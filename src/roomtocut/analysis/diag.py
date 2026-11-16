"""EXPLORATORY diagnosis of two anomalies in the frozen run of 2026-10-26.

EXPLORATORY. Not part of the preregistration, not frozen, and nothing here replaces any frozen
result. It reads the frozen code and inputs and never writes to findings.yaml,
findings_meta.json, the config or the preregistration. Notes and tables go to
room_to_cut/analysis/exploratory/.

  1. NK model: extreme cumulative gaps in part of the grid (verdicts.nk H3_full_horizon, H4b,
     fiscal_rules_based) and 3,056 pairs with a failed run.
  2. FRB/US: negative fiscal "share filled".

The setup reproduces run_all's random stream exactly (same seed, same order of h1_block,
jst_block and make_draws), so (cell, draw) pairs are the frozen run's pairs.

Commands (main venv, PYTHONPATH=<worktree>/src):
  python -m roomtocut.analysis.diag nk-all [--jobs 12]   NK, every pair, every run, diagnostics
  python -m roomtocut.analysis.diag nk-pair CELL DRAW    one pair, paths printed
  python -m roomtocut.analysis.diag frbus-fiscal         FRB/US fiscal decomposition
"""
from __future__ import annotations

import argparse
import json
import pickle
import time

import numpy as np
import pandas as pd

from roomtocut.analysis import analysis as a
from roomtocut.analysis import cpu
from roomtocut.analysis import policy as P
from roomtocut.measure import shock as S
from roomtocut.utils import io

OUT = io.ROOT / "room_to_cut" / "analysis" / "exploratory"
CACHE = io.ROOT / "logs" / "diag"


# --- reproduction of run_all up to the draws -------------------------------------------------

def setup(with_basis: bool = True, driver=None) -> dict:
    """run_all steps 1-3 on the real inputs, with run_all's random stream: cells, draws, inp
    (with dbar) and the FRB/US credit basis (recomputed; compared with the frozen one)."""
    c = a.cfg()
    inp = a.load(c, real=True)
    rng = np.random.default_rng(c["seed"])
    h1 = a.h1_block(inp, c)
    jst = a.jst_block(inp["jst_panel"], c, rng, None, inp.get("jst_ind_dryrun"))
    inp = {**inp, "dbar": jst["dbar"]}
    cells = S.resolve_grid(c["grid"], h1["_rows"][0]["rho2001"], c["d2000"]["value"])
    draws = a.make_draws(h1, jst, c, inp, c["mc"]["draws_per_cell"], rng)
    out = {"c": c, "inp": inp, "cells": cells, "draws": draws, "h1": h1, "jst": jst}
    if with_basis:
        own = driver is None
        drv = driver or P.FrbusDriver(io.ROOT, 1)
        try:
            out["basis"] = a.frbus_credit_basis(c, inp, drv)
        finally:
            if own:
                drv.close()
    return out


# --- NK: one pair, every run, full perfect-foresight paths ----------------------------------

def nk_solve_full(model: P.NKModel, d=None, tp=None, sp=None, lb: float = -100.0,
                  i_lag_dev: float = 0.0, ell0: float = 0.0, learn: dict | None = None,
                  rho_i: float | None = None) -> dict:
    """NKModel.solve without the truncation to the 60 reported quarters: the whole
    perfect-foresight path (pf_horizon quarters, deviations from the steady state), or the
    solver's error message. Same shock series, initial values and parameters as NKModel.solve."""
    H = int(model.cfg["pf_horizon"])
    sh = np.zeros((H - 1, len(model.SHOCKS)))
    for k, path in ((1, d), (2, tp), (3, sp)):
        if path is not None:
            p = np.asarray(path, float)[: H - 1]
            sh[:len(p), k] = p
    init = np.zeros(len(model.var))
    init[model.ix["i"]] = i_lag_dev
    init[model.ix["ell"]] = ell0
    lp = P.learning_pars(learn)
    init[model.ix["g"]] = lp.pop("g0")
    kw = {"lb": lb, **lp}
    if rho_i is not None:
        kw["rho_i"] = rho_i
    try:
        x = model._stack(init, model.pars(**kw), sh, H, float(model.cfg["tol"]))[1:]
    except RuntimeError as e:
        return {"ok": False, "error": str(e)}
    return {"ok": True, **{v: x[:, model.ix[v]] for v in model.var}}


def pair_inputs(cell, dr, c, inp, basis, nq):
    """The NK demand impulse and spread path of one pair, exactly as nk_cell_runs builds them."""
    imp = a.impulses(cell, dr, c, inp, nq)
    d = imp["capex"] + imp["wealth"] + a.credit_invest(imp, basis, nq)
    return d, imp["spread"], imp


def spec_args(name, sp, d, sp_path, dr, c, inp, nq):
    """The keyword arguments nk_cell_runs passes to NKModel.solve for one run."""
    rm, fi = c["room"], c["fiscal"]
    i_ss = dr["rstar"] + rm["pi_star"]
    lb = -100.0 if sp["floor"] is None else rm["i_elb"] + sp["floor"] - i_ss
    dd = d.copy()
    if "fiscal" in sp:
        s, cap = sp["fiscal"]
        dd = dd + P.fiscal_path(s, fi["quarters"], fi["start_lag_quarters"], nq, cap)
    tp = np.full(nq, sp["tp"]) if "tp" in sp else None
    return {"d": dd, "tp": tp, "sp": sp_path, "lb": lb, "i_lag_dev": inp["policy"]["i0"] - i_ss,
            "ell0": sp.get("ell0", 0.0), "learn": sp.get("learn")}, i_ss


