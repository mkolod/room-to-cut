"""Post-freeze checks for manuscript v5 (author decisions 2026-11-24, the internal decision log).

POST-FREEZE. Not part of the preregistration and not a frozen path; nothing here replaces a frozen
number. Every command is pure post-processing of stored outputs (the audit's per-(cell, draw) tables
and paths, the v3 calibration tables, the v4 robustness tables, the exploratory NK report); no model
is re-solved.

Commands (main venv, PYTHONPATH=<worktree>/src, from the worktree root):
  all       every check below; writes room_to_cut/analysis/v5/checks.yaml
Checks:
  s8        Supplement Table S8 (NK scenarios excluded) recomputed from the run IDs: numerators,
            denominators, unweighted and equal-cell-weighted binding shares, duration bands
  mc        Monte Carlo error clustered by draw ID (equal-cell average of an indicator within each
            of the 200 draw IDs; SD across IDs / sqrt(200)); paired changes for the drawdown values
  pairs     drawdown robustness: change within the 36 affected cells, matched-pair gains and losses
            of binding draws, ties at exactly half of a cell's draws
  rule      the literal preregistered decision rule at the frozen calibration and at each drawdown
  path      one high-stress FRB/US scenario: historical target, fitted no-bound response, no-bound
            and constrained paths (stored audit and v3 paths)
  signed    the signed investment impulse on draws with a negative run-up, and its effect by R
  units     drawdown provenance (ERP endpoints, run value, OECD from FRED levels and CPI-U), the
            percent form of the JST contrast
"""
from __future__ import annotations

import argparse
import json
import pickle

import numpy as np
import pandas as pd
import yaml

from roomtocut.analysis import analysis as a
from roomtocut.analysis import policy as P
from roomtocut.utils import io

OUT = io.ROOT / "room_to_cut" / "analysis" / "v5"
AUDIT = io.ROOT / "data" / "interim" / "audit"
V3 = io.ROOT / "data" / "interim" / "v3"
V4 = io.ROOT / "data" / "interim" / "v4"
D_VALUES = ("0.418", "0.518", "0.487", "0.371")
I0, ELB = 3.875, 0.125
ROOM0 = I0 - ELB


def audit() -> dict:
    with open(AUDIT / "tables.pkl", "rb") as f:
        return pickle.load(f)


def cells_frame(meta) -> pd.DataFrame:
    cf = pd.DataFrame(meta["cells"]).set_index("cell")
    return cf.assign(R_label=cf.R_label.astype(str), d_label=cf.d_label.astype(str))


def primary_rules(t: pd.DataFrame, c: dict) -> pd.DataFrame:
    pr = c["rules"]["primary"]
    return t[(t.i0 == "i0") & (t.phi_y == pr["phi_y"]) & (t.inertia == pr["inertia"])]


def bind_col(fam: str) -> str:
    return "Q_t0" if fam == "rules" else "h3_Q"


def wshare(x: np.ndarray, t: pd.DataFrame) -> float:
    """Equal cell weights, split equally over a cell's kept draws (the frozen convention)."""
    w = 1.0 / t.groupby("cell").draw.transform("count").to_numpy()
    return float(np.sum(w * x) / np.sum(w))


def band(x, w, lo=0.05, hi=0.95) -> dict:
    b = P.band(np.asarray(x, float), np.asarray(w, float), (lo, hi))
    return {k: float(v) for k, v in b.items()}


# --- S8 ------------------------------------------------------------------------------------------

