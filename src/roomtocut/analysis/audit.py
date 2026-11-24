"""Versioned AUDIT run (post-freeze deviation 1, the internal decision log 2026-11-16).

POST-FREEZE. Not part of the preregistration and not a frozen path. It never writes to
findings.yaml, findings_meta.json, the config or the preregistration; the frozen record stays the
primary record. Outputs go to room_to_cut/analysis/audit/ (summaries, committed) and
data/interim/audit/ (per-draw paths and inputs, gitignored).

Order of work (fixed in the decisions entry before the run):
  0. refuse unless the frozen paths, config and preregistration equal tag prereg-v2 (the
     checks of run.check_frozen);
  1. re-run the frozen analysis (analysis.run_all, real inputs, 12 workers so that the NK
     chunking is the frozen run's) with two read-only hooks: the per-(cell, draw) summary also
     keeps the model paths and a few extra quantities (``aud_*`` columns; the frozen columns are
     the frozen function's output, untouched), and the draws are kept;
  2. compare every frozen summary with findings.yaml EXACTLY (bit-identical after the same YAML
     serialisation); if anything differs, write the differences and stop: no audit result is
     computed;
  3. only then compute C1-C5 from the saved per-draw tables (pure post-processing; no model is
     re-solved).

Commands (main venv, PYTHONPATH=<worktree>/src, from the worktree root):
  python -m roomtocut.analysis.audit run [--jobs 12] [--cores 5-9]
  python -m roomtocut.analysis.audit post        # step 3 again from the saved tables
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pickle
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from roomtocut.analysis import analysis as a
from roomtocut.analysis import policy as P
from roomtocut.utils import io

OUT = io.ROOT / "room_to_cut" / "analysis" / "audit"
CACHE = io.ROOT / "data" / "interim" / "audit"
FINDINGS = io.ROOT / "room_to_cut" / "analysis" / "findings.yaml"

# Runs whose paths are kept, and the variables kept per run (C3 needs them).
PATH_RUNS = ("nobound", "bound", "tools", "fisc_1", "fisc_2")
PATH_VARS = ("i", "gap", "u_gap", "gap_dev", "u_dev")
# C3 recovery thresholds, fixed in the decisions entry before the run.
RECOVERY = {"gap_pp": -0.5, "u_gap_pp": 0.25}
TOOLS_GRID = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 2.75, 3.0]
DRAWS_KEEP: dict = {}

_frozen_summarise = a.summarise
_frozen_frbus_paths = P.frbus_paths


# --- hooks (read-only additions; the frozen output is returned unchanged) -----------------------

def recovery_quarter(x: np.ndarray, ok) -> int:
    """First quarter t, at or after the worst quarter, such that ok(x_s) holds for every s >= t;
    len(x) (censored at the horizon) if there is none."""
    x = np.asarray(x, float)
    n = len(x)
    if not np.all(np.isfinite(x)):
        return -1
    good = ok(x)
    t = n
    for s in range(n - 1, -1, -1):
        if not good[s]:
            break
        t = s
    return int(t)


def extras(runs: dict) -> dict:
    """The audit quantities of one (cell, draw), from its model paths. Keys start with aud_ so that
    no frozen column (fisc_, lr_, dl_, h3_) is shadowed."""
    out: dict = {}
    nb, bd = runs.get("nobound"), runs.get("bound")
    keep = {}
    for r in PATH_RUNS:
        if runs.get(r) is not None:
            keep[r] = {v: np.asarray(runs[r][v], float) for v in PATH_VARS if v in runs[r]}
    out["_paths"] = keep
    if bd is None:
        return out
    g = bd.get("gap_dev", bd["gap"])
    out["aud_gap_basis"] = "dev" if "gap_dev" in bd else "level"
    out["aud_rec_gap_q"] = recovery_quarter(g, lambda x: x >= RECOVERY["gap_pp"])
    u = bd.get("u_dev", bd.get("u_gap"))
    if u is not None:
        out["aud_rec_u_q"] = recovery_quarter(u, lambda x: x <= RECOVERY["u_gap_pp"])
    out["aud_loss60_bound"] = P.cum_loss(g)
    out["aud_loss20_bound"] = P.cum_loss(np.asarray(g)[:20])
    if nb is not None:
        gn = nb.get("gap_dev", nb["gap"])
        out["aud_loss60_nobound"] = P.cum_loss(gn)
        out["aud_loss20_nobound"] = P.cum_loss(np.asarray(gn)[:20])
    for s in ("1", "2"):
        f = runs.get(f"fisc_{s}")
        if f is not None:
            out[f"aud_fiscgain60_{s}"] = float(np.sum(f["gap"]) - np.sum(bd["gap"]))
            out[f"aud_fiscgain20_{s}"] = float(np.sum(f["gap"][:20]) - np.sum(bd["gap"][:20]))
    return out


def summarise_audit(key, runs: dict, c: dict, inp: dict) -> dict:
    row = _frozen_summarise(key, runs, c, inp)
    ok = {k: v for k, v in runs.items() if v is not None}
    row.update(extras(ok))
    return row


def frbus_paths_audit(sim: dict, base: dict, shift: float) -> dict:
    p = _frozen_frbus_paths(sim, base, shift)
    s = sim["sim"]
    if "lur" in base and "lurnat" in base:
        p["u_dev"] = (np.asarray(s["lur"]) - np.asarray(s["lurnat"])) - (
            np.asarray(base["lur"]) - np.asarray(base["lurnat"]))
    return p


def _nk_chunk_audit(args):
    install_hooks()      # joblib workers import this module afresh
    return a._frozen_nk_chunk(args)


def make_draws_audit(h1, jst, c, inp, n, rng):
    dr = a._frozen_make_draws(h1, jst, c, inp, n, rng)
    DRAWS_KEEP["draws"] = dr
    DRAWS_KEEP["rows"] = [{k: v for k, v in r.items() if k != "A"} for r in h1["_rows"]]
    DRAWS_KEEP["mu"] = {r["name"]: r["A"] for r in h1["_rows"]}
    return dr


def install_hooks() -> None:
    if getattr(a, "_audit_hooks", False):
        return
    a._frozen_nk_chunk = a._nk_chunk
    a._frozen_make_draws = a.make_draws
    a.summarise = summarise_audit
    a._nk_chunk = _nk_chunk_audit
    a.make_draws = make_draws_audit
    P.frbus_paths = frbus_paths_audit
    a._audit_hooks = True


# --- step 2: bit-identical comparison ------------------------------------------------------------

def _same(x, y) -> bool:
    if isinstance(x, float) and isinstance(y, float):
        return (math.isnan(x) and math.isnan(y)) or x == y
    return x == y


def compare(mine, frozen, path="", diffs=None, subset_keys=False) -> list:
    """Exact recursive comparison of two YAML-loaded objects. subset_keys: dict keys of `mine` that
    are absent from `frozen` are ignored (the aud_ columns of per_cell records)."""
    diffs = [] if diffs is None else diffs
    if isinstance(frozen, dict):
        if not isinstance(mine, dict):
            diffs.append((path, "type"))
            return diffs
        for k in frozen:
            if k not in mine:
                diffs.append((f"{path}.{k}", "missing"))
            else:
                compare(mine[k], frozen[k], f"{path}.{k}", diffs, subset_keys)
        if not subset_keys:
            for k in mine:
                if k not in frozen:
                    diffs.append((f"{path}.{k}", "extra"))
    elif isinstance(frozen, list):
        if not isinstance(mine, list) or len(mine) != len(frozen):
            diffs.append((path, "length"))
            return diffs
        for k, (m, f) in enumerate(zip(mine, frozen)):
            compare(m, f, f"{path}[{k}]", diffs, subset_keys)
    elif not _same(mine, frozen):
        diffs.append((path, f"{mine!r} != {frozen!r}"))
    return diffs


def serialise(res: dict) -> dict:
    """The frozen runner's serialisation (run.write): plain() then yaml.safe_dump, loaded back."""
    from roomtocut.analysis.dryrun import plain
    r = {k: v for k, v in res.items() if k not in ("timing", "seconds")}
    r["per_cell"] = {m: [{k: v for k, v in rec.items() if not str(k).startswith("aud_")}
                         for rec in recs] for m, recs in r.get("per_cell", {}).items()}
    return yaml.safe_load(yaml.safe_dump(plain(r), sort_keys=False, width=100))


