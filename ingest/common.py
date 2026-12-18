import hashlib
import gzip
import json
import time
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError, HTTPError


def sha256_payload(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def fetch_json_with_retry(url: str, retries: int = 3, base_backoff: float = 1.5, timeout: int = 20) -> dict:
    last_exc = None
    for attempt in range(retries):
        try:
            with urlopen(url, timeout=timeout) as resp:
                raw = resp.read()
                encoding = (resp.headers.get("Content-Encoding") or "").lower()
                if "gzip" in encoding or raw[:2] == b"\x1f\x8b":
                    raw = gzip.decompress(raw)
                return json.loads(raw.decode("utf-8"))
        except (HTTPError, URLError, TimeoutError) as exc:
            last_exc = exc
            if attempt == retries - 1:
                break
            time.sleep(base_backoff * (2 ** attempt))
    raise RuntimeError(f"Échec appel HTTP après {retries} essais sur {url}: {last_exc}")


def load_checkpoint(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save_checkpoint(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")