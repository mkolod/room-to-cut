"""Post-freeze runs for manuscript v3 (deviation 3, the internal decision log 2026-11-16).

POST-FREEZE. Not part of the preregistration and not a frozen path; nothing here replaces a frozen
number. Every run uses the frozen code (analysis, policy, shock) on the frozen inputs,
draws and credit basis (the audit's saved basis), with read-only wrappers that change one stated
input. Outputs: room_to_cut/analysis/v3/ (summaries) and data/interim/v3/ (tables).

Commands (main venv, PYTHONPATH=<worktree>/src, RTC_AUDIT_RAW=<checkout>/data/raw):
  post      post-processing only, no model solve: ties and minimum tools per criterion, realized
            import weights and thirds reweighting, draw-half stability, between/within-cell
            variance, fitted credit shocks and the basis condition number, majority-binding recount
  matched   the primary specification on the central draw (rules, NK, FRB/US; nobound, bound,
            h4a_1): the matched baseline for the point-input sensitivities
  calib     FRB/US no-bound runs without the credit impulse, every pair with w > 0: realized
            incremental annual-mean gap response against the historical target
  anchored  FRB/US: expectations start 1 pp above target with anchored (no-learning) expectations
  decay     FRB/US nobound + bound with the drawdown and spread decaying after the trough
            (half-life 8 quarters) instead of held
  channels  FRB/US nobound + bound, draws 0-49 of every cell, with one channel removed at a time
            (wealth; spread; historical term) and historical-only (capex + historical term)
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import pickle
import time

import numpy as np
import pandas as pd
import yaml

from roomtocut.analysis import analysis as a
from roomtocut.analysis import audit as au
from roomtocut.analysis import policy as P
from roomtocut.utils import io

OUT = io.ROOT / "room_to_cut" / "analysis" / "v3"
CACHE = io.ROOT / "data" / "interim" / "v3"
AUDIT = io.ROOT / "data" / "interim" / "audit"
HALF_LIFE_Q = 8
CHANNEL_DRAWS = 50
_frozen_impulses = a.impulses


def pin(cores: list[int]) -> None:
    from roomtocut.analysis import cpu
    os.sched_setaffinity(0, cores)
    for k, v in cpu.THREAD_ENV.items():
        os.environ[k] = v
    from threadpoolctl import threadpool_limits
    threadpool_limits(1)


def load_audit() -> dict:
    with open(AUDIT / "tables.pkl", "rb") as f:
        return pickle.load(f)


def setup() -> dict:
    """Inputs, cells and draws on run_all's random stream (as diag.setup), and the audit's
    saved credit basis."""
    au.use_raw_from_env()
    c = a.cfg()
    inp = a.load(c, real=True)
    rng = np.random.default_rng(c["seed"])
    h1 = a.h1_block(inp, c)
    jst = a.jst_block(inp["jst_panel"], c, rng, None, inp.get("jst_ind_dryrun"))
    inp = {**inp, "dbar": jst["dbar"]}
    cells = a.S.resolve_grid(c["grid"], h1["_rows"][0]["rho2001"], c["d2000"]["value"])
    draws = a.make_draws(h1, jst, c, inp, c["mc"]["draws_per_cell"], rng)
    basis = np.array(load_audit()["meta"]["credit_basis"])
    return {"c": c, "inp": inp, "cells": cells, "draws": draws, "h1": h1, "jst": jst,
            "basis": basis}


# --- impulse variants (read-only wrappers around the frozen impulses) ---------------------------

def variant(name: str):
    def imp(cell, dr, c, inp, nq, mpc=None):
        x = dict(_frozen_impulses(cell, dr, c, inp, nq, mpc))
        z = np.zeros(nq)
        if name in ("no_credit", "no_historical"):
            x["credit_target"] = np.zeros_like(np.asarray(x["credit_target"], float))
            x["credit_q"] = z
        if name == "no_wealth":
            x["drawdown"] = z
            x["wealth"] = z
        if name == "no_spread":
            x["spread"] = z
        if name == "historical_only":
            x["drawdown"], x["wealth"], x["spread"] = z, z, z
        if name == "decay":
            t = np.arange(nq)
            k = cell["speed"] - 1
            f = np.where(t > k, 0.5 ** ((t - k) / HALF_LIFE_Q), 1.0)
            x["drawdown"] = np.asarray(x["drawdown"]) * f
            x["spread"] = np.asarray(x["spread"]) * f
        x["total"] = a.S.total_path(x["capex"], x["wealth"], x["credit_q"])
        return x
    return imp


def frbus_run(s, cells, draws, runs, cores, imp=None, extra_specs=None) -> pd.DataFrame:
    au.install_hooks()
    a.impulses = imp or _frozen_impulses
    try:
        specs = a.run_specs(s["c"], runs)
        if extra_specs:
            specs.update(extra_specs)
        # pyfrbus orders equations by string hashing: a fixed seed makes reruns bit-reproducible
        # (author decision 2026-11-24); the frozen driver's workers inherit this environment
        os.environ["PYTHONHASHSEED"] = "0"
        drv = P.FrbusDriver(io.ROOT, len(cores))
        try:
            tab = a.frbus_block(cells, draws, s["c"], s["inp"], s["basis"], len(cores), drv, specs)
        finally:
            drv.close()
    finally:
        a.impulses = _frozen_impulses
    return tab


def save(tab: pd.DataFrame, name: str) -> pd.DataFrame:
    CACHE.mkdir(parents=True, exist_ok=True)
    keep = tab.drop(columns=["_paths"], errors="ignore")
    if "_paths" in tab:
        with open(CACHE / f"{name}_paths.pkl", "wb") as f:
            pickle.dump({(c_, d_): p_ for c_, d_, p_ in zip(tab.cell, tab.draw, tab["_paths"])}, f)
    keep.to_pickle(CACHE / f"{name}.pkl")
    return keep


def summary(tab: pd.DataFrame, room: float) -> dict:
    t = tab[tab.C.notna()]
    w = au.pair_weights(t)
    out = {"pairs": int(len(t)), "simulated_binding_share": au.wshare(t.h3_Q > 0, w),
           "gross_exceedance_share": au.wshare(t.C_gross - room > 0, w),
           "C_gross_median": float(P.band(t.C_gross.to_numpy(), w)["median"])}
    for k in ("aud_rec_gap_q", "aud_rec_u_q", "aud_loss60_bound", "aud_loss20_bound"):
        if k in t:
            x = t[k].to_numpy(float)
            b = t.h3_Q.to_numpy() > 0
            if b.any():
                out[k + "_binding"] = au._dist(np.where(x[b] < 0, np.nan, x[b]), w[b])
                if k.startswith("aud_rec"):
                    out[k + "_binding_censored"] = au.wshare(x[b] >= 60, w[b])
    return out


# --- commands --------------------------------------------------------------------------------------

def cmd_matched(cores):
    s = setup()
    c, inp, cells = s["c"], s["inp"], s["cells"]
    dr0 = a.central_draw(s["h1"], s["jst"], inp)
    nq = int(c["nk"]["horizon_quarters"])
    h4a = f"h4a_{c['h4']['verdict_scenario']['h4a']['gap_pp']:g}"
    out = {}
    rt = a.rules_block(cells, [dr0], c, inp, nq)["rows"]
    pr = c["rules"]["primary"]
    out["rules_primary"] = a.sensitivity_summary(
        rt[(rt.i0 == "i0") & (rt.phi_y == pr["phi_y"]) & (rt.inertia == pr["inertia"])]
        .reset_index(drop=True), c, inp)
    out["nk_primary"] = a.sensitivity_summary(
        a.nk_block(cells, [dr0], c, inp, s["basis"], len(cores), a.run_specs(c, ["nobound", "bound", h4a])),
        c, inp)
    drv = P.FrbusDriver(io.ROOT, len(cores))
    try:
        out["frbus_primary"] = a.sensitivity_summary(
            a.frbus_block(cells, [dr0], c, inp, s["basis"], len(cores), drv,
                          a.run_specs(c, ["nobound", "bound", h4a])), c, inp)
    finally:
        drv.close()
    return out


def cmd_calib(cores):
    s = setup()
    cells = [x for x in s["cells"] if x["w"] > 0]
    tab = frbus_run(s, cells, s["draws"], ["nobound"], cores, variant("no_credit"))
    save(tab, "calib_nocredit")
    return {"pairs": int(len(tab))}


def cmd_anchored(cores):
    """Anchored comparator: the 'anch_1' run only (expectations start 1 pp above target, no
    learning); its path is kept and compared with the audit's saved bound path."""
    s = setup()
    au.PATH_RUNS = tuple(au.PATH_RUNS) + ("anch_1",)
    ex = {"anch_1": {"floor": 0.0, "ell0": 1.0}}
    tab = frbus_run(s, s["cells"], s["draws"], [], cores, None, ex)
    save(tab, "anchored")
    return {"pairs": int(len(tab))}