def check_identical(res: dict) -> list:
    frozen = yaml.safe_load(FINDINGS.read_text())
    frozen = {k: v for k, v in frozen.items() if k not in ("timing", "seconds")}
    return compare(serialise(res), frozen)


# --- step 3: post-processing (C1-C5) ---------------------------------------------------------------

def wshare(mask, w) -> float:
    w = np.asarray(w, float)
    return float(w[np.asarray(mask, bool)].sum() / w.sum())


def pair_weights(tab: pd.DataFrame) -> np.ndarray:
    """Equal cell weights, split equally over the draws of the cell (the frozen convention)."""
    return 1.0 / tab.groupby("cell").draw.transform("count").to_numpy()


def binding_col(tab: pd.DataFrame, family: str, tools: float = 0.0) -> str:
    """Simulated binding in the constrained run: rules Q_t0 / Q_t3; models h3_Q / h3_tools_Q."""
    if family == "rules":
        return f"Q_t{tools:g}"
    return "h3_Q" if tools == 0 else "h3_tools_Q"


def c1_room(tab: pd.DataFrame, family: str, room: float, tools: float = 0.0,
            delta2: float = 0.5) -> dict:
    """C1: the frozen net-cut exceedance (C - room > 0), the corrected exceedance (C_gross - room > 0,
    equivalently C - (room - C_noshock) > 0), and simulated binding (spell > 0), with the draw-level
    2 x 2 x 2 cross-tab in integer counts, and the cell-level counts."""
    t = tab[tab.C.notna()].reset_index(drop=True)
    w = pair_weights(t)
    net = (t.C - room > 0).to_numpy()
    gross = (t.C_gross - room > 0).to_numpy()
    alt = (t.C - (room - t.C_noshock) > 0).to_numpy()
    sim = (t[binding_col(t, family, tools)] > 0).to_numpy()
    xt = (pd.DataFrame({"net_exceeds": net, "gross_exceeds": gross, "binds": sim})
          .value_counts().sort_index().reset_index(name="pairs"))
    Gc = (t.C_gross - room).to_numpy()
    cell = t.assign(net=net, gross=gross, sim=sim).groupby("cell").agg(
        C_med=("C", "median"), Cg_med=("C_gross", "median"), sim_share=("sim", "mean"),
        net_share=("net", "mean"), gross_share=("gross", "mean"))
    return {
        "n_pairs": int(len(t)),
        "net_exceedance_share": wshare(net, w),
        "gross_exceedance_share": wshare(gross, w),
        "gross_equals_net_vs_room_minus_C0": bool(np.array_equal(gross, alt)),
        "simulated_binding_share": wshare(sim, w),
        "corrected_G_band": P.band(Gc, w),
        "corrected_room_suffices_share": wshare(Gc < -delta2, w),
        "crosstab_pairs": xt.to_dict("records"),
        "cells": {"n": int(len(cell)),
                  "median_net_cut_exceeds_room": int((cell.C_med > room).sum()),
                  "median_gross_cut_exceeds_room": int((cell.Cg_med > room).sum()),
                  "majority_of_draws_bind": int((cell.sim_share >= 0.5).sum()),
                  "any_draw_binds": int((cell.sim_share > 0).sum()),
                  "median_of_cell_median_C": float(cell.C_med.median()),
                  "pooled_weighted_median_C": float(P.band(t.C.to_numpy(), w)["median"])}}


