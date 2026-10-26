"""Raw inputs (preregistration/room_to_cut.md, section 15).

Before the freeze, by author decision:
- Shiller's monthly US stock market data (ie_data.xls), the source of the grid value d2000 (author
  decision 2026-10-25, before the freeze);
- the Federal Reserve's Distributional Financial Accounts (dfa.zip), for the Di Maggio
  wealth-gradient sensitivity (author decision 2026-10-26, before the freeze). Only its file
  names, column names and group labels are read before the freeze; the shares are computed by the
  frozen code after it.

After the freeze (tag prereg-v1; real-data loaders frozen under prereg-v2), the other
section 15 series that `roomtocut.analysis.load` reads. Each source's ids and vintage are in its
config/sources.yaml entry:
- `fred_alfred`: FRED/ALFRED observations as published on one real-time date (`realtime`), one JSON
  file per series. BEA series take the date of the data cut-off (the last BEA third estimate
  published before the tag); the others the last day before the tag.
- `bea_nipa_api`: BEA API tables (`bea_tables`), one JSON file per table. BEA sometimes returns an
  empty Data list with no error, so an empty result is a failure and is retried with backoff.
- `census_hs`: Census international trade API, monthly general imports by HS code, total for all
  countries, one JSON file per code.
- `fetch_urls`: plain file downloads.

API keys come from the environment (FRED_API_KEY, BEA_API_KEY, CENSUS_API_KEY; `.env`). They are
sent as request parameters and never written: the URL logged in data/provenance.jsonl has the key
removed, and saved responses never contain it.

Downloaded to data/raw/<source>/<date>/ and logged in data/provenance.jsonl.

Run: python -m roomtocut.ingest.room_to_cut [source ...]
"""
from __future__ import annotations

import datetime as dt
import os
import sys
import time
from urllib.parse import urlencode

from roomtocut.utils import io

FRED_OBS = "https://api.stlouisfed.org/fred/series/observations"
BEA_API = "https://apps.bea.gov/api/data"
CENSUS_HS = "https://api.census.gov/data/timeseries/intltrade/imports/hs"


def fetch_urls(name: str, src: dict) -> list:
    return [io.fetch(name, url, fname) for fname, url in src["urls"].items()]


def _key(var: str) -> str:
    k = os.environ.get(var, "").strip()
    if not k:
        raise SystemExit(f"{var} is not set; add it to .env (see .env.example)")
    return k


def _get_json(url: str, params: dict, ok, tries: int = 6, session=None) -> tuple[bytes, object]:
    """GET with retries and exponential backoff until ok(parsed JSON) is true. An empty result is
    a failure (BEA can return an empty Data list with no error)."""
    http = session or io.http_session()
    last = None
    for k in range(tries):
        try:
            r = http.get(url, params=params, timeout=io.TIMEOUT)
            r.raise_for_status()
            j = r.json()
            if ok(j):
                return r.content, j
            last = "empty or error result"
        except (ValueError, OSError) as e:      # JSON errors, HTTP and connection errors
            last = type(e).__name__
        time.sleep(min(2 ** k, 60))
    raise RuntimeError(f"no usable result from {url} after {tries} tries ({last})")


def _save(name: str, fname: str, content: bytes, logged_url: str, **extra) -> object:
    """Write one API response to data/raw/<name>/<today>/<fname> once and log it."""
    dest = io.paths()["raw"] / name / dt.date.today().isoformat() / fname
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(content)
    os.replace(tmp, dest)
    io.record_pull(name, logged_url, dest, **extra)
    return dest


def fred_alfred(name: str, src: dict) -> list:
    """Observations of each FRED id as published on src["realtime"] (ALFRED real-time period
    [realtime, realtime]): the vintage in force on that date."""
    key = _key("FRED_API_KEY")
    out = []
    for sid in src["fred_ids"]:
        p = {"series_id": sid, "realtime_start": src["realtime"], "realtime_end": src["realtime"],
             "file_type": "json"}
        content, _ = _get_json(FRED_OBS, {**p, "api_key": key},
                               lambda j: bool(j.get("observations")))
        out.append(_save(name, f"{sid}.json", content, f"{FRED_OBS}?{urlencode(p)}",
                         realtime=src["realtime"]))
    return out


def bea_nipa_api(name: str, src: dict) -> list:
    """BEA API GetData for each table in src["bea_tables"] ({dataset, table, frequency}); all
    years. BEA echoes the request parameters, UserID included, in the response; the UserID is
    replaced by "REMOVED" before the response is written."""
    key = _key("BEA_API_KEY")
    out = []
    for t in src["bea_tables"]:
        p = {"method": "GetData", "DataSetName": t["dataset"], "TableName": t["table"],
             "Frequency": t["frequency"], "Year": "ALL", "ResultFormat": "JSON"}

        def ok(j):
            res = j.get("BEAAPI", {}).get("Results", {})
            res = res[0] if isinstance(res, list) and res else res
            return isinstance(res, dict) and bool(res.get("Data")) and not res.get("Error")
        content, _ = _get_json(BEA_API, {**p, "UserID": key}, ok)
        if key in content.decode("utf-8", "replace"):
            # strip the echoed UserID before anything is written
            content = content.decode("utf-8").replace(key, "REMOVED").encode("utf-8")
        out.append(_save(name, f"{t['table']}_{t['frequency']}.json", content,
                         f"{BEA_API}?{urlencode(p)}"))
    return out


def census_hs(name: str, src: dict) -> list:
    """Monthly general imports (GEN_VAL_MO) for each HS code in src["hs_codes"] ({code: level}),
    total for all countries (CTY_CODE "-"), from src["first_month"]."""
    key = _key("CENSUS_API_KEY")
    out = []
    for code, lvl in src["hs_codes"].items():
        p = {"get": "I_COMMODITY,GEN_VAL_MO,CTY_CODE,CTY_NAME,COMM_LVL", "I_COMMODITY": code,
             "COMM_LVL": lvl, "CTY_CODE": "-", "time": f"from {src['first_month']}"}
        content, _ = _get_json(CENSUS_HS, {**p, "key": key},
                               lambda j: isinstance(j, list) and len(j) > 1)
        out.append(_save(name, f"{code}.json", content, f"{CENSUS_HS}?{urlencode(p)}"))
    return out


FETCHERS = {
    "shiller_ie_data": fetch_urls,
    "fed_dfa": fetch_urls,
    # after the freeze (section 15; loaders in roomtocut.analysis.load)
    "bea_release_schedule": fetch_urls,
    "fred_bea": fred_alfred,
    "fred_other": fred_alfred,
    "bea_structures": bea_nipa_api,
    "bea_io_import": fetch_urls,
    "census_hs": census_hs,
    "jst_macrohistory": fetch_urls,
    "nyfed_hlw": fetch_urls,
    "fed_z1": fetch_urls,
}


def main(names: list[str]) -> None:
    registry = {k: v for k, v in io.sources().items() if v.get("scope") == "paper"}
    for name in names or registry:
        files = FETCHERS[name](name, registry[name])
        print(f"{name}: {len(files)} file(s) in {files[-1].parent}")


if __name__ == "__main__":
    main(sys.argv[1:])