def cmd_decay(cores):
    s = setup()
    tab = frbus_run(s, s["cells"], s["draws"], ["nobound", "bound"], cores, variant("decay"))
    tab = save(tab, "decay")
    return {"decay": summary(tab, P.room(s["inp"]["policy"]["i0"], s["c"]["room"]["i_elb"]))}


def cmd_channels(cores):
    s = setup()
    dr = s["draws"][:CHANNEL_DRAWS]
    room = P.room(s["inp"]["policy"]["i0"], s["c"]["room"]["i_elb"])
    out = {}
    for v in ("no_wealth", "no_spread", "no_historical", "historical_only"):
        tab = save(frbus_run(s, s["cells"], dr, ["nobound", "bound"], cores, variant(v)),
                   f"channel_{v}")
        out[v] = {"all": summary(tab, room),
                  "by_w": {f"{w:g}": summary(tab[tab.cell.map({x['cell']: x['w'] for x in s['cells']}) == w],
                                             room) for w in (0.0, 0.5, 1.0)}}
    return out


def _fam_tab(T, fam, c):
    t = T[fam]
    if fam == "rules":
        pr = c["rules"]["primary"]
        t = t[(t.i0 == "i0") & (t.phi_y == pr["phi_y"]) & (t.inertia == pr["inertia"])]
    return t[t.C.notna()].reset_index(drop=True)


