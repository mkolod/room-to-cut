"""Raw inputs pulled before the freeze by author decision.

- Shiller's monthly US stock market data (ie_data.xls), the source of the grid value d2000 (author
  decision 2026-10-25, before the freeze);
- the Federal Reserve's Distributional Financial Accounts (dfa.zip), for the Di Maggio
  wealth-gradient sensitivity (author decision 2026-10-26, before the freeze). Only its file
  names, column names and group labels are read before the freeze; the shares are computed by the
  frozen code after it.

Downloaded to data/raw/<source>/<date>/ and logged in data/provenance.jsonl. The real-data loaders
for the other series are written after the freeze.

Run: python -m roomtocut.ingest.room_to_cut [source ...]
"""
from __future__ import annotations

import sys

from roomtocut.utils import io


def fetch_urls(name: str, src: dict) -> list:
    return [io.fetch(name, url, fname) for fname, url in src["urls"].items()]


FETCHERS = {
    "shiller_ie_data": fetch_urls,
    "fed_dfa": fetch_urls,
}


def main(names: list[str]) -> None:
    registry = {k: v for k, v in io.sources().items() if v.get("scope") == "paper"}
    for name in names or registry:
        files = FETCHERS[name](name, registry[name])
        print(f"{name}: {len(files)} file(s) in {files[-1].parent}")


if __name__ == "__main__":
    main(sys.argv[1:])
