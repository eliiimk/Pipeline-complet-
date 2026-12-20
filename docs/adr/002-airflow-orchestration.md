# ADR 002 — Orchestration avec Airflow 3.3.2 et `PYTHONPATH` explicite

- **Statut** : Accepté
- **Date** : Décembre 2026

## Contexte
Les scripts `ingest/` et `validation/` doivent être exécutés de façon fiable par le worker Docker Airflow, avec reprise sur erreur.

## Décision
- Utiliser un DAG dédié `pipeline_menu1_velib_meteo` avec 2 tentatives (`retries: 2`, `retry_delay: 2 min`).
- Copier/monter `ingest/` et `validation/` dans `/opt/airflow/dags` et définir explicitement `PYTHONPATH=/opt/airflow/dags` dans chaque `BashOperator`.

## Conséquences
- **Positif** : exécution reproductible dans le conteneur et gestion claire des dépendances entre tâches.
- **Point de vigilance** : penser à resynchroniser `/opt/airflow/dags` après modification locale (ou monter le volume directement dans Docker Compose).
