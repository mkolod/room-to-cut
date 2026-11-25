"""Post-freeze work for manuscript v4 (author decisions 2026-11-23, the internal decision log).

POST-FREEZE. Not part of the preregistration and not a frozen path; nothing here replaces a frozen
number. Robustness runs use the frozen code (analysis, policy, shock) on the frozen
inputs, draws and the audit's saved credit basis (as v3.setup); the one stated change is the
drawdown value of the 36 d2000 cells. The other 72 cells are held fixed at the audit's saved
per-(cell, draw) tables (which reproduce the frozen run), and the pooled results are recomputed by
the frozen verdict code with the original equal weights.

Commands (main venv, PYTHONPATH=<worktree>/src, RTC_AUDIT_RAW=<checkout>/data/raw):
  d2000                     d2000 from ERP Table B-95 + CPI-U NSA, and the robustness values
                            (S&P month-end, OECD share prices), against Shiller's file
  robust --fam F --d X      the 36 d2000 cells re-run with d = X for family F (rules, nk, frbus),
                            every draw, plus the family's central-draw sensitivities (rules, nk)
  timing --fam F            seconds per (cell, draw) pair on a few pairs, and an exactness check
                            against the audit table at the frozen d2000
  summary                   splice and recompute pooled results for every completed run
Added for v5 (author decision 2026-11-24, the internal decision log; a sensitivity, not a primary result):
  loo_est                   the historical path re-estimated without the 1928-30 peaks: the frozen
                            local projection on the frozen coding with those peaks removed; its joint
                            mean and country-clustered covariance (five horizons, high and low)
  loo --chunk k --chunks K  FRB/US, the w > 0 cells (every K-th from k), all 200 draws, runs no
                            bound, bound and 3 pp tools; the draws are the frozen ones with only the
                            mean and covariance of the historical paths replaced (same random stream)
  loo_summary               splice the chunks with the audit's w = 0 cells and report the results
Outputs: room_to_cut/analysis/v4/ (summaries), data/interim/v4/ (tables).
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np
import pandas as pd
import yaml

from roomtocut.analysis import analysis as a
from roomtocut.analysis import audit as au
from roomtocut.analysis import policy as P
from roomtocut.analysis import v3 as v3
from roomtocut.measure import d2000 as D
from roomtocut.utils import io

OUT = io.ROOT / "room_to_cut" / "analysis" / "v4"
CACHE = io.ROOT / "data" / "interim" / "v4"
D_ALT = {"0.418": "d2000 - 5 pp", "0.518": "d2000 + 5 pp",
         "0.487": "S&P 500 month-end closes, Aug 2000 to Sep 2002",
         "0.371": "OECD share prices (SPASTT01USM661N), Aug 2000 to Mar 2003"}
SENS_FAMS = ("rules", "nk")


def raw(*p):
    return io.paths()["raw"].joinpath(*p)


def cmd_d2000(args) -> dict:
    cpi = D.read_fred_json(raw("fred_d2000", "2026-11-23", "CPIAUCNS.json"))
    e = raw("erp_b95_sp500", "2026-11-23")
    out = {"label": "post-freeze (author decision 2026-11-23)",
           "erp_b95": D.d2000_from_erp(e / "ERP-2002-table95.xls", e / "ERP-2004-table95.xls", cpi),
           "sp500_month_end": D.drawdown(D.read_sec_month_end(
               raw("sec_sp500_month_end", "2026-11-23", "y92714e424b2.txt")), cpi),
           "oecd_share_prices": D.drawdown(D.read_fred_json(
               raw("fred_d2000", "2026-11-23", "SPASTT01USM661N.json")), cpi)}
    out["sp500_month_end"]["note"] = ("the filing's table ends 2003-11; the trough window ends "
                                      "2003-12 (December 2003 closed at 1,111.92, far above)")
    c = a.cfg()["d2000"]
    sh = None
    f = raw("shiller_ie_data", "2026-10-26", "ie_data.xls")
    if f.exists():
        from roomtocut.measure import shock as S
        sh = S.d2000_from_shiller(S.read_shiller_monthly(f).real_price, tuple(c["peak_window"]),
                                  c["trough_window_end"])
    out["shiller_frozen"] = {"config_value": float(c["value"]), "peak": c["peak"],
                             "trough": c["trough"], "recomputed": sh}
    v = out["erp_b95"]["value"]
    out["checks"] = {
        "erp_rounds_to_config_3dp": round(v, 3) == round(float(c["value"]), 3),
        "erp_months_equal_config": (out["erp_b95"]["peak_month"], out["erp_b95"]["trough_month"])
        == (c["peak"], c["trough"]),
        "erp_minus_config_pp": 100 * (v - float(c["value"])),
        "spread_difference_bp": 100 * 0.014 * 100 * (v - float(c["value"]))}
    return out


# --- robustness ------------------------------------------------------------------------------

def alt_cells(cells, d: float):
    return [{**x, "d": d} for x in cells if x["d_label"] == "d2000"]


def run_family(s, fam, cells, draws, cores):
    c, inp = s["c"], s["inp"]
    nq = int(c["nk"]["horizon_quarters"])
    if fam == "rules":
        return a.rules_block(cells, draws, c, inp, nq)["rows"]
    if fam == "nk":
        return a.nk_block(cells, draws, c, inp, s["basis"], len(cores))
    return v3.frbus_run(s, cells, draws, None, cores).drop(columns=["_paths"], errors="ignore")


def setup():
    au.install_hooks()
    return v3.setup()


def cmd_robust(args) -> dict:
    s = setup()
    d = float(args.d)
    cells = alt_cells(s["cells"], d)
    t0 = time.time()
    tab = run_family(s, args.fam, cells, s["draws"], args.cores)
    out = {"fam": args.fam, "d": d, "cells": [x["cell"] for x in cells], "pairs": int(len(tab)),
           "seconds_main": round(time.time() - t0, 1)}
    CACHE.mkdir(parents=True, exist_ok=True)
    tab.to_pickle(CACHE / f"robust_{args.fam}_{args.d}.pkl")
    if args.fam in SENS_FAMS:
        t0 = time.time()
        sens = a.sensitivity_block(cells, a.central_draw(s["h1"], s["jst"], s["inp"]), s["c"],
                                   s["inp"], s["basis"], [args.fam], len(args.cores))
        pd.to_pickle(sens, CACHE / f"robust_sens_{args.fam}_{args.d}.pkl")
        out["seconds_sens"] = round(time.time() - t0, 1)
    return out


def cmd_timing(args) -> dict:
    """A few pairs at the frozen d2000: seconds per pair and an exact comparison with the audit."""
    s = setup()
    cells = [x for x in s["cells"] if x["d_label"] == "d2000"][:1]
    draws = s["draws"][:args.n or 4]
    t0 = time.time()
    tab = run_family(s, args.fam, cells, draws, args.cores)
    sec = time.time() - t0
    CACHE.mkdir(parents=True, exist_ok=True)
    tab.to_pickle(CACHE / f"timing_{args.fam}.pkl")
    aud = v3.load_audit()["tables"][args.fam]
    key = ["cell", "draw"] + (["i0", "phi_y", "inertia"] if args.fam == "rules" else [])
    m = tab.merge(aud, on=key, suffixes=("", "_aud"))
    cols = [k for k in tab.columns if k not in key and k + "_aud" in m and k != "failed_runs"]
    diff = {}
    for k in cols:
        x = pd.to_numeric(m[k], errors="coerce").astype(float)
        y = pd.to_numeric(m[k + "_aud"], errors="coerce").astype(float)
        if x.notna().any() or y.notna().any():
            diff[k] = float(np.nanmax(np.abs(x - y))) if (x.notna() & y.notna()).any() else None
            diff[k + "_nan_pattern_equal"] = bool((x.isna() == y.isna()).all())
        else:
            diff[k] = "non-numeric, equal: " + str(bool((m[k].astype(str) == m[k + "_aud"].astype(str)).all()))
    return {"fam": args.fam, "pairs": len(draws) * len(cells), "seconds": round(sec, 2),
            "seconds_per_pair": sec / (len(draws) * len(cells)), "rows_matched": int(len(m)),
            "max_abs_diff_vs_audit": diff}


def _primary(rt, c):
    pr = c["rules"]["primary"]
    return rt[(rt.i0 == "i0") & (rt.phi_y == pr["phi_y"])
              & (rt.inertia == pr["inertia"])].reset_index(drop=True)


def _cell_status(tab, fam):
    q = "Q_t0" if fam == "rules" else "h3_Q"
    t = tab[tab.C.notna()]
    return (t[q] > 0).groupby(t.cell).mean()


def _compact(tab, ver, fam, c, inp):
    """The pooled quantities reported in the robustness table."""
    room = P.room(inp["policy"]["i0"], c["room"]["i_elb"])
    t = tab[tab.C.notna()].reset_index(drop=True)
    w = au.pair_weights(t)
    q = "Q_t0" if fam == "rules" else "h3_Q"
    st = _cell_status(tab, fam)
    out = {"simulated_binding_share": au.wshare(t[q] > 0, w),
           "gross_exceedance_share": au.wshare(t.C_gross - room > 0, w),
           "cells_at_least_half_bind": int((st >= 0.5).sum()), "cells_any_bind": int((st > 0).sum()),
           "H2_tools0": ver["H2_tools0"], "H2_tools3": ver["H2_tools3"], "H3_Q": ver["H3_Q"]}
    for h in ("H4a", "H4b"):
        if h in ver:
            out[h] = ver[h]
    if "fiscal" in ver:
        out["fiscal"] = ver["fiscal"]
        out["fiscal_rules_based"] = ver["fiscal_rules_based"]
    if fam != "rules":
        sm = v3.summary(tab, room)
        out["recovery"] = {k: sm[k] for k in sm if k.startswith("aud_rec")}
        out["loss"] = {k: sm[k] for k in sm if k.startswith("aud_loss")}
    return out


def cmd_summary(args) -> dict:
    s = setup()
    c, inp = s["c"], s["inp"]
    aud = v3.load_audit()["tables"]
    wcell = a.cell_weights(s["cells"], inp.get("scenario_probs"))
    d2k = [x["cell"] for x in s["cells"] if x["d_label"] == "d2000"]
    out = {"label": "ROBUSTNESS (post-freeze, author decision 2026-11-23): the 36 d2000 cells "
                    "re-run with another drawdown; the other 72 cells and the frozen main results "
                    "unchanged; equal cell weights", "d_values": D_ALT, "families": {}}
    for fam in ("rules", "nk", "frbus"):
        base = aud[fam]
        b0 = _primary(base, c) if fam == "rules" else base
        fo = {"frozen": _compact(b0, a.verdicts(b0, wcell, c, inp, fam), fam, c, inp)}
        st0 = _cell_status(b0, fam)
        for dk in D_ALT:
            f = CACHE / f"robust_{fam}_{dk}.pkl"
            if not f.exists():
                fo[dk] = "not run"
                continue
            alt = pd.read_pickle(f)
            spl = pd.concat([base[~base.cell.isin(d2k)], alt[base.columns.intersection(alt.columns)]],
                            ignore_index=True).sort_values(["cell", "draw"], kind="stable")
            spl = spl.reset_index(drop=True)
            t1 = _primary(spl, c) if fam == "rules" else spl
            r = _compact(t1, a.verdicts(t1, wcell, c, inp, fam), fam, c, inp)
            st1 = _cell_status(t1, fam)
            sw = [int(k) for k in d2k if (st0[k] >= 0.5) != (st1[k] >= 0.5)]
            r["cells_switching_status"] = {
                "rule": "at least half of the cell's draws bind (simulated lower bound)",
                "n": len(sw), "cells": sw,
                "to_binding": int(sum(st1[k] >= 0.5 for k in sw)),
                "to_not_binding": int(sum(st1[k] < 0.5 for k in sw)),
                "n_any_draw_switch": int(sum((st0[k] > 0) != (st1[k] > 0) for k in d2k))}
            r["d2000_cells_binding_share"] = {"frozen": float(st0[d2k].mean()),
                                              "robust": float(st1[d2k].mean())}
            sf = CACHE / f"robust_sens_{fam}_{dk}.pkl"
            if sf.exists():
                sens = pd.read_pickle(sf)
                r["sensitivity"] = {}
                for k0, v in sens.items():
                    k = "sens_" + k0
                    if k in aud:
                        b = aud[k]
                        sp = pd.concat([b[~b.cell.isin(d2k)], v[b.columns.intersection(v.columns)]],
                                       ignore_index=True)
                        r["sensitivity"][k] = {"frozen": a.sensitivity_summary(b, c, inp),
                                               "robust": a.sensitivity_summary(sp, c, inp)}
            fo[dk] = r
        out["families"][fam] = fo
    return out


# --- v5 sensitivity: the historical path without the 1928-30 peaks -----------------------------

LOO_YEARS = (1928, 1930)
LOO_RUNS = ["nobound", "bound", "tools"]
LOO_EST = OUT / "loo_est.yaml"


def cmd_loo_est(args) -> dict:
    """The frozen local projection (frozen panel, coding and controls) with the peaks of 1928-30
    removed; joint mean and covariance for the draws, and the five-horizon contrast. Bootstrap
    intervals use their own generator (they do not enter the draws)."""
    from roomtocut.analysis import jst as J
    s = setup()
    cj = s["c"]["jst"]
    panel = s["inp"]["jst_panel"]
    panel = panel[~panel.country.isin(list(J.countries_without_prices(panel, "logp_eq")))]
    panel = panel.reset_index(drop=True)
    ind = s["jst"]["ind"]
    keep = ~ind.year.between(*LOO_YEARS)
    est = J.lp_estimate(panel, ind[keep].reset_index(drop=True), cj,
                        rng=np.random.default_rng(0), reps=99, checks=False)
    fz = s["jst"]["est"]
    by = lambda e: {int(h): {"diff": float(r["diff"]), "se_diff": float(r["se_diff"]),
                             "high": float(r["high"]), "low": float(r["low"])}
                    for h, r in e["by_h"].items()}
    return {"label": "SENSITIVITY (post-freeze, author decision 2026-11-24): historical path "
                     "without the peaks of 1928-30",
            "peaks_dropped": int((~keep).sum()), "peaks_kept": int(keep.sum()),
            "joint_names": list(est["joint_names"]),
            "joint_mean": [float(x) for x in est["joint_mean"]],
            "joint_cov": np.asarray(est["joint_cov"], float).tolist(),
            "by_h": by(est), "frozen_by_h": by(fz),
            "frozen_joint_mean": [float(x) for x in fz["joint_mean"]],
            "frozen_joint_names": list(fz["joint_names"])}


def setup_loo():
    """v3.setup on the frozen random stream with the historical paths drawn from the
    leave-1928-30-out mean and covariance: the same standard-normal vectors (the frozen
    draw_paths call, method eigh) map into the new paths; nothing else changes."""
    from roomtocut.analysis import jst as J
    e = yaml.safe_load(LOO_EST.read_text())
    frozen_draw_paths = J.draw_paths

    def draw_paths(est, n, rng):
        assert list(est["joint_names"]) == e["joint_names"] == e["frozen_joint_names"]
        return frozen_draw_paths({**est, "joint_mean": np.asarray(e["joint_mean"]),
                                  "joint_cov": np.asarray(e["joint_cov"])}, n, rng)
    J.draw_paths = draw_paths
    try:
        s = setup()
    finally:
        J.draw_paths = frozen_draw_paths
    return s


def loo_cells(s, chunk: int, chunks: int):
    cells = sorted((x for x in s["cells"] if x["w"] > 0), key=lambda x: x["cell"])
    return cells[chunk::chunks]


def cmd_loo(args) -> dict:
    s = setup_loo()
    # identical draws apart from the historical paths: import element, run-up and r* as frozen
    fz = v3.load_audit()["meta"]["draws"]
    for x, y in zip(s["draws"], fz):
        assert (x["draw"], x["V"], x["A_AI"], x["rstar"]) == (y["draw"], y["V"], y["A_AI"], y["rstar"])
    cells = loo_cells(s, args.chunk, args.chunks)
    draws = s["draws"][:args.n] if args.n else s["draws"]
    t0 = time.time()
    tab = v3.frbus_run(s, cells, draws, LOO_RUNS, args.cores).drop(columns=["_paths"],
                                                                    errors="ignore")
    out = {"chunk": args.chunk, "chunks": args.chunks, "cells": [x["cell"] for x in cells],
           "draws": len(draws), "pairs": int(len(tab)), "seconds_main": round(time.time() - t0, 1),
           "seconds_per_pair": (time.time() - t0) / max(len(tab), 1)}
    d = CACHE / "loo"
    d.mkdir(parents=True, exist_ok=True)
    tag = "smoke" if args.n else "chunk"
    tab.to_pickle(d / f"loo_{tag}_{args.chunk}_of_{args.chunks}.pkl")
    return out


def _by_draw_se(t, x):
    v = pd.Series(np.asarray(x, float)).groupby(t.draw.to_numpy()).mean()
    return v


def cmd_loo_summary(args) -> dict:
    c = a.cfg()
    aud = v3.load_audit()
    base = aud["tables"]["frbus"]
    cf = pd.DataFrame(aud["meta"]["cells"]).set_index("cell")
    wpos = list(cf.index[cf.w > 0])
    parts = sorted((CACHE / "loo").glob(f"loo_chunk_*_of_{args.chunks}.pkl"))
    alt = pd.concat([pd.read_pickle(f) for f in parts], ignore_index=True)
    missing = sorted(set(wpos) - set(alt.cell))
    out = {"label": "SENSITIVITY (post-freeze, author decision 2026-11-24): FRB/US with the "
                    "historical path re-estimated without the 1928-30 peaks; w = 0 cells from the "
                    "audit (no historical term); the frozen results stay primary",
           "chunks_found": len(parts), "cells_missing": missing}
    if missing:
        return out
    cols = [k for k in base.columns if k in alt.columns]
    spl = pd.concat([base[~base.cell.isin(wpos)][cols], alt[cols]], ignore_index=True)
    spl = spl.sort_values(["cell", "draw"], kind="stable").reset_index(drop=True)
    room = {k: P.room(3.875, c["room"]["i_elb"], k) for k in (0, 1, 2, 3)}

    def summ(t):
        t = t[t.C.notna()].reset_index(drop=True)
        w = au.pair_weights(t)
        b = (t.h3_Q > 0).to_numpy()
        r = {"pairs": int(len(t)), "binding": au.wshare(b, w),
             "gross_exceedance": au.wshare(t.C_gross - room[0] > 0, w),
             "binding_tools3": au.wshare(t.h3_tools_Q > 0, w),
             **{f"room_to_spare_t{k}": au.wshare(t.C_gross - room[k] < -0.5, w) for k in room},
             "binding_by_w": {str(x): au.wshare(b[t.cell.map(cf.w) == x],
                                                w[t.cell.map(cf.w) == x]) for x in (0.0, 0.5, 1.0)},
             "binding_by_d": {str(x): au.wshare(b[t.cell.map(cf.d_label.astype(str)) == x],
                                                w[t.cell.map(cf.d_label.astype(str)) == x])
                              for x in ("0.2", "0.4", "d2000")},
             "cells_ge_half": int(((t.h3_Q > 0).groupby(t.cell).sum() >= 100).sum()),
             "cells_gt_half": int(((t.h3_Q > 0).groupby(t.cell).sum() > 100).sum())}
        # the frozen H2 statistic (net cut C against conventional room and 3 pp of tools) and its
        # label under the frozen rule, descriptively (added 2026-11-24 when the results were
        # written up; computed from the stored tables, no model re-solved)
        for k in (0, 3):
            r[f"H2_frozen_stat_tools{k}"] = P.h2_decision(
                t.C.to_numpy() - room[k], w, c["decision"]["delta2_pp_rate"],
                c["decision"]["p_threshold"])
        if b.any():
            dq = t.h3_Q.to_numpy()[b] - c["h3"]["benchmark_quarters"]
            r["dQ_mean"] = float(np.average(dq, weights=w[b]))
            rec = t.aud_rec_gap_q.to_numpy(float)[b]
            r["binding_count"] = int(b.sum())
            r["recovery_median_q"] = float(np.median(rec[rec >= 0]))
            r["not_recovered_by_q60_share"] = au.wshare(rec >= 60, w[b])
            r["not_recovered_by_q60_count"] = int((rec >= 60).sum())
        return r
    out["frozen"] = summ(base)
    out["loo"] = summ(spl)
    b0 = _by_draw_se(base.sort_values(["cell", "draw"]).reset_index(drop=True),
                     base.sort_values(["cell", "draw"]).h3_Q.to_numpy() > 0)
    b1 = _by_draw_se(spl, spl.h3_Q.to_numpy() > 0)
    out["mc_se_binding_loo"] = float(b1.std(ddof=1) / np.sqrt(len(b1)))
    out["paired_change_binding"] = float((b1 - b0).mean())
    out["paired_change_binding_se"] = float((b1 - b0).std(ddof=1) / np.sqrt(len(b1)))
    out["loo_est"] = yaml.safe_load(LOO_EST.read_text())["by_h"] if LOO_EST.exists() else None
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["d2000", "robust", "timing", "summary", "loo_est", "loo",
                                    "loo_summary"])
    ap.add_argument("--fam", choices=["rules", "nk", "frbus"])
    ap.add_argument("--d", choices=list(D_ALT))
    ap.add_argument("--n", type=int, default=None)
    ap.add_argument("--chunk", type=int, default=0)
    ap.add_argument("--chunks", type=int, default=24)
    ap.add_argument("--cores", default="0")
    args = ap.parse_args()
    args.cores = au.parse_cores(args.cores)
    v3.pin(args.cores)
    t0 = time.time()
    res = globals()[f"cmd_{args.cmd}"](args)
    res["seconds"] = round(time.time() - t0, 1)
    res["cores"] = args.cores
    OUT.mkdir(parents=True, exist_ok=True)
    name = args.cmd + (f"_{args.fam}" if args.fam else "") + (f"_{args.d}" if args.d else "")
    if args.cmd == "loo":
        name += (f"_smoke{args.n}" if args.n else "") + f"_{args.chunk}_of_{args.chunks}"
    from roomtocut.analysis.dryrun import plain
    (OUT / f"{name}.yaml").write_text(yaml.safe_dump(plain(res), sort_keys=False, width=100))
    print(json.dumps({"cmd": name, "seconds": res["seconds"]}))


if __name__ == "__main__":
    main()
