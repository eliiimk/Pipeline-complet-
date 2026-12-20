# ADR 001 — Séparation en 3 schémas Oracle (`staging`, `integration`, `mart`)

- **Statut** : Accepté
- **Date** : Décembre 2026

## Contexte
Un pipeline alimenté par des APIs externes peut subir des doublons, des champs manquants ou des relances manuelles (backfill).

## Décision
Séparer la base `oracle-free` en trois schémas distincts :
1. `staging` pour conserver la donnée brute ingérée.
2. `integration` pour les données nettoyées, idempotentes et la table `DATA_REJECTS`.
3. `mart` pour les vues/tables métier exposées à la BI.

## Conséquences
- **Positif** : traçabilité complète des rejets, relances sans doublon et isolation des droits (la BI ne lit que `mart`).
- **Coût** : un peu plus de scripts SQL de migration à maintenir (`db/migrations/`).
