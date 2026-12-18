-- Table 1 : remplissage_station_heure
CREATE TABLE mart.remplissage_station_heure (
    station_code    VARCHAR2(32) NOT NULL,
    arrondissement  VARCHAR2(32),
    jour            DATE NOT NULL,
    heure           NUMBER(2) NOT NULL,
    taux_moyen      NUMBER(5,2),
    nb_releves      NUMBER(10) NOT NULL,
    CONSTRAINT pk_remplissage_station_heure PRIMARY KEY (station_code, jour, heure)
);

-- Table 2 : meteo_et_velos
CREATE TABLE mart.meteo_et_velos (
    jour                         DATE NOT NULL,
    heure                        NUMBER(2) NOT NULL,
    pluie_mm                     NUMBER(8,2),
    temperature                  NUMBER(6,2),
    velos_dispo                  NUMBER(10),
    variation_vs_heure_precedente NUMBER(10),
    CONSTRAINT pk_meteo_et_velos PRIMARY KEY (jour, heure)
);
