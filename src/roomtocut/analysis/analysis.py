"""The pre-registered analysis (preregistration/room_to_cut.md, sections 2-10, 16).

`run_all(inp, c)` produces every pre-specified estimate from inputs: simulated or placeholder ones
in the dry run (roomtocut.analysis.dryrun), the real ones only after the freeze
(roomtocut.analysis.run; `load(real=True)` refuses before the prereg-v2 tag exists: v1 froze
the design, v2 adds only the real-data loaders, roomtocut.analysis.load).

Inputs (dict):
  nipa         quarterly DataFrame (PeriodIndex): E, S, Y, enduse_imp, comp_inv, dc, w003
  io_tables    long DataFrame for mu (shock.mu_io_annual)
  hs_monthly   DataFrame month (Period[M]), hs, value
  jst_panel    country, year, y, the six controls, loans_gdp, logp_eq, logp_hp
  z1           {"W0_over_Y": W0 / annual GDP, "loss2000_over_Y2000": 2000Q1-trough equity loss / GDP}
  dfa_equity_shares  {DFA wealth group: share of household corporate equities and mutual fund
               shares} in the last quarter before the freeze (shock.dfa_equity_shares), for
               the Di Maggio gradient sensitivity
  policy       {"i0": midpoint, "i0_upper": upper limit, "rstar": {case: value}}
  end          last quarter before the freeze ("YYYYQn")
  bench        {"cum_gap": 2009-15 cumulative output gap, "cum_u_gap": unemployment gap}
  frbus_start  first quarter of the FRB/US solves
  scenario_probs           None (equal weights) or [outside input] output (policy.scenario_weights)

Order of run_all:
  1. H1: mu and A for each element of the measurement set V; D, rho2001, A90, B, A_AI; D^T;
     structures bounds; total impulse and the 2000-02 total; band and verdict (section 4, 10).
  2. JST: peaks, episodes, credit split, local projections, the contrast test, d-bar (section 9).
  3. Grid and draws: 108 cells x draws (V element, JST path draw, r* case) (sections 3, 10).
  4. Rules family (section 5.2), NK family (5.4) and FRB/US family (5.3): needed cut, bound runs,
     tools, H4a, H4b, fiscal (sections 5-7).
  5. H2, H3, H4 verdicts per model and the common verdict (sections 2, 8); per-cell tables.
"""
from __future__ import annotations

import json
import subprocess
import time

import numpy as np
import pandas as pd
import yaml

from roomtocut.analysis import jst as J
from roomtocut.analysis import policy as P
from roomtocut.measure import shock as S
from roomtocut.utils import io

TAG = "prereg-v2"


def cfg() -> dict:
    """Section 0: the frozen config (config/prereg.yaml)."""
    return yaml.safe_load((io.ROOT / "config" / "prereg.yaml").read_text())


def frozen() -> bool:
    """Section 0, step 4: True once the tag TAG exists (prereg-v2: the design frozen under
    prereg-v1 plus the real-data loaders)."""
    out = subprocess.run(["git", "tag", "--list", TAG], cwd=io.ROOT, capture_output=True,
                         text=True, check=True).stdout
    return TAG in out.split()


def load(c: dict, real: bool = False) -> dict:
    """Section 0: real inputs are read only once the tag exists. Before it this refuses; the dry
    run builds simulated inputs instead. The real-data loaders (roomtocut.analysis.load) were
    written after the prereg-v1 freeze and are frozen under prereg-v2 (the internal decision log,
    "2026-10-26: The paper, real-data loaders before tag v2"); they return the structure of
    dryrun.simulated_inputs and refuse while an author item is open."""
    if not real:
        raise ValueError("before the freeze only simulated inputs are used (dryrun)")
    if not frozen():
        raise PermissionError(f"real this paper series are read only after the {TAG} tag exists")
    from roomtocut.analysis import load
    return load.load_real(c)


# --- 1. H1 -------------------------------------------------------------------------------------

def measurement_set(inp: dict, c: dict) -> list[dict]:
    """The measurement set V (section 4.1, 10): io (primary), enduse, and one element per HS GPU
    code alternative; weights 1/3 per variant, the HS weight split equally over its alternatives."""
    nipa = inp["nipa"]
    q = nipa.index
    ci = c["imports"]
    V = [{"name": "io", "w": 1 / 3, "mu": S.mu_io(inp["io_tables"], ci["io"], q)},
         {"name": "enduse", "w": 1 / 3,
          "mu": S.mu_ratio(nipa.enduse_imp, nipa.comp_inv).reindex(q)}]
    alts = ci["hs"]["gpu_alternatives"]
    base_codes = [x for x in ci["hs"]["codes_main"] if x not in {"847150", "847330", "854231"}]
    for k, alt in enumerate(alts):
        hs = S.hs_quarterly(inp["hs_monthly"], base_codes + list(alt))
        V.append({"name": f"hs{k + 1}", "w": 1 / 3 / len(alts),
                  "mu": S.mu_ratio(hs, nipa.E).reindex(q)})
    return V


