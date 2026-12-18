CREATE TABLE staging.velib_raw (
    id              RAW(16) DEFAULT SYS_GUID() PRIMARY KEY,
    station_code    VARCHAR2(32) NOT NULL,
    recorded_at     TIMESTAMP WITH TIME ZONE NOT NULL,
    bikes_available NUMBER(5),
    docks_available NUMBER(5),
    is_renting      NUMBER(1),
    is_returning    NUMBER(1),
    payload_hash    VARCHAR2(64) NOT NULL,
    ingested_at     TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT uq_velib_raw_hash UNIQUE (payload_hash)
);

CREATE TABLE staging.meteo_raw (
    id              RAW(16) DEFAULT SYS_GUID() PRIMARY KEY,
    forecast_hour   TIMESTAMP WITH TIME ZONE NOT NULL,
    rain_mm         NUMBER(8,2),
    temperature_c   NUMBER(6,2),
    payload_hash    VARCHAR2(64) NOT NULL,
    ingested_at     TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT uq_meteo_raw_hash UNIQUE (payload_hash)
);
EOF