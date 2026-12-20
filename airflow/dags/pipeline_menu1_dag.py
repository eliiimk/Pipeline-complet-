from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

DEFAULT_ARGS = {
    "owner": "data-eng",
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}

DAG_ENV = {
    "PYTHONPATH": "/opt/airflow/dags",
}

with DAG(
    dag_id="pipeline_menu1_velib_meteo",
    default_args=DEFAULT_ARGS,
    start_date=datetime(2026, 12, 18),
    schedule="@daily",
    catchup=False,
    tags=["menu1", "velib", "meteo", "oracle"],
) as dag:
    ingest_velib = BashOperator(
        task_id="ingest_velib",
        bash_command="cd /opt/airflow/dags && python -m ingest.velib",
        env=DAG_ENV,
        append_env=True,
    )

    ingest_meteo = BashOperator(
        task_id="ingest_meteo",
        bash_command="cd /opt/airflow/dags && python -m ingest.meteo",
        env=DAG_ENV,
        append_env=True,
    )

    validate_data = BashOperator(
        task_id="validate_data",
        bash_command="cd /opt/airflow/dags && python -m validation.run_validation",
        env=DAG_ENV,
        append_env=True,
    )

    refresh_mart = BashOperator(
        task_id="refresh_mart",
        bash_command=(
            "cd /opt/airflow/dags && python -c \""
            "import os, pathlib, oracledb; "
            "sql = pathlib.Path('db/refresh_mart.sql').read_text(encoding='utf-8'); "
            "conn = oracledb.connect("
            "user=os.environ.get('ORACLE_USER') or os.environ.get('MART_USER') or os.environ.get('DB_USER', 'staging'), "
            "password=os.environ.get('ORACLE_PASSWORD') or os.environ.get('MART_PASSWORD') or os.environ['DB_PASSWORD'], "
            "dsn=os.environ.get('ORACLE_DSN') or os.environ.get('DB_DSN', 'localhost:1521/FREEPDB1')"
            "); "
            "cur = conn.cursor(); "
            "[cur.execute(s.strip()) for s in sql.split(';') if s.strip()]; "
            "conn.commit(); "
            "cur.close(); conn.close(); "
            "print('refresh_mart OK')\""
        ),
        env=DAG_ENV,
        append_env=True,
    )

    [ingest_velib, ingest_meteo] >> validate_data >> refresh_mart