def h1_block(inp: dict, c: dict) -> dict:
    """Section 4.1: D for every element of V; the band over V (equal weights by variant); the
    verdict with Delta1; secondary D^T (the 1990s trend window needs mu from 1985: the IO variant
    falls back to end-use for both trends when its tables start later), structures bounds."""
    nipa, end = inp["nipa"], inp["end"]
    first_io = int(inp["io_tables"].year.min())
    V = measurement_set(inp, c)
    rows = []
    mu_enduse = next(v["mu"] for v in V if v["name"] == "enduse")
    for v in V:
        mu = v["mu"]
        if v["name"].startswith("hs"):
            # HS data start in 2010: the 1990s side uses the end-use share (the only 1990s
            # quarterly variant), the AI side the HS share.
            mu = mu.combine_first(mu_enduse)
        A = S.net_share(nipa.E, nipa.S, nipa.Y, mu)
        m = S.h1_measures(A, c["h1"], end)
        m["structures"] = S.structures_bounds(m, A, nipa.Y, nipa.dc.dropna(), nipa.w003, c["h1"],
                                              end)
        rows.append({"name": v["name"], "w": v["w"], **m, "A": A})
    tk = ("A90_T", "A_AI_T", "rho2001_T", "D_T", "slope_90", "slope_AI")
    if first_io > 1985:      # section 4.1: variant 3 (end-use) for both trends, stated
        eu = next(r for r in rows if r["name"] == "enduse")
        rows[0].update({k: eu[k] for k in tk if k in eu})
        rows[0]["trend_fallback"] = "end-use variant used for both trends (IO tables start later)"
    w = np.array([r["w"] for r in rows])
    D = np.array([r["D"] for r in rows])
    b = P.band(D, w, c["decision"]["band"])
    out = {"by_variant": [{k: v for k, v in r.items() if k != "A"} for r in rows],
           "D_primary": rows[0]["D"], "band": b,
           "verdict": P.band_decision(b["lo"], b["hi"], c["decision"]["delta1_pp_gdp"],
                                      "larger detected", "smaller detected"),
           "variants_disagree_by_more_than_2delta1":
               bool(D.max() - D.min() > 2 * c["decision"]["delta1_pp_gdp"])}
    DT = np.array([r.get("D_T", np.nan) for r in rows])
    ok = ~np.isnan(DT)
    if ok.any():
        out["D_T"] = {"primary": rows[0].get("D_T"), "band": P.band(DT[ok], w[ok]),
                      "slopes": {r["name"]: (r.get("slope_90"), r.get("slope_AI")) for r in rows}}
    tip = rows[0]["rho2001"]
    out["tipping"] = {"dD_dA_AI": tip,
                      "A_AI_at_D_plus_delta1": (c["decision"]["delta1_pp_gdp"] + rows[0]["B"]) / tip,
                      "A_AI_at_D_minus_delta1": (-c["decision"]["delta1_pp_gdp"] + rows[0]["B"]) / tip}
    out["_rows"] = rows
    return out


# --- 2. JST ------------------------------------------------------------------------------------

def jst_block(panel: pd.DataFrame, c: dict, rng, reps: int | None = None,
              ind_override: pd.DataFrame | None = None) -> dict:
    """Section 9: peaks, bubble episodes (equity, housing), credit split, local projections, the
    contrast test (5% and alpha / L), d-bar_JST. ind_override (dry run only) supplies planted
    peak indicators so that the simulated paths have known effects; episodes are still coded on
    the simulated prices for d-bar. The real run never passes it (run).
    Countries with no equity price observation are excluded from the panel and recorded
    (J.countries_without_prices; author decision 2026-10-26, after tag v1 and before tag v2);
    price runs shorter than the config minimum are not coded and counted (J.code_episodes)."""
    cj = c["jst"]
    excluded = J.countries_without_prices(panel, "logp_eq")
    panel = panel[~panel.country.isin(list(excluded))].reset_index(drop=True)
    peaks = J.bb_peaks(panel)
    eps, runs = {}, {}
    for a in ("eq", "hp"):
        rows = []
        cnt = {"runs_coded": 0, "runs_not_coded": 0, "years_not_coded": 0}
        for cc, g in panel.groupby("country"):
            e = J.code_episodes(g.year.to_numpy(), g[f"logp_{a}"].to_numpy(), cj["episodes"])
            for k in cnt:
                cnt[k] += e.attrs[k]
            rows.append(e.assign(country=cc))
        eps[a] = pd.concat([r for r in rows if len(r)] or rows[:1], ignore_index=True)
        runs[a] = cnt
    delta = J.credit_delta(peaks, panel)
    ind = J.peak_indicators(peaks, eps, delta) if ind_override is None else ind_override
    est = J.lp_estimate(panel, ind, cj, rng=rng, reps=reps)
    r5 = est["by_h"][max(cj["horizons"])]
    test = {"diff_5": r5["diff"], "se": r5["se_diff"], "p_wcr": r5["p_diff_wcr"],
            "reject_5pct": r5["p_diff_wcr"] < cj["inference"]["alpha"],
            "reject_per_look": r5["p_diff_wcr"] < cj["inference"]["alpha_per_look"],
            "published_5y": cj["inference"]["published_5y"]}
    return {"est": est, "test": test, "dbar": J.mean_drawdown(eps["eq"]),
            "n_peaks": len(peaks), "n_eq_episodes": len(eps["eq"]), "ind": ind,
            "excluded_countries": excluded, "price_runs": runs}


# --- 3. grid and draws -------------------------------------------------------------------------

def make_draws(h1: dict, jst: dict, c: dict, inp: dict, n: int, rng) -> list[dict]:
    """Section 10: each draw picks an element of V (by weight), a JST path from N(mean, clustered
    covariance) and an r* case (equal weights)."""
    rows = h1["_rows"]
    w = np.array([r["w"] for r in rows])
    vi = rng.choice(len(rows), size=n, p=w / w.sum())
    bh, bl = J.draw_paths(jst["est"], n, rng)
    cases = list(inp["policy"]["rstar"])
    ri = rng.integers(0, len(cases), size=n)
    return [{"draw": k, "V": rows[vi[k]]["name"], "A_AI": rows[vi[k]]["A_AI"],
             "rho2001": rows[vi[k]]["rho2001"], "bh": bh[k], "bl": bl[k],
             "rstar_case": cases[ri[k]], "rstar": inp["policy"]["rstar"][cases[ri[k]]]}
            for k in range(n)]