def cmd_post(cores):
    """Post-processing of the audit's saved tables (no model solve)."""
    d = load_audit()
    T, meta = d["tables"], d["meta"]
    c = a.cfg()
    i0, elb = meta["i0"], c["room"]["i_elb"]
    room0 = P.room(i0, elb)
    draws = pd.DataFrame(meta["draws"])
    cells = pd.DataFrame(meta["cells"])
    fam_of = {"io": "io", "enduse": "enduse"}
    draws["family"] = draws.V.map(lambda v: fam_of.get(v, "trade"))
    out = {"label": "POST-FREEZE deviation 3: post-processing of the audit's saved tables"}
    real = draws.family.value_counts().to_dict()
    out["draws"] = {"per_cell": int(len(draws)), "reused_across_cells_and_models": True,
                    "realized_family_counts_per_cell": {k: int(v) for k, v in real.items()},
                    "realized_family_shares": {k: v / len(draws) for k, v in real.items()},
                    "trade_elements": draws[draws.family == "trade"].V.value_counts().to_dict()}
    fw = {k: (1 / 3) / (v / len(draws)) for k, v in real.items()}
    grid = np.round(np.arange(0, 3.0001, 0.01), 2)
    for fam in ("rules", "nk", "frbus"):
        t = _fam_tab(T, fam, c).merge(draws[["draw", "family"]], on="draw")
        w = au.pair_weights(t)
        bcol = au.binding_col(t, fam)
        Cg = t.C_gross.to_numpy()
        S = np.array([au.wshare(Cg < room0 + T_ - 0.5, w) for T_ in grid])
        B = np.array([au.wshare(Cg > room0 + T_, w) for T_ in grid])
        ties = {f"{T_:.2f}": int(np.sum(np.isclose(Cg, room0 + T_, rtol=0, atol=1e-9)
                                        | np.isclose(Cg, room0 + T_ - 0.5, rtol=0, atol=1e-9)))
                for T_ in grid}
        def first(cond):
            idx = np.where(cond)[0]
            return float(grid[idx[0]]) if len(idx) else None
        r = {"min_tools_room_suffices_0.8": first(S >= 0.8),
             "min_tools_exceedance_le_0.10": first(B <= 0.10),
             "min_tools_exceedance_le_0.05": first(B <= 0.05),
             "min_tools_exceedance_le_0.01": first(B <= 0.01),
             "S_at": {f"{x:g}": float(S[np.where(grid == x)[0][0]]) for x in (0, 1, 1.5, 2, 2.5, 3)},
             "B_at": {f"{x:g}": float(B[np.where(grid == x)[0][0]]) for x in (0, 1, 1.5, 2, 2.5, 3)},
             "exact_ties_total": int(sum(ties.values())),
             "S_equals_1_minus_B_shifted_max_gap": float(np.max(np.abs(
                 S[50:] - (1 - B[:-50])))) if len(grid) > 50 else None}
        # thirds reweighting of the import families
        w3 = w * t.family.map(fw).to_numpy()
        r["thirds_reweighted"] = {"simulated_binding_share": au.wshare(t[bcol] > 0, w3),
                                  "gross_exceedance_share": au.wshare(Cg > room0, w3),
                                  "room_suffices_share": au.wshare(Cg < room0 - 0.5, w3)}
        r["equal_cell_weights"] = {"simulated_binding_share": au.wshare(t[bcol] > 0, w),
                                   "gross_exceedance_share": au.wshare(Cg > room0, w),
                                   "room_suffices_share": au.wshare(Cg < room0 - 0.5, w)}
        h = t.draw < 100
        r["draw_halves"] = {nm: {"simulated_binding_share": au.wshare(t[m][bcol] > 0, au.pair_weights(t[m])),
                                 "gross_exceedance_share": au.wshare(t[m].C_gross > room0, au.pair_weights(t[m]))}
                            for nm, m in (("draws_0_99", h), ("draws_100_199", ~h))}
        # between- and within-cell variation
        ind = (t[bcol] > 0).astype(float)
        g = t.assign(b=ind).groupby("cell")
        r["variance_decomposition"] = {
            "binding_indicator": {"total": float(ind.var(ddof=0)),
                                  "between_cells": float(g.b.mean().var(ddof=0)),
                                  "within_cells_mean": float(g.b.var(ddof=0).mean())},
            "C_gross": {"total": float(t.C_gross.var(ddof=0)),
                        "between_cells": float(g.C_gross.mean().var(ddof=0)),
                        "within_cells_mean": float(g.C_gross.var(ddof=0).mean())}}
        # majority-binding cells, explicit Boolean
        nb = g.b.sum()
        r["cells_binding"] = {"at_least_half": int((nb >= 100).sum()),
                              "strict_majority": int((nb > 100).sum()),
                              "exactly_half": int((nb == 100).sum()),
                              "any": int((nb > 0).sum())}
        cw = cells.set_index("cell")
        r["cells_binding_by"] = {
            dim: {str(k): {"at_least_half": int(((nb >= 100) & (cw.loc[nb.index, dim] == k)).sum()),
                           "strict_majority": int(((nb > 100) & (cw.loc[nb.index, dim] == k)).sum())}
                  for k in sorted(cw[dim].astype(str).unique())}
            for dim in ("R_label", "speed", "d_label", "w")} if fam == "frbus" else None
        if fam == "frbus":
            cw2 = cw.assign(R_label=cw.R_label.astype(str), d_label=cw.d_label.astype(str),
                            w=cw.w.astype(str), speed=cw.speed.astype(str))
            r["cells_binding_by"] = {
                dim: {k: {"at_least_half": int((nb[cw2.loc[nb.index, dim] == k] >= 100).sum()),
                          "strict_majority": int((nb[cw2.loc[nb.index, dim] == k] > 100).sum())}
                      for k in sorted(cw2[dim].unique())}
                for dim in ("R_label", "speed", "d_label", "w")}
        out[fam] = r
    # credit basis conditioning and fitted shocks
    M = np.array(meta["credit_basis"])
    dbar = None
    dd = load_audit()["meta"]
    out["credit_basis"] = {"matrix": M.tolist(), "condition_number": float(np.linalg.cond(M)),
                           "singular_values": np.linalg.svd(M, compute_uv=False).tolist()}
    return out