def c2_tools(tab: pd.DataFrame, i0: float, elb: float, delta2: float = 0.5) -> list:
    """C2: share of pairs whose gross cut exceeds the room with t pp of assumed tool effectiveness,
    t = 0, 0.25, ..., 3 (corrected metric; no model re-solved, so this is the unconstrained-path
    exceedance, not simulated binding)."""
    t = tab[tab.C.notna()].reset_index(drop=True)
    w = pair_weights(t)
    out = []
    for tl in TOOLS_GRID:
        r = P.room(i0, elb, tl)
        G = (t.C_gross - r).to_numpy()
        out.append({"tools_pp": tl, "room": r, "gross_exceedance_share": wshare(G > 0, w),
                    "room_suffices_share": wshare(G < -delta2, w),
                    "G_median": float(P.band(G, w)["median"])})
    return out


def _dist(x, w) -> dict | None:
    x = np.asarray(x, float)
    ok = np.isfinite(x)
    if not ok.any():
        return None
    b = P.band(x[ok], np.asarray(w)[ok])
    b95 = P.band(x[ok], np.asarray(w)[ok], (0.025, 0.975))
    return {"median": b["median"], "p05": b["lo"], "p95": b["hi"], "p025": b95["lo"],
            "p975": b95["hi"], "n": int(ok.sum())}