def impulses(cell: dict, dr: dict, c: dict, inp: dict, nq: int, mpc: float | None = None) -> dict:
    """Quarterly paths for one (cell, draw): capex (R x A_AI over the speed, flat, recovery),
    wealth (m d W0), credit output target (annual, w s (high - low)) and its quarterly path,
    drawdown and spread (sensitivity)."""
    g = c["grid"]
    R = dr["rho2001"] if cell["R_label"] == "rho2001" else cell["R"]
    capex = S.capex_path(R * dr["A_AI"], cell["speed"], g["recovery"]["flat_quarters"],
                         g["recovery"]["linear_quarters"], nq)
    m = c["wealth"]["mpc_primary"] if mpc is None else mpc
    wealth = S.wealth_path(cell["d"], inp["z1"]["W0_over_Y"], m, cell["speed"], nq,
                           c["wealth"]["response_form"], c["wealth"]["response_quarters"])
    s = S.jst_scale(cell["d"], inp["dbar"])
    target = P.credit_target_annual(cell["w"], s, dr["bh"], dr["bl"])
    credit_q = S.credit_path(cell["w"], s, dr["bh"], dr["bl"], nq)
    # BBB spread channel driven by the drawdown (author decision 2026-10-26), pp
    spread = S.spread_path(cell["d"], cell["speed"], nq, c["frbus"]["spread_pp_per_pp_drawdown"])
    return {"capex": capex, "wealth": wealth, "credit_target": target, "credit_q": credit_q,
            "drawdown": S.drawdown_path(cell["d"], cell["speed"], nq), "spread": spread,
            "total": S.total_path(capex, wealth, credit_q)}


def net_cut(c: dict) -> bool:
    """§5.1: C net of the no-shock path (room.needed_cut = net_of_noshock, decided 2026-10-25) or
    gross."""
    v = c["room"].get("needed_cut", "net_of_noshock")
    if v not in ("net_of_noshock", "gross"):
        raise ValueError(f"unknown room.needed_cut {v}")
    return v == "net_of_noshock"


# --- 4a. rules ---------------------------------------------------------------------------------

def rules_block(cells, draws, c, inp, nq) -> dict:
    """Section 5.2 on the model-free paths: C for every rule variant, the floored path for Q, with
    and without tools; i0 midpoint (primary) and upper limit (sensitivity)."""
    rc, rm = c["rules"], c["room"]
    out = []
    for cell in cells:
        for dr in draws:
            imp = impulses(cell, dr, c, inp, nq)
            y, pi = P.model_free_paths(imp["total"], rm["pi_star"], rc["model_free_multiplier"])
            for i0name in ("i0", "i0_upper"):
                i0 = inp["policy"][i0name]
                for phi in rc["phi_y"]:
                    for lam in rc["inertia"]:
                        iu = P.rule_path(y, pi, dr["rstar"], rm["pi_star"], phi, lam, i0,
                                         rc["pi_coef"])
                        noshock = P.rule_path(0 * y, pi, dr["rstar"], rm["pi_star"], phi, lam,
                                              i0, rc["pi_coef"])
                        cg, cn = P.needed_cut(i0, iu), P.needed_cut(i0, noshock)
                        # C is net of the no-shock path (author decision 2026-10-25); gross
                        # reported
                        row = {"cell": cell["cell"], "draw": dr["draw"], "i0": i0name,
                               "phi_y": phi, "inertia": lam,
                               "C": cg - (cn if net_cut(c) else 0.0), "C_gross": cg,
                               "C_noshock": cn}
                        for tools in rm["tools_pp"]:
                            floor = rm["i_elb"] - tools
                            ib = P.rule_path(y, pi, dr["rstar"], rm["pi_star"], phi, lam, i0,
                                             rc["pi_coef"], floor=floor)
                            row[f"Q_t{tools:g}"] = P.spell(ib, floor)[0]
                        out.append(row)
    return {"rows": pd.DataFrame(out)}


# --- 4b/4c. models: run specifications ---------------------------------------------------------

def learning_rule(c: dict) -> dict:
    """H4a learning rule (section 7.1): the endogenous gain-switching rule of Carvalho, Eusepi,
    Moench & Preston (2023) with their published parameters (config h4.learning); constant gains are
    sensitivities (h4.gain_sensitivity)."""
    return dict(c["h4"]["learning"])


def run_specs(c: dict, only: list[str] | None = None) -> dict:
    """The model runs per (cell, draw) (sections 5-7): floor offset from i_ELB (None = no bound),
    learning (rule, starting gap), term premium (pp), fiscal (size pp, cap). only: keep these."""
    h4, rm, fi = c["h4"], c["room"], c["fiscal"]
    learn = learning_rule(c)
    s1 = fi["stimulus_pp_gdp"][0]
    sp = {"nobound": {"floor": None}, "bound": {"floor": 0.0},
          "tools": {"floor": -rm["tools_pp"][1]}}
    for g0 in h4["deanchor_gaps_pp"]:
        sp[f"h4a_{g0:g}"] = {"floor": 0.0, "learn": learn, "ell0": g0}
    for s in fi["stimulus_pp_gdp"]:
        sp[f"fisc_{s:g}"] = {"floor": 0.0, "fiscal": (s, None)}
    for tp in h4["term_premium_bp"]:
        if tp == 0:
            continue
        caps = [None] if tp != max(h4["term_premium_bp"]) else h4["fiscal_space_73bp"]
        for cap in caps:
            sp[f"h4b_{tp}_{cap or 'full'}"] = {"floor": 0.0, "tp": tp / 100, "fiscal": (s1, cap)}
    if only is not None:
        sp = {k: v for k, v in sp.items() if k in only}
    return sp


def credit_invest(imp: dict, basis: np.ndarray, nq: int) -> np.ndarray:
    """The credit/demand impulse (pp of GDP of investment, quarterly), sized once in FRB/US (author
    decision 2026-10-25): least-squares weights on the yearly basis impulses so that FRB/US's
    no-bound annual-mean output-gap response matches the JST target. The same path enters the NK
    model; there is no separate NK sizing."""
    return P.credit_basis_fit(basis, imp["credit_target"]) @ P.basis_impulses(nq)


def frbus_credit_basis(c: dict, inp: dict, driver) -> np.ndarray:
    """§5.3: the 5 x 5 matrix of FRB/US no-bound annual-mean output-gap responses (primary rule, VAR
    expectations) to the yearly basis impulses (1 pp of GDP of investment in each quarter of year
    k). Computed once and used to size the credit impulse for every model and run."""
    nq = int(c["frbus"]["horizon_quarters"])
    coefs = driver.coeffs()
    key = P.frbus_key(c, inp["frbus_start"])
    base = driver.baseline(key)
    B = P.basis_impulses(nq)
    res = driver.map([P.frbus_job(key, base, coefs, invest_pp=B[k]) for k in range(len(B))])
    return np.column_stack([P.annual_means(np.asarray(r["sim"]["xgap2"]) - base["xgap2"])
                            for r in res])


