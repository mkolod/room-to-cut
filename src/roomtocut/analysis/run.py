"""The pre-registered analysis on the REAL inputs (preregistration/room_to_cut.md).

Refuses to run unless (section 0, step 5):
  1. the tag prereg-v2 exists (analysis.TAG: the prereg-v1 design plus the real-data
     loaders);
  2. the frozen paths (analysis code, measure code, worker, config, preregistration, FRB/US
     requirements) have no diff against the tag;
  3. the sha256 of config/prereg.yaml equals that of the config blob at the tag, and the sha256
     of the preregistration document is in the author's internal decision log (LOG below), which isn't in this
     repository, so the runner always refuses here;
  4. the downloaded FRB/US zips (models/frbus/dl) have the sha256 fixed in the config.
Writes room_to_cut/analysis/findings.yaml (every pre-specified estimate, whatever its
sign; section 16) and findings_meta.json (tag, commits, time).

Run (in tmux, logs in logs/): python -m roomtocut.analysis.run [--jobs 12]. The process pins
itself to config mc.cpu_set with one thread per worker (roomtocut.analysis.cpu).
Logged deviations run on their own: python -m roomtocut.analysis.run --deviation 1
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time

import yaml

from roomtocut.analysis import analysis as a
from roomtocut.analysis import cpu
from roomtocut.utils import io

OUT = io.ROOT / "room_to_cut" / "analysis"
CONFIG = "config/prereg.yaml"
LOG = "decision_log.md"        # the author's internal decision log; not in this repository
PREREG = "preregistration/room_to_cut.md"
FROZEN_PATHS = ["src/roomtocut/analysis/analysis.py", "src/roomtocut/analysis/policy.py",
                "src/roomtocut/analysis/cpu.py", "src/roomtocut/ingest/room_to_cut.py",
                "src/roomtocut/analysis/jst.py", "src/roomtocut/analysis/run.py",
                "src/roomtocut/analysis/frbus_worker.py", "src/roomtocut/analysis/dryrun.py",
                "src/roomtocut/measure/shock.py", "src/roomtocut/utils/io.py",
                "src/roomtocut/analysis/load.py",
                "models/frbus/requirements.txt", CONFIG, PREREG]
DEVIATIONS: dict = {}   # k -> function(inputs, cfg) -> dict, added only with a logged deviation


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=io.ROOT, capture_output=True, text=True,
                          check=True).stdout.strip()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def meta() -> dict:
    return {"tag": a.TAG, "tag_commit": git("rev-list", "-n", "1", a.TAG),
            "head": git("rev-parse", "HEAD"),
            "dirty": bool(git("status", "--porcelain", "--", *FROZEN_PATHS)),
            "config_sha256": sha256_bytes((io.ROOT / CONFIG).read_bytes()),
            "prereg_sha256": sha256_bytes((io.ROOT / PREREG).read_bytes()),
            "run_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def check_frozen() -> None:
    """Section 0, step 5: tag, frozen paths, config hash, logged document hash, FRB/US zips."""
    if not a.frozen():
        raise SystemExit(f"not frozen: create the {a.TAG} tag first (preregistration section 0)")
    changed = git("diff", "--name-only", a.TAG, "--", *FROZEN_PATHS)
    if changed:
        raise SystemExit(f"analysis code differs from {a.TAG}; log a deviation first:\n{changed}")
    tagged = subprocess.run(["git", "show", f"{a.TAG}:{CONFIG}"], cwd=io.ROOT,
                            capture_output=True, check=True).stdout
    if sha256_bytes(tagged) != sha256_bytes((io.ROOT / CONFIG).read_bytes()):
        raise SystemExit("config hash differs from the tagged config")
    doc = sha256_bytes((io.ROOT / PREREG).read_bytes())
    if not (io.ROOT / LOG).exists() or doc not in (io.ROOT / LOG).read_text():
        raise SystemExit(f"the preregistration sha256 {doc} is not logged in {LOG}")
    c = a.cfg()
    for k in ("pyfrbus_zip", "data_zip"):
        f = io.ROOT / "models" / "frbus" / "dl" / c["frbus"][k]["url"].rsplit("/", 1)[1]
        if not f.exists() or io.sha256_file(f) != c["frbus"][k]["sha256"]:
            raise SystemExit(f"FRB/US download {f.name} missing or not the pinned version")


def write(res: dict, name: str) -> None:
    from roomtocut.analysis.dryrun import plain
    (OUT / name).write_text(yaml.safe_dump(plain(res), sort_keys=False, width=100))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--deviation", type=int)
    args = ap.parse_args()
    # pinned to the measured fast-core set, one thread per worker (decision 2026-10-26, §12)
    pinned = cpu.pin(a.cfg())
    jobs = min(len(pinned["cores"]), args.jobs)
    if args.deviation is not None:
        if not a.frozen():
            raise SystemExit(f"not frozen: create the {a.TAG} tag first")
        if args.deviation not in DEVIATIONS:
            raise SystemExit(f"deviation {args.deviation} is not defined; log it "
                             "and add it to DEVIATIONS")
        c = a.cfg()
        res = {"deviation": args.deviation,
               **DEVIATIONS[args.deviation](a.load(c, real=True), c), "meta": meta()}
        write(res, f"findings_deviation{args.deviation}.yaml")
        return
    check_frozen()
    c = a.cfg()
    inp = a.load(c, real=True)
    t0 = time.time()
    res = a.run_all(inp, c, n_jobs=jobs)
    res.pop("_tables", None)
    res["seconds"] = round(time.time() - t0, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    write(res, "findings.yaml")
    (OUT / "findings_meta.json").write_text(json.dumps(meta(), indent=1) + "\n")
    print(f"wrote {OUT / 'findings.yaml'} in {res['seconds']} s")


if __name__ == "__main__":
    main()