def cmd_fitted(cores):
    """Fitted annual investment add-factors a = M^-1 target for every (cell, draw) with w > 0."""
    s = setup()
    M = s["basis"]
    rows = []
    for cell in s["cells"]:
        if cell["w"] == 0:
            continue
        for dr in s["draws"]:
            imp = _frozen_impulses(cell, dr, s["c"], s["inp"], 60)
            tgt = np.asarray(imp["credit_target"], float)
            av = P.credit_basis_fit(M, tgt)
            rows.append({"cell": cell["cell"], "draw": dr["draw"], "w": cell["w"],
                         **{f"target_y{k + 1}": tgt[k] for k in range(5)},
                         **{f"a_y{k + 1}": av[k] for k in range(5)}})
    t = pd.DataFrame(rows)
    save(t, "fitted")
    q = lambda x: {"p05": float(np.quantile(x, 0.05)), "median": float(np.median(x)),
                   "p95": float(np.quantile(x, 0.95)), "min": float(x.min()), "max": float(x.max())}
    return {"pairs": int(len(t)),
            "fitted_a": {f"y{k}": q(t[f"a_y{k}"].to_numpy()) for k in range(1, 6)},
            "target": {f"y{k}": q(t[f"target_y{k}"].to_numpy()) for k in range(1, 6)},
            "share_targets_positive_y5": float((t.target_y5 > 0).mean())}


def cmd_calib_post(cores):
    """Realized incremental annual-mean gap response (composite minus no-credit, no-bound runs)
    against the historical target, from the audit's paths and the calib run."""
    s = setup()
    z = np.load(AUDIT / "paths_frbus.npz")
    P_, cell, draw = z["paths"], z["cell"], z["draw"]
    runs, vars_ = list(z["runs"]), list(z["vars"])
    ix = {(int(c_), int(d_)): k for k, (c_, d_) in enumerate(zip(cell, draw))}
    with open(CACHE / "calib_nocredit_paths.pkl", "rb") as f:
        nc = pickle.load(f)
    fit = pd.read_pickle(CACHE / "fitted.pkl")
    rows = []
    for r in fit.itertuples():
        k = ix[(r.cell, r.draw)]
        comp = P_[k, runs.index("nobound"), vars_.index("gap_dev")]
        noc = nc[(r.cell, r.draw)]["nobound"]["gap_dev"]
        real = P.annual_means(comp - noc)
        tgt = np.array([getattr(r, f"target_y{j}") for j in range(1, 6)])
        res = real - tgt
        rows.append({"cell": r.cell, "draw": r.draw, "w": r.w,
                     "max_abs_resid": float(np.max(np.abs(res))),
                     "rel_resid": float(np.max(np.abs(res)) / max(np.max(np.abs(tgt)), 1e-9)),
                     **{f"resid_y{j + 1}": res[j] for j in range(5)},
                     "y6_10_mean_response": float(np.mean((comp - noc)[20:40]))})
    t = pd.DataFrame(rows)
    t.to_pickle(CACHE / "calib_residuals.pkl")
    q = lambda x: {"p05": float(np.quantile(x, 0.05)), "median": float(np.median(x)),
                   "p95": float(np.quantile(x, 0.95)), "max": float(np.max(x))}
    return {"pairs": int(len(t)), "max_abs_resid_pp": q(t.max_abs_resid.to_numpy()),
            "relative_resid": q(t.rel_resid.to_numpy()),
            "by_year": {f"y{j}": q(np.abs(t[f"resid_y{j}"].to_numpy())) for j in range(1, 6)},
            "after_year5_mean_response_y6_10": q(t.y6_10_mean_response.to_numpy())}


def cmd_anchored_post(cores):
    """lr_anch = log(cum loss anchored-gap run / cum loss bound run), pair by pair, beside the frozen
    learning case lr_h4a_1 (audit table)."""
    with open(CACHE / "anchored_paths.pkl", "rb") as f:
        an = pickle.load(f)
    z = np.load(AUDIT / "paths_frbus.npz")
    runs, vars_ = list(z["runs"]), list(z["vars"])
    gb = z["paths"][:, runs.index("bound"), vars_.index("gap")]
    ix = {(int(c_), int(d_)): k for k, (c_, d_) in enumerate(zip(z["cell"], z["draw"]))}
    d = load_audit()["tables"]["frbus"][["cell", "draw", "lr_h4a_1"]].copy()
    lr = []
    for c_, d_ in zip(d.cell, d.draw):
        p_ = an.get((c_, d_), {}).get("anch_1", {})
        if "gap" not in p_:
            lr.append(np.nan)
            continue
        lr.append(P.log_ratio(P.cum_loss(p_["gap"]), P.cum_loss(gb[ix[(c_, d_)]])))
    d["lr_anch"] = lr
    w = au.pair_weights(d)
    x, y = d.lr_anch.to_numpy(), d.lr_h4a_1.to_numpy()
    ok, ok2 = np.isfinite(x), np.isfinite(x) & np.isfinite(y)
    return {"anchored_same_gap": {**P.band(x[ok], w[ok]), "n": int(ok.sum())},
            "learning_minus_anchored": {**P.band(y[ok2] - x[ok2], w[ok2]), "n": int(ok2.sum())},
            "learning_frozen": {**P.band(y[ok2], w[ok2])}}


