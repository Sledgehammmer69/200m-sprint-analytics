import os
from pathlib import Path

import pandas as pd
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas


PROJECT_ROOT = Path(__file__).resolve().parents[1]

SESSIONS_CSV = PROJECT_ROOT / "data/processed/sessions_clean.csv"
ATTEMPTS_CSV = PROJECT_ROOT / "data/processed/attempts_clean.csv"


def get_snowflake_connection():
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        authenticator="SNOWFLAKE_JWT",
        private_key_file="/opt/airflow/secrets/sprint_dbt_rsa_key.p8",
        private_key_file_pwd=os.environ[
            "DBT_SNOWFLAKE_PRIVATE_KEY_PASSPHRASE"
        ],
        role="ACCOUNTADMIN",
        warehouse="COMPUTE_WH",
        database="SPRINT_DB",
        schema="RAW",
    )


def upsert_dataframe(cursor, connection, dataframe, table_name, key_column):
    staging_table = f"TEMP_{table_name}"

    cursor.execute(f"""
        CREATE OR REPLACE TEMPORARY TABLE {staging_table}
        LIKE {table_name}
    """)

    success, chunks, rows, output = write_pandas(
        connection,
        dataframe,
        staging_table,
        database="SPRINT_DB",
        schema="RAW",
        auto_create_table=False,
        overwrite=False,
    )

    if not success:
        raise RuntimeError(f"Failed to stage data for {table_name}")

    columns = list(dataframe.columns)
    update_columns = [column for column in columns if column != key_column]

    update_clause = ", ".join(
        f"target.{column} = source.{column}"
        for column in update_columns
    )

    insert_columns = ", ".join(columns)
    insert_values = ", ".join(
        f"source.{column}" for column in columns
    )

    cursor.execute(f"""
        MERGE INTO SPRINT_DB.RAW.{table_name} target
        USING SPRINT_DB.RAW.{staging_table} source
        ON target.{key_column} = source.{key_column}

        WHEN MATCHED THEN UPDATE SET
            {update_clause}

        WHEN NOT MATCHED THEN INSERT (
            {insert_columns}
        )
        VALUES (
            {insert_values}
        )
    """)

    print(f"{table_name}: {rows} rows staged and merged.")


def load_to_snowflake():
    sessions = pd.read_csv(SESSIONS_CSV)
    attempts = pd.read_csv(ATTEMPTS_CSV)

    sessions.columns = sessions.columns.str.upper()
    attempts.columns = attempts.columns.str.upper()

    connection = get_snowflake_connection()

    try:
        with connection.cursor() as cursor:
            upsert_dataframe(
                cursor,
                connection,
                sessions,
                "SESSIONS_RAW",
                "SESSION_ID",
            )

            upsert_dataframe(
                cursor,
                connection,
                attempts,
                "ATTEMPTS_RAW",
                "ATTEMPT_ID",
            )

        print("Snowflake RAW ingestion completed!")

    finally:
        connection.close()


if __name__ == "__main__":
    load_to_snowflake()