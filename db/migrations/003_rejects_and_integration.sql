-- Table de rejets (avec raison explicite)
CREATE TABLE staging.data_rejects (
    reject_id      RAW(16) DEFAULT SYS_GUID() PRIMARY KEY,
    source_name    VARCHAR2(32) NOT NULL,
    payload_hash   VARCHAR2(64),
    reject_reason  VARCHAR2(255) NOT NULL,
    raw_excerpt    VARCHAR2(2000),
    rejected_at    TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL
);

-- Tables d'intégration : une ligne par clé métier (relançables)
CREATE TABLE integration.velib_station_status (
    station_code    VARCHAR2(32) PRIMARY KEY,
    recorded_at     TIMESTAMP WITH TIME ZONE NOT NULL,
    bikes_available NUMBER(5) NOT NULL,
    docks_available NUMBER(5) NOT NULL,
    is_renting      NUMBER(1) NOT NULL,
    is_returning    NUMBER(1) NOT NULL,
    payload_hash    VARCHAR2(64) NOT NULL,
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL
);

CREATE TABLE integration.meteo_hourly (
    forecast_hour   TIMESTAMP WITH TIME ZONE PRIMARY KEY,
    rain_mm         NUMBER(8,2),
    temperature_c   NUMBER(6,2),
    payload_hash    VARCHAR2(64) NOT NULL,
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL
);