def cmd_fiscal_off(cores):
    """Matched fiscal comparison: FRB/US bound and fisc_1 runs with the debt-stabilizing tax rule
    off (dfpdbt = dfpsrp = 0), every pair; compared pair by pair with the audit's rule-on runs."""
    s = setup()
    s["c"] = copy.deepcopy(s["c"])
    s["c"]["frbus"]["fiscal_switches"] = {"dfpdbt": 0, "dfpsrp": 0}
    tab = save(frbus_run(s, s["cells"], s["draws"], ["nobound", "bound", "fisc_1"], cores),
               "fiscal_off")
    on = load_audit()["tables"]["frbus"][["cell", "draw", "aud_fiscgain20_1", "aud_fiscgain60_1",
                                            "h3_Q"]]
    m = tab[["cell", "draw", "aud_fiscgain20_1", "aud_fiscgain60_1"]].merge(
        on, on=["cell", "draw"], suffixes=("_off", "_on"))
    w = au.pair_weights(m)
    b = m.h3_Q.to_numpy() > 0
    out = {}
    for nm, sel in (("all_pairs", np.ones(len(m), bool)), ("binding_pairs_rule_on", b)):
        d = {}
        for h in ("20", "60"):
            on_, off_ = m[f"aud_fiscgain{h}_1_on"].to_numpy(), m[f"aud_fiscgain{h}_1_off"].to_numpy()
            d[f"gain{h}_on"] = au._dist(on_[sel], w[sel])
            d[f"gain{h}_off"] = au._dist(off_[sel], w[sel])
            d[f"gain{h}_off_minus_on"] = au._dist(off_[sel] - on_[sel], w[sel])
        out[nm] = d
    return out


# --- second set of v3 runs (2026-11-16): wealth timing, tools check, NK diagnostics, JST LOO, bridge ----

_frozen_wealth_path = a.S.wealth_path
WEALTH_DECAY_HALF_LIFE_Q = 4


def wealth_path_decaying(d, w0_over_y, mpc, speed, nq, form="one_time_total", resp_q=4):
    """'decaying': the lasting annual-rate flow, decaying with a half-life of 4 quarters after the
    drawdown is complete (a response concentrated in about two years); other forms: frozen."""
    if form != "decaying":
        return _frozen_wealth_path(d, w0_over_y, mpc, speed, nq, form, resp_q)
    p = _frozen_wealth_path(d, w0_over_y, mpc, speed, nq, "permanent_flow", resp_q)
    t = np.arange(nq)
    k = speed - 1 + resp_q
    return p * np.where(t > k, 0.5 ** ((t - k) / WEALTH_DECAY_HALF_LIFE_Q), 1.0)


def _nk_chunk_wealth(args):
    """joblib worker: the frozen NK chunk with the decaying wealth form available."""
    a.S.wealth_path = wealth_path_decaying
    return _frozen_nk_chunk(args)


_frozen_nk_chunk = a._nk_chunk


def cmd_wealth(cores):
    s = setup()
    c0, inp = s["c"], s["inp"]
    nq = int(c0["nk"]["horizon_quarters"])
    room = P.room(inp["policy"]["i0"], c0["room"]["i_elb"])
    a.S.wealth_path = wealth_path_decaying
    a._nk_chunk = _nk_chunk_wealth
    out = {"impulse_example": {}, "rules": {}, "nk_draws_0_49": {}}
    try:
        ex = {"d": 0.4, "speed": 8}
        for form in ("one_time_total", "permanent_flow", "decaying"):
            wp = a.S.wealth_path(ex["d"], inp["z1"]["W0_over_Y"], c0["wealth"]["mpc_primary"], ex["speed"],
                                 nq, form, c0["wealth"]["response_quarters"])
            out["impulse_example"][form] = {"path_first_16q": [float(x) for x in wp[:16]],
                                            "cumulative_pp_gdp_years_60q": float(np.sum(wp) / 4),
                                            "cumulative_8q": float(np.sum(wp[:8]) / 4)}
            cc = copy.deepcopy(c0)
            cc["wealth"]["response_form"] = form
            rt = a.rules_block(s["cells"], s["draws"], cc, inp, nq)["rows"]
            pr = cc["rules"]["primary"]
            rt = rt[(rt.i0 == "i0") & (rt.phi_y == pr["phi_y"]) & (rt.inertia == pr["inertia"])].reset_index(drop=True)
            w = au.pair_weights(rt)
            out["rules"][form] = {"binding": au.wshare(rt.Q_t0 > 0, w),
                                  "gross_exceedance": au.wshare(rt.C_gross - room > 0, w),
                                  "C_gross_median": float(P.band(rt.C_gross.to_numpy(), w)["median"])}
            nk = a.nk_block(s["cells"], s["draws"][:CHANNEL_DRAWS], cc, inp, s["basis"], len(cores),
                            a.run_specs(cc, ["nobound", "bound"]))
            nk = nk[nk.C.notna()].reset_index(drop=True)
            w = au.pair_weights(nk)
            out["nk_draws_0_49"][form] = {"binding": au.wshare(nk.h3_Q > 0, w),
                                          "gross_exceedance": au.wshare(nk.C_gross - room > 0, w),
                                          "pairs": int(len(nk))}
    finally:
        a.S.wealth_path = _frozen_wealth_path
        a._nk_chunk = _frozen_nk_chunk
    out["W0_over_Y"] = float(inp["z1"]["W0_over_Y"])
    return out


