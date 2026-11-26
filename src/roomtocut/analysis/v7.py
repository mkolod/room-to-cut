"""Descriptive statistics for manuscript v7 (final) from stored outputs only (author decision
2026-11-26, the internal decision log, "the paper v7", logged before computing). No model is run.

POST-FREEZE. Nothing here replaces a frozen number or label.

Commands (main venv, PYTHONPATH=<worktree>/src):
  refit_fit      the full refit's numerical accuracy: maximum residual and the count above the declared
                 tolerance (0.10 pp of GDP, largest absolute annual-mean miss after step 4), by binding
                 status after the refit; the worked-example pair (cell 89, draw 67) before and after
  within_pair    output recovery for the pairs that bind under both the held-shock (audit) and the
                 fading-shock (v3 decay) designs
Outputs: room_to_cut/analysis/v7/<cmd>.yaml
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import pandas as pd
import yaml

from roomtocut.analysis import audit as au
from roomtocut.analysis import policy as P
from roomtocut.utils import io

OUT = io.ROOT / "room_to_cut" / "analysis" / "v7"
V6C = io.ROOT / "data" / "interim" / "v6"
V3C = io.ROOT / "data" / "interim" / "v3"
FIT_TOL = 0.10          # pp of GDP; declared before the count (the internal decision log, the paper v7)
CENSOR_Q = 60
EXAMPLE = (89, 67)


def load_refit() -> pd.DataFrame:
    parts = sorted(V6C.glob("refit_full_*_of_48.pkl"))
    return pd.concat([pd.read_pickle(f) for f in parts], ignore_index=True)


def fit_stats(R: pd.DataFrame, tol: float = FIT_TOL) -> dict:
    before = np.array([np.max(np.abs(h[0])) for h in R.miss_history])
    after = np.array([np.max(np.abs(h[-1])) for h in R.miss_history])
    binds = (R.h3_Q > 0).to_numpy()
    out = {"tolerance_pp": tol, "pairs": int(len(R)),
           "max_abs_miss_after": {"max": float(after.max()), "median": float(np.median(after)),
                                  "p95": float(np.quantile(after, 0.95)),
                                  "p99": float(np.quantile(after, 0.99))},
           "max_abs_miss_before": {"max": float(before.max()), "median": float(np.median(before)),
                                   "p95": float(np.quantile(before, 0.95))},
           "above_tol": {"all": int((after > tol).sum()), "share": float((after > tol).mean()),
                         "binding_after": int((after[binds] > tol).sum()),
                         "binding_after_n": int(binds.sum()),
                         "nonbinding_after": int((after[~binds] > tol).sum()),
                         "nonbinding_after_n": int((~binds).sum())},
           "above_tol_before": int((before > tol).sum())}
    # descriptive detail of the pairs above the tolerance (added after the count, labeled as such)
    H = np.array([h[-1] for h in R.miss_history], float)
    k = np.abs(H).argmax(1)
    sgn = H[np.arange(len(H)), k]
    big = after > tol
    if big.any():
        G = R.G_after.to_numpy(float)
        out["above_tol_detail"] = {
            "label": "descriptive, added after the count",
            "largest_miss_adds_loss_share": float((sgn[big] < 0).mean()),
            "largest_miss_year_counts": np.bincount(k[big] + 1, minlength=6)[1:].tolist(),
            "cells": int(R.cell[big].nunique()),
            "max_abs_miss_median": float(np.median(after[big])),
            "gross_beyond_floor_after": {"min": float(G[big].min()), "median": float(np.median(G[big]))},
            "min_gross_beyond_floor_minus_miss": float((G[big] - after[big]).min())}
    # each step's median and p95 of the largest annual miss
    steps = len(R.miss_history.iloc[0])
    out["by_step"] = [{"step": k,
                       "median": float(np.median([np.max(np.abs(h[k])) for h in R.miss_history])),
                       "p95": float(np.quantile([np.max(np.abs(h[k])) for h in R.miss_history], 0.95))}
                      for k in range(steps)]
    return out


def cmd_refit_fit(args) -> dict:
    R = load_refit()
    out = fit_stats(R)
    ex = R[(R.cell == EXAMPLE[0]) & (R.draw == EXAMPLE[1])]
    if len(ex):
        fit = pd.read_pickle(V3C / "fitted.pkl").set_index(["cell", "draw"])
        tgt = np.array([fit.loc[EXAMPLE][f"target_y{j}"] for j in range(1, 6)])
        h = ex.miss_history.iloc[0]
        out["example"] = {"cell": EXAMPLE[0], "draw": EXAMPLE[1], "target": tgt.tolist(),
                          "realized_before": (tgt + np.asarray(h[0])).tolist(),
                          "realized_after": (tgt + np.asarray(h[-1])).tolist(),
                          "binds_before": bool(ex.binds_before.iloc[0]),
                          "binds_after": bool(ex.h3_Q.iloc[0] > 0),
                          "G_before": float(ex.G_before.iloc[0]), "G_after": float(ex.G_after.iloc[0])}
    return out


def within_pair(held: pd.DataFrame, fade: pd.DataFrame) -> dict:
    """Pairs with h3_Q > 0 under both designs; recovery quarter under each, frozen equal cell weights
    over the full grid; held values >= 60 (or negative) are censored and set to 60 (a lower bound)."""
    h = held[held.C.notna()].copy()
    h["_w"] = au.pair_weights(h)
    m = h.merge(fade[["cell", "draw", "h3_Q", "aud_rec_gap_q"]], on=["cell", "draw"],
                suffixes=("", "_f"))
    bh, bf = m.h3_Q > 0, m.h3_Q_f > 0
    both = m[bh & bf]
    w = both._w.to_numpy()
    xh = both.aud_rec_gap_q.to_numpy(float)
    xf = both.aud_rec_gap_q_f.to_numpy(float)
    cens_h = (xh >= CENSOR_Q) | (xh < 0)
    cens_f = (xf >= CENSOR_Q) | (xf < 0)
    xh_c = np.where(cens_h, CENSOR_Q, xh)
    xf_c = np.where(cens_f, CENSOR_Q, xf)
    d = xh_c - xf_c
    med = lambda x: float(P.band(x, w)["median"])
    return {"held_binding": int(bh.sum()), "fading_binding": int(bf.sum()), "both": int(len(both)),
            "held_only": int((bh & ~bf).sum()), "fading_only": int((~bh & bf).sum()),
            "held_censored_in_both": int(cens_h.sum()), "fading_censored_in_both": int(cens_f.sum()),
            "median_held": med(xh_c), "median_fading": med(xf_c),
            "median_diff_held_minus_fading": med(d),
            "diff_p05": float(P.band(d, w)["lo"]), "diff_p95": float(P.band(d, w)["hi"]),
            "share_held_longer": au.wshare(d > 0, w), "share_equal": au.wshare(d == 0, w),
            "share_fading_longer": au.wshare(d < 0, w),
            "note": "held values censored at quarter 59 set to 60 (lower bound); medians weighted by "
                    "the frozen equal cell weights over the full grid"}


def cmd_within_pair(args) -> dict:
    from roomtocut.analysis import v3 as v3
    held = v3.load_audit()["tables"]["frbus"]
    fade = pd.read_pickle(V3C / "decay.pkl")
    return within_pair(held, fade)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["refit_fit", "within_pair"])
    args = ap.parse_args()
    res = globals()[f"cmd_{args.cmd}"](args)
    OUT.mkdir(parents=True, exist_ok=True)
    from roomtocut.analysis.dryrun import plain
    (OUT / f"{args.cmd}.yaml").write_text(yaml.safe_dump(plain(res), sort_keys=False, width=100))
    print(json.dumps({"cmd": args.cmd}))


if __name__ == "__main__":
    main()