def c3_recovery(tab: pd.DataFrame, family: str, nq: int) -> dict:
    """C3: recovery quarters (output, unemployment), losses over a common horizon, absolute fiscal
    gains; over all pairs and over binding pairs."""
    if family == "rules":
        return {"note": "rules have no output feedback; not applicable"}
    t = tab[tab.C.notna()].reset_index(drop=True)
    w = pair_weights(t)
    sim = (t.h3_Q > 0).to_numpy()
    out = {}
    for name, m in (("all_pairs", np.ones(len(t), bool)), ("binding_pairs", sim)):
        if not m.any():
            continue
        tt, ww = t[m], w[m]
        d = {"n": int(m.sum())}
        for k in ("aud_rec_gap_q", "aud_rec_u_q"):
            if k in tt:
                x = tt[k].to_numpy(float)
                d[k] = _dist(np.where(x < 0, np.nan, x), ww)
                d[k + "_censored_share"] = wshare(x >= nq, ww)
        for k in ("aud_loss60_bound", "aud_loss60_nobound", "aud_loss20_bound",
                  "aud_loss20_nobound", "aud_fiscgain60_1", "aud_fiscgain60_2",
                  "aud_fiscgain20_1", "aud_fiscgain20_2", "bound_cost_cum_gap"):
            if k in tt:
                d[k] = _dist(tt[k], ww)
        out[name] = d
    return out


def conditional(tab: pd.DataFrame, family: str, cells: pd.DataFrame, draws: pd.DataFrame,
                room: float) -> dict:
    """C4/C5: outcomes conditional on financing w, drawdown d (and without the d2000 cells),
    reversal R, speed, and the measurement element V (io; enduse; io and enduse), by equal-weight
    reweighting of the saved pairs."""
    cells = cells.assign(R_label=cells.R_label.astype(str), d_label=cells.d_label.astype(str))
    t = tab[tab.C.notna()].merge(cells, on="cell").merge(draws[["draw", "V"]], on="draw")
    bc = binding_col(t, family)

    def summ(s: pd.DataFrame) -> dict:
        if not len(s):
            return {"pairs": 0}
        w = pair_weights(s)
        return {"pairs": int(len(s)), "cells": int(s.cell.nunique()),
                "simulated_binding_share": wshare(s[bc] > 0, w),
                "gross_exceedance_share": wshare(s.C_gross - room > 0, w),
                "net_exceedance_share": wshare(s.C - room > 0, w),
                "C_gross_median": float(P.band(s.C_gross.to_numpy(), w)["median"])}
    out = {"all": summ(t)}
    for col in ("w", "d_label", "R_label", "speed"):
        out[f"by_{col}"] = {str(k): summ(g) for k, g in t.groupby(col)}
    out["without_d2000_cells"] = summ(t[t.d_label != "d2000"])
    out["by_measurement"] = {"io": summ(t[t.V == "io"]), "enduse": summ(t[t.V == "enduse"]),
                             "io_and_enduse": summ(t[t.V.isin(["io", "enduse"])]),
                             "hs": summ(t[t.V.str.startswith("hs")])}
    out["by_w_and_d"] = {f"w={k[0]:g}, d={k[1]}": summ(g) for k, g in t.groupby(["w", "d_label"])}
    return out


def post(tables: dict, inp_meta: dict, c: dict) -> dict:
    rm = c["room"]
    i0, elb = inp_meta["i0"], rm["i_elb"]
    room0 = P.room(i0, elb)
    cells = pd.DataFrame(inp_meta["cells"])
    draws = pd.DataFrame(inp_meta["draws"])
    nq = int(c["frbus"]["horizon_quarters"])
    res = {"label": "POST-FREEZE deviation 1 (audit); the frozen findings.yaml is the primary record",
           "room_conventional": room0, "recovery_thresholds": RECOVERY}
    for fam in ("rules", "nk", "frbus"):
        if fam not in tables:
            continue
        tab = tables[fam]
        if fam == "rules":
            pr = c["rules"]["primary"]
            tab = tab[(tab.i0 == "i0") & (tab.phi_y == pr["phi_y"])
                      & (tab.inertia == pr["inertia"])].reset_index(drop=True)
        res[fam] = {"C1": c1_room(tab, fam, room0, 0.0, c["decision"]["delta2_pp_rate"]),
                    "C1_tools3": c1_room(tab, fam, P.room(i0, elb, 3.0), 3.0,
                                         c["decision"]["delta2_pp_rate"]),
                    "C2": c2_tools(tab, i0, elb, c["decision"]["delta2_pp_rate"]),
                    "C3": c3_recovery(tab, fam, nq),
                    "C4_C5": conditional(tab, fam, cells, draws, room0)}
        if "failed_runs" in tab:
            fr = tab.failed_runs.fillna("")
            res[fam]["failures"] = {"pairs_with_any_failed_run": int((fr != "").sum()),
                                    "by_run": {k: int(fr.str.split(",").apply(lambda x: k in x).sum())
                                               for k in sorted({s for v in fr for s in v.split(",")
                                                                if s})}}
    return res


# --- driver ------------------------------------------------------------------------------------------