def cmd_s8(c) -> dict:
    A = audit()
    nk = A["tables"]["nk"].reset_index(drop=True)
    z = np.load(AUDIT / "paths_nk.npz")
    runs, vars_ = list(z["runs"]), list(z["vars"])
    gap = z["paths"][:, runs.index("bound"), vars_.index("gap"), :]
    key = pd.DataFrame({"cell": z["cell"], "draw": z["draw"], "min_gap60": gap.min(axis=1)})
    m = nk.merge(key, on=["cell", "draw"], how="left")
    assert m.min_gap60.notna().all()
    m = m[m.C.notna()].reset_index(drop=True)
    expl = (m.min_gap60 < -10).to_numpy()
    failed = (m.failed_runs.fillna("") != "").to_numpy()
    binds = (m.h3_Q > 0).to_numpy()
    out = {"n_scenarios": int(len(m)), "n_binding": int(binds.sum()),
           "n_explosive_bound_run": int(expl.sum()),
           "n_binding_and_explosive": int((binds & expl).sum()),
           "n_explosive_not_binding": int((expl & ~binds).sum()), "rows": {}}
    for nm, drop in (("none", np.zeros(len(m), bool)), ("any_failed_run", failed),
                     ("explosive_bound_run", expl)):
        k = m[~drop].reset_index(drop=True)
        b = (k.h3_Q > 0).to_numpy()
        w = 1.0 / k.groupby("cell").draw.transform("count").to_numpy()
        dq = k.h3_Q.to_numpy()[b] - c["h3"]["benchmark_quarters"]
        per_cell = k.groupby("cell").draw.count()
        out["rows"][nm] = {
            "kept": int(len(k)), "binding_kept": int(b.sum()),
            "share_unweighted": float(b.mean()),
            "share_equal_cell_weight": float(np.sum(w[b]) / np.sum(w)),
            "cells_with_dropped_draws": int((per_cell < 200).sum()),
            "min_draws_in_a_cell": int(per_cell.min()),
            "dQ_band_equal_cell_weight": band(dq, w[b]) if b.any() else None,
            "dQ_band_unweighted": band(dq, np.ones(b.sum())) if b.any() else None,
            "dQ_mean_unweighted": float(dq.mean()) if b.any() else None}
    rep = json.loads((io.ROOT / "room_to_cut/analysis/exploratory/nk_report.json")
                     .read_text())["recomputed_without_affected"]["EB_explosive_bound_run@-10"]
    out["v4_table_value"] = {"n_kept": rep["n_kept"], "share": rep["H3_Q.share_binding"],
                             "band": rep["H3_Q.band"]}
    return out


# --- Monte Carlo error clustered by draw ID ------------------------------------------------------

def by_draw(t: pd.DataFrame, x: np.ndarray) -> pd.Series:
    """Equal-cell average of x within each draw ID (each cell contributes once per draw)."""
    return pd.Series(np.asarray(x, float), index=t.index).groupby(t.draw.to_numpy()).mean()


def mc_se(s: pd.Series) -> float:
    return float(s.std(ddof=1) / np.sqrt(len(s)))


def stats(t: pd.DataFrame, fam: str) -> dict:
    """Indicators per pair: binding, corrected room to spare at 0 and 1 pp of tools, frozen P_room."""
    room = {k: P.room(I0, ELB, k) for k in (0, 1)}
    return {"binding": (t[bind_col(fam)] > 0).to_numpy(float),
            "spare_t0": (t.C_gross - room[0] < -0.5).to_numpy(float),
            "spare_t1": (t.C_gross - room[1] < -0.5).to_numpy(float),
            "frozen_P_room": (t.C - room[0] < -0.5).to_numpy(float),
            "frozen_P_net": (t.C - room[0] > 0).to_numpy(float)}


def spliced(fam: str, dk: str, base: pd.DataFrame, d2k) -> pd.DataFrame:
    alt = pd.read_pickle(V4 / f"robust_{fam}_{dk}.pkl")
    s = pd.concat([base[~base.cell.isin(d2k)], alt[base.columns.intersection(alt.columns)]],
                  ignore_index=True)
    return s.sort_values(["cell", "draw"], kind="stable").reset_index(drop=True)


def family_tables(c, A):
    cf = cells_frame(A["meta"])
    d2k = list(cf.index[cf.d_label == "d2000"])
    out = {}
    for fam in ("rules", "nk", "frbus"):
        base = A["tables"][fam]
        pick = (lambda t: primary_rules(t, c)) if fam == "rules" else (lambda t: t)
        b0 = pick(base).sort_values(["cell", "draw"], kind="stable").reset_index(drop=True)
        tabs = {"frozen": b0}
        for dk in D_VALUES:
            tabs[dk] = pick(spliced(fam, dk, base, d2k)).reset_index(drop=True)
        out[fam] = tabs
    return out, cf, d2k


