# Runbook operationnel - Pipeline Menu 1 (Velib' & Meteo)

## 1. Verifier l'etat des services
- Commande : docker ps -a
- Si oracle-free est arrete : docker start oracle-free
- Interface Airflow : http://localhost:8080 (DAG pipeline_menu1_velib_meteo)

## 2. Relancer un run
- Depause : docker exec airflow-airflow-scheduler-1 airflow dags unpause pipeline_menu1_velib_meteo
- Declenchement : docker exec airflow-airflow-scheduler-1 airflow dags trigger pipeline_menu1_velib_meteo
- Suivi : docker exec airflow-airflow-scheduler-1 airflow dags list-runs pipeline_menu1_velib_meteo

## 3. Diagnostic rapide
- Echec connecteur : verifier les logs de la tache rouge dans Airflow et l'etat d'oracle-free.
- Module Python introuvable : verifier ingest/ et validation/ dans /opt/airflow/dags et PYTHONPATH=/opt/airflow/dags.
- Pic de rejets : consulter integration.DATA_REJECTS dans SQL Developer.
- Donnees perimees : verifier que le DAG n'est pas en pause et relancer un run.

## 4. Securite
- Ne jamais committer .env ni d'identifiants Oracle.
