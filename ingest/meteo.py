import argparse
from datetime import datetime, timezone
from pathlib import Path

from ingest.common import fetch_json_with_retry, save_checkpoint, sha256_payload

OPEN_METEO_PARIS_URL = (
    "https://api.open-meteo.com/v1/forecast"
    "?latitude=48.8566&longitude=2.3522"
    "&hourly=temperature_2m,precipitation&timezone=Europe%2FParis"
)
CHECKPOINT_PATH = Path(".checkpoints/meteo.json")


def fetch_meteo_records(url: str = OPEN_METEO_PARIS_URL) -> list[dict]:
    data = fetch_json_with_retry(url)
    hourly = data.get("hourly") or {}
    times = hourly.get("time") or []
    temps = hourly.get("temperature_2m") or []
    rains = hourly.get("precipitation") or []

    rows = []
    for idx, ts in enumerate(times):
        temp = temps[idx] if idx < len(temps) else None
        rain = rains[idx] if idx < len(rains) else None
        payload = {"forecast_hour": ts, "temperature_c": temp, "rain_mm": rain}
        rows.append(
            {
                "forecast_hour": ts,
                "temperature_c": temp,
                "rain_mm": rain,
                "payload_hash": sha256_payload(payload),
            }
        )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Connecteur Météo Open-Meteo Paris (Étape 2)")
    parser.add_argument("--dry-run", action="store_true", help="Affiche le résumé sans écrire en base")
    args = parser.parse_args()

    rows = fetch_meteo_records()
    unique_hashes = {r["payload_hash"] for r in rows}

    if not args.dry_run:
        save_checkpoint(
            CHECKPOINT_PATH,
            {
                "last_run_utc": datetime.now(timezone.utc).isoformat(),
                "fetched_rows": len(rows),
                "unique_hashes": len(unique_hashes),
            },
        )

    print(f"meteo: {len(rows)} heures récupérées, {len(unique_hashes)} empreintes uniques")


if __name__ == "__main__":
    main()