def nk_cell_runs(model: P.NKModel, cells, draws, c, inp, nq, specs, basis) -> list[dict]:
    """NK runs for a chunk of (cell, draw) pairs, grouped by parameter set (econpizza recompiles
    when lb or the learning parameters change). The demand impulse is capex + wealth + the credit
    impulse sized in FRB/US (credit_invest). Returns rows with the paths' summaries."""
    rm, fi = c["room"], c["fiscal"]
    out = {}
    # sorted by r* so that runs sharing a parameter set (lb = floor - i_ss) are consecutive
    tasks = sorted(((cell, dr) for cell in cells for dr in draws),
                   key=lambda t: (t[1]["rstar"], t[0]["cell"], t[1]["draw"]))
    prep = {}
    for cell, dr in tasks:
        imp = impulses(cell, dr, c, inp, nq)
        d = imp["capex"] + imp["wealth"] + credit_invest(imp, basis, nq)
        prep[(cell["cell"], dr["draw"])] = (d, imp["spread"])
    i0 = inp["policy"]["i0"]
    noshock = {}
    for rs in sorted({dr["rstar"] for dr in draws}):
        i_ss = rs + rm["pi_star"]
        r = model.solve(i_lag_dev=i0 - i_ss)
        noshock[rs] = {"i": r["i"] + i_ss}
    for name, sp in specs.items():
        for cell, dr in tasks:
            d, sp_path = prep[(cell["cell"], dr["draw"])]
            i_ss = dr["rstar"] + rm["pi_star"]
            lb = -100.0 if sp["floor"] is None else rm["i_elb"] + sp["floor"] - i_ss
            dd = d.copy()
            if "fiscal" in sp:
                s, cap = sp["fiscal"]
                dd = dd + P.fiscal_path(s, fi["quarters"], fi["start_lag_quarters"], nq, cap)
            tp = np.full(nq, sp["tp"]) if "tp" in sp else None
            key = (cell["cell"], dr["draw"])
            out.setdefault(key, {})["noshock"] = noshock[dr["rstar"]]
            try:
                r = model.solve(d=dd, tp=tp, sp=sp_path, lb=lb, i_lag_dev=i0 - i_ss,
                                ell0=sp.get("ell0", 0.0), learn=sp.get("learn"))
            except RuntimeError:   # non-convergence is recorded and reported, never dropped
                out[key][name] = None
                continue
            out[key][name] = {"i": r["i"] + i_ss, "gap": r["gap"],
                              "u_gap": c["nk"]["okun"] * r["gap"], "pi": r["pi"]}
    return [summarise(k, v, c, inp) for k, v in out.items()]


def summarise(key, runs: dict, c: dict, inp: dict) -> dict:
    """Per (cell, draw): C (net of the no-shock path; gross and C_noshock reported), Q (with and
    without tools), H3 gaps over the spell (the verdict window) and over the full horizon
    (reported), H4 log ratios, fiscal shares. runs["noshock"] is the policy-rate path without the
    shock and without the bound (FRB/US: the baseline; NK: a run with no impulse)."""
    rm, h3c = c["room"], c["h3"]
    i0 = inp["policy"]["i0"]
    elb = rm["i_elb"]
    failed = sorted(k for k, v in runs.items() if v is None)
    runs = {k: v for k, v in runs.items() if v is not None}
    row = {"cell": key[0], "draw": key[1], "failed_runs": ",".join(failed)}
    if "nobound" not in runs or "bound" not in runs:
        return row
    nb, bd = runs["nobound"], runs["bound"]
    row["C_gross"] = P.needed_cut(i0, nb["i"])
    row["C_noshock"] = P.needed_cut(i0, runs["noshock"]["i"]) if "noshock" in runs else 0.0
    row["C"] = row["C_gross"] - (row["C_noshock"] if net_cut(c) else 0.0)
    h3 = P.h3_run(bd["i"], bd["gap"], nb["gap"], elb, bd["u_gap"], h3c["gap_window"])
    row.update({f"h3_{k}": v for k, v in h3.items()})
    if h3["binds"]:
        hh = P.h3_run(bd["i"], bd["gap"], nb["gap"], elb, bd["u_gap"], "horizon")
        row.update({f"h3_horizon_{k}": hh[k] for k in ("cum_gap", "cum_gap_cost", "cum_u_gap")
                    if k in hh})
    if "tools" in runs:
        ht = P.h3_run(runs["tools"]["i"], runs["tools"]["gap"], nb["gap"],
                      elb - rm["tools_pp"][1], runs["tools"]["u_gap"], h3c["gap_window"])
        row["h3_tools_Q"] = ht["Q"]
    loss_ref = P.cum_loss(bd["gap"])
    for k in runs:
        if k.startswith("h4a_"):
            row[f"lr_{k}"] = P.log_ratio(P.cum_loss(runs[k]["gap"]), loss_ref)
            # difference of cumulative losses (pp-quarters), always defined; the form in which
            # the NK model reports H4 (author decision 2026-10-26)
            row[f"dl_{k}"] = P.cum_loss(runs[k]["gap"]) - loss_ref
    s1 = c["fiscal"]["stimulus_pp_gdp"][0]
    ref_b = runs.get(f"fisc_{s1:g}")
    for k in runs:
        if k.startswith("h4b_") and ref_b is not None:
            row[f"lr_{k}"] = P.log_ratio(P.cum_loss(runs[k]["gap"]), P.cum_loss(ref_b["gap"]))
            row[f"dl_{k}"] = P.cum_loss(runs[k]["gap"]) - P.cum_loss(ref_b["gap"])
    cost = float(np.sum(bd["gap"]) - np.sum(nb["gap"]))
    row["bound_cost_cum_gap"] = cost
    for s in c["fiscal"]["stimulus_pp_gdp"]:
        f = runs.get(f"fisc_{s:g}")
        if f is None:
            continue
        # multiplier: cumulative output gain over the stimulus quarters per pp-quarter of
        # stimulus; share filled: cumulative gain over the horizon over the bound-induced
        # cumulative gap, only where the bound costs output (binding pairs)
        lag, nqs = c["fiscal"]["start_lag_quarters"], c["fiscal"]["quarters"]
        sl = slice(lag, lag + nqs)
        row[f"fisc_{s:g}_multiplier"] = float(np.sum(f["gap"][sl]) - np.sum(bd["gap"][sl])) / (
            s * nqs)
        gain = float(np.sum(f["gap"]) - np.sum(bd["gap"]))
        row[f"fisc_{s:g}_share_filled"] = gain / -cost if cost < -1e-6 else np.nan
    return row


