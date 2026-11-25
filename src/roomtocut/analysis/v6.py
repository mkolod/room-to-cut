"""Post-freeze sensitivity runs and checks for manuscript v6 (author approval 2026-11-24,
the internal decision log, "the paper v6", logged before any run).

POST-FREEZE. Not part of the preregistration and not a frozen path; nothing here replaces a frozen
number. Every run calls the frozen functions (analysis, policy, shock) through the v3/v4
setup (frozen inputs, frozen random stream, the audit's saved credit basis, audit hooks) with one
stated change of input; every FRB/US run sets PYTHONHASHSEED=0 (v3.frbus_run or here).

Commands (main venv, PYTHONPATH=<worktree>/src, RTC_AUDIT_RAW=<checkout>/data/raw):
  zeroinv --fam F [--chunk k --chunks K]
        B1: the draws with a negative run-up (trade-code elements) re-run with A_AI = 0 (no
        investment impulse) in all 108 cells; rules (every frozen variant), NK and FRB/US (runs
        nobound, bound, tools)
  zeroinv_summary
        splice into the audit tables (those (cell, draw) rows replaced) and recompute the frozen
        H2/H3 labels, the corrected room statistics and the common room label
  samedraw --fam F [--chunk k --chunks K]
        B2: every draw re-run under each import element it was not drawn with (historical
        coefficients and r* kept); rules all 200 draws, FRB/US draws 0-49 (runs nobound, bound)
  samedraw_summary
        binding and room by element on the same draws; the intended weights on the same draws
  misses
        B3: signed nonlinear fit misses by year for binding, nonbinding and near-floor FRB/US
        scenarios (stored outputs only), and the borderline selection for the refit
  refit
        B3: paired nonlinear refit of the 20 borderline cases (four quasi-Newton steps on the
        add-factor), then the bound run
  refit_full [--chunk k --chunks K] [--limit n]
        full refit (approval 2026-11-24): the same refit for every w > 0 FRB/US pair
  refit_full_summary
        the refit spliced into the audit FRB/US table: binding, room to spare, misses
  xmachine --host H
        B4: two FRB/US cases (binding: cell 89 draw 67; borderline: the binding pair closest to the
        floor) with runs nobound, bound, tools; rows and paths saved per host
  xmachine_compare
        compare the hosts with each other and with the audit
Outputs: room_to_cut/analysis/v6/ (summaries), data/interim/v6/ (tables).
"""
from __future__ import annotations

import argparse
import json
import os
import pickle
import socket
import time

import numpy as np
import pandas as pd
import yaml

from roomtocut.analysis import analysis as a
from roomtocut.analysis import audit as au
from roomtocut.analysis import policy as P
from roomtocut.analysis import v3 as v3
from roomtocut.analysis import v4 as v4
from roomtocut.utils import io

OUT = io.ROOT / "room_to_cut" / "analysis" / "v6"
CACHE = io.ROOT / "data" / "interim" / "v6"
V3C = io.ROOT / "data" / "interim" / "v3"
I0, ELB = 3.875, 0.125
ROOM0 = I0 - ELB
MODEL_RUNS = ["nobound", "bound", "tools"]
SAMEDRAW_FRBUS_DRAWS = 50
ELEMENTS = ("io", "enduse", "hs1", "hs2", "hs3")
REFIT_N = 10
REFIT_STEPS = 4
XM_BINDING = (89, 67)


def nq_of(c) -> int:
    return int(c["nk"]["horizon_quarters"])


def neg_draws(s) -> list[dict]:
    return [d for d in s["draws"] if d["A_AI"] < 0]


def chunk_cells(cells, k, K):
    return sorted(cells, key=lambda x: x["cell"])[k::K]


def run_fam(s, fam, cells, draws, cores, runs=MODEL_RUNS):
    c, inp = s["c"], s["inp"]
    if fam == "rules":
        return a.rules_block(cells, draws, c, inp, nq_of(c))["rows"]
    if fam == "nk":
        return a.nk_block(cells, draws, c, inp, s["basis"], len(cores),
                          specs=a.run_specs(c, runs)).drop(columns=["_paths"], errors="ignore")
    return v3.frbus_run(s, cells, draws, runs, cores).drop(columns=["_paths"], errors="ignore")


def _save(tab, name):
    CACHE.mkdir(parents=True, exist_ok=True)
    tab.to_pickle(CACHE / f"{name}.pkl")


# --- B1: zero investment response on the negative-run-up draws -----------------------------------

def cmd_zeroinv(args) -> dict:
    s = v4.setup()
    draws = [{**d, "A_AI": 0.0, "A_AI_frozen": d["A_AI"]} for d in neg_draws(s)]
    cells = chunk_cells(s["cells"], args.chunk, args.chunks)
    t0 = time.time()
    tab = run_fam(s, args.fam, cells, draws, args.cores)
    _save(tab, f"zeroinv_{args.fam}_{args.chunk}_of_{args.chunks}")
    return {"fam": args.fam, "chunk": args.chunk, "chunks": args.chunks,
            "cells": [x["cell"] for x in cells], "draws": [d["draw"] for d in draws],
            "pairs": int(len(tab)), "seconds_main": round(time.time() - t0, 1),
            "seconds_per_pair": (time.time() - t0) / max(len(tab), 1)}


