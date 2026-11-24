"""Post-freeze (author decision 2026-11-23, the internal decision log): sources of d2000 and of
the drawdown robustness values, replacing Shiller's ie_data.xls.

- `erp_b95_sp500`: Economic Report of the President, Table B-95, 2002 and 2004 editions (xls and
  pdf from GovInfo): monthly averages of daily S&P 500 closes;
- `fred_d2000`: CPIAUCNS (BLS CPI-U, all items, US city average, NSA) and SPASTT01USM661N
  (OECD share prices, United States), via FRED/ALFRED on 2026-11-23;
- `sec_sp500_month_end`: a 2004 SEC prospectus supplement with month-end S&P 500 closes
  (robustness value only); sec.gov asks for a declared User-Agent, taken from the SEC_USER_AGENT
  entry of .env as in roomtocut.ingest.sec (never printed).

The frozen ingest (roomtocut.ingest.room_to_cut) is not edited; these sources use its fetch functions and
the same provenance log (data/raw/<source>/<date>/, data/provenance.jsonl, sha256).

Run: python -m roomtocut.ingest.d2000 [source ...]
"""
from __future__ import annotations

import sys

from roomtocut.ingest.room_to_cut import fetch_urls, fred_alfred
from roomtocut.utils import io



def sec_urls(name: str, src: dict) -> list:
    from roomtocut.ingest.sec import _env_user_agent
    ua = {"User-Agent": _env_user_agent()}
    return [io.fetch(name, url, fname, headers=ua) for fname, url in src["urls"].items()]


FETCHERS = {"erp_b95_sp500": fetch_urls, "fred_d2000": fred_alfred,
            "sec_sp500_month_end": sec_urls}


def main(names: list[str]) -> None:
    registry = {k: v for k, v in io.sources().items() if v.get("paper") == "d2000"}
    for name in names or registry:
        files = FETCHERS[name](name, registry[name])
        print(f"{name}: {len(files)} file(s) in {files[-1].parent}")


if __name__ == "__main__":
    main(sys.argv[1:])
