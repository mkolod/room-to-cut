"""Paths, downloads and their provenance log.

Raw files are fetched once into data/raw/<source>/<YYYY-MM-DD>/ and never edited. Every fetch
appends a record (URL, time, bytes, sha256, HTTP validators) to data/provenance.jsonl, which is
committed, so each result can be traced to the exact raw bytes it came from.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[3]
PROVENANCE_LOG = ROOT / "data" / "provenance.jsonl"
USER_AGENT = "roomtocut-research/0.1 (+https://github.com/mkolod/room-to-cut)"
# Connect timeout short enough that a dead IPv6 route falls through to IPv4 quickly.
TIMEOUT = (10, 300)


def paths() -> dict[str, Path]:
    cfg = yaml.safe_load((ROOT / "config" / "paths.yaml").read_text())
    return {k: ROOT / v for k, v in cfg.items()}


def sources() -> dict[str, dict]:
    """Source registry (URL, licence, terms, redistribution) from config/sources.yaml."""
    return yaml.safe_load((ROOT / "config" / "sources.yaml").read_text())["sources"]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _rel(path: Path) -> str:
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def http_session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    return s


def fetch(source: str, url: str, filename: str, *, date: str | None = None,
          raw_dir: Path | None = None, log: Path | None = None, session=None,
          headers: dict | None = None) -> Path:
    """Download url to <raw>/<source>/<date>/<filename> once; log provenance; return the path.

    An existing file for the same source, date and name is never overwritten: re-running on the
    same day reuses it, and a pull on a later day goes in a new dated directory.
    """
    date = date or dt.date.today().isoformat()
    raw_dir = raw_dir or paths()["raw"]
    log = log or PROVENANCE_LOG
    dest = raw_dir / source / date / filename
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    http = session or http_session()
    resp = http.get(url, headers=headers or {}, timeout=TIMEOUT, stream=True)
    resp.raise_for_status()
    tmp = dest.with_name(dest.name + ".part")
    with open(tmp, "wb") as f:
        f.writelines(resp.iter_content(1 << 20))
    os.replace(tmp, dest)
    record_pull(source, url, dest, log=log, etag=resp.headers.get("ETag"),
                last_modified=resp.headers.get("Last-Modified"))
    return dest


def record_pull(source: str, url: str, path: Path, *, log: Path | None = None, **extra) -> dict:
    """Append one provenance record for a raw file obtained by any route (download, API extract)."""
    log = log or PROVENANCE_LOG
    record = {
        "source": source,
        "url": url,
        "file": _rel(path),
        "pulled": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        **extra,
    }
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a") as f:
        f.write(json.dumps(record) + "\n")
    return record