def save_paths(tab: pd.DataFrame, fam: str) -> pd.DataFrame:
    """Per-draw paths to data/interim (npz, float64) and the table without them."""
    if "_paths" not in tab:
        return tab
    if fam not in ("nk", "frbus"):
        return tab.drop(columns="_paths")
    n = len(tab)
    nq = None
    for p in tab["_paths"]:
        for r in p.values():
            nq = len(next(iter(r.values())))
            break
        if nq:
            break
    arr = np.full((n, len(PATH_RUNS), len(PATH_VARS), nq or 0), np.nan)
    for k, p in enumerate(tab["_paths"]):
        for j, r in enumerate(PATH_RUNS):
            for v, x in (p or {}).get(r, {}).items():
                arr[k, j, PATH_VARS.index(v)] = x
    np.savez_compressed(CACHE / f"paths_{fam}.npz", paths=arr, cell=tab.cell.to_numpy(),
                        draw=tab.draw.to_numpy(), runs=np.array(PATH_RUNS),
                        vars=np.array(PATH_VARS))
    return tab.drop(columns="_paths")


def use_raw_from_env() -> None:
    """Read-only: when RTC_AUDIT_RAW is set (a checkout whose data/raw holds the pinned pulls), the
    loaders read raw files from there; the loaders still verify every file's sha256."""
    raw = os.environ.get("RTC_AUDIT_RAW")
    if not raw:
        return
    frozen_paths = io.paths

    def paths():
        p = frozen_paths()
        p["raw"] = Path(raw)
        return p
    io.paths = paths
    # the provenance log keys files by their path relative to the checkout ("data/raw/..."):
    # map the external raw directory back to that key; the sha256 check itself is unchanged
    from roomtocut.analysis import load
    frozen_logged = load.logged_sha256

    def logged(path: Path, log: Path | None = None) -> set[str]:
        path = Path(path)
        if path.is_relative_to(Path(raw)):
            path = io.ROOT / "data" / "raw" / path.relative_to(Path(raw))
        return frozen_logged(path, log)
    load.logged_sha256 = logged


def parse_cores(s: str) -> list[int]:
    out = []
    for part in s.split(","):
        lo, _, hi = part.partition("-")
        out += list(range(int(lo), int(hi or lo) + 1))
    return out


def run(jobs: int, cores: list[int]) -> None:
    from roomtocut.analysis import cpu, run
    os.sched_setaffinity(0, cores)
    for k, v in cpu.THREAD_ENV.items():
        os.environ[k] = v
    from threadpoolctl import threadpool_limits
    threadpool_limits(1)
    run.check_frozen()
    install_hooks()
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    use_raw_from_env()
    c = a.cfg()
    inp = a.load(c, real=True)
    t0 = time.time()
    res = a.run_all(inp, c, n_jobs=jobs)
    secs = time.time() - t0
    tables = res.pop("_tables")
    for fam in list(tables):
        tables[fam] = save_paths(tables[fam], fam)
    meta = {"cells": a.S.resolve_grid(c["grid"], DRAWS_KEEP["rows"][0]["rho2001"],
                                      c["d2000"]["value"]),
            "draws": [{k: (list(map(float, v)) if isinstance(v, np.ndarray) else v)
                       for k, v in d.items()} for d in DRAWS_KEEP["draws"]],
            "i0": inp["policy"]["i0"], "i0_upper": inp["policy"]["i0_upper"],
            "rstar": inp["policy"]["rstar"], "W0_over_Y": inp["z1"]["W0_over_Y"],
            "measurement_rows": DRAWS_KEEP["rows"], "credit_basis": res.get("credit_basis_frbus"),
            "seconds": secs, "cores": cores, "jobs": jobs}
    with open(CACHE / "tables.pkl", "wb") as f:
        pickle.dump({"tables": tables, "meta": meta}, f)
    pd.DataFrame({k: v for k, v in DRAWS_KEEP["mu"].items()}).to_csv(CACHE / "net_share_A_by_element.csv")
    # import shares by element and quarter (the HS elements as used: end-use before 2010)
    V = a.measurement_set(inp, c)
    mu_eu = next(v["mu"] for v in V if v["name"] == "enduse")
    pd.DataFrame({v["name"]: (v["mu"].combine_first(mu_eu) if v["name"].startswith("hs")
                              else v["mu"]) for v in V}).to_csv(OUT / "import_shares_by_element.csv")
    diffs = check_identical(res)
    rep = {"bit_identical": not diffs, "n_differences": len(diffs),
           "differences": [f"{p}: {d}" for p, d in diffs[:200]], "seconds": round(secs, 1),
           "cores": cores, "jobs": jobs}
    (OUT / "reproduction.json").write_text(json.dumps(rep, indent=1) + "\n")
    if diffs:
        raise SystemExit(f"NOT bit-identical ({len(diffs)} differences); see {OUT / 'reproduction.json'};"
                         " no audit result computed")
    write_post(tables, meta, c)