def cmd_tools_verify(cores):
    """Constrained FRB/US runs with the floor lowered by 1 and 2 pp (draws 0-49), against the
    unconstrained-path exceedance on the same pairs."""
    s = setup()
    dr = s["draws"][:CHANNEL_DRAWS]
    i0, elb = s["inp"]["policy"]["i0"], s["c"]["room"]["i_elb"]
    aud = load_audit()["tables"]["frbus"][["cell", "draw", "C_gross"]]
    out = {}
    for T in (1.0, 2.0):
        cc = copy.deepcopy(s["c"])
        cc["room"]["tools_pp"] = [0.0, T]
        s2 = {**s, "c": cc}
        tab = frbus_run(s2, s["cells"], dr, ["tools"], cores)
        sim = []
        for p_ in tab["_paths"]:
            pth = (p_ or {}).get("tools", {})
            sim.append(P.spell(pth["i"], elb - T)[0] > 0 if "i" in pth else np.nan)
        t = tab[["cell", "draw"]].assign(sim=sim).merge(aud, on=["cell", "draw"])
        w = au.pair_weights(t)
        gross = (t.C_gross > P.room(i0, elb, T)).to_numpy()
        simb = t.sim.astype(bool).to_numpy()
        out[f"T={T:g}"] = {"pairs": int(len(t)), "simulated_binding": au.wshare(simb, w),
                           "gross_exceedance": au.wshare(gross, w),
                           "disagreements": int((simb != gross).sum())}
    return out


def _nk_pair_inputs(s, cell, dr):
    c, inp = s["c"], s["inp"]
    nq = int(c["nk"]["horizon_quarters"])
    imp = _frozen_impulses(cell, dr, c, inp, nq)
    d = imp["capex"] + imp["wealth"] + a.credit_invest(imp, s["basis"], nq)
    return d, imp["spread"]


def cmd_nk_diag(cores):
    """24 explosive NK bound runs (all start at the floor in quarter 0): terminal horizon 300 vs 200;
    shocks delayed by 8 quarters; and sequential revelation (at each quarter the shocks realized so
    far are known and expected to stay at their current level)."""
    s = setup()
    c, inp = s["c"], s["inp"]
    nq = int(c["nk"]["horizon_quarters"])
    z = np.load(AUDIT / "paths_nk.npz")
    runs, vars_ = list(z["runs"]), list(z["vars"])
    gap = z["paths"][:, runs.index("bound"), vars_.index("gap")]
    mn = np.nanmin(gap, axis=1)
    idx = np.where(mn < -10)[0]
    rng = np.random.default_rng(1)
    pick = rng.choice(idx, size=min(24, len(idx)), replace=False)
    cells = {x["cell"]: x for x in s["cells"]}
    draws = {x["draw"]: x for x in s["draws"]}
    rows = []
    for k in pick:
        cell, dr = cells[int(z["cell"][k])], draws[int(z["draw"][k])]
        d, sp = _nk_pair_inputs(s, cell, dr)
        i_ss = dr["rstar"] + c["room"]["pi_star"]
        lb = c["room"]["i_elb"] - i_ss
        lag = inp["policy"]["i0"] - i_ss
        row = {"cell": cell["cell"], "draw": dr["draw"]}
        for nm, horizon, shift in (("frozen", 200, 0), ("horizon_300", 300, 0), ("delayed_8q", 200, 8)):
            cn = dict(c["nk"])
            cn["pf_horizon"] = horizon
            m = P.NKModel(cn, nq)
            dd = np.concatenate([np.zeros(shift), d])[:nq] if shift else d
            ss = np.concatenate([np.zeros(shift), sp])[:nq] if shift else sp
            try:
                r = m.solve(d=dd, sp=ss, lb=lb, i_lag_dev=lag)
                Q, st = P.spell(r["i"] + i_ss, c["room"]["i_elb"])
                row[nm] = {"min_gap": float(np.min(r["gap"])), "spell": int(Q), "start": int(st)}
            except RuntimeError as e:
                row[nm] = {"failed": str(e)[:80]}
        # sequential revelation
        m = P.NKModel(c["nk"], nq)
        H = int(c["nk"]["pf_horizon"])
        state = None
        path_i, path_x = [], []
        ok = True
        for t in range(nq):
            dk = np.full(H, d[t]); sk = np.full(H, sp[t])
            try:
                if state is None:
                    r = m.solve(d=dk, sp=sk, lb=lb, i_lag_dev=lag)
                else:
                    r = m.solve(d=dk, sp=sk, lb=lb, i_lag_dev=state)
            except RuntimeError:
                ok = False
                break
            path_i.append(float(r["i"][0])); path_x.append(float(r["gap"][0]))
            state = float(r["i"][0])
        if ok:
            Q, st = P.spell(np.array(path_i) + i_ss, c["room"]["i_elb"])
            row["sequential"] = {"min_gap": float(np.min(path_x)), "spell": int(Q), "start": int(st)}
        else:
            row["sequential"] = {"failed": "newton"}
        rows.append(row)
    return {"pairs": rows,
            "note": "sequential revelation approximates surprise shocks; only the policy-rate lag is "
                    "carried between quarters (the model's other lags, inflation and expectations, "
                    "restart from steady state), so it is a diagnostic, not an alternative solution"}


