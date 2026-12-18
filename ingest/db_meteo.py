from datetime import datetime
from ingest.db import get_connection

MERGE_SQL = """
MERGE INTO staging.meteo_raw tgt
USING (
    SELECT
        :forecast_hour AS forecast_hour,
        :rain_mm       AS rain_mm,
        :temperature_c AS temperature_c,
        :payload_hash  AS payload_hash
    FROM dual
) src
ON (tgt.payload_hash = src.payload_hash)
WHEN NOT MATCHED THEN
    INSERT (
        forecast_hour,
        rain_mm,
        temperature_c,
        payload_hash
    )
    VALUES (
        src.forecast_hour,
        src.rain_mm,
        src.temperature_c,
        src.payload_hash
    )
"""


def upsert_meteo_rows(rows: list[dict]) -> int:
    if not rows:
        return 0

    payloads = [
        {
            "forecast_hour": datetime.fromisoformat(r["forecast_hour"]),
            "rain_mm": r["rain_mm"],
            "temperature_c": r["temperature_c"],
            "payload_hash": r["payload_hash"],
        }
        for r in rows
        if r.get("forecast_hour")
    ]

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.executemany(MERGE_SQL, payloads)
            merged = cur.rowcount
        conn.commit()
    return merged