def run_stats(r: dict, i_ss: float, lb: float, nq: int, okun: float, elb: float) -> dict:
    """Summary of one run: over the 60 reported quarters and over the whole pf horizon."""
    if not r["ok"]:
        return {"ok": False, "error": r["error"][:200]}
    i = r["i"] + i_ss
    x, pi = r["x"], r["Pi"]
    Q, s0 = P.spell(i[:nq], elb if lb > -50 else -1e9)
    Qf, s0f = P.spell(r["i"], lb) if lb > -50 else (0, -1)
    return {"ok": True, "Q60": Q, "start60": s0, "Q_full": Qf, "start_full": s0f,
            "last_at_bound_full": int(np.max(np.where(r["i"] <= lb + 1e-6)[0])) if Qf else -1,
            "sum_gap60": float(np.sum(x[:nq])), "min_gap60": float(np.min(x[:nq])),
            "min_gap_full": float(np.min(x)), "min_pi60": float(np.min(pi[:nq])),
            "gap_q59": float(x[nq - 1]), "gap_q60": float(x[nq]), "max_abs_gap_after60":
            float(np.max(np.abs(x[nq:]))), "ell_min": float(np.min(r["ell"]))}


def nk_pair(model, cell, dr, c, inp, basis, specs=None, keep_paths=False) -> dict:
    """Every run of run_specs for one pair; stats per run (and the paths if asked)."""
    nq = int(c["nk"]["horizon_quarters"])
    specs = a.run_specs(c) if specs is None else specs
    d, sp_path, _imp = pair_inputs(cell, dr, c, inp, basis, nq)
    out = {"cell": cell["cell"], "draw": dr["draw"], "impulse_min": float(np.min(d)),
           "impulse_q59": float(d[nq - 1]), "impulse_sum": float(np.sum(d)),
           "spread_max": float(np.max(sp_path)), "A_AI": dr["A_AI"], "rstar": dr["rstar"],
           "runs": {}, "paths": {}}
    for name, sp in specs.items():
        kw, i_ss = spec_args(name, sp, d, sp_path, dr, c, inp, nq)
        r = nk_solve_full(model, **kw)
        out["runs"][name] = run_stats(r, i_ss, kw["lb"], nq, c["nk"]["okun"],
                                      c["room"]["i_elb"] + (sp["floor"] or 0.0))
        if keep_paths:
            out["paths"][name] = {k: v for k, v in r.items() if k != "ok"} | {"i_ss": i_ss}
    return out


# --- NK: piecewise-linear guess-and-verify solver (bound runs without learning) --------------

def nk_regime(c: dict, d, tp, sp, lb: float, i_lag_dev: float, bind: np.ndarray,
              T: int = 199) -> dict:
    """The NK model of nk_equations with ell = 0 (no learning) for a GIVEN set of quarters at the
    bound (bind: boolean, length T): i_t = lb there, the inertial rule elsewhere; stacked and
    solved exactly with zero terminal conditions at T (econpizza's pf_horizon 200 leaves T = 199
    free quarters). Returns the paths and whether the guess is verified: iu_t <= lb in the bound
    quarters and iu_t > lb elsewhere (iu, the rule's rate, computed from the solution)."""
    k4, b, s = 4 * P.nk_kappa(c["nk"]), c["nk"]["beta"], c["nk"]["sigma"]
    rho, fp, fy = c["nk"]["inertia"], c["nk"]["phi_pi"], c["nk"]["phi_y_annualised"]
    dd = np.zeros(T + 1)
    dd[:len(d)] = d
    tt = np.zeros(T)
    if tp is not None:
        tt[:len(tp)] += tp
    if sp is not None:
        tt[:len(sp)] += c["nk"]["spread_weight"] * np.asarray(sp)
    n = 3 * T
    A = np.zeros((n, n))
    rhs = np.zeros(n)
    for t in range(T):
        r = 3 * t
        A[r, r + 1] = 1
        A[r, r] = -k4
        if t + 1 < T:
            A[r, r + 4] = -b
        A[r + 1, r] = 1
        A[r + 1, r + 2] = 1 / (4 * s)
        if t + 1 < T:
            A[r + 1, r + 3] = -1
            A[r + 1, r + 4] = -1 / (4 * s)
        rhs[r + 1] = dd[t] - dd[t + 1] - tt[t] / (4 * s)
        A[r + 2, r + 2] = 1
        if bind[t]:
            rhs[r + 2] = lb
        else:
            A[r + 2, r + 1] = -(1 - rho) * fp
            A[r + 2, r] = -(1 - rho) * fy
            if t > 0:
                A[r + 2, r - 1] = -rho
            else:
                rhs[r + 2] = rho * i_lag_dev
    z = np.linalg.solve(A, rhs)
    x, pi, i = z[0::3], z[1::3], z[2::3]
    ilag = np.concatenate([[i_lag_dev], i[:-1]])
    iu = rho * ilag + (1 - rho) * (fp * pi + fy * x)
    ok = bool(np.all(iu[bind] <= lb + 1e-9) and np.all(iu[~bind] > lb - 1e-9))
    return {"x": x, "Pi": pi, "i": i, "iu": iu, "verified": ok}