def write_post(tables, meta, c) -> None:
    from roomtocut.analysis.dryrun import plain
    res = post(tables, meta, c)
    (OUT / "audit_results.yaml").write_text(yaml.safe_dump(plain(res), sort_keys=False, width=100))
    print(f"wrote {OUT / 'audit_results.yaml'}")


def smoke(jobs: int, cores: list[int]) -> None:
    """Code-path check on 2 cells x 2 draws (no comparison with the frozen record; nothing kept
    under analysis/audit)."""
    from roomtocut.analysis import cpu
    os.sched_setaffinity(0, cores)
    for k, v in cpu.THREAD_ENV.items():
        os.environ[k] = v
    from threadpoolctl import threadpool_limits
    threadpool_limits(1)
    install_hooks()
    use_raw_from_env()
    c = a.cfg()
    inp = a.load(c, real=True)
    t0 = time.time()
    res = a.run_all(inp, c, draws=2, n_jobs=jobs, cells_subset=[0, 107])
    secs = time.time() - t0
    tables = res.pop("_tables")
    for fam in ("nk", "frbus"):
        assert "_paths" in tables[fam] and tables[fam]["_paths"].iloc[0]
    tables = {k: v.drop(columns="_paths", errors="ignore") for k, v in tables.items()}
    meta = {"cells": [x for x in a.S.resolve_grid(c["grid"], DRAWS_KEEP["rows"][0]["rho2001"],
                                                  c["d2000"]["value"]) if x["cell"] in (0, 107)],
            "draws": [{k: v for k, v in d.items() if k in ("draw", "V")} for d in DRAWS_KEEP["draws"]],
            "i0": inp["policy"]["i0"]}
    print(json.dumps({"seconds": round(secs, 1), "timing": res["timing"]}, default=str), flush=True)
    out = post(tables, meta, c)
    print(json.dumps({"seconds": round(secs, 1), "timing": res["timing"],
                      "frbus_C1": out["frbus"]["C1"]["crosstab_pairs"],
                      "frbus_C3_keys": list(out["frbus"]["C3"].get("all_pairs", {}).keys())},
                     default=str)[:1500])


# deviation 2 as revised (author decision 2026-11-16): |d| <= max(1e-8 |frozen|, 1e-9)
COMBINED = True
ABS_FLOOR = 1e-9
LABEL_KEYS = ("verdict", "P_bind", "P_room", "share_binding", "mean", "n_failed_pairs",
              "n_pairs_with_any_failed_run", "n_undefined", "reject_5pct", "reject_per_look")


def compare_tol(mine, frozen, path="", out=None, rel=1e-8, zero=1e-10, abs_zero=1e-12):
    """Deviation 2 comparison: numbers within `rel` relative (|frozen| < `zero`: absolute
    `abs_zero`), everything else exact; label-type keys (LABEL_KEYS) must be identical."""
    out = {"violations": [], "zero_entries": [], "label_diffs": [], "n_numbers": 0,
           "max_rel": 0.0} if out is None else out
    key = path.rsplit(".", 1)[-1]
    if isinstance(frozen, dict):
        for k in frozen:
            if not isinstance(mine, dict) or k not in mine:
                out["violations"].append(f"{path}.{k}: missing")
            else:
                compare_tol(mine[k], frozen[k], f"{path}.{k}", out, rel, zero, abs_zero)
    elif isinstance(frozen, list):
        if not isinstance(mine, list) or len(mine) != len(frozen):
            out["violations"].append(f"{path}: length")
        else:
            for i, (m, f) in enumerate(zip(mine, frozen)):
                compare_tol(m, f, f"{path}[{i}]", out, rel, zero, abs_zero)
    elif isinstance(frozen, float) and isinstance(mine, (int, float)) and not isinstance(mine, bool):
        out["n_numbers"] += 1
        if key in LABEL_KEYS and not _same(float(mine), frozen):
            out["label_diffs"].append(f"{path}: {mine!r} != {frozen!r}")
        if math.isnan(frozen) or math.isnan(mine):
            if not (math.isnan(frozen) and math.isnan(mine)):
                out["violations"].append(f"{path}: NaN pattern")
            return out
        d = abs(mine - frozen)
        if COMBINED:
            out["max_rel"] = max(out["max_rel"], d / abs(frozen) if frozen else 0.0)
            if d > max(rel * abs(frozen), ABS_FLOOR):
                out["violations"].append(f"{path}: {mine!r} vs {frozen!r} (combined)")
            return out
        if abs(frozen) < zero:
            if d > 0:
                out["zero_entries"].append(f"{path}: {mine!r} vs {frozen!r}")
            if d >= abs_zero:
                out["violations"].append(f"{path}: {mine!r} vs {frozen!r} (zero entry)")
        else:
            r = d / abs(frozen)
            out["max_rel"] = max(out["max_rel"], r)
            if r > rel:
                out["violations"].append(f"{path}: {mine!r} vs {frozen!r} (rel {r:.2e})")
    elif not _same(mine, frozen):
        (out["label_diffs"] if key in LABEL_KEYS or isinstance(frozen, str) else
         out["violations"]).append(f"{path}: {mine!r} != {frozen!r}")
    return out