def cmd_mc(c, T=None) -> dict:
    A = audit()
    T, cf, d2k = T or family_tables(c, A)
    out = {"method": "indicator averaged over the 108 cells within each draw ID (equal cell "
                     "weights), SD across the 200 IDs / sqrt(200); differences: the same on the "
                     "paired per-ID change. Conditional on the grid; not the 5th-95th bands."}
    for fam, tabs in T.items():
        f0 = tabs["frozen"]
        assert (f0.C.notna()).all()
        s0 = {k: by_draw(f0, v) for k, v in stats(f0, fam).items()}
        fo = {"frozen": {k: {"share": float(v.mean()), "se": mc_se(v)} for k, v in s0.items()}}
        for dk in D_VALUES:
            t = tabs[dk]
            s1 = {k: by_draw(t, v) for k, v in stats(t, fam).items()}
            fo[dk] = {k: {"share": float(v.mean()), "se": mc_se(v),
                          "paired_change": float((v - s0[k]).mean()),
                          "paired_change_se": mc_se(v - s0[k]),
                          "z_vs_0.8": float((v.mean() - 0.8) / mc_se(v))}
                      for k, v in s1.items()}
        for k, v in s0.items():
            fo["frozen"][k]["z_vs_0.8"] = float((v.mean() - 0.8) / mc_se(v))
        # the binomial SE that would wrongly treat 21,600 pairs as independent, for contrast
        p = fo["frozen"]["binding"]["share"]
        fo["binomial_se_if_independent_binding"] = float(np.sqrt(p * (1 - p) / len(f0)))
        out[fam] = fo
    # FRB/US tools threshold: unrounded ample-room share at 1 pp, frozen drawdown
    f0 = T["frbus"]["frozen"]
    x = (f0.C_gross - P.room(I0, ELB, 1.0) < -0.5).to_numpy(float)
    out["frbus_spare_t1_unrounded"] = {"share": wshare(x, f0), "count": int(x.sum()),
                                       "of": int(len(f0))}
    grid = np.round(np.arange(0.9, 1.11, 0.01), 2)
    out["frbus_spare_by_tools_near_1pp"] = {
        f"{g:.2f}": wshare((f0.C_gross - P.room(I0, ELB, g) < -0.5).to_numpy(float), f0)
        for g in grid}
    return out


# --- pooled vs affected cells; matched pairs ----------------------------------------------------

def cmd_pairs(c, T=None) -> dict:
    A = audit()
    T, cf, d2k = T or family_tables(c, A)
    out = {}
    for fam, tabs in T.items():
        q = bind_col(fam)
        f0 = tabs["frozen"].set_index(["cell", "draw"])
        st0 = (f0[q] > 0).groupby(level="cell").sum()
        fo = {"frozen": {"cells_ge_half": int((st0 >= 100).sum()),
                         "cells_gt_half": int((st0 > 100).sum()),
                         "cells_exactly_half": int((st0 == 100).sum()),
                         "d2000_cells_binding_share": float((f0.loc[d2k, q] > 0).mean())}}
        for dk in D_VALUES:
            t = tabs[dk].set_index(["cell", "draw"])
            st1 = (t[q] > 0).groupby(level="cell").sum()
            b0 = (f0.loc[d2k, q] > 0)
            b1 = (t.loc[d2k, q] > 0).reindex(b0.index)
            sw = [int(k) for k in d2k if (st0[k] >= 100) != (st1[k] >= 100)]
            sw_gt = [int(k) for k in d2k if (st0[k] > 100) != (st1[k] > 100)]
            gain = (b1 & ~b0)
            loss = (b0 & ~b1)
            in_sw = b0.index.get_level_values("cell").isin(sw)
            pool0 = float((f0[q] > 0).mean())
            pool1 = float((t[q] > 0).mean())
            fo[dk] = {
                "pooled_binding": [pool0, pool1],
                "affected_cells_binding": [float(b0.mean()), float(b1.mean())],
                "affected_change_pp": 100 * float(b1.mean() - b0.mean()),
                "pooled_change_pp": 100 * (pool1 - pool0),
                "pairs_gain_binding": int(gain.sum()), "pairs_lose_binding": int(loss.sum()),
                "switching_cells_ge_half": sw, "switching_cells_gt_half": sw_gt,
                "switching_cells_gain": int(gain[in_sw].sum()),
                "switching_cells_lose": int(loss[in_sw].sum()),
                "cells_ge_half": int((st1 >= 100).sum()), "cells_gt_half": int((st1 > 100).sum()),
                "cells_exactly_half": int((st1 == 100).sum())}
        if fam != "rules":
            for dk in ("frozen",) + D_VALUES:
                t = tabs[dk]
                b = t[t[q] > 0]
                fo[dk]["binding_count"] = int(len(b))
                fo[dk]["not_recovered_q60_count"] = int((b.aud_rec_gap_q >= 60).sum())
                fo[dk]["not_recovered_q60_share"] = float((b.aud_rec_gap_q >= 60).mean())
                fo[dk]["recovery_median_q"] = float(b.aud_rec_gap_q[b.aud_rec_gap_q >= 0].median())
        out[fam] = fo
    return out