def _primary(t, c):
    pr = c["rules"]["primary"]
    return t[(t.i0 == "i0") & (t.phi_y == pr["phi_y"]) & (t.inertia == pr["inertia"])]


def _pool(t, fam, c, inp, wcell, cf) -> dict:
    """Corrected and frozen-statistic room results, H3 labels, for one family's table."""
    t = t[t.C.notna()].sort_values(["cell", "draw"], kind="stable").reset_index(drop=True)
    w = au.pair_weights(t)
    q = "Q_t0" if fam == "rules" else "h3_Q"
    b = (t[q] > 0).to_numpy()
    room = {k: P.room(I0, ELB, k) for k in (0, 1, 2, 3)}
    ver = a.verdicts(t, wcell, c, inp, fam)
    r = {"pairs": int(len(t)), "binding": au.wshare(b, w),
         "binding_count": int(b.sum()),
         **{f"room_to_spare_t{k}": au.wshare(t.C_gross - room[k] < -0.5, w) for k in room},
         "binding_tools3": au.wshare((t["Q_t3"] if fam == "rules" else t.h3_tools_Q) > 0, w),
         "binding_by_w": {str(x): au.wshare(b[t.cell.map(cf.w) == x], w[t.cell.map(cf.w) == x])
                          for x in (0.0, 0.5, 1.0)},
         "cells_ge_half": int(((t[q] > 0).groupby(t.cell).sum() >= 100).sum()),
         "cells_gt_half": int(((t[q] > 0).groupby(t.cell).sum() > 100).sum()),
         "H2_tools0": ver["H2_tools0"], "H2_tools3": ver["H2_tools3"], "H3_Q": ver["H3_Q"]}
    for k in ("H3_cum_gap_logratio", "H3_cum_u_gap_logratio"):
        if k in ver:
            r[k] = ver[k]
    if fam != "rules" and b.any():
        rec = t.aud_rec_gap_q.to_numpy(float)[b]
        r["recovery_median_q"] = float(np.median(rec[rec >= 0]))
        r["not_recovered_by_q60_count"] = int((rec >= 60).sum())
        r["not_recovered_by_q60_share"] = au.wshare(rec >= 60, w[b])
    return r


def _by_draw(t, x):
    return pd.Series(np.asarray(x, float)).groupby(t.draw.to_numpy()).mean()