def rebuild(tables: dict, meta: dict, c: dict, inp: dict) -> dict:
    """The frozen summaries, rebuilt from the saved per-draw tables with the frozen functions
    (run_all's own steps after the model blocks), plus h1/jst/total impulse on the same inputs."""
    rng = np.random.default_rng(c["seed"])
    res: dict = {}
    h1 = a.h1_block(inp, c)
    res["H1"] = {k: v for k, v in h1.items() if k != "_rows"}
    jst = a.jst_block(inp["jst_panel"], c, rng, None, inp.get("jst_ind_dryrun"))
    res["JST"] = {"by_h": jst["est"]["by_h"], "test": jst["test"], "dbar": jst["dbar"],
                  "n_peaks": jst["n_peaks"], "n_eq_episodes": jst["n_eq_episodes"],
                  "excluded_countries": jst["excluded_countries"], "price_runs": jst["price_runs"]}
    inp = {**inp, "dbar": jst["dbar"]}
    cells = a.S.resolve_grid(c["grid"], h1["_rows"][0]["rho2001"], c["d2000"]["value"])
    dr = a._frozen_make_draws(h1, jst, c, inp, c["mc"]["draws_per_cell"], rng) \
        if hasattr(a, "_frozen_make_draws") else a.make_draws(h1, jst, c, inp,
                                                              c["mc"]["draws_per_cell"], rng)
    wcell = a.cell_weights(cells, inp.get("scenario_probs"))
    res["grid"] = {"n_cells": len(cells), "draws": c["mc"]["draws_per_cell"],
                   "weights": c["weights"]["label_equal"]}
    nq = int(c["nk"]["horizon_quarters"])
    res["total_impulse"] = {
        "min_by_cell_draw0": [float(np.min(a.impulses(cl, dr[0], c, inp, nq)["total"])) for cl in cells],
        "total_2000_02": a.S.total_2000_02(h1["_rows"][0]["B"], c["wealth"]["mpc_primary"],
                                           inp["z1"]["loss2000_over_Y2000"], 1.0)}
    res["credit_basis_frbus"] = meta["credit_basis"]
    ver = {}
    rt = tables["rules"]
    pr = c["rules"]["primary"]
    prim = rt[(rt.i0 == "i0") & (rt.phi_y == pr["phi_y"]) & (rt.inertia == pr["inertia"])]
    ver["rules"] = a.verdicts(prim.reset_index(drop=True), wcell, c, inp, "rules")
    ver["rules"]["variants"] = {f"{k}": float(np.median(g.C))
                                for k, g in rt.groupby(["i0", "phi_y", "inertia"])}
    for fam in ("nk", "frbus"):
        ver[fam] = a.verdicts(tables[fam], wcell, c, inp, fam)
    res["sensitivity"] = {k[5:]: a.sensitivity_summary(v, c, inp)
                          for k, v in tables.items() if k.startswith("sens_")}
    if inp.get("dfa_equity_shares"):
        gr = c["wealth"]["dimaggio_gradient"]
        bounds = {}
        for name, part in (("next40_all_p50_70", [["p50_70", 1.0]]),
                           ("next40_all_p70_90", [["p70_90", 1.0]])):
            g2 = {**gr, "dfa_map": {**gr["dfa_map"], "Next40": part}}
            bounds[name] = a.S.dimaggio_mpc(inp["dfa_equity_shares"], g2)
        res["dimaggio_gradient"] = {"mpc": a.S.dimaggio_mpc(inp["dfa_equity_shares"], gr),
                                    "group_mpcs": a.S.dimaggio_group_mpcs(gr),
                                    "bounds_next40_split": bounds,
                                    "equity_shares": inp["dfa_equity_shares"]}
    res["verdicts"] = ver
    h4m = c["decision"].get("h4_verdict_models", c["decision"]["models"])
    res["common"] = {h: P.common_verdict({m: ver[m].get(h, {}).get("verdict", "not applicable")
                                          for m in ver if not h.startswith("H4") or m in h4m})
                     for h in ("H2_tools0", "H2_tools3", "H3_Q", "H4a", "H4b")}
    res["per_cell"] = {m: tab.groupby("cell").median(numeric_only=True).reset_index()
                       .to_dict("records") for m, tab in tables.items()}
    return res