def cmd_jst_loo(cores):
    """Leave-one-country-out and leave-one-major-episode-out five-year contrasts (point estimate and
    country-clustered SE), on the frozen coding."""
    from roomtocut.analysis import jst as J
    s = setup()
    c, inp = s["c"], s["inp"]
    cj = c["jst"]
    panel = inp["jst_panel"]
    ex = J.countries_without_prices(panel, "logp_eq")
    panel = panel[~panel.country.isin(list(ex))].reset_index(drop=True)
    peaks = J.bb_peaks(panel)
    eps = {}
    for a_ in ("eq", "hp"):
        rows = []
        for cc_, g in panel.groupby("country"):
            e = J.code_episodes(g.year.to_numpy(), g[f"logp_{a_}"].to_numpy(), cj["episodes"])
            rows.append(e.assign(country=cc_))
        eps[a_] = pd.concat([r for r in rows if len(r)] or rows[:1], ignore_index=True)
    ind = J.peak_indicators(peaks, eps, J.credit_delta(peaks, panel))

    def est(pn, ii):
        e = J.lp_estimate(pn, ii, cj, rng=np.random.default_rng(0), reps=99, checks=False,
                          horizons=[5])
        r = e["by_h"][5]
        return {"diff": float(r["diff"]), "se": float(r["se_diff"]),
                "secondary": float(r.get("secondary", {}).get("diff", np.nan))}
    out = {"full": est(panel, ind), "leave_one_country": {}, "leave_one_episode": {}}
    for cc_ in sorted(panel.country.unique()):
        out["leave_one_country"][cc_] = est(panel[panel.country != cc_].reset_index(drop=True),
                                            ind[ind.country != cc_].reset_index(drop=True))
    for nm, (y0, y1) in {"1929": (1928, 1930), "1989-90": (1989, 1991), "2000": (1999, 2001),
                         "2007-08": (2006, 2008), "1970s": (1972, 1974)}.items():
        keep = ~ind.year.between(y0, y1)
        out["leave_one_episode"][nm] = {**est(panel, ind[keep].reset_index(drop=True)),
                                        "peaks_dropped": int((~keep).sum())}
    return out


def cmd_bridge(cores):
    """Category bridge and scalar inputs: components of the investment proxy at the window endpoints
    (current-dollar billions, annual rates) and the scalar inputs of the design."""
    s = setup()
    inp = s["inp"]
    nipa = inp["nipa"]
    V = a.measurement_set(inp, s["c"])
    mu = {v["name"]: v["mu"] for v in V}
    q = {k: pd.Period(k, "Q") for k in ("1995Q1", "2000Q4", "2022Q4", "2026Q2")}
    rows = {}
    for k, p in q.items():
        r = {"E": float(nipa.E.loc[p]), "S": float(nipa.S.loc[p]), "Y": float(nipa.Y.loc[p])}
        for nm in ("io", "enduse"):
            m_ = mu[nm].get(p, np.nan)
            r[f"mu_{nm}"] = float(m_)
            r[f"imports_{nm}"] = float(m_ * r["E"])
            r[f"A_{nm}_pct"] = float(100 * ((1 - m_) * r["E"] + r["S"]) / r["Y"])
        rows[k] = r
    pol = inp["policy"]
    return {"components": rows,
            "scalars": {"i0": pol["i0"], "i0_upper": pol["i0_upper"], "rstar": pol["rstar"],
                        "W0_over_Y": float(inp["z1"]["W0_over_Y"]),
                        "loss2000_over_Y2000": float(inp["z1"]["loss2000_over_Y2000"]),
                        "bench": {k: float(v) for k, v in (inp.get("bench") or {}).items()
                                  if isinstance(v, (int, float, np.floating))},
                        "dbar_jst": float(inp["dbar"])}}