def nk_spell_equilibria(c: dict, d, tp, sp, lb: float, i_lag_dev: float, max_start: int = 40,
                        max_len: int = 60, T: int = 199) -> list[dict]:
    """Every single-spell regime [s, s + Q) (s < max_start, Q <= max_len) plus "never binds" that
    is verified by nk_regime: the perfect-foresight equilibria with one spell at the bound."""
    out = []
    none = np.zeros(T, bool)
    r = nk_regime(c, d, tp, sp, lb, i_lag_dev, none, T)
    if r["verified"]:
        out.append({"start": -1, "Q": 0, "sum_gap60": float(r["x"][:60].sum()),
                    "min_gap": float(r["x"].min()), "min_pi": float(r["Pi"].min())})
    for s0 in range(max_start):
        for q in range(1, max_len + 1):
            bind = none.copy()
            bind[s0:s0 + q] = True
            r = nk_regime(c, d, tp, sp, lb, i_lag_dev, bind, T)
            if r["verified"]:
                out.append({"start": s0, "Q": q, "sum_gap60": float(r["x"][:60].sum()),
                            "min_gap": float(r["x"].min()), "min_pi": float(r["Pi"].min())})
    return out


# --- NK: every pair, every run (the frozen nk_block, with diagnostics kept) ------------------

RUN_FIELDS = ("ok", "Q60", "start60", "min_gap60", "sum_gap60", "min_pi60", "error")


def _nk_diag_chunk(args):
    """nk_cell_runs with the per-run diagnostics kept: the same loop order (run spec outer, pairs
    sorted by r* inner, so econpizza recompiles only when the parameters change)."""
    cells, draws, c, inp, basis = args
    nq = int(c["nk"]["horizon_quarters"])
    model = P.NKModel(c["nk"], nq)
    specs = a.run_specs(c)
    rm = c["room"]
    i0 = inp["policy"]["i0"]
    noshock = {}
    for rs in sorted({dr["rstar"] for dr in draws}):
        i_ss = rs + rm["pi_star"]
        noshock[rs] = {"i": model.solve(i_lag_dev=i0 - i_ss)["i"] + i_ss}
    tasks = sorted(((cell, dr) for cell in cells for dr in draws),
                   key=lambda t: (t[1]["rstar"], t[0]["cell"], t[1]["draw"]))
    prep, runs, diag = {}, {}, {}
    for cell, dr in tasks:
        key = (cell["cell"], dr["draw"])
        d, sp_path, _ = pair_inputs(cell, dr, c, inp, basis, nq)
        prep[key] = (d, sp_path)
        runs[key] = {"noshock": noshock[dr["rstar"]]}
        diag[key] = {"cell": key[0], "draw": key[1], "impulse_min": float(np.min(d)),
                     "impulse_sum": float(np.sum(d)), "spread_max": float(np.max(sp_path)),
                     "A_AI": dr["A_AI"], "rstar": dr["rstar"], "V": dr["V"]}
    for name, sp in specs.items():
        for cell, dr in tasks:
            key = (cell["cell"], dr["draw"])
            d, sp_path = prep[key]
            kw, i_ss = spec_args(name, sp, d, sp_path, dr, c, inp, nq)
            r = nk_solve_full(model, **kw)
            st = run_stats(r, i_ss, kw["lb"], nq, c["nk"]["okun"],
                           rm["i_elb"] + (sp["floor"] or 0.0))
            for f in RUN_FIELDS:
                if f in st:
                    diag[key][f"{name}.{f}"] = st[f]
            if not r["ok"]:
                runs[key][name] = None
                continue
            runs[key][name] = {"i": r["i"][:nq] + i_ss, "gap": r["x"][:nq],
                               "u_gap": c["nk"]["okun"] * r["x"][:nq], "pi": r["Pi"][:nq]}
    rows = [a.summarise(k, v, c, inp) for k, v in runs.items()]
    return rows, [diag[k] for k in runs]


def nk_all(jobs: int = 12) -> None:
    """The frozen NK block on every pair, keeping per-run diagnostics; writes
    logs/diag/nk_all.pkl (the summarise rows, exactly as nk_block builds them, and the
    diagnostics)."""
    from joblib import Parallel, delayed
    s = setup()
    c, inp, cells, draws, basis = s["c"], s["inp"], s["cells"], s["draws"], s["basis"]
    t0 = time.time()
    chunks = [cells[k::jobs] for k in range(jobs)]
    res = Parallel(n_jobs=jobs)(delayed(_nk_diag_chunk)((ch, draws, c, inp, basis))
                                for ch in chunks if ch)
    tab = pd.DataFrame([r for rr, _ in res for r in rr])
    dg = pd.DataFrame([r for _, dd in res for r in dd])
    CACHE.mkdir(parents=True, exist_ok=True)
    with open(CACHE / "nk_all.pkl", "wb") as f:
        pickle.dump({"tab": tab, "diag": dg, "seconds": time.time() - t0}, f)
    print(f"nk_all: {len(tab)} pairs in {time.time() - t0:.0f} s", flush=True)


# --- FRB/US: fiscal "share filled" ----------------------------------------------------------

FISC_VARS = ["rff", "xgap2", "egfe", "trp", "trpt", "gfsrpn", "xgdpn", "xgdp"]
FISC_SETTINGS = {"frozen": None,                                  # dfpdbt 0, dfpsrp 1 (config)
                 "no_fiscal_rule": {"dfpdbt": 0, "dfpsrp": 0}}    # tax-rate trend exogenous