def _nk_chunk(args):
    cells, draws, c, inp, nq, specs, basis = args
    model = P.NKModel(c["nk"], nq)
    return nk_cell_runs(model, cells, draws, c, inp, nq, specs, basis)


def nk_block(cells, draws, c, inp, basis: np.ndarray, n_jobs: int = 1,
             specs: dict | None = None) -> pd.DataFrame:
    """Section 5.4 on the impulses of every (cell, draw); basis: frbus_credit_basis."""
    from joblib import Parallel, delayed
    nq = int(c["nk"]["horizon_quarters"])
    specs = run_specs(c) if specs is None else specs
    chunks = [cells[k::n_jobs] for k in range(n_jobs)]
    res = Parallel(n_jobs=n_jobs)(delayed(_nk_chunk)((ch, draws, c, inp, nq, specs, basis))
                                  for ch in chunks if ch)
    return pd.DataFrame([r for rr in res for r in rr])


def frbus_block(cells, draws, c, inp, basis: np.ndarray, n_jobs: int = 1, driver=None,
                specs: dict | None = None, rule: str | None = None,
                mce: str | None = None) -> pd.DataFrame:
    """Section 5.3: every run of run_specs for every (cell, draw) through the worker pool. The
    policy rate is re-centred at i0 by a constant shift; the bound is rffmin = floor - shift. The
    credit impulse is the one sized in the primary configuration (basis). rule / mce: the
    sensitivity settings (Taylor rule; model-consistent expectations)."""
    nq = int(c["frbus"]["horizon_quarters"])
    own = driver is None
    drv = driver or P.FrbusDriver(io.ROOT, n_jobs)
    rule = rule or c["frbus"]["policy_primary"]
    try:
        coefs = drv.coeffs()
        rm, fi = c["room"], c["fiscal"]
        specs = run_specs(c) if specs is None else specs
        keys = {"var": P.frbus_key(c, inp["frbus_start"], rule=rule, mce=mce)}
        for sp in specs.values():
            if "learn" in sp:
                lk = json.dumps(sp["learn"], sort_keys=True)
                keys.setdefault(lk, P.frbus_key(c, inp["frbus_start"], rule=rule, mce=mce,
                                                learn=sp["learn"]))
        base = {k: drv.baseline(v) for k, v in keys.items()}
        shift = inp["policy"]["i0"] - base["var"]["rff"][0]
        jobs, meta = [], []
        for cell in cells:
            for dr in draws:
                imp = impulses(cell, dr, c, inp, nq)
                inv = imp["capex"] + credit_invest(imp, basis, nq)
                for name, sp in specs.items():
                    kk = json.dumps(sp["learn"], sort_keys=True) if "learn" in sp else "var"
                    floor = -100.0 if sp["floor"] is None else rm["i_elb"] + sp["floor"] - shift
                    fis = None
                    if "fiscal" in sp:
                        s, cap = sp["fiscal"]
                        fis = P.fiscal_path(s, fi["quarters"], fi["start_lag_quarters"], nq, cap)
                    jobs.append(P.frbus_job(
                        keys[kk], base[kk], coefs, invest_pp=inv, drawdown=imp["drawdown"],
                        spread=imp["spread"], tp=np.full(nq, sp["tp"]) if "tp" in sp else None,
                        fiscal_pp=fis, rffmin=floor,
                        lag_add={"ptr": sp["ell0"]} if sp.get("ell0") else None))
                    meta.append((cell["cell"], dr["draw"], name, kk))
        res = drv.map(jobs)
    finally:
        if own:
            drv.close()
    runs: dict = {}
    noshock = {"i": np.asarray(base["var"]["rff"]) + shift}
    for (ci, di, name, kk), r in zip(meta, res):
        p = P.frbus_paths(r, base[kk], shift)
        runs.setdefault((ci, di), {"noshock": noshock})[name] = p
    return pd.DataFrame([summarise(k, v, c, inp) for k, v in runs.items()])


def central_draw(h1: dict, jst: dict, inp: dict) -> dict:
    """Point inputs for the sensitivity runs: V = io (primary), the JST point estimates, the first
    r* case."""
    r0 = h1["_rows"][0]
    case = next(iter(inp["policy"]["rstar"]))
    m = jst["est"]["joint_mean"]
    return {"draw": -1, "V": r0["name"], "A_AI": r0["A_AI"], "rho2001": r0["rho2001"],
            "bh": m[0::2], "bl": m[1::2], "rstar_case": case,
            "rstar": inp["policy"]["rstar"][case]}


