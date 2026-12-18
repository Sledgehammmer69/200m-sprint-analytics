from datetime import datetime

from airflow import DAG
from airflow.providers.standard.operators.bash import BashOperator


PROJECT_DIR = "/opt/sprint-project"
DBT_PROJECT_DIR = f"{PROJECT_DIR}/sprint_analytics"
DBT_PROFILES_DIR = "/opt/airflow/config/dbt"


with DAG(
    dag_id="sprint_analytics_pipeline",
    description="200m sprint analytics end-to-end data pipeline",
    start_date=datetime(2026, 12, 1),
    schedule=None,
    catchup=False,
    tags=["sprint", "snowflake", "dbt"],
) as dag:

    ingest_excel = BashOperator(
        task_id="ingest_excel",
        bash_command=(
            f"python {PROJECT_DIR}/ingestion/read_excel.py"
        ),
    )

    load_snowflake = BashOperator(
        task_id="load_snowflake",
        bash_command=(
            f"python {PROJECT_DIR}/ingestion/snowflake_loader.py"
        ),
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=(
            "export DBT_TARGET_PATH=/tmp/dbt-target && "
            "dbt --log-path /tmp/dbt-logs "
            f"run --project-dir {DBT_PROJECT_DIR} "
            f"--profiles-dir {DBT_PROFILES_DIR}"
        ),
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=(
            "export DBT_TARGET_PATH=/tmp/dbt-target && "
            "dbt --log-path /tmp/dbt-logs "
            f"test --project-dir {DBT_PROJECT_DIR} "
            f"--profiles-dir {DBT_PROFILES_DIR}"
        ),
    )

    ingest_excel >> load_snowflake >> dbt_run >> dbt_test