def tolerance(cores: list[int]) -> None:
    os.sched_setaffinity(0, cores)
    use_raw_from_env()
    c = a.cfg()
    inp = a.load(c, real=True)
    with open(CACHE / "tables.pkl", "rb") as f:
        d = pickle.load(f)
    res = rebuild(d["tables"], d["meta"], c, inp)
    mine = serialise(res)
    frozen = yaml.safe_load(FINDINGS.read_text())
    frozen = {k: v for k, v in frozen.items() if k not in ("timing", "seconds")}
    exact = compare(mine, frozen)
    tol = compare_tol(mine, frozen)
    ok = not tol["violations"] and not tol["label_diffs"]
    rep = {"accepted_under_deviation_2_revised": ok, "rule": "|d| <= max(1e-8|frozen|, 1e-9); labels identical", "n_exact_differences": len(exact),
           "n_numbers": tol["n_numbers"], "max_rel": tol["max_rel"],
           "n_violations": len(tol["violations"]), "violations": tol["violations"],
           "violations_by_key": dict(__import__("collections").Counter(
               __import__("re").sub(r"\[\d+\]", "[]", x.split(":")[0]) for x in tol["violations"])),
           "max_abs_violation": max([abs(float(x.split(": ")[1].split(" vs ")[0]) -
                                         float(x.split(" vs ")[1].split(" ")[0]))
                                     for x in tol["violations"] if " vs " in x] or [0.0]),
           "n_label_diffs": len(tol["label_diffs"]), "label_diffs": tol["label_diffs"][:200],
           "n_zero_entries_differing": len(tol["zero_entries"]),
           "zero_entries": tol["zero_entries"][:200]}
    (OUT / "reproduction_tolerance.json").write_text(json.dumps(rep, indent=1) + "\n")
    print(json.dumps({k: v for k, v in rep.items() if not isinstance(v, list)}))
    if ok:
        write_post(d["tables"], d["meta"], c)


def cause(cores: list[int]) -> None:
    """Diagnostic: the FRB/US credit basis alone, frozen thread settings, 12 workers."""
    from roomtocut.analysis import cpu
    os.sched_setaffinity(0, cores)
    for k, v in cpu.THREAD_ENV.items():
        os.environ[k] = v
    from threadpoolctl import threadpool_limits
    threadpool_limits(1)
    use_raw_from_env()
    c = a.cfg()
    inp = a.load(c, real=True)
    drv = P.FrbusDriver(io.ROOT, 12)
    try:
        B = a.frbus_credit_basis(c, inp, drv)
    finally:
        drv.close()
    frozen = np.array(yaml.safe_load(FINDINGS.read_text())["credit_basis_frbus"])
    with open(CACHE / "tables.pkl", "rb") as f:
        audit = np.array(pickle.load(f)["meta"]["credit_basis"])
    print(json.dumps({"cores": cores, "equal_frozen": bool(np.array_equal(B, frozen)),
                      "equal_audit": bool(np.array_equal(B, audit)),
                      "max_abs_vs_frozen": float(np.max(np.abs(B - frozen))),
                      "max_abs_vs_audit": float(np.max(np.abs(B - audit))),
                      "B00": repr(float(B[0, 0]))}))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "post", "smoke", "tolerance", "cause"])
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--cores", default="5-9")
    args = ap.parse_args()
    if args.cmd == "run":
        run(args.jobs, parse_cores(args.cores))
    elif args.cmd == "smoke":
        smoke(args.jobs, parse_cores(args.cores))
    elif args.cmd == "tolerance":
        tolerance(parse_cores(args.cores))
    elif args.cmd == "cause":
        cause(parse_cores(args.cores))
    else:
        rep = json.loads((OUT / "reproduction.json").read_text())
        if not rep.get("bit_identical"):
            raise SystemExit("the reproduction was not bit-identical; no audit result is computed")
        with open(CACHE / "tables.pkl", "rb") as f:
            d = pickle.load(f)
        write_post(d["tables"], d["meta"], a.cfg())


if __name__ == "__main__":
    main()