def sensitivity_settings(c: dict, inp: dict | None = None) -> list[dict]:
    """The sensitivities on point inputs (no verdict): name, families, config override, runs.
      taylor_var, inertial_mce   FRB/US Taylor rule; model-consistent expectations (§5.3);
      wealth_permanent_flow      the wealth response as a lasting annual flow (author decision
                                 2026-10-26: the one-time response within the year is primary);
      dimaggio_gradient          m from the Di Maggio gradient weighted by DFA equity shares
                                 (§4.2, E3); needs inp["dfa_equity_shares"];
      nk_no_smoothing            NK rule without interest-rate smoothing;
      okun_0.5                   NK Okun coefficient -0.5 (headline -0.41, decision 2026-10-26);
      gain_const_<g>             H4a with a constant gain g, 0.02 and 0.145."""
    import copy
    h4a = f"h4a_{c['h4']['verdict_scenario']['h4a']['gap_pp']:g}"
    out = [{"name": "taylor_var", "families": ["frbus"], "cfg": c,
            "rule": c["frbus"]["policy_secondary"], "runs": ["nobound", "bound"]},
           {"name": "inertial_mce", "families": ["frbus"], "cfg": c,
            "mce": c["frbus"]["expectations_sensitivity"], "runs": ["nobound", "bound"]}]
    cw = copy.deepcopy(c)
    cw["wealth"]["response_form"] = c["wealth"]["response_form_sensitivity"]
    # FRB/US is left out of the two wealth sensitivities: its consumption responds to the equity
    # drawdown through its own wealth channel (wpsn), so the MPC path of S.wealth_path does not
    # enter it and its runs would repeat the primary ones
    out.append({"name": "wealth_permanent_flow", "families": ["rules", "nk"], "cfg": cw,
                "runs": ["nobound", "bound"]})
    if inp is not None and inp.get("dfa_equity_shares"):
        cd = copy.deepcopy(c)
        m = S.dimaggio_mpc(inp["dfa_equity_shares"], c["wealth"]["dimaggio_gradient"])
        cd["wealth"]["mpc_primary"] = m
        out.append({"name": "dimaggio_gradient", "families": ["rules", "nk"], "cfg": cd,
                    "runs": ["nobound", "bound"], "mpc": m})
    cn = copy.deepcopy(c)
    cn["nk"]["inertia"] = c["nk"]["inertia_sensitivity"]
    out.append({"name": "nk_no_smoothing", "families": ["nk"], "cfg": cn,
                "runs": ["nobound", "bound", h4a]})
    co = copy.deepcopy(c)
    co["nk"]["okun"] = c["nk"]["okun_sensitivity"]
    out.append({"name": f"okun_{abs(c['nk']['okun_sensitivity']):g}", "families": ["nk"],
                "cfg": co, "runs": ["nobound", "bound"]})
    for g in c["h4"]["gain_sensitivity"]:
        cg = copy.deepcopy(c)
        cg["h4"]["learning"] = {"rule": "constant", "gain": float(g)}
        out.append({"name": f"gain_const_{g:g}", "families": ["nk", "frbus"], "cfg": cg,
                    "runs": ["nobound", "bound", h4a]})
    return out


def sensitivity_block(cells, dr0: dict, c: dict, inp: dict, basis: np.ndarray, models,
                      n_jobs: int = 1, driver=None) -> dict:
    """Every sensitivity of sensitivity_settings on the point inputs (central draw), every cell,
    with the credit impulse sized once in the primary FRB/US configuration. Reported beside the
    primary results, no verdict."""
    out = {}
    nq = int(c["nk"]["horizon_quarters"])
    for st in sensitivity_settings(c, inp):
        cc = st["cfg"]
        for fam in st["families"]:
            if fam not in models:
                continue
            if fam == "rules":
                rt = rules_block(cells, [dr0], cc, inp, nq)["rows"]
                pr = cc["rules"]["primary"]
                tab = rt[(rt.i0 == "i0") & (rt.phi_y == pr["phi_y"])
                         & (rt.inertia == pr["inertia"])].reset_index(drop=True)
            elif fam == "nk":
                tab = nk_block(cells, [dr0], cc, inp, basis, n_jobs, run_specs(cc, st["runs"]))
            else:
                tab = frbus_block(cells, [dr0], cc, inp, basis, n_jobs, driver,
                                  run_specs(cc, st["runs"]), rule=st.get("rule"),
                                  mce=st.get("mce"))
            out[f"{fam}_{st['name']}"] = tab
    return out


# --- 5. verdicts -------------------------------------------------------------------------------

def sensitivity_summary(v: pd.DataFrame, c: dict, inp: dict) -> dict:
    """Point inputs, equal cell weights, no verdict: H2 shares, C (net and gross), share binding,
    the H4a verdict-scenario log ratio where run."""
    out = {"label": "point inputs, equal cell weights, no verdict", "n": len(v)}
    v = v[v.C.notna()] if "C" in v else v
    if not len(v):
        return out
    out["H2_tools0"] = P.h2_decision(v.C.to_numpy() - P.room(inp["policy"]["i0"],
                                                             c["room"]["i_elb"]),
                                     np.ones(len(v)), c["decision"]["delta2_pp_rate"],
                                     c["decision"]["p_threshold"])
    out["C_median"] = float(v.C.median())
    if "C_gross" in v:
        out["C_gross_median"] = float(v.C_gross.median())
    qc = "Q_t0" if "Q_t0" in v else "h3_Q"
    out["share_binding"] = float((v[qc] > 0).mean())
    for k in v.columns:
        if k.startswith("dl_h4a_"):
            x = v[k].to_numpy()
            ok = np.isfinite(x)
            out[k] = P.band(x[ok], np.ones(ok.sum())) if ok.any() else None
        if k.startswith("lr_h4a_"):
            x = v[k].to_numpy()
            ok = np.isfinite(x)
            out[k] = P.band(x[ok], np.ones(ok.sum())) if ok.any() else None
    if "failed_runs" in v:
        out["n_pairs_with_any_failed_run"] = int((v.failed_runs.fillna("") != "").sum())
    return out


def cell_weights(cells, scenario_probs) -> pd.Series:
    return pd.Series(P.scenario_weights(cells, scenario_probs), index=[x["cell"] for x in cells])