# --- the literal decision rule ------------------------------------------------------------------

def cmd_rule(c) -> dict:
    fz = yaml.load((io.ROOT / "room_to_cut/analysis/findings.yaml").read_text(),
                   Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
    v4 = yaml.safe_load((io.ROOT / "room_to_cut/analysis/v4/summary.yaml").read_text())
    h1 = fz["H1"]["verdict"] if "H1" in fz else None
    out = {"rule": "the liquidity-trap route as stated fails for this boom IF the shock is "
                   "'smaller detected' OR the room suffices in all three approaches with "
                   "conventional room (frozen labels, frozen statistic)",
           "H1_label": h1, "values": {}}
    for dk in ("frozen",) + D_VALUES:
        by = {fam: v4["families"][fam][dk]["H2_tools0"]["verdict"]
              for fam in ("rules", "nk", "frbus")}
        P_room = {fam: v4["families"][fam][dk]["H2_tools0"]["P_room"]
                  for fam in ("rules", "nk", "frbus")}
        common = P.common_verdict(by)
        room_clause = all(v.startswith("room suffices") for v in by.values())
        inv_clause = h1 == "smaller detected"
        out["values"][dk] = {"labels": by, "P_room": P_room, "common_room_label": common,
                             "investment_clause_fires": inv_clause,
                             "room_clause_fires": room_clause,
                             "literal_decision": ("route as stated fails" if inv_clause or room_clause
                                                  else "rule does not fire")}
    return out


# --- one high-stress FRB/US scenario -------------------------------------------------------------

def cmd_path(c) -> dict:
    A = audit()
    cf = cells_frame(A["meta"])
    fr = A["tables"]["frbus"]
    # high-stress: d2000, w = 1, R = 1.0, speed 4; the binding draw whose recovery is the median
    # among the cell's binding draws that recover within 60 quarters (picked by a fixed rule)
    cell = int(cf.index[(cf.d_label == "d2000") & (cf.w == 1.0) & (cf.R_label == "1.0")
                        & (cf.speed == 4)][0])
    io_draws = [d["draw"] for d in A["meta"]["draws"] if d["V"] == "io"]
    t = fr[(fr.cell == cell) & (fr.h3_Q > 0) & fr.draw.isin(io_draws)]
    t = t[t.aud_rec_gap_q < 60].sort_values(["aud_rec_gap_q", "draw"], kind="stable")
    row = t.iloc[len(t) // 2]
    dr = int(row.draw)
    z = np.load(AUDIT / "paths_frbus.npz")
    k = int(np.where((z["cell"] == cell) & (z["draw"] == dr))[0][0])
    runs, vars_ = list(z["runs"]), list(z["vars"])
    pth = {r: {v: z["paths"][k, runs.index(r), vars_.index(v), :].tolist() for v in ("i", "gap_dev")}
           for r in ("nobound", "bound")}
    with open(V3 / "calib_nocredit_paths.pkl", "rb") as f:
        nc = pickle.load(f)[(cell, dr)]
    nc_gap = np.asarray(nc["nobound"]["gap_dev"] if "gap_dev" in nc["nobound"]
                        else nc["nobound"]["gap"], float)
    fit = np.asarray(pth["nobound"]["gap_dev"]) - nc_gap
    dmeta = A["meta"]["draws"][dr]
    ft = pd.read_pickle(V3 / "fitted.pkl")
    fr_ = ft[(ft.cell == cell) & (ft.draw == dr)].iloc[0]
    tgt = [float(fr_[f"target_y{j}"]) for j in range(1, 6)]
    af = [float(fr_[f"a_y{j}"]) for j in range(1, 6)]
    # the quarter-60 recovery tail: where the censored binding scenarios end up
    gb = z["paths"][:, runs.index("bound"), vars_.index("gap_dev"), :]
    key = pd.DataFrame({"cell": z["cell"], "draw": z["draw"], "g59": gb[:, 59]})
    mb = fr.merge(key, on=["cell", "draw"])
    mb = mb[mb.h3_Q > 0]
    cen = mb[mb.aud_rec_gap_q >= 60]
    q = lambda x: {k: float(v) for k, v in x.quantile([0, 0.05, 0.5, 0.95, 1]).items()}
    tail = {"binding": int(len(mb)), "censored": int(len(cen)),
            "censored_share_of_binding": float(len(cen) / len(mb)),
            "censored_by_d": {str(k): int(v) for k, v in
                              cen.cell.map(cf.d_label).value_counts().items()},
            "censored_by_w": {str(k): int(v) for k, v in cen.cell.map(cf.w).value_counts().items()},
            "gap_q59_censored": q(cen.g59), "gap_q59_recovered": q(mb[mb.aud_rec_gap_q < 60].g59),
            "nocredit_gap_q59_this_cell_draw": float(nc_gap[59])}
    fig = pd.DataFrame({"quarter": np.arange(60), "nobound_gap": pth["nobound"]["gap_dev"],
                        "bound_gap": pth["bound"]["gap_dev"], "nobound_i": pth["nobound"]["i"],
                        "bound_i": pth["bound"]["i"], "historical_fit": fit,
                        "historical_target": np.repeat(tgt, 4).tolist() + [np.nan] * 40})
    fig.to_csv(io.ROOT / "room_to_cut/figures/data/v5_path.csv", index=False)
    return {"cell": cell, "cell_def": {k: (float(v) if isinstance(v, (int, float, np.floating))
                                          else str(v)) for k, v in cf.loc[cell].items()},
            "draw": dr, "V": dmeta["V"], "A_AI": float(dmeta["A_AI"]),
            "binding_io_draws_in_cell": int(len(t)),
            "Q": float(row.h3_Q), "rec_gap_q": float(row.aud_rec_gap_q),
            "C_gross": float(row.C_gross), "target_annual": tgt, "addfactor_annual": af,
            "fit_annual_means": P.annual_means(fit).tolist(),
            "fit_q20_59_mean": float(np.mean(fit[20:])), "fit_q20_59_max": float(np.max(fit[20:])),
            "fit_q": fit.tolist(),
            "nobound_gap": pth["nobound"]["gap_dev"], "bound_gap": pth["bound"]["gap_dev"],
            "nobound_i": pth["nobound"]["i"], "bound_i": pth["bound"]["i"],
            "nocredit_gap": nc_gap.tolist(), "recovery_tail": tail}


# --- the signed investment impulse ---------------------------------------------------------------

def cmd_signed(c) -> dict:
    A = audit()
    cf = cells_frame(A["meta"])
    draws = pd.DataFrame([{k: v for k, v in d.items() if k in ("draw", "V", "A_AI", "rho2001")}
                          for d in A["meta"]["draws"]])
    neg = draws[draws.A_AI < 0]
    g = c["grid"]
    # trace: the first negative-run-up draw in cell (R = 1.0, speed 4, d = 0.2, w = 0)
    d0 = neg.iloc[0]
    cell = int(cf.index[(cf.R_label == "1.0") & (cf.speed == 4) & (cf.d_label == "0.2")
                        & (cf.w == 0.0)][0])
    path = a.S.capex_path(1.0 * d0.A_AI, 4, g["recovery"]["flat_quarters"],
                          g["recovery"]["linear_quarters"], 60)
    out = {"code": "capex_path(size = R * A_AI): p[t] = -size * profile, no floor, no abs, no "
                   "common run-up: a negative A_AI gives a positive (demand-raising) impulse",
           "draws_negative_runup": int(len(neg)), "of": int(len(draws)),
           "by_variant": {v: {"n": int((draws.V == v).sum()),
                              "A_AI": float(draws.loc[draws.V == v, "A_AI"].iloc[0])}
                          for v in sorted(draws.V.unique())},
           "trace": {"draw": int(d0.draw), "V": d0.V, "A_AI": float(d0.A_AI),
                     "rho2001": float(d0.rho2001), "cell": cell, "R": 1.0, "speed": 4,
                     "impulse_q0_to_q7": path[:8].tolist(),
                     "impulse_at_quarter_S_minus_1": float(path[3])}}
    fam_out = {}
    for fam in ("rules", "nk", "frbus"):
        t = A["tables"][fam]
        if fam == "rules":
            t = primary_rules(t, c)
        t = t.merge(draws[["draw", "V", "A_AI"]], on="draw")
        t["R_label"] = t.cell.map(cf.R_label)
        q = bind_col(fam)
        r = {}
        for grp, sel in (("negative_runup_draws", t.A_AI < 0), ("positive_runup_draws", t.A_AI > 0)):
            u = t[sel]
            r[grp] = {str(R): float((u.loc[u.R_label == R, q] > 0).mean())
                      for R in ("0.25", "0.5", "rho2001", "1.0")}
            r[grp + "_C_gross_median"] = {str(R): float(u.loc[u.R_label == R, "C_gross"].median())
                                          for R in ("0.25", "0.5", "rho2001", "1.0")}
        # effect of flooring the negative run-ups at zero, by linear extrapolation in R within
        # the same draws and cells: binding at R minus the slope times R
        u = t[t.A_AI < 0].copy()
        u["b"] = (u[q] > 0).astype(float)
        Rv = {"0.25": 0.25, "0.5": 0.5, "1.0": 1.0}
        m = u[u.R_label.isin(Rv)].groupby("R_label").b.mean()
        x = np.array([Rv[k] for k in m.index])
        slope = float(np.polyfit(x, m.to_numpy(), 1)[0])
        r["slope_binding_per_unit_R_negative_draws"] = slope
        fam_out[fam] = r
    out["by_family"] = fam_out
    return out


# --- provenance and units ------------------------------------------------------------------------

def cmd_units(c) -> dict:
    d = yaml.safe_load((io.ROOT / "room_to_cut/analysis/v4/d2000.yaml").read_text())
    e, o = d["erp_b95"], d["oecd_share_prices"]
    erp = 1 - (e["nominal_trough"] / e["cpi_trough"]) / (e["nominal_peak"] / e["cpi_peak"])
    oecd = 1 - (o["nominal_trough"] / o["cpi_trough"]) / (o["nominal_peak"] / o["cpi_peak"])
    cfgv = float(c["d2000"]["value"])
    jl = yaml.safe_load((io.ROOT / "room_to_cut/analysis/v3/jst_loo.yaml").read_text())
    x = jl["full"]["diff"]
    return {"erp_from_endpoints": erp, "config_value": cfgv,
            "gap_pp": 100 * (cfgv - erp), "spread_gap_bp": 100 * 0.014 * 100 * (cfgv - erp),
            "oecd": {"formula": "1 - (P_Mar2003 / CPI_Mar2003) / (P_Aug2000 / CPI_Aug2000)",
                     "P_Aug2000": o["nominal_peak"], "CPI_Aug2000": o["cpi_peak"],
                     "P_Mar2003": o["nominal_trough"], "CPI_Mar2003": o["cpi_trough"],
                     "value": oecd},
            "jst_contrast_5y_100log": x, "jst_contrast_5y_percent": 100 * (np.exp(x / 100) - 1),
            "jst_loo_1929_100log": jl["leave_one_episode"]["1929"]["diff"],
            "jst_loo_1929_percent": 100 * (np.exp(jl["leave_one_episode"]["1929"]["diff"] / 100) - 1)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["all", "s8", "mc", "pairs", "rule", "path", "signed", "units"])
    args = ap.parse_args()
    from roomtocut.analysis import audit as au
    au.use_raw_from_env()
    c = a.cfg()
    res = {"label": "POST-FREEZE checks for v5 (author decisions 2026-11-24); stored outputs only"}
    todo = ["s8", "mc", "pairs", "rule", "path", "signed", "units"] if args.cmd == "all" else [args.cmd]
    T = None
    if "mc" in todo or "pairs" in todo:
        T = family_tables(c, audit())
    for k in todo:
        f = globals()[f"cmd_{k}"]
        res[k] = f(c, T) if k in ("mc", "pairs") else f(c)
    OUT.mkdir(parents=True, exist_ok=True)
    from roomtocut.analysis.dryrun import plain
    name = "checks" if args.cmd == "all" else args.cmd
    (OUT / f"{name}.yaml").write_text(yaml.safe_dump(plain(res), sort_keys=False, width=100))
    print(json.dumps({"written": str(OUT / f"{name}.yaml")}))


if __name__ == "__main__":
    main()