def frbus_fiscal_pairs(s: dict, drv, pairs: list[tuple[int, int]]) -> pd.DataFrame:
    """For each (cell, draw): nobound, bound, fisc_1, fisc_2 and the fiscal runs without the bound,
    under the frozen fiscal closure (surplus-ratio rule, dfpsrp = 1) and with the fiscal rule off.
    Returns per pair and setting: the summarise quantities (cost, gain, share filled, multiplier),
    the gain split into the stimulus quarters and the quarters after, and the rate and tax paths."""
    import copy
    c, inp, basis = s["c"], s["inp"], s["basis"]
    nq = int(c["frbus"]["horizon_quarters"])
    coefs = drv.coeffs()
    rm, fi = c["room"], c["fiscal"]
    cells = {x["cell"]: x for x in s["cells"]}
    rows = []
    for sname, sw in FISC_SETTINGS.items():
        cc = copy.deepcopy(c)
        if sw is not None:
            cc["frbus"]["fiscal_switches"] = sw
        key = P.frbus_key(cc, inp["frbus_start"], rule=c["frbus"]["policy_primary"])
        base = drv.baseline(key)
        shift = inp["policy"]["i0"] - base["rff"][0]
        jobs, meta = [], []
        for ci, di in pairs:
            imp = a.impulses(cells[ci], s["draws"][di], c, inp, nq)
            inv = imp["capex"] + a.credit_invest(imp, basis, nq)
            for name, floor, size in (("nobound", None, None), ("bound", 0.0, None),
                                      ("fisc_1", 0.0, 1.0), ("fisc_2", 0.0, 2.0),
                                      ("fisc_1_nobound", None, 1.0)):
                fis = None if size is None else P.fiscal_path(size, fi["quarters"],
                                                              fi["start_lag_quarters"], nq)
                rmin = -100.0 if floor is None else rm["i_elb"] + floor - shift
                j = P.frbus_job(key, base, coefs, invest_pp=inv, drawdown=imp["drawdown"],
                                spread=imp["spread"], fiscal_pp=fis, rffmin=rmin)
                j["vars"] = FISC_VARS
                jobs.append(j)
                meta.append((ci, di, name))
        res = drv.map(jobs)
        sims: dict = {}
        for (ci, di, name), r in zip(meta, res):
            sims.setdefault((ci, di), {})[name] = {k: np.asarray(v) for k, v in r["sim"].items()}
        lag, nqs = fi["start_lag_quarters"], fi["quarters"]
        sl, after = slice(lag, lag + nqs), slice(lag + nqs, nq)
        for (ci, di), r in sims.items():
            bd, nb = r["bound"], r["nobound"]
            cost = float(np.sum(bd["xgap2"]) - np.sum(nb["xgap2"]))
            row = {"setting": sname, "cell": ci, "draw": di, "cost": cost,
                   "Q_bound": P.spell(bd["rff"] + shift, rm["i_elb"])[0]}
            for fname, size, ref in (("fisc_1", 1.0, bd), ("fisc_2", 2.0, bd),
                                     ("fisc_1_nobound", 1.0, nb)):
                f = r[fname]
                g = f["xgap2"] - ref["xgap2"]
                row.update({
                    f"{fname}_gain": float(g.sum()),
                    f"{fname}_gain_stim": float(g[sl].sum()),
                    f"{fname}_gain_after": float(g[after].sum()),
                    f"{fname}_gain_q0": float(g[:lag].sum()),
                    f"{fname}_multiplier": float(g[sl].sum()) / (size * nqs),
                    f"{fname}_share_filled": float(g.sum()) / -cost if cost < -1e-6 else np.nan,
                    f"{fname}_drff_max": float(np.max(f["rff"] - ref["rff"])),
                    f"{fname}_drff_sum": float(np.sum(f["rff"] - ref["rff"])),
                    f"{fname}_dtrp_max": float(np.max(f["trp"] - ref["trp"])),
                    f"{fname}_dtrp_end": float(f["trp"][-1] - ref["trp"][-1]),
                    f"{fname}_dlog_egfe_stim": float(np.mean(np.log(f["egfe"][sl] / ref["egfe"][sl]))),
                    f"{fname}_dlog_egfe_after": float(np.mean(np.log(f["egfe"][after] / ref["egfe"][after]))),
                    f"{fname}_Q": P.spell(f["rff"] + shift, rm["i_elb"])[0]})
            rows.append(row)
    return pd.DataFrame(rows)


