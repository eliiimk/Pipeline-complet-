import argparse
from datetime import datetime, timezone
from pathlib import Path

from ingest.common import fetch_json_with_retry, save_checkpoint, sha256_payload
from ingest.db_velib import upsert_velib_rows

VELIB_STATUS_URL = (
    "https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/"
    "velib-disponibilite-en-temps-reel/records?limit=100"
)
CHECKPOINT_PATH = Path(".checkpoints/velib.json")


def fetch_velib_records(url: str = VELIB_STATUS_URL, max_pages: int = 20) -> list[dict]:
    rows = []
    offset = 0
    for _ in range(max_pages):
        paged_url = f"{url}&offset={offset}" if "limit=" in url else url
        data = fetch_json_with_retry(paged_url)
        results = data.get("results") or []
        if not results:
            break
        for item in results:
            payload = {
                "stationcode": item.get("stationcode"),
                "duedate": item.get("duedate"),
                "numbikesavailable": item.get("numbikesavailable"),
                "numdocksavailable": item.get("numdocksavailable"),
                "is_renting": item.get("is_renting"),
                "is_returning": item.get("is_returning"),
            }
            rows.append(
                {
                    "station_code": str(payload["stationcode"] or ""),
                    "recorded_at": payload["duedate"] or datetime.now(timezone.utc).isoformat(),
                    "bikes_available": payload["numbikesavailable"],
                    "docks_available": payload["numdocksavailable"],
                    "is_renting": 1 if str(payload["is_renting"]).lower() in ("oui", "1", "true") else 0,
                    "is_returning": 1 if str(payload["is_returning"]).lower() in ("oui", "1", "true") else 0,
                    "payload_hash": sha256_payload(payload),
                }
            )
        if len(results) < 100:
            break
        offset += len(results)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Connecteur Vélib' (Étape 2)")
    parser.add_argument("--dry-run", action="store_true", help="Affiche le résumé sans écrire en base")
    args = parser.parse_args()

    rows = fetch_velib_records()
    unique_hashes = {r["payload_hash"] for r in rows if r["station_code"]}

    merged = 0
    if not args.dry_run:
        merged = upsert_velib_rows(rows)
        save_checkpoint(
            CHECKPOINT_PATH,
            {
                "last_run_utc": datetime.now(timezone.utc).isoformat(),
                "fetched_rows": len(rows),
                "unique_hashes": len(unique_hashes),
                "merged_rows": merged,
            },
        )

    print(
        f"velib: {len(rows)} lignes récupérées, {len(unique_hashes)} empreintes uniques"
        + ("" if args.dry_run else f", {merged} lignes fusionnées/insérées")
    )


if __name__ == "__main__":
    main()