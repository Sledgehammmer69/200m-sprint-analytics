import os
from pathlib import Path

import snowflake.connector
from cryptography.hazmat.primitives import serialization

def get_connection():
    """Create an authenticated Snowflake connection using RSA key-pair auth."""

    private_key_path = Path(__file__).resolve().parents[1] / "airflow" / "secrets" / "sprint_dbt_rsa_key.p8"
    passphrase = os.environ.get(
        "DBT_SNOWFLAKE_PRIVATE_KEY_PASSPHRASE"
    )

    if not passphrase:
        raise EnvironmentError(
            "Snowflake private key passphrase environment variable is missing."
        )

    with open(private_key_path, "rb") as key_file:
        private_key = serialization.load_pem_private_key(
            key_file.read(),
            password=passphrase.encode(),
        )

    private_key_der = private_key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )

    connection = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        authenticator="SNOWFLAKE_JWT",
        private_key=private_key_der,
        role="ACCOUNTADMIN",
        warehouse="COMPUTE_WH",
        database="SPRINT_DB",
        schema="ANALYTICS",
        enable_server_session_keep_alive_auto_detection=True,
    )

    return connection