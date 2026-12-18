-- 1. remplissage_station_heure
MERGE INTO mart.remplissage_station_heure tgt
USING (
    SELECT
        v.station_code,
        r.arrondissement,
        TRUNC(CAST(v.recorded_at AS DATE)) AS jour,
        EXTRACT(HOUR FROM CAST(v.recorded_at AS TIMESTAMP AT TIME ZONE 'Europe/Paris')) AS heure,
        ROUND(
            AVG(
                CASE
                    WHEN (v.bikes_available + v.docks_available) > 0
                    THEN (v.bikes_available / (v.bikes_available + v.docks_available)) * 100
                END
            ),
            2
        ) AS taux_moyen,
        COUNT(*) AS nb_releves
    FROM integration.velib_station_status v
    LEFT JOIN staging.velib_stations_ref r
        ON r.station_code = v.station_code
    GROUP BY
        v.station_code,
        r.arrondissement,
        TRUNC(CAST(v.recorded_at AS DATE)),
        EXTRACT(HOUR FROM CAST(v.recorded_at AS TIMESTAMP AT TIME ZONE 'Europe/Paris'))
) src
ON (
    tgt.station_code = src.station_code
    AND tgt.jour = src.jour
    AND tgt.heure = src.heure
)
WHEN MATCHED THEN
    UPDATE SET
        tgt.arrondissement = src.arrondissement,
        tgt.taux_moyen     = src.taux_moyen,
        tgt.nb_releves     = src.nb_releves
WHEN NOT MATCHED THEN
    INSERT (station_code, arrondissement, jour, heure, taux_moyen, nb_releves)
    VALUES (src.station_code, src.arrondissement, src.jour, src.heure, src.taux_moyen, src.nb_releves);

-- 2. meteo_et_velos
MERGE INTO mart.meteo_et_velos tgt
USING (
    WITH velib_h AS (
        SELECT
            TRUNC(CAST(recorded_at AS DATE)) AS jour,
            EXTRACT(HOUR FROM CAST(recorded_at AS TIMESTAMP AT TIME ZONE 'Europe/Paris')) AS heure,
            SUM(bikes_available) AS velos_dispo
        FROM integration.velib_station_status
        GROUP BY
            TRUNC(CAST(recorded_at AS DATE)),
            EXTRACT(HOUR FROM CAST(recorded_at AS TIMESTAMP AT TIME ZONE 'Europe/Paris'))
    ),
    meteo_h AS (
        SELECT
            TRUNC(CAST(forecast_hour AS DATE)) AS jour,
            EXTRACT(HOUR FROM CAST(forecast_hour AS TIMESTAMP AT TIME ZONE 'Europe/Paris')) AS heure,
            AVG(rain_mm) AS pluie_mm,
            AVG(temperature_c) AS temperature
        FROM integration.meteo_hourly
        GROUP BY
            TRUNC(CAST(forecast_hour AS DATE)),
            EXTRACT(HOUR FROM CAST(forecast_hour AS TIMESTAMP AT TIME ZONE 'Europe/Paris'))
    ),
    joined AS (
        SELECT
            COALESCE(v.jour, m.jour) AS jour,
            COALESCE(v.heure, m.heure) AS heure,
            m.pluie_mm,
            m.temperature,
            v.velos_dispo,
            v.velos_dispo - LAG(v.velos_dispo) OVER (
                ORDER BY COALESCE(v.jour, m.jour), COALESCE(v.heure, m.heure)
            ) AS variation_vs_heure_precedente
        FROM velib_h v
        FULL OUTER JOIN meteo_h m
            ON v.jour = m.jour AND v.heure = m.heure
    )
    SELECT * FROM joined
) src
ON (tgt.jour = src.jour AND tgt.heure = src.heure)
WHEN MATCHED THEN
    UPDATE SET
        tgt.pluie_mm                      = src.pluie_mm,
        tgt.temperature                   = src.temperature,
        tgt.velos_dispo                   = src.velos_dispo,
        tgt.variation_vs_heure_precedente = src.variation_vs_heure_precedente
WHEN NOT MATCHED THEN
    INSERT (jour, heure, pluie_mm, temperature, velos_dispo, variation_vs_heure_precedente)
    VALUES (src.jour, src.heure, src.pluie_mm, src.temperature, src.velos_dispo, src.variation_vs_heure_precedente);

COMMIT;