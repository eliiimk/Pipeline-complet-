-- Rafraîchissement idempotent des tables MART (Menu 1 : Vélib' et Météo)

-- 1. Table : mart.remplissage_station_heure
MERGE INTO mart.remplissage_station_heure tgt
USING (
    SELECT
        s.station_code,
        r.arrondissement,
        TRUNC(CAST(s.recorded_at AT TIME ZONE 'Europe/Paris' AS DATE)) AS jour,
        TO_NUMBER(TO_CHAR(s.recorded_at AT TIME ZONE 'Europe/Paris', 'HH24')) AS heure,
        ROUND(
            AVG(
                CASE
                    WHEN (s.bikes_available + s.docks_available) > 0
                        THEN (s.bikes_available * 100.0) / (s.bikes_available + s.docks_available)
                    ELSE NULL
                END
            ),
            2
        ) AS taux_moyen,
        COUNT(*) AS nb_releves
    FROM integration.velib_station_status s
    LEFT JOIN staging.velib_stations_ref r
        ON s.station_code = r.station_code
    GROUP BY
        s.station_code,
        r.arrondissement,
        TRUNC(CAST(s.recorded_at AT TIME ZONE 'Europe/Paris' AS DATE)),
        TO_NUMBER(TO_CHAR(s.recorded_at AT TIME ZONE 'Europe/Paris', 'HH24'))
) src
ON (
    tgt.station_code = src.station_code
    AND tgt.jour = src.jour
    AND tgt.heure = src.heure
)
WHEN MATCHED THEN UPDATE SET
    tgt.arrondissement = src.arrondissement,
    tgt.taux_moyen     = src.taux_moyen,
    tgt.nb_releves     = src.nb_releves
WHEN NOT MATCHED THEN INSERT (
    station_code,
    arrondissement,
    jour,
    heure,
    taux_moyen,
    nb_releves
) VALUES (
    src.station_code,
    src.arrondissement,
    src.jour,
    src.heure,
    src.taux_moyen,
    src.nb_releves
);

-- 2. Table : mart.meteo_et_velos
MERGE INTO mart.meteo_et_velos tgt
USING (
    SELECT
        j.jour,
        j.heure,
        j.pluie_mm,
        j.temperature,
        j.velos_dispo,
        j.velos_dispo - LAG(j.velos_dispo) OVER (ORDER BY j.jour, j.heure) AS variation_vs_heure_precedente
    FROM (
        SELECT
            COALESCE(v.jour, m.jour)   AS jour,
            COALESCE(v.heure, m.heure) AS heure,
            m.pluie_mm,
            m.temperature,
            v.velos_dispo
        FROM (
            SELECT
                TRUNC(CAST(recorded_at AT TIME ZONE 'Europe/Paris' AS DATE)) AS jour,
                TO_NUMBER(TO_CHAR(recorded_at AT TIME ZONE 'Europe/Paris', 'HH24')) AS heure,
                SUM(bikes_available) AS velos_dispo
            FROM integration.velib_station_status
            GROUP BY
                TRUNC(CAST(recorded_at AT TIME ZONE 'Europe/Paris' AS DATE)),
                TO_NUMBER(TO_CHAR(recorded_at AT TIME ZONE 'Europe/Paris', 'HH24'))
        ) v
        FULL OUTER JOIN (
            SELECT
                TRUNC(CAST(forecast_hour AS DATE)) AS jour,
                TO_NUMBER(TO_CHAR(forecast_hour, 'HH24')) AS heure,
                AVG(rain_mm) AS pluie_mm,
                AVG(temperature_c) AS temperature
            FROM integration.meteo_hourly
            GROUP BY
                TRUNC(CAST(forecast_hour AS DATE)),
                TO_NUMBER(TO_CHAR(forecast_hour, 'HH24'))
        ) m
            ON v.jour = m.jour
           AND v.heure = m.heure
    ) j
) src
ON (
    tgt.jour = src.jour
    AND tgt.heure = src.heure
)
WHEN MATCHED THEN UPDATE SET
    tgt.pluie_mm                      = src.pluie_mm,
    tgt.temperature                   = src.temperature,
    tgt.velos_dispo                   = src.velos_dispo,
    tgt.variation_vs_heure_precedente = src.variation_vs_heure_precedente
WHEN NOT MATCHED THEN INSERT (
    jour,
    heure,
    pluie_mm,
    temperature,
    velos_dispo,
    variation_vs_heure_precedente
) VALUES (
    src.jour,
    src.heure,
    src.pluie_mm,
    src.temperature,
    src.velos_dispo,
    src.variation_vs_heure_precedente
);

COMMIT;