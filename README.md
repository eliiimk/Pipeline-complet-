# Pipeline Menu 1 - Velib' & Meteo (Oracle + Airflow)

Pipeline de bout en bout pour le projet final Menu 1, orchestre avec Apache Airflow 3.3.2, stocke dans Oracle Free (staging, integration, mart) et observe via monitoring/metrics.py et monitoring/alerts.yml.

## Prerequis
- Docker Desktop (oracle-free sur le port 1521 et pile Airflow)
- Python 3.x (.venv local)
- Fichier .env en local (jamais committe dans Git)

## Demarrage rapide
1. docker ps -a && docker start oracle-free
2. cp -r ingest validation airflow/dags/pipeline_menu1_dag.py /Users/eliiimk/Documents/airflow/dags/
3. docker exec airflow-airflow-scheduler-1 airflow dags reserialize
4. docker exec airflow-airflow-scheduler-1 airflow dags trigger pipeline_menu1_velib_meteo

## Documentation
- docs/architecture.md
- docs/adr/001-oracle-schemas.md
- docs/adr/002-airflow-orchestration.md
- docs/adr/003-monitoring-alerts.md
- docs/runbook.md