def cmd_zeroinv_summary(args) -> dict:
    s = v4.setup()
    c, inp = s["c"], s["inp"]
    A = v3.load_audit()
    cf = pd.DataFrame(A["meta"]["cells"]).set_index("cell")
    wcell = a.cell_weights(s["cells"], inp.get("scenario_probs"))
    neg = [d["draw"] for d in neg_draws(s)]
    out = {"label": "SENSITIVITY (post-freeze, author approval 2026-11-24, logged before the run): "
                    "the 59 negative-run-up draws with A_AI = 0 (no investment impulse) in all 108 "
                    "cells; other draws as in the audit; equal cell weights; frozen labels stand",
           "draws_replaced": neg, "n_draws_replaced": len(neg),
           "covers": "H2 frozen statistic and labels (0 and 3 pp tools), common room label, room "
                     "clause of the literal rule, H3 duration and gap-ratio labels, corrected "
                     "binding / room to spare / binding with tools, cell counts, recovery",
           "not_covered": "H4 constraint labels, fiscal results (runs not repeated); H1 "
                          "(measurement, unaffected by construction)",
           "families": {}}
    labels = {"frozen": {}, "zeroinv": {}}
    for fam in ("rules", "nk", "frbus"):
        parts = sorted(CACHE.glob(f"zeroinv_{fam}_*_of_*.pkl"))
        if not parts:
            out["families"][fam] = "not run"
            continue
        alt = pd.concat([pd.read_pickle(f) for f in parts], ignore_index=True)
        base = A["tables"][fam]
        key = ["cell", "draw"] + (["i0", "phi_y", "inertia"] if fam == "rules" else [])
        n_exp = 108 * len(neg) * (len(base) // 21600)
        cols = [k for k in base.columns if k in alt.columns]
        spl = pd.concat([base[~base.draw.isin(neg)][cols], alt[cols]], ignore_index=True)
        spl = spl.sort_values(key, kind="stable").reset_index(drop=True)
        b0 = _primary(base, c) if fam == "rules" else base
        b1 = _primary(spl, c) if fam == "rules" else spl
        r0 = _pool(b0, fam, c, inp, wcell, cf)
        r1 = _pool(b1, fam, c, inp, wcell, cf)
        q = "Q_t0" if fam == "rules" else "h3_Q"
        s0 = b0.sort_values(["cell", "draw"], kind="stable").reset_index(drop=True)
        s1 = b1.sort_values(["cell", "draw"], kind="stable").reset_index(drop=True)
        d0, d1 = _by_draw(s0, s0[q] > 0), _by_draw(s1, s1[q] > 0)
        m0, m1 = s0[s0.draw.isin(neg)], s1[s1.draw.isin(neg)]
        mm = m0[["cell", "draw", q]].merge(m1[["cell", "draw", q]], on=["cell", "draw"],
                                           suffixes=("_0", "_1"))
        out["families"][fam] = {
            "pairs_run": int(len(alt)), "pairs_expected": int(n_exp),
            "frozen": r0, "zeroinv": r1,
            "paired_change_binding": float((d1 - d0).mean()),
            "paired_change_binding_se": float((d1 - d0).std(ddof=1) / np.sqrt(len(d0))),
            "within_neg_draws_binding": {"frozen": float((m0[q] > 0).mean()),
                                         "zeroinv": float((m1[q] > 0).mean())},
            "within_neg_draws_switches": {
                "start_binding": int(((mm[q + "_0"] <= 0) & (mm[q + "_1"] > 0)).sum()),
                "stop_binding": int(((mm[q + "_0"] > 0) & (mm[q + "_1"] <= 0)).sum())},
            "label_changes": {k: (r0[k]["verdict"], r1[k]["verdict"])
                              for k in ("H2_tools0", "H2_tools3", "H3_Q")
                              if r0[k]["verdict"] != r1[k]["verdict"]}}
        for k in ("frozen", "zeroinv"):
            labels[k][fam] = (r0 if k == "frozen" else r1)["H2_tools0"]["verdict"]
    if all(f in labels["zeroinv"] for f in ("rules", "nk", "frbus")):
        out["common_room_label"] = {k: P.common_verdict(v) for k, v in labels.items()}
        out["room_clause_fires"] = {k: all(x.startswith("room suffices") for x in v.values())
                                    for k, v in labels.items()}
    return out


# --- B2: same-draw import comparison ------------------------------------------------------------

def element_rows(s) -> dict:
    return {r["name"]: r for r in s["h1"]["_rows"]}


def cmd_samedraw(args) -> dict:
    s = v4.setup()
    rows = element_rows(s)
    nd = SAMEDRAW_FRBUS_DRAWS if args.fam == "frbus" else len(s["draws"])
    base = s["draws"][:nd]
    cells = chunk_cells(s["cells"], args.chunk, args.chunks)
    tabs, t0 = [], time.time()
    for e in ELEMENTS:
        dr = [{**d, "V": e, "A_AI": rows[e]["A_AI"], "rho2001": rows[e]["rho2001"]}
              for d in base if d["V"] != e]
        tab = run_fam(s, args.fam, cells, dr, args.cores,
                      runs=["nobound", "bound"]) if args.fam != "rules" else run_fam(
                          s, "rules", cells, dr, args.cores)
        tabs.append(tab.assign(elem=e))
    tab = pd.concat(tabs, ignore_index=True)
    _save(tab, f"samedraw_{args.fam}_{args.chunk}_of_{args.chunks}")
    return {"fam": args.fam, "chunk": args.chunk, "chunks": args.chunks,
            "cells": [x["cell"] for x in cells], "draws": nd, "pairs": int(len(tab)),
            "seconds_main": round(time.time() - t0, 1),
            "seconds_per_pair": (time.time() - t0) / max(len(tab), 1)}


def cmd_samedraw_summary(args) -> dict:
    s = v4.setup()
    c = s["c"]
    A = v3.load_audit()
    own = {d["draw"]: d["V"] for d in A["meta"]["draws"]}
    wts = {r["name"]: r["w"] for r in s["h1"]["_rows"]}
    out = {"label": "SENSITIVITY (post-freeze, author approval 2026-11-24, logged before the run): "
                    "each draw re-run under every import element, historical coefficients and r* "
                    "kept; intended weights 1/3, 1/3, 1/9 x 3 on the same draws",
           "intended_weights": wts, "families": {}}
    for fam in ("rules", "frbus"):
        parts = sorted(CACHE.glob(f"samedraw_{fam}_*_of_*.pkl"))
        if not parts:
            out["families"][fam] = "not run"
            continue
        alt = pd.concat([pd.read_pickle(f) for f in parts], ignore_index=True)
        base = A["tables"][fam]
        if fam == "rules":
            base, alt = _primary(base, c), _primary(alt, c)
        nd = SAMEDRAW_FRBUS_DRAWS if fam == "frbus" else 200
        b = base[base.draw < nd].assign(elem=lambda x: x.draw.map(own))
        cols = ["cell", "draw", "elem", "C", "C_gross", "Q_t0" if fam == "rules" else "h3_Q"]
        T = pd.concat([b[cols], alt[cols]], ignore_index=True)
        q = cols[-1]
        T["bind"] = (T[q] > 0).astype(float)
        T["spare"] = (T.C_gross - ROOM0 < -0.5).astype(float)
        T["P_room_frozen"] = (T.C - ROOM0 < -0.5).astype(float)
        cnt = T.groupby(["cell", "draw"]).elem.nunique()
        r = {"draws": nd, "pairs": int(len(T)), "complete": bool((cnt == 5).all()),
             "pairs_per_element": {e: int((T.elem == e).sum()) for e in ELEMENTS}}
        # same draws, every element (cells equal weight; every cell has the same nd draws)
        per = T.groupby(["elem", "draw"])[["bind", "spare", "P_room_frozen"]].mean()
        r["same_draw_by_element"] = {e: {k: float(per.loc[e][k].mean()) for k in per.columns}
                                     for e in ELEMENTS}
        hs = per.loc[["hs1", "hs2", "hs3"]].groupby("draw").mean()
        r["same_draw_by_element"]["hs (mean of 3)"] = {k: float(hs[k].mean()) for k in hs.columns}
        iw = sum(wts[e] * per.loc[e] for e in ELEMENTS)
        r["intended_weights_same_draws"] = {k: float(iw[k].mean()) for k in iw.columns}
        rl = b.assign(bind=(b[q] > 0).astype(float), spare=(b.C_gross - ROOM0 < -0.5).astype(float))
        rd = rl.groupby("draw")[["bind", "spare"]].mean()
        r["realized_elements_same_draws"] = {k: float(rd[k].mean()) for k in rd.columns}
        r["realized_draws_by_own_element"] = {
            e: {"n_draws": int(sum(own[d] == e for d in range(nd))),
                "bind": float(rd.bind[[d for d in range(nd) if own[d] == e]].mean())
                if any(own[d] == e for d in range(nd)) else None}
            for e in ELEMENTS}
        pd_ = {}
        for e1, e2 in (("hs (mean of 3)", "enduse"), ("io", "enduse"), ("hs (mean of 3)", "io")):
            x1 = hs.bind if e1.startswith("hs") else per.loc[e1].bind
            x2 = hs.bind if e2.startswith("hs") else per.loc[e2].bind
            dd = (x1 - x2)
            pd_[f"{e1} minus {e2}"] = {"mean": float(dd.mean()),
                                       "se": float(dd.std(ddof=1) / np.sqrt(len(dd)))}
        r["paired_binding_differences"] = pd_
        dd = iw.bind - rd.bind
        r["intended_minus_realized_binding"] = {"mean": float(dd.mean()),
                                                "se": float(dd.std(ddof=1) / np.sqrt(len(dd)))}
        out["families"][fam] = r
    return out


# --- B3: signed fit misses and the borderline refit ----------------------------------------------

def _miss_table():
    A = v3.load_audit()
    fr = A["tables"]["frbus"][["cell", "draw", "C_gross", "h3_Q"]]
    res = pd.read_pickle(V3C / "calib_residuals.pkl")
    t = res.merge(fr, on=["cell", "draw"])
    t["G"] = t.C_gross - ROOM0
    t["binds"] = t.h3_Q > 0
    return t


def borderline(t) -> pd.DataFrame:
    b = t[t.binds & (t.G > 0)].sort_values(["G", "cell", "draw"]).head(REFIT_N)
    n = t[~t.binds & (t.G < 0)].sort_values(["G", "cell", "draw"], ascending=[False, True, True])
    return pd.concat([b, n.head(REFIT_N)], ignore_index=True)


def cmd_misses(args) -> dict:
    t = _miss_table()
    q = lambda x: {"p05": float(np.quantile(x, 0.05)), "median": float(np.median(x)),
                   "p95": float(np.quantile(x, 0.95)), "mean": float(np.mean(x))}
    ys = [f"resid_y{j}" for j in range(1, 6)]
    t["sum_y1_5"] = t[ys].sum(axis=1)
    k = np.abs(t[ys].to_numpy()).argmax(axis=1)
    t["signed_at_max"] = t[ys].to_numpy()[np.arange(len(t)), k]
    groups = {"all w > 0": t, "binding": t[t.binds], "nonbinding": t[~t.binds],
              "near floor |G| <= 0.5": t[t.G.abs() <= 0.5],
              "near floor, binding": t[(t.G.abs() <= 0.5) & t.binds],
              "near floor, nonbinding": t[(t.G.abs() <= 0.5) & ~t.binds]}
    out = {"label": "POST-FREEZE (author approval 2026-11-24): signed misses = realized incremental "
                    "annual-mean output-gap response minus the historical target (pp); negative = "
                    "more loss than targeted; from v3 calib_residuals and the audit tables",
           "groups": {}}
    for g, u in groups.items():
        out["groups"][g] = {"n": int(len(u)), **{y: q(u[y]) for y in ys},
                            "sum_y1_5": q(u.sum_y1_5), "signed_at_max_abs_year": q(u.signed_at_max),
                            "share_y5_negative": float((u.resid_y5 < 0).mean()),
                            "share_sum_negative": float((u.sum_y1_5 < 0).mean())}
    bl = borderline(t)
    out["refit_selection"] = bl[["cell", "draw", "G", "binds", "max_abs_resid"]].to_dict("records")
    return out


def _override_hooks(ovr: dict):
    frozen_imp, frozen_ci = v3._frozen_impulses, a.credit_invest

    def imp(cell, dr, c, inp, nq, mpc=None):
        x = dict(frozen_imp(cell, dr, c, inp, nq, mpc))
        k = (cell["cell"], dr["draw"])
        if k in ovr:
            x["_ovr"] = np.asarray(ovr[k], float)
        return x

    def ci(imp_, basis, nq):
        return imp_["_ovr"] if "_ovr" in imp_ else frozen_ci(imp_, basis, nq)
    return imp, ci, frozen_ci


def _driver_runs(s, pairs, runs, ovr=None):
    """FRB/US runs for a list of (cell, draw) pairs through one driver (one worker)."""
    au.install_hooks()
    os.environ["PYTHONHASHSEED"] = "0"
    ovr = ovr or {}
    imp, ci, frozen_ci = _override_hooks(ovr)
    a.impulses, a.credit_invest = imp, ci
    cells = {x["cell"]: x for x in s["cells"]}
    draws = {d["draw"]: d for d in s["draws"]}
    specs = a.run_specs(s["c"], runs)
    drv = P.FrbusDriver(io.ROOT, 1)
    try:
        rows = [a.frbus_block([cells[ce]], [draws[d]], s["c"], s["inp"], s["basis"], 1, drv, specs)
                for ce, d in pairs]
    finally:
        drv.close()
        a.impulses, a.credit_invest = v3._frozen_impulses, frozen_ci
    return pd.concat(rows, ignore_index=True)


def cmd_refit(args) -> dict:
    s = v4.setup()
    c = s["c"]
    t = _miss_table()
    bl = borderline(t)
    nq = int(c["frbus"]["horizon_quarters"])
    M, B = s["basis"], P.basis_impulses(nq)
    fit = pd.read_pickle(V3C / "fitted.pkl").set_index(["cell", "draw"])
    with open(V3C / "calib_nocredit_paths.pkl", "rb") as f:
        nc = pickle.load(f)
    z = np.load(io.ROOT / "data/interim/audit/paths_frbus.npz")
    zi = {(int(c_), int(d_)): k for k, (c_, d_) in enumerate(zip(z["cell"], z["draw"]))}
    runs_, vars_ = list(z["runs"]), list(z["vars"])
    pairs = [(int(r.cell), int(r.draw)) for r in bl.itertuples()]
    tgt = {p: np.array([fit.loc[p][f"target_y{j}"] for j in range(1, 6)]) for p in pairs}
    av = {p: np.array([fit.loc[p][f"a_y{j}"] for j in range(1, 6)]) for p in pairs}
    noc = {p: np.asarray(nc[p]["nobound"]["gap_dev"], float) for p in pairs}
    real = {p: P.annual_means(z["paths"][zi[p], runs_.index("nobound"), vars_.index("gap_dev")]
                              - noc[p]) for p in pairs}
    hist = {p: [{"step": 0, "a": av[p].tolist(), "miss": (real[p] - tgt[p]).tolist()}] for p in pairs}
    t0 = time.time()
    for step in range(1, REFIT_STEPS + 1):
        for p in pairs:
            av[p] = av[p] + np.linalg.solve(M, tgt[p] - real[p])
        last = step == REFIT_STEPS
        tab = _driver_runs(s, pairs, ["nobound", "bound"] if last else ["nobound"],
                           {p: av[p] @ B for p in pairs})
        for ce, d, pth in zip(tab.cell, tab.draw, tab["_paths"]):
            p = (int(ce), int(d))
            real[p] = P.annual_means(np.asarray(pth["nobound"]["gap_dev"], float) - noc[p])
            hist[p].append({"step": step, "a": av[p].tolist(), "miss": (real[p] - tgt[p]).tolist()})
        if last:
            final = tab.set_index(["cell", "draw"])
    rows = []
    for r in bl.itertuples():
        p = (int(r.cell), int(r.draw))
        f = final.loc[p]
        rows.append({"cell": p[0], "draw": p[1], "G_before": float(r.G),
                     "binds_before": bool(r.binds),
                     "max_abs_miss_before": float(np.max(np.abs(hist[p][0]["miss"]))),
                     "signed_miss_y5_before": float(hist[p][0]["miss"][4]),
                     "max_abs_miss_after": float(np.max(np.abs(hist[p][-1]["miss"]))),
                     "G_after": float(f.C_gross - ROOM0), "binds_after": bool(f.h3_Q > 0),
                     "Q_before": float(r.h3_Q), "Q_after": float(f.h3_Q),
                     "history": hist[p]})
    R = pd.DataFrame(rows)
    return {"label": "SENSITIVITY (post-freeze, author approval 2026-11-24): borderline FRB/US "
                     "pairs refit so that the nonlinear no-bound response matches the historical "
                     "target (four quasi-Newton steps on the add-factor), then the bound run",
            "seconds": round(time.time() - t0, 1), "cases": rows,
            "binding_switches": {"start": int((~R.binds_before & R.binds_after).sum()),
                                 "stop": int((R.binds_before & ~R.binds_after).sum())},
            "median_abs_miss_before": float(R.max_abs_miss_before.median()),
            "median_abs_miss_after": float(R.max_abs_miss_after.median()),
            "G_change_median": float((R.G_after - R.G_before).median()),
            "G_change_range": [float((R.G_after - R.G_before).min()),
                               float((R.G_after - R.G_before).max())]}


REFIT_FULL_CHUNKS = 48


def refit_pairs_all(t) -> list[tuple[int, int]]:
    """Every positive-weight FRB/US pair (the rows of the miss table), sorted by cell, draw."""
    return sorted((int(c_), int(d_)) for c_, d_ in zip(t.cell, t.draw))


def cmd_refit_full(args) -> dict:
    """Full refit (author approval 2026-11-24, logged before the run): the B3 refit applied to every
    positive-weight pair, chunk k of K (pairs sorted by cell, draw, taken k::K). Same steps as
    cmd_refit: four quasi-Newton steps on the add-factor (no-bound run), then the bound run."""
    s = v4.setup()
    c = s["c"]
    t = _miss_table().set_index(["cell", "draw"])
    pairs = refit_pairs_all(t.reset_index())[args.chunk::args.chunks]
    if args.limit:
        pairs = pairs[:args.limit]
    nq = int(c["frbus"]["horizon_quarters"])
    M, B = s["basis"], P.basis_impulses(nq)
    fit = pd.read_pickle(V3C / "fitted.pkl").set_index(["cell", "draw"])
    with open(V3C / "calib_nocredit_paths.pkl", "rb") as f:
        nc = pickle.load(f)
    z = np.load(io.ROOT / "data/interim/audit/paths_frbus.npz")
    zi = {(int(c_), int(d_)): k for k, (c_, d_) in enumerate(zip(z["cell"], z["draw"]))}
    runs_, vars_ = list(z["runs"]), list(z["vars"])
    zg = z["paths"][:, runs_.index("nobound"), vars_.index("gap_dev")]
    tgt = {p: np.array([fit.loc[p][f"target_y{j}"] for j in range(1, 6)]) for p in pairs}
    av = {p: np.array([fit.loc[p][f"a_y{j}"] for j in range(1, 6)]) for p in pairs}
    noc = {p: np.asarray(nc[p]["nobound"]["gap_dev"], float) for p in pairs}
    del nc
    real = {p: P.annual_means(zg[zi[p]] - noc[p]) for p in pairs}
    hist = {p: [(real[p] - tgt[p]).tolist()] for p in pairs}
    t0 = time.time()
    for step in range(1, REFIT_STEPS + 1):
        for p in pairs:
            av[p] = av[p] + np.linalg.solve(M, tgt[p] - real[p])
        last = step == REFIT_STEPS
        tab = _driver_runs(s, pairs, ["nobound", "bound"] if last else ["nobound"],
                           {p: av[p] @ B for p in pairs})
        for ce, d, pth in zip(tab.cell, tab.draw, tab["_paths"]):
            p = (int(ce), int(d))
            real[p] = P.annual_means(np.asarray(pth["nobound"]["gap_dev"], float) - noc[p])
            hist[p].append((real[p] - tgt[p]).tolist())
    final = tab.drop(columns=["_paths"], errors="ignore")
    final = final.assign(
        G_before=[float(t.loc[p].G) for p in pairs],
        binds_before=[bool(t.loc[p].binds) for p in pairs],
        h3_Q_before=[float(t.loc[p].h3_Q) for p in pairs],
        a_final=[av[p].tolist() for p in pairs], miss_history=[hist[p] for p in pairs])
    final["G_after"] = final.C_gross - ROOM0
    nm = f"refit_full_{args.chunk}_of_{args.chunks}"
    if args.limit:  # probes go to a subdirectory the summary does not read
        (CACHE / "probe").mkdir(parents=True, exist_ok=True)
        final.to_pickle(CACHE / "probe" / f"{nm}_limit{args.limit}.pkl")
    else:
        _save(final, nm)
    return {"chunk": args.chunk, "chunks": args.chunks, "pairs": len(pairs),
            "seconds_main": round(time.time() - t0, 1),
            "seconds_per_pair": (time.time() - t0) / max(len(pairs), 1)}


def cmd_refit_full_summary(args) -> dict:
    """The full refit spliced into the audit FRB/US table (every w > 0 pair replaced), equal cell
    weights as frozen; the same measures as refit_approx, plus the actual binding share."""
    parts = sorted(CACHE.glob("refit_full_*_of_*.pkl"))
    R = pd.concat([pd.read_pickle(f) for f in parts], ignore_index=True)
    n_exp = len(_miss_table())
    fr = v3.load_audit()["tables"]["frbus"].sort_values(["cell", "draw"], kind="stable")
    fr = fr.reset_index(drop=True)
    key = fr.set_index(["cell", "draw"]).index
    rr = R.set_index(["cell", "draw"])
    hit = key.isin(rr.index)
    new = fr.copy()
    for col in ("C", "C_gross", "h3_Q"):
        new.loc[hit, col] = rr.loc[key[hit], col].to_numpy()
    w = au.pair_weights(fr)
    out = {"label": "SENSITIVITY (post-freeze, author approval 2026-11-24, logged before the run): "
                    "every w > 0 FRB/US pair refit (four quasi-Newton steps on the add-factor, then "
                    "the bound run); frozen numbers and labels stand",
           "pairs_refit": int(len(R)), "pairs_expected": int(n_exp), "complete": bool(len(R) == n_exp),
           "failed_runs": int(R.failed_runs.astype(bool).sum()) if "failed_runs" in R else None}
    for nm, col in (("corrected_gross", "C_gross"), ("frozen_net", "C")):
        x0, x1 = fr[col].to_numpy(float), new[col].to_numpy(float)
        out[nm] = {"exceed_or_bind": [au.wshare(x0 - ROOM0 > 0, w), au.wshare(x1 - ROOM0 > 0, w)],
                   "room_to_spare": [au.wshare(x0 - ROOM0 < -0.5, w),
                                     au.wshare(x1 - ROOM0 < -0.5, w)]}
    out["binding_h3_Q"] = [au.wshare(fr.h3_Q > 0, w), au.wshare(new.h3_Q > 0, w)]
    mb = np.array([np.max(np.abs(h[0])) for h in R.miss_history])
    ma = np.array([np.max(np.abs(h[-1])) for h in R.miss_history])
    out["max_abs_miss_median"] = [float(np.median(mb)), float(np.median(ma))]
    out["max_abs_miss_p95"] = [float(np.quantile(mb, 0.95)), float(np.quantile(ma, 0.95))]
    out["binding_switches"] = {"start": int((~R.binds_before & (R.h3_Q > 0)).sum()),
                               "stop": int((R.binds_before & ~(R.h3_Q > 0)).sum())}
    dG = R.G_after - R.G_before
    out["G_change"] = {"median": float(dG.median()), "p05": float(dG.quantile(0.05)),
                       "p95": float(dG.quantile(0.95))}
    return out


def cmd_refit_approx(args) -> dict:
    """Descriptive only (added after the refit, not logged in advance): a linear approximation of what a
    full refit would do, from the 20 refit cases. dG = k x (sum of the five signed annual misses), k by
    least squares through the origin on the 20 cases; applied to every w > 0 pair. Not a run."""
    t = _miss_table()
    ys = [f"resid_y{j}" for j in range(1, 6)]
    t["sum"] = t[ys].sum(axis=1)
    rf = yaml.safe_load((OUT / "refit.yaml").read_text())
    c_ = pd.DataFrame(rf["cases"]).merge(t[["cell", "draw", "sum"]], on=["cell", "draw"])
    dG = c_.G_after - c_.G_before
    k = float(np.sum(dG * c_["sum"]) / np.sum(c_["sum"] ** 2))
    r = float(np.corrcoef(c_["sum"], dG)[0, 1])
    fr = v3.load_audit()["tables"]["frbus"]
    m = fr.merge(t[["cell", "draw", "sum"]], on=["cell", "draw"], how="left").fillna({"sum": 0.0})
    w = au.pair_weights(m)
    out = {"label": "DESCRIPTIVE APPROXIMATION (not a run; added after the refit): dG = k x sum of the "
                    "signed annual misses, k fitted on the 20 refit cases, applied to all pairs",
           "k": k, "corr_dG_sum_20_cases": r}
    for nm, col in (("corrected_gross", "C_gross"), ("frozen_net", "C")):
        x = m[col].to_numpy()
        xp = x + k * m["sum"].to_numpy()
        out[nm] = {"exceed_or_bind": [au.wshare(x - ROOM0 > 0, w), au.wshare(xp - ROOM0 > 0, w)],
                   "room_to_spare": [au.wshare(x - ROOM0 < -0.5, w), au.wshare(xp - ROOM0 < -0.5, w)]}
    b = t[t.binds]
    out["binding_within"] = {f"{x:g}": float((b.G <= x).mean()) for x in (0.1, 0.16, 0.32, 0.5)}
    return out


# --- B4: second machine ---------------------------------------------------------------------------

def xm_pairs() -> list[tuple[int, int]]:
    t = _miss_table()
    b = t[t.binds & (t.G > 0)].sort_values(["G", "cell", "draw"]).iloc[0]
    return [XM_BINDING, (int(b.cell), int(b.draw))]


def cmd_xmachine(args) -> dict:
    s = v4.setup()
    pairs = [XM_BINDING, tuple(int(x) for x in args.pair.split(","))] if args.pair else xm_pairs()
    t0 = time.time()
    tab = _driver_runs(s, pairs, MODEL_RUNS)
    CACHE.mkdir(parents=True, exist_ok=True)
    host = args.host or socket.gethostname()
    tab.to_pickle(CACHE / f"xmachine_{host}.pkl")
    return {"host": host, "pairs": [list(p) for p in pairs], "seconds_main": round(time.time() - t0, 1),
            "PYTHONHASHSEED": os.environ.get("PYTHONHASHSEED")}


def _num_diff(x, y) -> float | None:
    x = pd.to_numeric(pd.Series(x), errors="coerce").to_numpy(float)
    y = pd.to_numeric(pd.Series(y), errors="coerce").to_numpy(float)
    ok = np.isfinite(x) & np.isfinite(y)
    return float(np.max(np.abs(x[ok] - y[ok]))) if ok.any() else None


def cmd_xmachine_compare(args) -> dict:
    files = sorted(CACHE.glob("xmachine_*.pkl"))
    T = {f.stem.split("_", 1)[1]: pd.read_pickle(f) for f in files}
    aud = v3.load_audit()["tables"]["frbus"]
    out = {"hosts": list(T), "pairs": None, "host_vs_host": {}, "host_vs_audit": {}}
    hosts = list(T)
    for h, t in T.items():
        t = t.sort_values(["cell", "draw"]).reset_index(drop=True)
        T[h] = t
        out["pairs"] = t[["cell", "draw"]].values.tolist()
        m = t.merge(aud, on=["cell", "draw"], suffixes=("", "_aud"))
        cols = [k for k in t.columns if k + "_aud" in m and k not in ("cell", "draw", "failed_runs",
                                                                       "_paths", "aud_gap_basis")]
        d = {k: _num_diff(m[k], m[k + "_aud"]) for k in cols}
        d = {k: v for k, v in d.items() if v is not None}
        rel = max((v / max(np.nanmax(np.abs(pd.to_numeric(m[k + "_aud"], errors="coerce"))), 1e-300)
                   for k, v in d.items()), default=0.0)
        out["host_vs_audit"][h] = {"max_abs_diff": max(d.values(), default=0.0),
                                   "worst_column": max(d, key=d.get) if d else None,
                                   "max_rel_diff": float(rel),
                                   "binding_equal": bool(((m.h3_Q > 0) == (m.h3_Q_aud > 0)).all()),
                                   "Q_equal": bool((m.h3_Q == m.h3_Q_aud).all())}
    for i in range(len(hosts)):
        for j in range(i + 1, len(hosts)):
            x, y = T[hosts[i]], T[hosts[j]]
            cols = [k for k in x.columns if k in y.columns and k not in ("cell", "draw", "_paths",
                                                                          "failed_runs",
                                                                          "aud_gap_basis")]
            d = {k: _num_diff(x[k], y[k]) for k in cols}
            pdiff = 0.0
            for px, py in zip(x["_paths"], y["_paths"]):
                for r in px:
                    for v in px[r]:
                        pdiff = max(pdiff, float(np.max(np.abs(np.asarray(px[r][v])
                                                               - np.asarray(py[r][v])))))
            out["host_vs_host"][f"{hosts[i]} vs {hosts[j]}"] = {
                "max_abs_diff_columns": max((v for v in d.values() if v is not None), default=0.0),
                "columns_compared": len(d), "max_abs_diff_paths": pdiff,
                "bit_identical": all(v == 0.0 for v in d.values() if v is not None) and pdiff == 0.0}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["zeroinv", "zeroinv_summary", "samedraw", "samedraw_summary",
                                    "misses", "refit", "refit_approx", "refit_full",
                                    "refit_full_summary", "xmachine",
                                    "xmachine_compare"])
    ap.add_argument("--fam", choices=["rules", "nk", "frbus"])
    ap.add_argument("--chunk", type=int, default=0)
    ap.add_argument("--chunks", type=int, default=1)
    ap.add_argument("--cores", default="0")
    ap.add_argument("--host", default=None)
    ap.add_argument("--pair", default=None)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    args.cores = au.parse_cores(args.cores)
    v3.pin(args.cores)
    t0 = time.time()
    res = globals()[f"cmd_{args.cmd}"](args)
    res["seconds"] = round(time.time() - t0, 1)
    res["cores"] = args.cores
    OUT.mkdir(parents=True, exist_ok=True)
    name = args.cmd + (f"_{args.fam}" if args.fam else "")
    if args.cmd in ("zeroinv", "samedraw", "refit_full"):
        name += f"_{args.chunk}_of_{args.chunks}"
    if args.limit:
        name += f"_limit{args.limit}"
    if args.cmd == "xmachine":
        name += "_" + res["host"]
    from roomtocut.analysis.dryrun import plain
    (OUT / f"{name}.yaml").write_text(yaml.safe_dump(plain(res), sort_keys=False, width=100))
    print(json.dumps({"cmd": name, "seconds": res["seconds"]}))


if __name__ == "__main__":
    main()
