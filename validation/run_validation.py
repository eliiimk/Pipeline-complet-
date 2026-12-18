import argparse
import ast
import json
import os
from datetime import datetime, timezone
from decimal import Decimal

import oracledb

from ingest.db import get_connection


SELECT_VELIB_STAGING_SQL = """
SELECT payload_hash, payload
FROM staging.velib_raw
WHERE payload IS NOT NULL
"""

SELECT_METEO_STAGING_SQL = """
SELECT payload_hash, payload
FROM staging.meteo_raw
WHERE payload IS NOT NULL
"""

INSERT_REJECT_SQL = """
INSERT INTO staging.data_rejects (
    source_name,
    payload_hash,
    reject_reason,
    raw_excerpt
)
SELECT
    :source_name,
    :payload_hash,
    :reject_reason,
    :raw_excerpt
FROM dual
WHERE NOT EXISTS (
    SELECT 1
    FROM staging.data_rejects d
    WHERE d.source_name = :source_name
      AND d.payload_hash = :payload_hash
      AND d.reject_reason = :reject_reason
)
"""

MERGE_VELIB_SQL = """
MERGE INTO integration.velib_station_status tgt
USING (
    SELECT
        :station_code    AS station_code,
        :recorded_at     AS recorded_at,
        :bikes_available AS bikes_available,
        :docks_available AS docks_available,
        :is_renting      AS is_renting,
        :is_returning    AS is_returning,
        :payload_hash    AS payload_hash
    FROM dual
) src
ON (tgt.station_code = src.station_code)
WHEN MATCHED THEN UPDATE SET
    tgt.recorded_at     = src.recorded_at,
    tgt.bikes_available = src.bikes_available,
    tgt.docks_available = src.docks_available,
    tgt.is_renting      = src.is_renting,
    tgt.is_returning    = src.is_returning,
    tgt.payload_hash    = src.payload_hash,
    tgt.updated_at      = SYSTIMESTAMP
WHEN NOT MATCHED THEN INSERT (
    station_code, recorded_at, bikes_available, docks_available,
    is_renting, is_returning, payload_hash
) VALUES (
    src.station_code, src.recorded_at, src.bikes_available, src.docks_available,
    src.is_renting, src.is_returning, src.payload_hash
)
"""

MERGE_METEO_SQL = """
MERGE INTO integration.meteo_hourly tgt
USING (
    SELECT
        :forecast_hour AS forecast_hour,
        :rain_mm       AS rain_mm,
        :temperature_c AS temperature_c,
        :payload_hash  AS payload_hash
    FROM dual
) src
ON (tgt.forecast_hour = src.forecast_hour)
WHEN MATCHED THEN UPDATE SET
    tgt.rain_mm       = src.rain_mm,
    tgt.temperature_c = src.temperature_c,
    tgt.payload_hash  = src.payload_hash,
    tgt.updated_at    = SYSTIMESTAMP
WHEN NOT MATCHED THEN INSERT (
    forecast_hour, rain_mm, temperature_c, payload_hash
) VALUES (
    src.forecast_hour, src.rain_mm, src.temperature_c, src.payload_hash
)
"""


def _parse_payload(raw_val) -> dict:
    text = raw_val.read() if hasattr(raw_val, "read") else str(raw_val)
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    data = eval(text, {"__builtins__": {}}, {"Decimal": Decimal})
    if not isinstance(data, dict):
        raise ValueError("Payload is not a dict")
    return data


def _to_float(val):
    if val is None:
        return None
    if isinstance(val, Decimal):
        return float(val)
    return float(val)


def _to_int(val):
    if val is None:
        return None
    if isinstance(val, Decimal):
        return int(val)
    return int(val)


def _to_aware_datetime(value) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, (int, float, Decimal)):
        return datetime.fromtimestamp(float(value), tz=timezone.utc)
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def validate_velib_row(row: dict) -> tuple[bool, str | None]:
    station_code = str(row.get("station_code") or "").strip()
    bikes = row.get("bikes_available")
    docks = row.get("docks_available")
    recorded_at = row.get("recorded_at")

    if not station_code:
        return False, "MISSING_STATION_CODE"
    if bikes is None or docks is None:
        return False, "MISSING_COUNTS"
    if bikes < 0 or docks < 0:
        return False, "NEGATIVE_COUNTS"
    if row.get("is_renting") == 0 and row.get("is_returning") == 0:
        return False, "STATION_CLOSED_OR_MAINTENANCE"
    if not recorded_at:
        return False, "MISSING_RECORDED_AT"
    try:
        _to_aware_datetime(recorded_at)
    except (ValueError, TypeError):
        return False, "INVALID_TIMESTAMP"
    return True, None


def validate_meteo_row(row: dict) -> tuple[bool, str | None]:
    forecast_hour = row.get("forecast_hour")
    rain = row.get("rain_mm")
    temp = row.get("temperature_c")

    if not forecast_hour:
        return False, "MISSING_FORECAST_HOUR"
    try:
        _to_aware_datetime(forecast_hour)
    except (ValueError, TypeError):
        return False, "INVALID_TIMESTAMP"
    if rain is not None and rain < 0:
        return False, "NEGATIVE_RAIN"
    if temp is not None and (temp < -50 or temp > 60):
        return False, "OUT_OF_RANGE_TEMPERATURE"
    return True, None


