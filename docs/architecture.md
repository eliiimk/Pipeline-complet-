# Architecture — Pipeline Menu 1 (Vélib' & Météo)

## Vue d'ensemble
Le pipeline collecte les données temps réel **Vélib'** et **Météo**, les stocke de façon idempotente dans **Oracle Free**, valide la qualité avec mise en quarantaine des rejets, puis expose des tables analytiques (`mart`) prêtes pour la BI.

## Flux de données
1. **Sources** : APIs Vélib' et Météo.
2. **Ingestion (`ingest/`)** : connecteurs Python idempotents (calcul d'empreintes uniques pour éviter les doublons lors des relances ou backfills).
3. **Stockage Oracle (`oracle-free`, port 1521)** :
   - **`staging`** : données brutes (`VELIB_RAW`, `METEO_RAW`).
   - **`integration`** : données typées, dédupliquées et contrôlées (`VELIB_STATION_STATUS`, `METEO_HOURLY`) + quarantaine (`DATA_REJECTS`).
   - **`mart`** : agrégats prêts pour la consommation analytique (`REMPLISSAGE_STATION_HEURE`, `METEO_ET_VELOS`).
4. **Orchestration (`airflow/`)** : DAG `pipeline_menu1_velib_meteo` sur Apache Airflow 3.3.2 (`[ingest_velib, ingest_meteo] >> validate_data >> refresh_mart`).
5. **Observabilité (`monitoring/`)** : serveur HTTP de métriques Prometheus (`port 8000`) et règles d'alerte (`alerts.yml`).

## Sécurité et hygiène
- Aucun secret ni fichier `.env` n'est versionné dans Git.
- L'accès BI se fait en lecture seule sur le schéma `mart`.
