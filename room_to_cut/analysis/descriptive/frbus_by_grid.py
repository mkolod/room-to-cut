"""FRB/US results by grid dimension, from the stored per-cell medians (DESCRIPTIVE).

Decided 2026-10-29. Not preregistered and not a verdict: it tabulates the frozen
record's per-cell medians over the 200 draws (`findings.yaml`, `per_cell.frbus`) by the values of
each grid dimension (reversal R, speed, drawdown d, financing weight w) and by w x d. No model is
run, nothing is estimated and no data are read. Cells are matched to grid values in the order of
`roomtocut.measure.shock.resolve_grid` (itertools.product over GRID_DIMS of the config grid).

Columns:
- n_cells: cells in the group;
- C_median: median over the group's cells of the per-cell median net cut C (pp);
- C_max: largest per-cell median C in the group;
- cells_C_above_room: cells whose median C exceeds the conventional room (3.75 pp, the room of
  the frozen run, diagnosis_2026-10-26.md section 1.3), i.e. median G > 0;
- share_binds: mean over the group's cells of the per-cell median of the binding indicator
  (h3_binds), i.e. the share of cells in which the bound binds in at least half of the draws
  (a per-cell median of 0.5 counts one half);
- uses_d2000: the group contains cells with the drawdown d2000 (the measured 2000-02 fall).

Usage (repo root): python room_to_cut/analysis/descriptive/frbus_by_grid.py
It first checks, in code, that at least 3 cores stay idle machine-wide and MemAvailable >= 40 GB,
then pins itself to one idle core from {2, 3, 4, 10}.
"""
from __future__ import annotations

import itertools
import os
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
ANALYSIS = ROOT / "room_to_cut" / "analysis"
FINDINGS = ANALYSIS / "findings.yaml"
CONFIG = ROOT / "config" / "prereg.yaml"
OUT = ANALYSIS / "descriptive" / "frbus_by_grid_dimension.csv"
GRID_DIMS = ("reversal_R", "speed_quarters", "drawdown_d", "financing_w")
ROOM = 3.75          # conventional room of the frozen run (diagnosis note, section 1.3)
ALLOWED_CORES = (2, 3, 4, 10)


def grid_labels(cfg_grid: dict) -> pd.DataFrame:
    rows = [dict(zip(GRID_DIMS, (str(v) for v in combo)), cell=i)
            for i, combo in enumerate(itertools.product(*(cfg_grid[k] for k in GRID_DIMS)))]
    return pd.DataFrame(rows)


def summarise(per_cell: pd.DataFrame, room: float = ROOM) -> pd.DataFrame:
    def one(g: pd.DataFrame, dim: str, val: str) -> dict:
        return {"dimension": dim, "value": val, "n_cells": len(g),
                "C_median": float(g["C"].median()), "C_max": float(g["C"].max()),
                "cells_C_above_room": int((g["C"] > room).sum()),
                "share_binds": float(g["h3_binds"].mean()),
                "uses_d2000": bool((g["drawdown_d"] == "d2000").any())}
    out = [one(per_cell, "all", "all")]
    for dim in GRID_DIMS:
        for val, g in per_cell.groupby(dim, sort=False):
            out.append(one(g, dim, val))
    for (w, d), g in per_cell.groupby(["financing_w", "drawdown_d"], sort=False):
        out.append(one(g, "financing_w x drawdown_d", f"w={w}, d={d}"))
    return pd.DataFrame(out)


def build(findings: dict, cfg: dict) -> pd.DataFrame:
    pc = pd.DataFrame(findings["per_cell"]["frbus"])[["cell", "C", "h3_binds"]]
    labels = grid_labels(cfg["grid"])
    if len(pc) != len(labels):
        raise ValueError(f"{len(pc)} stored cells against {len(labels)} grid cells")
    return summarise(labels.merge(pc, on="cell", validate="one_to_one"))


def pin_one_idle_core() -> dict:
    sys.path.insert(0, str(ROOT / "src"))
    from roomtocut.analysis import cpu_guard
    g = cpu_guard.guard(jobs=1, min_idle_after=3, min_mem_gb=40.0)
    core = next(c for c in ALLOWED_CORES if c in os.sched_getaffinity(0))
    os.sched_setaffinity(0, {core})
    for k, v in cpu_guard.THREAD_ENV.items():
        os.environ[k] = v
    return {**g, "core": core}


def main() -> None:
    info = pin_one_idle_core()
    load = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    findings = yaml.load(FINDINGS.read_text(), Loader=load)
    cfg = yaml.safe_load(CONFIG.read_text())
    df = build(findings, cfg)
    df.to_csv(OUT, index=False, float_format="%.4f")
    print(info)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