def frbus_fiscal_rate_held(s: dict, drv, pairs: list[tuple[int, int]]) -> pd.DataFrame:
    """Monetary channel of the fiscal runs: the policy rate held at the bound run's path
    (exogenous rule, dmpex = 1, rffrule moved by an add-factor to the bound run's rff), so the
    stimulus cannot raise the rate. Under the frozen fiscal closure and with the fiscal rule off.
    Gain over the horizon, the stimulus quarters and after, per pair."""
    import copy
    c, inp, basis = s["c"], s["inp"], s["basis"]
    nq = int(c["frbus"]["horizon_quarters"])
    coefs = drv.coeffs()
    rm, fi = c["room"], c["fiscal"]
    cells = {x["cell"]: x for x in s["cells"]}
    lag, nqs = fi["start_lag_quarters"], fi["quarters"]
    sl, after = slice(lag, lag + nqs), slice(lag + nqs, nq)
    rows = []
    for sname, sw in FISC_SETTINGS.items():
        cc = copy.deepcopy(c)
        if sw is not None:
            cc["frbus"]["fiscal_switches"] = sw
        key = P.frbus_key(cc, inp["frbus_start"], rule=c["frbus"]["policy_primary"])
        kex = P.frbus_key(cc, inp["frbus_start"], rule="dmpex")
        base, bex = drv.baseline(key), drv.baseline(kex)
        shift = inp["policy"]["i0"] - base["rff"][0]
        for ci, di in pairs:
            imp = a.impulses(cells[ci], s["draws"][di], c, inp, nq)
            inv = imp["capex"] + a.credit_invest(imp, basis, nq)
            kw = {"invest_pp": inv, "drawdown": imp["drawdown"], "spread": imp["spread"],
                      "rffmin": rm["i_elb"] - shift}
            fis = P.fiscal_path(1.0, nqs, lag, nq)
            bd = drv.ask(P.frbus_job(key, base, coefs, **kw) | {"vars": FISC_VARS})["sim"]
            fr = drv.ask(P.frbus_job(key, base, coefs, fiscal_pp=fis, **kw)
                         | {"vars": FISC_VARS})["sim"]
            held = {"rffrule_aerr": (np.asarray(bd["rff"]) - bex["rff"]).tolist()}
            out = {}
            for name, f in (("bound_held", None), ("fisc_1_held", fis)):
                j = P.frbus_job(kex, bex, coefs, fiscal_pp=f, **kw)
                j["aerr"] = {**j["aerr"], **held}
                j["vars"] = FISC_VARS
                out[name] = drv.ask(j)["sim"]
            g = np.asarray(fr["xgap2"]) - np.asarray(bd["xgap2"])
            gh = np.asarray(out["fisc_1_held"]["xgap2"]) - np.asarray(out["bound_held"]["xgap2"])
            rows.append({"setting": sname, "cell": ci, "draw": di,
                         "check_bound_held_max_abs_drff": float(np.max(np.abs(
                             np.asarray(out["bound_held"]["rff"]) - np.asarray(bd["rff"])))),
                         "check_bound_held_max_abs_dgap": float(np.max(np.abs(
                             np.asarray(out["bound_held"]["xgap2"]) - np.asarray(bd["xgap2"])))),
                         "fisc_1_held_max_abs_drff": float(np.max(np.abs(
                             np.asarray(out["fisc_1_held"]["rff"]) - np.asarray(bd["rff"])))),
                         "gain": float(g.sum()), "gain_stim": float(g[sl].sum()),
                         "gain_after": float(g[after].sum()),
                         "gain_rate_held": float(gh.sum()), "gain_stim_rate_held": float(gh[sl].sum()),
                         "gain_after_rate_held": float(gh[after].sum())})
    return pd.DataFrame(rows)


def frbus_fiscal(jobs: int = 12, pairs=None) -> None:
    """FRB/US fiscal decomposition on a sample of pairs: every cell, draws 0-1 (216 pairs);
    writes logs/diag/frbus_fiscal.pkl."""
    pairs = pairs or [(ci, di) for ci in range(108) for di in range(2)]
    drv = P.FrbusDriver(io.ROOT, jobs)
    try:
        s = setup(driver=drv)
        t0 = time.time()
        tab = frbus_fiscal_pairs(s, drv, pairs)
        held = frbus_fiscal_rate_held(s, drv, pairs[::9])
    finally:
        drv.close()
    CACHE.mkdir(parents=True, exist_ok=True)
    tab.to_pickle(CACHE / "frbus_fiscal.pkl")
    held.to_pickle(CACHE / "frbus_fiscal_rate_held.pkl")
    print(f"frbus_fiscal: {len(pairs)} pairs in {time.time() - t0:.0f} s", flush=True)