def verdicts(tab: pd.DataFrame, wcell: pd.Series, c: dict, inp: dict, family: str) -> dict:
    """H2 (conventional room and with tools; room neutral reported), H3 (binding pairs), H4a and
    H4b (verdict scenarios), for one model family's per-(cell, draw) table."""
    dc, rm = c["decision"], c["room"]
    n_all = len(tab)
    tab = tab[tab.C.notna()].reset_index(drop=True) if "C" in tab else tab
    w = tab.cell.map(wcell).to_numpy() / tab.groupby("cell").draw.transform("count").to_numpy()
    out = {"n_pairs": n_all, "n_failed_pairs": n_all - len(tab)}
    if "failed_runs" in tab:
        out["n_pairs_with_any_failed_run"] = int((tab.failed_runs.fillna("") != "").sum())
    i0 = inp["policy"]["i0"]
    for tools in rm["tools_pp"]:
        G = tab.C.to_numpy() - P.room(i0, rm["i_elb"], tools)
        out[f"H2_tools{tools:g}"] = P.h2_decision(G, w, dc["delta2_pp_rate"], dc["p_threshold"])
        out[f"H2_tools{tools:g}"]["G_band"] = P.band(G, w, dc["band"])
    out["C_band"] = P.band(tab.C.to_numpy(), w, dc["band"])
    if "C_gross" in tab:           # C is net of C_noshock (decision 2026-10-25); gross reported
        out["C_gross_band"] = P.band(tab.C_gross.to_numpy(), w, dc["band"])
        out["C_noshock_median"] = float(np.median(tab.C_noshock))
    rs = np.mean(list(inp["policy"]["rstar"].values()))
    out["room_neutral"] = P.room_neutral(rs, rm["pi_star"], rm["i_elb"])
    if family == "rules":
        Q = tab["Q_t0"].to_numpy()
    else:
        Q = tab["h3_Q"].to_numpy()
    binds = Q > 0
    if binds.any():
        dQ = Q[binds] - c["h3"]["benchmark_quarters"]
        b = P.band(dQ, w[binds], dc["band"])
        out["H3_Q"] = {"band": b, "mean": float(np.average(dQ, weights=w[binds])),
                       "share_binding": float(w[binds].sum() / w.sum()),
                       "verdict": P.band_decision(b["lo"], b["hi"], dc["delta3_quarters"],
                                                  "longer detected", "shorter detected")}
        if family != "rules" and inp.get("bench"):
            lo, hi = np.log(dc["gap_ratio_bounds"])
            for k, bk in (("h3_cum_gap", "cum_gap"), ("h3_cum_u_gap", "cum_u_gap")):
                if k in tab:
                    r = np.log(tab.loc[binds, k].to_numpy() / inp["bench"][bk])
                    okr = np.isfinite(r)
                    if okr.any():
                        bb = P.band(r[okr], w[binds][okr], dc["band"])
                        out[f"H3_{bk}_logratio"] = {
                            "band": bb,
                            "verdict": "no difference of practical size" if lo < bb["lo"] and bb[
                                "hi"] < hi else P.band_decision(bb["lo"], bb["hi"], 0.0,
                                                                "larger detected",
                                                                "smaller detected")}
        hz = {k: P.band(tab.loc[binds, k].to_numpy(), w[binds], dc["band"])
              for k in ("h3_horizon_cum_gap", "h3_horizon_cum_gap_cost", "h3_horizon_cum_u_gap")
              if k in tab and tab.loc[binds, k].notna().all()}
        if hz:      # the full horizon is reported beside the spell window (no verdict)
            out["H3_full_horizon"] = hz
    else:
        out["H3_Q"] = {"verdict": "not applicable", "share_binding": 0.0}
    if family == "rules":
        out["H4a"] = out["H4b"] = {"verdict": "not applicable"}
        return out
    vs = c["h4"]["verdict_scenario"]
    s1 = c["fiscal"]["stimulus_pp_gdp"][0]
    carries = family in c["decision"].get("h4_verdict_models", c["decision"]["models"])
    for h, col in (("H4a", f"lr_h4a_{vs['h4a']['gap_pp']:g}"),
                   ("H4b", f"lr_h4b_{vs['h4b']['tp_bp']}_{vs['h4b']['fiscal']}")):
        if not carries:
            # author decision 2026-10-26: FRB/US carries H4; the other models report the
            # difference of cumulative losses and the share of undefined log ratios
            dcol = "dl_" + col[3:]
            out[h] = {"verdict": "reported only (H4 verdict carried by "
                                 + ", ".join(c["decision"]["h4_verdict_models"]) + ")",
                      "scenario": dcol}
            if dcol in tab:
                xd = tab[dcol].to_numpy()
                okd = np.isfinite(xd)
                out[h]["difference_band"] = P.band(xd[okd], w[okd], dc["band"])
                out[h]["difference_other_scenarios"] = {
                    k: P.band(tab[k].dropna().to_numpy(), w[tab[k].notna().to_numpy()],
                              dc["band"])
                    for k in tab.columns if k.startswith(f"dl_{h.lower()}_") and k != dcol
                    and tab[k].notna().any()}
            if col in tab:
                out[h]["share_log_ratio_undefined"] = float((~np.isfinite(tab[col])).mean())
            continue
        x = tab[col].to_numpy() if col in tab else np.array([np.nan])
        ok = np.isfinite(x)
        if not ok.any():
            out[h] = {"verdict": "not computable"}
            continue
        b = P.band(x[ok], w[ok], dc["band"])
        out[h] = {"scenario": col, "band": b, "n_undefined": int((~ok).sum()),
                  "verdict": P.band_decision(b["lo"], b["hi"], dc["delta4_log"],
                                             "constraint worsens", "constraint eases")}
        out[h]["other_scenarios"] = {k: P.band(tab[k].dropna().to_numpy(),
                                               w[tab[k].notna().to_numpy()], dc["band"])
                                     for k in tab.columns if k.startswith(f"lr_{h.lower()}_")
                                     and k != col and tab[k].notna().any()}
    out["fiscal"] = {k: float(np.nanmedian(tab[k])) for k in tab.columns if k.startswith("fisc_")}
    cost = tab.bound_cost_cum_gap.to_numpy()
    cost = cost[cost < -1e-6]           # pairs where the bound costs output
    out["fiscal_rules_based"] = P.fiscal_rules(float(np.median(cost)) if len(cost) else 0.0, s1,
                                               c["fiscal"]["quarters"],
                                               c["fiscal"]["multipliers_rules"])
    return out


