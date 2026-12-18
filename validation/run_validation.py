import argparse
from datetime import datetime


def validate_velib_row(row: dict) -> tuple[bool, str | None]:
    station_code = (row.get("station_code") or "").strip()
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
        datetime.fromisoformat(str(recorded_at).replace("Z", "+00:00"))
    except ValueError:
        return False, "INVALID_TIMESTAMP"
    return True, None


def validate_meteo_row(row: dict) -> tuple[bool, str | None]:
    forecast_hour = row.get("forecast_hour")
    rain = row.get("rain_mm")
    temp = row.get("temperature_c")

    if not forecast_hour:
        return False, "MISSING_FORECAST_HOUR"
    try:
        datetime.fromisoformat(str(forecast_hour).replace("Z", "+00:00"))
    except ValueError:
        return False, "INVALID_TIMESTAMP"
    if rain is not None and rain < 0:
        return False, "NEGATIVE_RAIN"
    if temp is not None and (temp < -50 or temp > 60):
        return False, "OUT_OF_RANGE_TEMPERATURE"
    return True, None


def main() -> None:
    parser = argparse.ArgumentParser(description="Validation & rejets Menu 1 (Étape 3)")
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


if __name__ == "__main__":
    main()