def nk_uniqueness_sample(n: int = 24, seed: int = 1) -> pd.DataFrame:
    """For a random sample of pairs whose bound run is explosive (min gap < -10) and of pairs whose
    bound run binds mildly: (i) econpizza's path against the piecewise-linear solution on its own
    regime (max abs difference of the gap); (ii) every verified single-spell equilibrium
    (nk_spell_equilibria, spells starting before quarter 40, up to 60 quarters long); (iii) the
    same with the impulse and spread scaled by 0.9 and 1.1. Writes the table beside the note."""
    with open(CACHE / "nk_all.pkl", "rb") as f:
        dg = pickle.load(f)["diag"]
    s = setup()
    c, inp, basis = s["c"], s["inp"], s["basis"]
    nq = int(c["nk"]["horizon_quarters"])
    spec = a.run_specs(c, ["bound"])["bound"]
    rng = np.random.default_rng(seed)
    exp_ = dg[dg["bound.min_gap60"] < -10]
    mild = dg[(dg["bound.Q60"] > 0) & (dg["bound.min_gap60"] >= -10)]
    pick = pd.concat([exp_.iloc[rng.choice(len(exp_), n, replace=False)].assign(kind="explosive"),
                      mild.iloc[rng.choice(len(mild), n // 2, replace=False)].assign(kind="mild")])
    model = P.NKModel(c["nk"], nq)
    cells = {x["cell"]: x for x in s["cells"]}
    rows = []
    for _, r in pick.iterrows():
        cell, dr = cells[int(r.cell)], s["draws"][int(r.draw)]
        d, spp, _ = pair_inputs(cell, dr, c, inp, basis, nq)
        kw, _ = spec_args("bound", spec, d, spp, dr, c, inp, nq)
        full = nk_solve_full(model, **kw)
        bind = full["i"][:199] <= kw["lb"] + 1e-7
        reg = nk_regime(c, kw["d"], kw["tp"], kw["sp"], kw["lb"], kw["i_lag_dev"], bind)
        row = {"kind": r.kind, "cell": int(r.cell), "draw": int(r.draw),
               "newton_Q": int(bind.sum()), "newton_start": int(np.argmax(bind)) if bind.any() else -1,
               "newton_min_gap": float(full["x"].min()), "regime_verified": reg["verified"],
               "max_abs_diff_gap": float(np.abs(reg["x"] - full["x"][:199]).max())}
        for sc in (1.0, 0.9, 1.1):
            eq = nk_spell_equilibria(c, sc * kw["d"], kw["tp"], sc * np.asarray(kw["sp"]),
                                     kw["lb"], kw["i_lag_dev"])
            row[f"equilibria_x{sc:g}"] = ";".join(f"({e['start']},{e['Q']},{e['min_gap']:.1f})"
                                                  for e in eq) or "none"
        rows.append(row)
    out = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT / "nk_uniqueness_sample.csv", index=False)
    return out


# --- NK report: reproduction check, affected pairs, common verdicts without them ------------

THRESHOLDS = (-5.0, -10.0, -20.0, -50.0)     # min output gap of a run, % of potential


def frozen_findings() -> dict:
    import yaml
    f = io.ROOT / "room_to_cut" / "analysis" / "findings.yaml"
    return yaml.load(f.read_text(), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))


def affected_sets(tab: pd.DataFrame, dg: pd.DataFrame, thr: float = -10.0) -> dict:
    """Boolean masks over pairs (aligned on cell, draw): F = any failed run (the frozen
    n_pairs_with_any_failed_run); EB = the bound run's minimum gap below thr (explosive bound
    run); EA = any converged run below thr; and unions."""
    m = tab[["cell", "draw", "failed_runs"]].merge(dg, on=["cell", "draw"], how="left")
    F = (m.failed_runs.fillna("") != "").to_numpy()
    EB = (m["bound.min_gap60"] < thr).to_numpy()
    runs = [k[:-len(".min_gap60")] for k in m.columns if k.endswith(".min_gap60")]
    EA = np.column_stack([(m[f"{r}.min_gap60"] < thr).to_numpy() for r in runs]).any(axis=1)
    return {"F_any_failed_run": F, "EB_explosive_bound_run": EB, "F_or_EB": F | EB,
            "EA_any_explosive_run": EA, "F_or_EA": F | EA}


def common_without(ver_nk: dict, frozen: dict) -> dict:
    """The common verdicts (run_all's rule) with the NK verdicts replaced; rules and FRB/US as
    frozen. H4 is carried by FRB/US alone (decision.h4_verdict_models), so NK cannot change it."""
    out = {}
    for h in ("H2_tools0", "H2_tools3", "H3_Q"):
        by = {"rules": frozen["verdicts"]["rules"][h]["verdict"], "nk": ver_nk[h]["verdict"],
              "frbus": frozen["verdicts"]["frbus"][h]["verdict"]}
        out[h] = {"by_model": by, "common": P.common_verdict(by)}
    return out


def nk_report() -> dict:
    """Reads logs/diag/nk_all.pkl; returns and writes the exploratory NK tables."""
    with open(CACHE / "nk_all.pkl", "rb") as f:
        d = pickle.load(f)
    tab, dg = d["tab"], d["diag"]
    s = setup(with_basis=False)
    c, inp, cells = s["c"], {**s["inp"]}, s["cells"]
    fz = frozen_findings()
    wcell = a.cell_weights(cells, inp.get("scenario_probs"))
    rep: dict = {"seconds": d["seconds"]}
    # 1. reproduction: per-cell medians and the NK verdict block against the frozen record
    pc = tab.groupby("cell").median(numeric_only=True).reset_index()
    fpc = pd.DataFrame(fz["per_cell"]["nk"])
    cols = [k for k in fpc.columns if k in pc.columns and k not in ("cell", "draw")]
    diff = (pc[cols] - fpc[cols]).abs()
    rep["repro_max_abs_diff_per_cell_median"] = float(np.nanmax(diff.to_numpy()))
    rep["repro_nan_pattern_equal"] = bool((pc[cols].isna() == fpc[cols].isna()).all().all())
    v_all = a.verdicts(tab, wcell, c, inp, "nk")
    fv = fz["verdicts"]["nk"]
    rep["repro_verdicts"] = {
        "n_pairs_with_any_failed_run": (v_all["n_pairs_with_any_failed_run"],
                                        fv["n_pairs_with_any_failed_run"]),
        **{f"{h}.{k}": (v_all[h][k], fv[h][k]) for h in ("H2_tools0", "H2_tools3")
           for k in ("P_bind", "P_room", "verdict")},
        "H3_Q.verdict": (v_all["H3_Q"]["verdict"], fv["H3_Q"]["verdict"]),
        "H3_Q.share_binding": (v_all["H3_Q"]["share_binding"], fv["H3_Q"]["share_binding"]),
        "H3_full_horizon.cum_gap.median": (v_all["H3_full_horizon"]["h3_horizon_cum_gap"]["median"],
                                           fv["H3_full_horizon"]["h3_horizon_cum_gap"]["median"])}
    # 2. which runs fail, which runs explode
    runs = [k[:-3] for k in dg.columns if k.endswith(".ok")]
    rep["failed_runs_by_spec"] = {r: int((~dg[f"{r}.ok"].astype(bool)).sum()) for r in runs}
    rep["explosive_runs_by_spec"] = {
        f"{t:g}": {r: int((dg[f"{r}.min_gap60"] < t).sum()) for r in runs} for t in THRESHOLDS}
    rep["failed_error_max"] = dg[[f"{r}.error" for r in runs if f"{r}.error" in dg]].stack() \
        .str.extract(r"Max. error is ([0-9.e+-]+[0-9])")[0].astype(float).describe().to_dict()
    # bound runs: spell start and length, mild vs explosive
    b = dg[dg["bound.Q60"] > 0]
    rep["bound_binding"] = {
        "n": len(b),
        "n_start_q0": int((b["bound.start60"] == 0).sum()),
        "n_explosive_lt_-10": int((b["bound.min_gap60"] < -10).sum()),
        "n_start_q0_and_explosive": int(((b["bound.start60"] == 0)
                                         & (b["bound.min_gap60"] < -10)).sum()),
        "min_gap_quantiles_mild": b.loc[b["bound.min_gap60"] >= -10, "bound.min_gap60"]
        .quantile([0, .5, 1]).to_dict(),
        "min_gap_quantiles_explosive": b.loc[b["bound.min_gap60"] < -10, "bound.min_gap60"]
        .quantile([0, .5, 1]).to_dict(),
        "Q_explosive": b.loc[b["bound.min_gap60"] < -10, "bound.Q60"].value_counts()
        .sort_index().to_dict(),
        "Q_mild": b.loc[b["bound.min_gap60"] >= -10, "bound.Q60"].value_counts()
        .sort_index().to_dict()}
    # 3. affected pairs by grid dimension
    cdf = pd.DataFrame(cells)[["cell", "R", "R_label", "speed", "d", "d_label", "w"]]
    sets = affected_sets(tab, dg)
    m = tab[["cell", "draw"]].merge(cdf, on="cell").merge(dg[["cell", "draw", "V", "A_AI"]],
                                                          on=["cell", "draw"])
    for k, v in sets.items():
        m[k] = v
    by = {}
    for dim in ("R_label", "speed", "d_label", "w", "V"):
        by[dim] = m.groupby(dim)[list(sets)].mean().round(4).to_dict("index")
    rep["affected_share_by_dimension"] = by
    rep["affected_counts"] = {k: int(v.sum()) for k, v in sets.items()}
    m.groupby("cell")[list(sets)].sum().join(cdf.set_index("cell")).to_csv(
        OUT / "nk_affected_pairs_by_cell.csv")
    # 4. the NK inputs to the common verdicts without the affected pairs
    rec = {}
    for thr in THRESHOLDS:
        for k, mask in affected_sets(tab, dg, thr).items():
            if thr != -10.0 and not k.startswith(("EB", "F_or_EB")):
                continue
            keep = tab[~mask].reset_index(drop=True)
            v = a.verdicts(keep, wcell, c, inp, "nk")
            name = k if k.startswith("F_any") else f"{k}@{thr:g}"
            rec[name] = {"n_kept": len(keep), "cells_kept": int(keep.cell.nunique()),
                         **{f"{h}.{q}": v[h][q] for h in ("H2_tools0", "H2_tools3")
                            for q in ("P_bind", "P_room", "verdict")},
                         "H3_Q.verdict": v["H3_Q"]["verdict"],
                         "H3_Q.share_binding": v["H3_Q"]["share_binding"],
                         "H3_Q.band": v["H3_Q"].get("band"),
                         "common": {h: x["common"] for h, x in common_without(v, fz).items()}}
    rep["recomputed_without_affected"] = rec
    rep["frozen_common"] = fz["common"]
    rep["frozen_nk"] = {f"{h}.{q}": fv[h][q] for h in ("H2_tools0", "H2_tools3")
                        for q in ("P_bind", "P_room", "verdict")} | {
        "H3_Q.verdict": fv["H3_Q"]["verdict"], "H3_Q.share_binding": fv["H3_Q"]["share_binding"],
        "H3_Q.band": fv["H3_Q"]["band"]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "nk_report.json").write_text(json.dumps(rep, indent=1, default=float) + "\n")
    return rep


def frbus_fiscal_report() -> pd.DataFrame:
    """Quantiles of the FRB/US fiscal decomposition over the pairs where the bound costs output
    (cost < 0), by fiscal closure; and the rate-held decomposition. Written beside the note."""
    t = pd.read_pickle(CACHE / "frbus_fiscal.pkl")
    h = pd.read_pickle(CACHE / "frbus_fiscal_rate_held.pkl")
    cols = [k for k in t.columns if k.startswith(("cost", "fisc_1_", "fisc_2_"))
            and not k.endswith("_Q") and "nobound_share" not in k]
    rows = []
    for sname, g in t.groupby("setting"):
        b = g[g.cost < -1e-6]
        q = b[cols].quantile([0.05, 0.5, 0.95]).T
        q.columns = ["p05", "median", "p95"]
        rows.append(q.assign(setting=sname, n_binding=len(b), n_pairs=len(g)))
    out = pd.concat(rows).reset_index(names="quantity")
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT / "frbus_fiscal_decomposition.csv", index=False)
    h.to_csv(OUT / "frbus_fiscal_rate_held.csv", index=False)
    return out


# --- FRB/US fiscal block with the fiscal rule off (author decision 2026-10-26, exploratory) ---

RULE_OFF_RUNS = ["nobound", "bound", "fisc_1", "fisc_2"]


def frbus_rule_off_table(s: dict, drv, cells: list[dict], draws: list[dict]) -> pd.DataFrame:
    """The frozen frbus_block, unchanged, on the runs the fiscal summary needs (no-bound, bound,
    fisc_1, fisc_2), with config frbus.fiscal_switches set to dfpdbt = 0, dfpsrp = 0 (the
    personal tax-rate trend follows its baseline). Every other setting as frozen."""
    import copy
    cc = copy.deepcopy(s["c"])
    cc["frbus"]["fiscal_switches"] = {"dfpdbt": 0, "dfpsrp": 0}
    return a.frbus_block(cells, draws, cc, s["inp"], s["basis"], len(drv.procs), drv,
                         a.run_specs(cc, RULE_OFF_RUNS))


def fiscal_summary(tab: pd.DataFrame, s: dict) -> dict:
    """The frozen verdicts() fiscal summary (medians, fiscal_rules_based) plus a 5-95% band and
    the count of pairs where the bound costs output, for fisc_1 and fisc_2."""
    c = s["c"]
    v = a.verdicts(tab, a.cell_weights(s["cells"], s["inp"].get("scenario_probs")), c, s["inp"], "frbus")
    out = {"n_pairs": len(tab),
           "n_pairs_bound_costs_output": int((tab.bound_cost_cum_gap < -1e-6).sum()),
           "fiscal": v["fiscal"], "fiscal_rules_based": v["fiscal_rules_based"],
           "bands_unweighted_5_95": {}}
    for k in [x for x in tab.columns if x.startswith("fisc_")]:
        x = tab[k].dropna().to_numpy()
        out["bands_unweighted_5_95"][k] = {
            "n": len(x), "lo": float(np.quantile(x, 0.05)),
            "median": float(np.median(x)), "hi": float(np.quantile(x, 0.95)),
            "share_neg": float((x < 0).mean())}
    return out


def frbus_rule_off(jobs: int = 12, n_draws: int | None = None, time_pairs: int = 0) -> None:
    """time_pairs > 0: time that many pairs (cells 0, 54, ...; draw 0 onward) and print the
    projection for the full grid. Otherwise run every cell x the first n_draws draws (all 200 if
    None) and write exploratory/frbus_fiscal_rule_off.yaml with the frozen values beside it."""
    import yaml
    drv = P.FrbusDriver(io.ROOT, jobs)
    try:
        s = setup(driver=drv)
        if time_pairs:
            cells = [s["cells"][0], s["cells"][54]]
            dr = s["draws"][: max(1, time_pairs // 2)]
            t0 = time.time()
            frbus_rule_off_table(s, drv, cells, dr)
            sec = time.time() - t0
            n = len(cells) * len(dr)
            full = len(s["cells"]) * len(s["draws"])
            print(f"timed {n} pairs ({len(RULE_OFF_RUNS)} runs each) on {jobs} workers: "
                  f"{sec:.1f} s; projected {full} pairs: {sec / n * full / 60:.1f} min", flush=True)
            return
        dr = s["draws"] if n_draws is None else s["draws"][:n_draws]
        t0 = time.time()
        tab = frbus_rule_off_table(s, drv, s["cells"], dr)
        sec = time.time() - t0
    finally:
        drv.close()
    CACHE.mkdir(parents=True, exist_ok=True)
    tab.to_pickle(CACHE / "frbus_rule_off.pkl")
    fz = frozen_findings()["verdicts"]["frbus"]
    res = {"label": "EXPLORATORY sensitivity (author decision 2026-10-26); not preregistered; "
                    "replaces no frozen result",
           "setting": "FRB/US, fiscal switches dfpdbt = 0, dfpsrp = 0 (frozen: dfpdbt 0, "
                      "dfpsrp 1); every other setting as frozen",
           "coverage": {"cells": len(s["cells"]), "draws_per_cell": len(dr),
                        "pairs": len(tab), "runs": RULE_OFF_RUNS, "seconds": round(sec, 1)},
           "rule_off": fiscal_summary(tab, s),
           "frozen": {"fiscal": fz["fiscal"], "fiscal_rules_based": fz["fiscal_rules_based"],
                      "source": "findings.yaml verdicts.frbus (dfpsrp = 1, 200 draws)"}}
    from roomtocut.analysis.dryrun import plain
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "frbus_fiscal_rule_off.yaml").write_text(
        yaml.safe_dump(plain(res), sort_keys=False, width=100))
    print(f"frbus_rule_off: {len(tab)} pairs in {sec:.0f} s", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--cells", type=int, nargs="*")
    ap.add_argument("--draws", type=int)
    ap.add_argument("--time-pairs", type=int, default=0)
    args = ap.parse_args()
    pinned = cpu.pin(a.cfg())        # the runner's core set, one thread per worker
    jobs = min(len(pinned["cores"]), args.jobs)
    if args.cmd == "nk-all":
        nk_all(jobs)
    elif args.cmd == "nk-report":
        print(json.dumps(nk_report(), indent=1, default=float))
    elif args.cmd == "nk-unique":
        print(nk_uniqueness_sample().to_string())
    elif args.cmd == "frbus-rule-off":
        frbus_rule_off(jobs, args.draws, args.time_pairs)
    elif args.cmd == "frbus-report":
        print(frbus_fiscal_report().to_string())
    elif args.cmd == "frbus-fiscal":
        frbus_fiscal(jobs)
    else:
        raise SystemExit(f"unknown command {args.cmd}")


if __name__ == "__main__":
    main()
