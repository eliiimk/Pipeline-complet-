CREATE TABLE staging.velib_stations_ref (
    station_code    VARCHAR2(32) PRIMARY KEY,
    station_name    VARCHAR2(255),
    arrondissement  VARCHAR2(32),
    latitude        NUMBER(9,6),
    longitude       NUMBER(9,6),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL
);