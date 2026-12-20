# ADR 003 — Observabilité par 4 signaux et alertes Prometheus

- **Statut** : Accepté
- **Date** : Décembre 2026

## Contexte
Une panne silencieuse ou un pic de rejets doit être détecté rapidement sans fouiller manuellement les logs.

## Décision
Exposer **4 métriques** via `monitoring/metrics.py` (port `8000`) :
1. Statut d'exécution par connecteur (`connector`, `status`).
2. Volume de lignes (`pipeline_connector_rows_total`).
3. Volume de rejets (`pipeline_validation_rejects_total`).
4. Fraîcheur des données (`pipeline_data_freshness_seconds`).

Coupler ces métriques à des règles Prometheus (`monitoring/alerts.yml`) pour les échecs critiques, les pics de rejets (> 5) et la donnée périmée (> 1 h).

## Conséquences
- **Positif** : visibilité immédiate sur la santé du pipeline et base prête pour un dashboard Grafana.
- **Action restante** : renseigner les champs `action` et `owner` dans chaque alerte pour l'astreinte.
