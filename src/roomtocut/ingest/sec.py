"""The declared User-Agent that sec.gov asks for (used by roomtocut.ingest.d2000 for one SEC filing).

It is the `SEC_USER_AGENT` entry of `.env` in the repository's root, sent only to
sec.gov hosts, never printed, logged or written to any file.
"""
from __future__ import annotations

from roomtocut.utils import io


def _env_user_agent() -> str:
    path = io.ROOT / ".env"
    for line in path.read_text().splitlines():
        if line.strip().startswith("SEC_USER_AGENT="):
            v = line.split("=", 1)[1].strip().strip('"').strip("'")
            if v:
                return v
    raise RuntimeError("SEC_USER_AGENT not set in .env (its value is never printed)")
