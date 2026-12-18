from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

DEFAULT_ARGS = {
    "owner": "data-eng",
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="pipeline_menu1_velib_meteo",
    default_args=DEFAULT_ARGS,
    start_date=datetime(2026, 12, 18),
    schedule="*/15 * * * *",
    catchup=False,
    tags=["menu1", "velib", "meteo", "oracle"],
) as dag:
    ingest_velib = BashOperator(
        task_id="ingest_velib",
        bash_command="python -m ingest.velib --dry-run",
    )
    ingest_meteo = BashOperator(
        task_id="ingest_meteo",
        bash_command="python -m ingest.meteo --dry-run",
    )
    validate_data = BashOperator(
        task_id="validate_data",
        bash_command="python -m validation.run_validation --self-test",
    )
    refresh_mart = BashOperator(
        task_id="refresh_mart",
        bash_command="echo 'Exécuter db/refresh_mart.sql via sqlplus / oracledb'",
    )

    [ingest_velib, ingest_meteo] >> validate_data >> refresh_mart