def _get_integration_connection():
    user = os.getenv("INT_USER", "integration")
    password = os.getenv("INT_PASSWORD", "")
    dsn = os.getenv("ORACLE_DSN") or os.getenv("DB_DSN", "localhost:1521/FREEPDB1")
    return oracledb.connect(user=user, password=password, dsn=dsn)


def run_pipeline() -> None:
    velib_ok = velib_ko = 0
    meteo_ok = meteo_ko = 0

    with get_connection() as staging_conn, _get_integration_connection() as int_conn:
        s_cur = staging_conn.cursor()
        i_cur = int_conn.cursor()
        try:
            # 1. Vélib'
            s_cur.execute(SELECT_VELIB_STAGING_SQL)
            for payload_hash, raw_payload in s_cur.fetchall():
                try:
                    p = _parse_payload(raw_payload)
                except Exception:
                    velib_ko += 1
                    s_cur.execute(
                        INSERT_REJECT_SQL,
                        {
                            "source_name": "velib",
                            "payload_hash": payload_hash,
                            "reject_reason": "INVALID_PAYLOAD",
                            "raw_excerpt": str(raw_payload)[:400],
                        },
                    )
                    continue

                row = {
                    "station_code": p.get("stationCode") or p.get("station_id"),
                    "recorded_at": p.get("last_reported"),
                    "bikes_available": _to_int(p.get("num_bikes_available")),
                    "docks_available": _to_int(p.get("numDocksAvailable")),
                    "is_renting": _to_int(p.get("is_renting")),
                    "is_returning": _to_int(p.get("is_returning")),
                }
                valid, reason = validate_velib_row(row)
                if not valid:
                    velib_ko += 1
                    s_cur.execute(
                        INSERT_REJECT_SQL,
                        {
                            "source_name": "velib",
                            "payload_hash": payload_hash,
                            "reject_reason": reason,
                            "raw_excerpt": str(row)[:400],
                        },
                    )
                    continue

                i_cur.execute(
                    MERGE_VELIB_SQL,
                    {
                        "station_code": str(row["station_code"]).strip(),
                        "recorded_at": _to_aware_datetime(row["recorded_at"]),
                        "bikes_available": row["bikes_available"],
                        "docks_available": row["docks_available"],
                        "is_renting": row["is_renting"] if row["is_renting"] is not None else 0,
                        "is_returning": row["is_returning"] if row["is_returning"] is not None else 0,
                        "payload_hash": payload_hash,
                    },
                )
                velib_ok += 1

            # 2. Météo
            s_cur.execute(SELECT_METEO_STAGING_SQL)
            for payload_hash, raw_payload in s_cur.fetchall():
                try:
                    p = _parse_payload(raw_payload)
                except Exception:
                    meteo_ko += 1
                    s_cur.execute(
                        INSERT_REJECT_SQL,
                        {
                            "source_name": "meteo",
                            "payload_hash": payload_hash,
                            "reject_reason": "INVALID_PAYLOAD",
                            "raw_excerpt": str(raw_payload)[:400],
                        },
                    )
                    continue

                current = p.get("current") if isinstance(p.get("current"), dict) else p
                rain_val = current.get("rain", current.get("precipitation", 0.0))
                row = {
                    "forecast_hour": current.get("time"),
                    "rain_mm": _to_float(rain_val),
                    "temperature_c": _to_float(current.get("temperature_2m")),
                }
                valid, reason = validate_meteo_row(row)
                if not valid:
                    meteo_ko += 1
                    s_cur.execute(
                        INSERT_REJECT_SQL,
                        {
                            "source_name": "meteo",
                            "payload_hash": payload_hash,
                            "reject_reason": reason,
                            "raw_excerpt": str(row)[:400],
                        },
                    )
                    continue

                dt_naive = _to_aware_datetime(row["forecast_hour"]).astimezone(timezone.utc).replace(tzinfo=None)
                i_cur.execute(
                    MERGE_METEO_SQL,
                    {
                        "forecast_hour": dt_naive,
                        "rain_mm": row["rain_mm"],
                        "temperature_c": row["temperature_c"],
                        "payload_hash": payload_hash,
                    },
                )
                meteo_ok += 1

            staging_conn.commit()
            int_conn.commit()
            print(f"velib: ok={velib_ok}, rejects={velib_ko} | meteo: ok={meteo_ok}, rejects={meteo_ko}")
        finally:
            s_cur.close()
            i_cur.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Validation, rejets & intégration Menu 1 (Étape 3)")
    parser.add_argument("--self-test", action="store_true", help="Teste les règles sur un jeu d'exemple")
    args = parser.parse_args()

    if args.self_test:
        sample_velib = [
            {"station_code": "16107", "recorded_at": "2026-12-18T15:00:00+00:00", "bikes_available": 10, "docks_available": 15, "is_renting": 1, "is_returning": 1},
            {"station_code": "99999", "recorded_at": "2026-12-18T15:00:00+00:00", "bikes_available": -1, "docks_available": 10, "is_renting": 1, "is_returning": 1},
        ]
        ok_v = [r for r in sample_velib if validate_velib_row(r)[0]]
        ko_v = [(r, validate_velib_row(r)[1]) for r in sample_velib if not validate_velib_row(r)[0]]
        print(f"velib self-test: ok={len(ok_v)}, rejects={ko_v}")
        return

    run_pipeline()


if __name__ == "__main__":
    main()