def cmd_post2(cores):
    """Weighting sensitivity and floor-tolerance stability from the audit's saved tables and paths."""
    d = load_audit()
    T, meta = d["tables"], d["meta"]
    c = a.cfg()
    room0 = P.room(meta["i0"], c["room"]["i_elb"])
    cells = pd.DataFrame(meta["cells"]).assign(d_label=lambda x: x.d_label.astype(str),
                                               R_label=lambda x: x.R_label.astype(str))
    out = {"weighting": {}, "floor_tolerance": {}}
    schemes = {"equal": {},
               "w_0_and_0.5_only": {"w": {0.0: 1, 0.5: 1, 1.0: 0}},
               "w_weights_0.5_0.3_0.2": {"w": {0.0: 0.5, 0.5: 0.3, 1.0: 0.2}},
               "d_weights_0.5_0.3_0.2": {"d_label": {"0.2": 0.5, "0.4": 0.3, "d2000": 0.2}},
               "R_without_0.25": {"R_label": {"0.25": 0, "0.5": 1, "rho2001": 1, "1.0": 1}}}
    for fam in ("rules", "nk", "frbus"):
        t = _fam_tab(T, fam, c).merge(cells, on="cell")
        bcol = au.binding_col(t, fam)
        res = {}
        for nm, sc in schemes.items():
            w = au.pair_weights(t)
            for col, mp in sc.items():
                w = w * t[col].map(lambda v: mp.get(v, mp.get(str(v), 1))).to_numpy(float)
            res[nm] = {"binding": au.wshare(t[bcol] > 0, w), "gross_exceedance": au.wshare(t.C_gross > room0, w)}
        out["weighting"][fam] = res
    for fam in ("nk", "frbus"):
        z = np.load(AUDIT / f"paths_{fam}.npz")
        runs, vars_ = list(z["runs"]), list(z["vars"])
        ip = z["paths"][:, runs.index("bound"), vars_.index("i")]
        elb = c["room"]["i_elb"]
        r = {}
        for tol in (1e-8, 1e-6, 1e-4, 1e-2):
            b = np.array([P.spell(x, elb, tol)[0] > 0 if np.all(np.isfinite(x)) else False for x in ip])
            r[f"{tol:g}"] = int(b.sum())
        out["floor_tolerance"][fam] = {"binding_pairs_by_tolerance": r, "pairs": int(len(ip))}
    return out


def cmd_windows(cores):
    """Matched-duration windows (no model): run-ups of the proxy A over windows as long as the AI
    window (2022Q4-2026Q2, 14 quarters), for the 1990s boom and for alternative AI start dates."""
    s = setup()
    out = {}
    for r in s["h1"]["_rows"]:
        if r["name"] not in ("io", "enduse"):
            continue
        A = r["A"]
        q = lambda k: pd.Period(k, "Q")
        L = q("2026Q2").ordinal - q("2022Q4").ordinal
        ru = lambda s0, s1: float(A.loc[q(s1)] - A.loc[q(s0)])
        nineties = {}
        for st in pd.period_range("1994Q1", "1997Q2", freq="Q"):
            en = st + L
            nineties[str(st)] = ru(str(st), str(en))
        ai = {str(st): ru(str(st), "2026Q2") for st in pd.period_range("2021Q4", "2023Q4", freq="Q")}
        out[r["name"]] = {"window_quarters": int(L), "ai_2022Q4_2026Q2": ru("2022Q4", "2026Q2"),
                          "nineties_full_1995Q1_2000Q4": ru("1995Q1", "2000Q4"),
                          "nineties_same_length_by_start": nineties,
                          "nineties_same_length_max": max(nineties.values()),
                          "ai_by_start_to_2026Q2": ai}
    return out


def cmd_survival(cores):
    """Recovery survival curves (no model): share of binding FRB/US scenarios not yet recovered, by
    quarter, for output (within 0.5 pp of the no-shock path) and unemployment (within 0.25 pp)."""
    t = load_audit()["tables"]["frbus"]
    t = t[t.C.notna()].reset_index(drop=True)
    t = t.assign(_w=au.pair_weights(t))          # cell-equal weights over the whole grid
    t = t[t.h3_Q > 0].reset_index(drop=True)
    w = t._w.to_numpy()
    out = {"pairs": int(len(t))}
    for k, nm in (("aud_rec_gap_q", "output"), ("aud_rec_u_q", "unemployment")):
        x = t[k].to_numpy(float)
        out[nm] = [{"quarter": q_, "unrecovered": au.wshare(x > q_, w)} for q_ in range(0, 60)]
    lines = ["series,quarter,unrecovered"]
    for nm in ("output", "unemployment"):
        lines += [f"{nm},{r['quarter']},{r['unrecovered']}" for r in out[nm]]
    (io.ROOT / "room_to_cut" / "figures" / "data" / "survival.csv").write_text("\n".join(lines) + "\n")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["post", "fitted", "matched", "calib", "calib_post", "anchored",
                                       "anchored_post", "decay", "channels", "fiscal_off", "wealth",
                                       "tools_verify", "nk_diag", "jst_loo", "bridge", "post2",
                                       "windows", "survival"])
    ap.add_argument("--cores", default="7-9")
    args = ap.parse_args()
    cores = au.parse_cores(args.cores)
    pin(cores)
    t0 = time.time()
    res = globals()[f"cmd_{args.cmd}"](cores)
    res["seconds"] = round(time.time() - t0, 1)
    res["cores"] = cores
    OUT.mkdir(parents=True, exist_ok=True)
    from roomtocut.analysis.dryrun import plain
    (OUT / f"{args.cmd}.yaml").write_text(yaml.safe_dump(plain(res), sort_keys=False, width=100))
    print(json.dumps({"cmd": args.cmd, "seconds": res["seconds"]}))


if __name__ == "__main__":
    main()