def run_all(inp: dict, c: dict, draws: int | None = None, n_jobs: int = 1, models=None,
            jst_reps: int | None = None, frbus_driver=None, seed: int | None = None,
            cells_subset: list[int] | None = None) -> dict:
    """Every pre-specified estimate (sections 2-10). models: subset of ("rules", "nk", "frbus").
    draws: Monte Carlo draws per cell (default config mc.draws_per_cell)."""
    t0 = time.time()
    rng = np.random.default_rng(c["seed"] if seed is None else seed)
    models = models or c["decision"]["models"]
    draws = draws or c["mc"]["draws_per_cell"]
    res: dict = {"timing": {}}
    h1 = h1_block(inp, c)
    res["H1"] = {k: v for k, v in h1.items() if k != "_rows"}
    res["timing"]["h1"] = time.time() - t0
    t = time.time()
    jst = jst_block(inp["jst_panel"], c, rng, jst_reps, inp.get("jst_ind_dryrun"))
    res["JST"] = {"by_h": jst["est"]["by_h"], "test": jst["test"], "dbar": jst["dbar"],
                  "n_peaks": jst["n_peaks"], "n_eq_episodes": jst["n_eq_episodes"],
                  "excluded_countries": jst["excluded_countries"], "price_runs": jst["price_runs"]}
    res["timing"]["jst"] = time.time() - t
    inp = {**inp, "dbar": jst["dbar"]}
    cells = S.resolve_grid(c["grid"], h1["_rows"][0]["rho2001"], c["d2000"]["value"])
    if cells_subset is not None:
        cells = [x for x in cells if x["cell"] in cells_subset]
    dr = make_draws(h1, jst, c, inp, draws, rng)
    wcell = cell_weights(cells, inp.get("scenario_probs"))
    res["grid"] = {"n_cells": len(cells), "draws": draws, "weights": inp.get("scenario_probs") is None
                   and c["weights"]["label_equal"] or "[outside input]"}
    # secondary: total impulse and the 2000-02 total
    nq = int(c["nk"]["horizon_quarters"])
    tot = [float(np.min(impulses(cell, dr[0], c, inp, nq)["total"])) for cell in cells]
    res["total_impulse"] = {"min_by_cell_draw0": tot,
                            "total_2000_02": S.total_2000_02(h1["_rows"][0]["B"],
                                                             c["wealth"]["mpc_primary"],
                                                             inp["z1"]["loss2000_over_Y2000"], 1.0)}
    tables, ver = {}, {}
    if "rules" in models:
        t = time.time()
        rt = rules_block(cells, dr, c, inp, nq)["rows"]
        pr = c["rules"]["primary"]
        prim = rt[(rt.i0 == "i0") & (rt.phi_y == pr["phi_y"]) & (rt.inertia == pr["inertia"])]
        tables["rules"] = rt
        ver["rules"] = verdicts(prim.reset_index(drop=True), wcell, c, inp, "rules")
        ver["rules"]["variants"] = {f"{k}": float(np.median(g.C))
                                    for k, g in rt.groupby(["i0", "phi_y", "inertia"])}
        res["timing"]["rules"] = time.time() - t
    basis, drv = None, None
    if "nk" in models or "frbus" in models:
        # the credit impulse is sized once, in FRB/US (primary configuration), for every model
        drv = frbus_driver or P.FrbusDriver(io.ROOT, n_jobs)
    try:
        if drv is not None:
            t = time.time()
            basis = frbus_credit_basis(c, inp, drv)
            res["credit_basis_frbus"] = basis
            res["timing"]["credit_basis"] = time.time() - t
        if "nk" in models:
            t = time.time()
            tables["nk"] = nk_block(cells, dr, c, inp, basis, n_jobs)
            ver["nk"] = verdicts(tables["nk"], wcell, c, inp, "nk")
            res["timing"]["nk"] = time.time() - t
        if "frbus" in models:
            t = time.time()
            tables["frbus"] = frbus_block(cells, dr, c, inp, basis, n_jobs, drv)
            ver["frbus"] = verdicts(tables["frbus"], wcell, c, inp, "frbus")
            res["timing"]["frbus"] = time.time() - t
        t = time.time()
        sens = sensitivity_block(cells, central_draw(h1, jst, inp), c, inp, basis, models,
                                 n_jobs, drv)
        res["sensitivity"] = {k: sensitivity_summary(v, c, inp) for k, v in sens.items()}
        if inp.get("dfa_equity_shares"):
            gr = c["wealth"]["dimaggio_gradient"]
            bounds = {}
            for name, part in (("next40_all_p50_70", [["p50_70", 1.0]]),
                               ("next40_all_p70_90", [["p70_90", 1.0]])):
                g2 = {**gr, "dfa_map": {**gr["dfa_map"], "Next40": part}}
                bounds[name] = S.dimaggio_mpc(inp["dfa_equity_shares"], g2)
            res["dimaggio_gradient"] = {
                "mpc": S.dimaggio_mpc(inp["dfa_equity_shares"], gr),
                "group_mpcs": S.dimaggio_group_mpcs(gr), "bounds_next40_split": bounds,
                "equity_shares": inp["dfa_equity_shares"]}
        tables.update({f"sens_{k}": v for k, v in sens.items()})
        res["timing"]["sensitivity"] = time.time() - t
    finally:
        if drv is not None and frbus_driver is None:
            drv.close()
    res["verdicts"] = ver
    common = {}
    h4m = c["decision"].get("h4_verdict_models", c["decision"]["models"])
    for h in ("H2_tools0", "H2_tools3", "H3_Q", "H4a", "H4b"):
        fams = [m for m in ver if not h.startswith("H4") or m in h4m]
        common[h] = P.common_verdict({m: ver[m].get(h, {}).get("verdict", "not applicable")
                                      for m in fams})
    res["common"] = common
    res["per_cell"] = {m: tab.groupby("cell").median(numeric_only=True).reset_index()
                       .to_dict("records") for m, tab in tables.items()}
    res["timing"]["total"] = time.time() - t0
    res["_tables"] = tables
    return res
