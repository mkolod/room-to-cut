"""Dry run on simulated and placeholder inputs (preregistration §11, §12).

No series named in preregistration §15 is downloaded, read or printed. Every input is simulated
(JST-shaped panels, synthetic input-output tables and trade, synthetic NIPA-like shares) or a
placeholder (i0, r*, W0/GDP). FRB/US runs on its own illustrative LONGBASE in the demo window
(2040Q1 on), never on history, and only deviations from that baseline are recorded.

Checks (pass criteria fixed in §11):
  1. local projections: bias, 90% wild-cluster-bootstrap coverage (85-95% at every h), size of the
     h = 5 contrast test (3-8%), 500 replications per design; the MDE at h = 5 (§12);
  2. episode coding on a synthetic price series with planted episodes;
  3. import netting: synthetic use/import tables (tolerance 1e-10); HS and end-use variants;
  4. H1 arithmetic: D, rho2001, D^T and the total impulse on synthetic series with known answers;
  5. FRB/US: baseline reproduced (< 1e-6), floor respected, symmetry with rffmin = -100 within 1%
     at one tenth of the unit shock (the unit-shock asymmetry is reported), bound run equal to
     the no-bound run when the bound does not bind;
  6. NK: econpizza against the analytical linear solution (1e-6); econpizza against pydsge on a
     textbook natural-rate shock with the bound (duration within one quarter, gap within 5%);
  7. rules and grid: hand-computed rule paths; [outside input] weights sum to one and leave every
     conditional result unchanged;
  8. Monte Carlo band code recovers known quantiles.
Plus run_all end to end on simulated inputs with timing, for §12.

Commands: python -m roomtocut.analysis.dryrun checks | lp [--reps 500] | lpdiag [--reps 2000] |
e2e [--draws 2]. Each pins itself to config mc.cpu_set with one thread per worker (cpu). Outputs: data/interim/dryrun/*.json; summary in
room_to_cut/analysis/dryrun/README.md (written by hand from summary.json).
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np
import pandas as pd
import yaml

from roomtocut.analysis import jst as J
from roomtocut.measure import shock as S
from roomtocut.utils import io

OUT = io.paths()["interim"] / "dryrun"
REPORT = io.ROOT / "room_to_cut" / "analysis" / "dryrun"


def cfg() -> dict:
    return yaml.safe_load((io.ROOT / "config" / "prereg.yaml").read_text())


# --- simulated JST panels (check 1) ------------------------------------------------------------

YEARS = np.arange(1870, 2021)
CONTROLS = ["gdppc_growth", "invpc_growth", "cpi_inflation", "short_rate", "long_rate", "ca_gdp"]


def planted(diff5: float, H: int = 5, contrast: str = "including_delta") -> dict:
    """Planted year-h effects (pp of GDP per capita): low-credit equity bubble gLo, credit main
    effect delta, house bubbles, and gHi set so that the tested contrast equals diff5 h / 5:
    (delta + gHi) - gLo for "including_delta" (the primary contrast, decided 2026-10-25), gHi - gLo
    for "gamma_hi_minus_gamma_lo". Effects are held after year 5."""
    h = np.arange(1, H + 1)
    lo = -0.4 * h
    delta = -0.3 * h
    hi = lo + diff5 * h / 5 - (delta if contrast == "including_delta" else 0.0)
    return {"eq_lo": lo, "eq_hi": hi, "delta": delta, "hp_hi": -1.0 * h, "hp_lo": -0.5 * h}


def simulate_jst(rng, corr: float, diff5: float, n_c: int = 18, p_eq: float = 0.4,
                 p_hp: float = 0.25, p_hi: float = 0.5, sigma: float = 1.8,
                 phi: float = 0.3, mu0: float = 2.3,
                 contrast: str = "including_delta") -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """A JST-shaped panel: 18 countries x 1870-2020; real GDP per capita growth AR(1) (phi) around
    a country mean near 2.3% (sd of shocks 1.8, so about one peak per 12 years, as in JST), shocks with cross-country correlation `corr` (common factor);
    unit-root short and long rates, persistent inflation and current account, investment growth
    tied to GDP growth. Peaks are dated (Bry-Boschan) on the path without bubble effects; at each
    peak an equity bubble (p_eq), a housing bubble (p_hp) and high credit (p_hi) are drawn
    independently; the planted effects are then added to log GDP from t + 1 on. Returns the
    panel, the peak indicators and the truth."""
    T = len(YEARS)
    eff = planted(diff5, contrast=contrast)
    f = rng.normal(size=T)
    rows, inds = [], []
    for c in range(n_c):
        mu = mu0 + rng.normal(0, 0.3)
        e = np.sqrt(corr) * f + np.sqrt(1 - corr) * rng.normal(size=T)
        g = np.empty(T)
        g[0] = mu
        for t in range(1, T):
            g[t] = mu + phi * (g[t - 1] - mu) + sigma * e[t]
        y0 = np.cumsum(g)
        pk = J.bb_peaks(pd.DataFrame({"country": c, "year": YEARS, "y": y0}))
        add = np.zeros(T)
        for r in pk.itertuples(index=False):
            t = r.year - YEARS[0]
            d_eq, d_hp, dl = rng.random() < p_eq, rng.random() < p_hp, rng.random() < p_hi
            path = dl * eff["delta"]
            if d_eq:
                path = path + (eff["eq_hi"] if dl else eff["eq_lo"])
            if d_hp:
                path = path + (eff["hp_hi"] if dl else eff["hp_lo"])
            for h in range(1, T - t):
                add[t + h] += path[min(h, 5) - 1]
            inds.append({"country": c, "year": r.year, "prev_trough": r.prev_trough,
                         "delta": int(dl), "d_eq": int(d_eq), "eq_hi": int(d_eq and dl),
                         "eq_lo": int(d_eq and not dl), "d_hp": int(d_hp),
                         "hp_hi": int(d_hp and dl), "hp_lo": int(d_hp and not dl)})
        y = y0 + add
        dy = np.concatenate([[mu], np.diff(y)])
        infl = np.zeros(T)
        ca = np.zeros(T)
        for t in range(1, T):
            infl[t] = 2 + 0.7 * (infl[t - 1] - 2) + rng.normal(0, 2)
            ca[t] = 0.9 * ca[t - 1] + rng.normal(0, 1)
        sr = 4 + np.cumsum(rng.normal(0, 0.8, T))
        rows.append(pd.DataFrame({"country": c, "year": YEARS, "y": y, "gdppc_growth": dy,
                                  "invpc_growth": 2.5 * dy + rng.normal(0, 4, T),
                                  "cpi_inflation": infl, "short_rate": sr,
                                  "long_rate": sr + 1 + np.cumsum(rng.normal(0, 0.2, T)) * 0.3,
                                  "ca_gdp": ca}))
    ind = pd.DataFrame(inds)
    return pd.concat(rows, ignore_index=True), ind.drop(columns=["prev_trough"]), eff


def jst_truth(eff: dict, contrast: str) -> dict:
    hi = eff["eq_hi"] + (eff["delta"] if contrast == "including_delta" else 0)
    return {"high": hi, "low": eff["eq_lo"], "diff": hi - eff["eq_lo"]}


def lp_rep(seed: int, corr: float, diff5: float, c: dict, reps: int) -> dict:
    """One replication of check 1: estimates, SEs, intervals and the h = 5 test."""
    rng = np.random.default_rng(seed)
    panel, ind, eff = simulate_jst(rng, corr, diff5, contrast=c["jst"]["lp"]["contrast"])
    est = J.lp_estimate(panel, ind, c["jst"], rng=rng, reps=reps, checks=False)
    tr = jst_truth(eff, c["jst"]["lp"]["contrast"])
    out = {"seed": seed, "corr": corr, "diff5": diff5}
    for h, r in est["by_h"].items():
        out[f"n_{h}"] = r["n"]
        out[f"diff_{h}"] = r["diff"]
        out[f"se_{h}"] = r["se_diff"]
        out[f"err_{h}"] = r["diff"] - tr["diff"][h - 1]
        out[f"err_high_{h}"] = r["high"] - tr["high"][h - 1]
        out[f"err_low_{h}"] = r["low"] - tr["low"][h - 1]
        lo, hi = r["ci_diff"]
        out[f"cover_{h}"] = bool(lo <= tr["diff"][h - 1] <= hi)
        out[f"p_{h}"] = r["p_diff_wcr"]
        for k, t in (("gamma_hi", eff["eq_hi"]), ("gamma_lo", eff["eq_lo"])):
            lo, hi = r[f"ci_{k}"]
            out[f"cover_{k}_{h}"] = bool(lo <= t[h - 1] <= hi)
            out[f"err_{k}_{h}"] = r[k] - t[h - 1]
    return out


def lp_mc(c: dict, reps: int = 500, n_jobs: int = 12, boot: int = 999) -> pd.DataFrame:
    """Check 1: 500 replications for each design: cross-country correlation 0 and 0.5, planted
    contrast (delta + gHi) - gLo of 0 and -3 pp at h = 5."""
    from joblib import Parallel, delayed
    designs = [(corr, d5) for corr in (0.0, 0.5) for d5 in (0.0, -3.0)]
    jobs = [(1000 * k + r, corr, d5) for k, (corr, d5) in enumerate(designs) for r in range(reps)]
    rows = Parallel(n_jobs=n_jobs)(delayed(lp_rep)(s, corr, d5, c, boot) for s, corr, d5 in jobs)
    return pd.DataFrame(rows)


def lp_diagnostic(c: dict, reps: int = 2000, n_jobs: int = 12, boot: int = 999, h: int = 1,
                  corr: float = 0.0, diff5: float = -3.0, seed0: int = 100_000) -> dict:
    """Diagnostic for the one check-1 cell below the 85% criterion (author decision 2026-10-26):
    the primary contrast at h = 1, correlation 0, planted -3 pp, with `reps` fresh replications
    (seeds from seed0, disjoint from check 1's). It does not change check 1's verdict (FAILED) or
    its method; reported as a diagnostic only. Coverage with its simulation SE sqrt(p(1-p)/n)."""
    from joblib import Parallel, delayed
    rows = Parallel(n_jobs=n_jobs)(delayed(lp_rep)(seed0 + r, corr, diff5, c, boot)
                                   for r in range(reps))
    df = pd.DataFrame(rows)
    p = float(df[f"cover_{h}"].mean())
    return {"label": "diagnostic only; check 1 stays FAILED and its method is unchanged",
            "cell": {"contrast": c["jst"]["lp"]["contrast"], "h": h, "corr": corr,
                     "diff5": diff5},
            "reps": reps, "seeds": [seed0, seed0 + reps - 1], "coverage": p,
            "sim_se": float(np.sqrt(p * (1 - p) / reps)),
            "coverage_other_h": {k: float(df[f"cover_{k}"].mean()) for k in range(1, 6)},
            "bias": float(df[f"err_{h}"].mean()),
            "bias_se": float(df[f"err_{h}"].std(ddof=1) / np.sqrt(reps))}


def lp_summary(df: pd.DataFrame, H: int = 5) -> dict:
    """Bias (and its simulation SE), coverage of the 90% WCU intervals (diff, gamma_hi, gamma_lo),
    size of the h = 5 WCR test at 5% (diff = 0 designs) and the MDE at h = 5 (80% power, 5%
    two-sided: 2.80 x the simulation sd of the estimate)."""
    out = {}
    for (corr, d5), g in df.groupby(["corr", "diff5"]):
        r = {"reps": len(g)}
        for h in range(1, H + 1):
            e = g[f"err_{h}"]
            r[f"h{h}"] = {"bias": float(e.mean()), "bias_se": float(e.std(ddof=1) / np.sqrt(len(e))),
                          "cover_diff": float(g[f"cover_{h}"].mean()),
                          "cover_gamma_hi": float(g[f"cover_gamma_hi_{h}"].mean()),
                          "cover_gamma_lo": float(g[f"cover_gamma_lo_{h}"].mean()),
                          "bias_gamma_hi": float(g[f"err_gamma_hi_{h}"].mean()),
                          "bias_gamma_lo": float(g[f"err_gamma_lo_{h}"].mean()),
                          "sd": float(g[f"diff_{h}"].std(ddof=1)),
                          "mean_se": float(g[f"se_{h}"].mean()), "n_mean": float(g[f"n_{h}"].mean())}
        r["size_h5"] = float((g[f"p_{H}"] < 0.05).mean()) if d5 == 0 else None
        r["power_h5"] = float((g[f"p_{H}"] < 0.05).mean()) if d5 != 0 else None
        r["mde_h5"] = 2.80 * r[f"h{H}"]["sd"]
        out[f"corr{corr:g}_diff{d5:g}"] = r
    cov_ok = all(0.85 <= v[f"h{h}"][k] <= 0.95 for v in out.values() for h in range(1, H + 1)
                 for k in ("cover_diff", "cover_gamma_hi", "cover_gamma_lo"))
    for (corr, d5), g in df.groupby(["corr", "diff5"]):
        for h in range(1, H + 1):
            for k in ("gamma_hi", "gamma_lo"):
                e = g[f"err_{k}_{h}"]
                out[f"corr{corr:g}_diff{d5:g}"][f"h{h}"][f"bias_se_{k}"] = float(
                    e.std(ddof=1) / np.sqrt(len(e)))
    bias_ok = all(abs(v[f"h{h}"][f"bias{s}"]) <= 3 * v[f"h{h}"][f"bias_se{s}"]
                  for v in out.values() for h in range(1, H + 1)
                  for s in ("", "_gamma_hi", "_gamma_lo"))
    size_ok = all(0.03 <= v["size_h5"] <= 0.08 for v in out.values() if v["size_h5"] is not None)
    out["pass"] = {"bias_within_3_sim_se": bias_ok, "coverage_85_95": cov_ok, "size_3_8": size_ok}
    return out


# --- synthetic H1 inputs (checks 3, 4 and e2e) --------------------------------------------------

def synthetic_nipa(rng=None, noise: float = 0.0) -> tuple[pd.DataFrame, dict]:
    """Quarterly 1985Q1-2026Q2 synthetic current-dollar series with known shares: GDP grows 1.25% a
    quarter; equipment E and software S as GDP shares with a 1995-2000 boom, a 2001-02 fall and
    a 2023- boom; true mu path; end-use imports = mu_true x computer investment (0.4 E); data
    centres from 2020Q1; W003. Returns the frame and the true mu (quarterly)."""
    q = pd.period_range("1985Q1", "2026Q2", freq="Q")
    t = np.arange(len(q))
    Y = 1000 * 1.0125 ** t
    yr = q.year + (q.quarter - 1) / 4

    def bump(x, a, b, h):
        return h * np.clip((x - a) / (b - a), 0, 1)
    e_share = (0.020 + 0.0002 * (yr - 1985) + bump(yr, 1995, 2001, 0.012) - bump(yr, 2001, 2002.5, 0.010)
               + bump(yr, 2023, 2026.5, 0.012))
    s_share = 0.008 + 0.0004 * (yr - 1985) + bump(yr, 2023, 2026.5, 0.004)
    mu = 0.30 + 0.25 * np.clip((yr - 1990) / 30, 0, 1)
    if rng is not None and noise:
        e_share = e_share * (1 + noise * rng.normal(size=len(q)))
    E, S_ = e_share * Y, s_share * Y
    comp = 0.4 * E
    df = pd.DataFrame({"E": E, "S": S_, "Y": Y, "comp_inv": comp, "enduse_imp": mu * comp,
                       "dc": np.where(q >= pd.Period("2020Q1", "Q"),
                                      Y * (0.001 + bump(yr, 2022, 2026.5, 0.002)), np.nan),
                       "w003": Y * (0.006 + bump(yr, 1996, 2000, 0.002))}, index=q)
    return df, {"mu": pd.Series(mu, index=q)}


def synthetic_io(mu_by_year: dict[int, float], detail_2017: float) -> pd.DataFrame:
    """Use and import tables (long) with known import shares in column F02E: summary commodity
    334 every year, detail commodities in 2017 with an overall share `detail_2017`; other columns
    and commodities are noise that must be ignored."""
    rows = []
    rng = np.random.default_rng(7)
    for y, m in mu_by_year.items():
        tot = 100.0 + y - 1997
        rows += [{"year": y, "table": "use", "level": "summary", "commodity": "334",
                  "user": "F02E", "value": tot},
                 {"year": y, "table": "import", "level": "summary", "commodity": "334",
                  "user": "F02E", "value": m * tot},
                 {"year": y, "table": "use", "level": "summary", "commodity": "333",
                  "user": "F02E", "value": 50.0},
                 {"year": y, "table": "import", "level": "summary", "commodity": "333",
                  "user": "F02E", "value": 40.0},
                 {"year": y, "table": "use", "level": "summary", "commodity": "334",
                  "user": "F010", "value": 70.0},
                 {"year": y, "table": "import", "level": "summary", "commodity": "334",
                  "user": "F010", "value": 69.0}]
    codes = ["334111", "334112", "334118", "334413", "334210", "334220", "334290"]
    vals = rng.uniform(5, 15, len(codes))
    for cd, v in zip(codes, vals):
        rows += [{"year": 2017, "table": "use", "level": "detail", "commodity": cd,
                  "user": "F02E", "value": v},
                 {"year": 2017, "table": "import", "level": "detail", "commodity": cd,
                  "user": "F02E", "value": detail_2017 * v}]
    rows += [{"year": 2017, "table": "use", "level": "detail", "commodity": "336111",
              "user": "F02E", "value": 9.0},
             {"year": 2017, "table": "import", "level": "detail", "commodity": "336111",
              "user": "F02E", "value": 1.0}]
    return pd.DataFrame(rows)


def synthetic_hs(nipa: pd.DataFrame, mu: pd.Series, codes: list[str]) -> pd.DataFrame:
    """Monthly HS imports from 2010-01 summing, over `codes`, to mu x E in each quarter (equal
    thirds per month, equal split over codes), plus an unrelated code."""
    rows = []
    for p in nipa.index[nipa.index >= pd.Period("2010Q1", "Q")]:
        tot = mu.loc[p] * nipa.E.loc[p]
        for mth in pd.period_range(p.asfreq("M", "s"), p.asfreq("M", "e"), freq="M"):
            for cd in codes:
                rows.append({"month": mth, "hs": cd, "value": tot / 3 / len(codes)})
            rows.append({"month": mth, "hs": "8703", "value": 999.0})
    return pd.DataFrame(rows)


def simulated_inputs(rng, nq_jst_corr: float = 0.0) -> dict:
    """Every input of run_all, simulated or placeholder (none is a real value of a section 15
    series). JST prices and loans are random walks with drift; GDP as in simulate_jst."""
    c = cfg()
    nipa, truth = synthetic_nipa()
    mu_y = {y: float(truth["mu"][truth["mu"].index.year == y].iloc[0]) for y in range(1997, 2024)}
    io_t = synthetic_io(mu_y, 0.6)
    hs = synthetic_hs(nipa, truth["mu"], c["imports"]["hs"]["codes_main"])
    panel, ind, _ = simulate_jst(rng, nq_jst_corr, -3.0)
    parts = []
    for cc, g in panel.groupby("country"):
        n = len(g)
        parts.append(g.assign(logp_eq=np.cumsum(rng.normal(0.02, 0.15, n)),
                              logp_hp=np.cumsum(rng.normal(0.01, 0.07, n)),
                              loans_gdp=np.clip(30 + np.cumsum(rng.normal(0.3, 2.0, n)), 1, None)))
    return {"nipa": nipa, "io_tables": io_t, "hs_monthly": hs,
            "jst_panel": pd.concat(parts, ignore_index=True),
            "z1": {"W0_over_Y": 1.5, "loss2000_over_Y2000": 0.4},
            "policy": {"i0": 3.875, "i0_upper": 4.0,
                       "rstar": {"hlw_one_sided": 0.8, "hlw_two_sided": 1.2}},
            "end": "2026Q2", "bench": {"cum_gap": -40.0, "cum_u_gap": 60.0},
            "frbus_start": c["frbus"]["dryrun_start"], "scenario_probs": None, "jst_ind_dryrun": ind,
            # placeholder DFA equity shares by wealth group (not DFA values; the DFA file's
            # values were not read before the freeze)
            "dfa_equity_shares": {"Bottom50": 0.02, "Next40": 0.18, "Next9": 0.40,
                                  "RemainingTop1": 0.22, "TopPt1": 0.18}}


def plain(x):
    """Numpy, pandas and tuples to plain JSON/YAML types."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items() if not str(k).startswith("_")}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, pd.DataFrame):
        return plain(x.to_dict("records"))
    if isinstance(x, (pd.Series, np.ndarray)):
        return plain(list(x))
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else float(x)
    return x


# --- checks 2-8 ----------------------------------------------------------------------------------

def check2_episodes(c: dict) -> dict:
    """A synthetic real price series (150 years, gentle trend, small noise) with three planted
    bubbles (run-up then a fall of 0.5 log points within three years) and one boom that is not
    corrected (it must not be coded); the code must find exactly the planted peaks. Also the
    link to business-cycle peaks and the credit split on a toy panel."""
    rng = np.random.default_rng(11)
    yrs = np.arange(1870, 2020)
    lp = 0.015 * np.arange(len(yrs)) + rng.normal(0, 0.01, len(yrs))
    planted_peaks = []
    for start in (30, 80, 120):
        up = np.array([0.15, 0.30, 0.45, 0.60])
        lp[start:start + 4] += up
        lp[start + 4:start + 7] += np.array([0.40, 0.20, 0.10])
        planted_peaks.append(int(yrs[start + 3]))
    lp[55:62] += np.array([0.10, 0.20, 0.30, 0.40, 0.45, 0.45, 0.45])   # boom, no correction
    lp[62:] += 0.45
    e = J.code_episodes(yrs, lp, c["jst"]["episodes"])
    found = sorted(e.peak_year.tolist())
    # linking and credit on a toy panel: two peaks, one with a bubble in its expansion
    panel = pd.DataFrame({"country": 0, "year": np.arange(1900, 1920),
                          "y": [0, 1, 2, 3, 2, 3, 4, 5, 6, 7, 8, 7, 8, 9, 10, 11, 12, 13, 14, 13],
                          "loans_gdp": np.r_[np.linspace(20, 24, 5), np.linspace(24, 40, 7),
                                             np.linspace(40, 41, 8)]})
    pk = J.bb_peaks(panel)
    eps = {"eq": pd.DataFrame({"country": [0], "start": [1908], "end": [1909]}),
           "hp": pd.DataFrame(columns=["country", "start", "end"])}
    ind = J.peak_indicators(pk, eps, J.credit_delta(pk, panel))
    toy = {"peaks": pk.year.tolist(), "d_eq": ind.d_eq.tolist(), "delta": ind.delta.tolist()}
    toy_ok = toy["peaks"] == [1903, 1910, 1918] and toy["d_eq"] == [0, 1, 0] and \
        toy["delta"] == [0, 1, 0]
    return {"planted": planted_peaks, "found": found, "toy": toy,
            "pass": found == planted_peaks and toy_ok}


def check3_imports(c: dict) -> dict:
    """Synthetic use/import tables with known shares: the IO share is recovered to 1e-10, the
    2017 scaling is exact, and the HS and end-use variants recover mu on synthetic trade."""
    from roomtocut.measure import shock as S
    nipa, tr = synthetic_nipa()
    mu = tr["mu"]
    mu_y = {y: float(mu[mu.index.year == y].iloc[0]) for y in range(1997, 2024)}
    io_t = synthetic_io(mu_y, 0.6)
    cio = dict(c["imports"]["io"])
    q = nipa.index
    err = {}
    cio["combine"] = "summary"
    m_sum = S.mu_io(io_t, cio, q)
    exp = pd.Series([mu_y[min(max(p.year, 1997), 2023)] for p in q], index=q)
    err["io_summary"] = float((m_sum - exp).abs().max())
    cio["combine"] = "summary_scaled_by_2017_detail"
    m_sc = S.mu_io(io_t, cio, q)
    err["io_scaled"] = float((m_sc - exp * 0.6 / mu_y[2017]).abs().max())
    hs = synthetic_hs(nipa, mu, c["imports"]["hs"]["codes_main"])
    m_hs = S.mu_ratio(S.hs_quarterly(hs, c["imports"]["hs"]["codes_main"]), nipa.E)
    err["hs"] = float((m_hs - mu.loc[m_hs.index]).abs().max())
    m_eu = S.mu_ratio(nipa.enduse_imp, nipa.comp_inv)
    err["enduse"] = float((m_eu - mu).abs().max())
    return {"max_abs_error": err, "pass": all(v < 1e-10 for v in err.values())}


def check4_h1(c: dict) -> dict:
    """H1 arithmetic on synthetic series with answers computed independently: D, rho2001, A90, B,
    A_AI from the generating shares; D^T on a series that is exactly linear in both trend
    windows; the impulse paths' known totals."""
    from roomtocut.measure import shock as S
    nipa, tr = synthetic_nipa()
    A = S.net_share(nipa.E, nipa.S, nipa.Y, tr["mu"])
    a = (100 * ((1 - tr["mu"]) * nipa.E + nipa.S) / nipa.Y).to_numpy()
    q = list(nipa.index.astype(str))
    ix = q.index
    a90 = a[ix("2000Q4")] - a[ix("1995Q1")]
    B = a[ix("2000Q4")] - a[ix("2001Q1"):ix("2003Q4") + 1].min()
    aai = a[ix("2026Q2")] - a[ix("2022Q4")]
    m = S.h1_measures(A, c["h1"], "2026Q2")
    exp = {"A90": a90, "B": B, "rho2001": B / a90, "A_AI": aai, "D": B / a90 * aai - B}
    err = {k: abs(m[k] - v) for k, v in exp.items()}
    # D^T: A = 2 + 0.01 t exactly in 1985-1994 and in 2012-2022 (+1 level shift), booms after
    idx = nipa.index
    t = np.arange(len(idx), dtype=float)
    At = pd.Series(2 + 0.01 * t, index=idx)
    yr = idx.year
    At[(yr >= 1995) & (yr <= 2000)] += 0.8
    At[(yr >= 2001) & (yr <= 2011)] += 0.2
    At[(yr >= 2012)] += 1.0
    At[idx >= pd.Period("2023Q1", "Q")] += 1.5
    mt = S.h1_measures(At, c["h1"], "2026Q2")
    t90 = 2 + 0.01 * (ix("2000Q4"))
    tai = 3 + 0.01 * (ix("2026Q2"))
    a90t = At.iloc[ix("2000Q4")] - t90
    aait = At.iloc[ix("2026Q2")] - tai
    Bt = At.iloc[ix("2000Q4")] - At.iloc[ix("2001Q1"):ix("2003Q4") + 1].min()
    err["D_T"] = abs(mt["D_T"] - (Bt / a90t * aait - Bt))
    err["slope_90"] = abs(mt["slope_90"] - 0.01)
    # impulse totals
    cap = S.capex_path(1.2, 8, 4, 8, 60)
    wl = S.wealth_path(0.4, 1.5, 0.032, 8, 60)
    cr = S.credit_path(1.0, 0.8, np.array([-1, -2, -3, -4, -5.0]), np.zeros(5), 60)
    err["capex_trough"] = abs(cap.min() + 1.2) + abs(cap[8 + 4 + 8 - 1])
    err["wealth_total"] = abs(wl.sum() / 4 + 100 * 0.032 * 0.4 * 1.5)
    err["credit_y5"] = abs(cr[19] + 4.0) + abs(cr[30] + 4.0) + abs(cr[3] + 0.8)
    err["total_2000_02"] = abs(S.total_2000_02(1.0, 0.032, 0.4, 1.0) - (1.0 + 1.28))
    return {"abs_error": err, "pass": all(v < 1e-10 for v in err.values())}


def check5_frbus(c: dict) -> dict:
    """FRB/US in the demo window of the illustrative baseline: (a) the baseline is reproduced with
    no shock (max |sim - base| < 1e-6); (b) with a unit placeholder demand shock (-1 pp of GDP of
    investment for 8 quarters) and rffmin = -100 the responses to +shock and -shock are symmetric
    within 1% at one tenth of the unit shock (author decision 2026-10-25; the asymmetry at the unit
    shock is reported as a property of the nonlinear model); (c) with a floor that binds, rff never falls below rffmin, and the bound run equals
    the no-bound run before the first quarter in which the no-bound rate is below the floor;
    (d) with a floor that never binds, the bound run equals the no-bound run. Responses to the unit
    shock are model properties, logged as seen."""
    from roomtocut.analysis import policy as P
    if not P.FrbusDriver.available(io.ROOT):
        return {"skipped": "FRB/US venv or data missing", "pass": None}
    drv = P.FrbusDriver(io.ROOT, 1)
    try:
        coefs = drv.coeffs()
        key = P.frbus_key(c, c["frbus"]["dryrun_start"])
        base = drv.baseline(key)
        nq = int(c["frbus"]["horizon_quarters"])
        t0 = time.time()
        s0 = drv.ask(P.frbus_job(key, base, coefs))
        t_solve = time.time() - t0
        dev0 = max(float(np.max(np.abs(np.asarray(s0["sim"][v]) - base[v])))
                   for v in ("rff", "xgap2", "lur", "picxfe"))
        shock = np.zeros(nq)
        shock[:8] = -1.0
        sm = drv.ask(P.frbus_job(key, base, coefs, invest_pp=shock))
        dm = {v: np.asarray(sm["sim"][v]) - base[v] for v in ("rff", "xgap2")}

        def asym_of(aerr):
            a = drv.ask({"op": "solve", "key": key, "rffmin": -100.0, "vars": ["rff", "xgap2"],
                         "aerr": {"ebfi_aerr": list(aerr)}})
            b = drv.ask({"op": "solve", "key": key, "rffmin": -100.0, "vars": ["rff", "xgap2"],
                         "aerr": {"ebfi_aerr": list(-np.asarray(aerr))}})
            return max(float(np.max(np.abs((np.asarray(a["sim"][v]) - base[v])
                                           + (np.asarray(b["sim"][v]) - base[v])))
                             / np.max(np.abs(np.asarray(a["sim"][v]) - base[v])))
                       for v in ("rff", "xgap2"))
        # The shock is the add-factor; +shock and -shock are equal and opposite add-factors (the
        # add-factor of the unit -1 pp of GDP impulse). Also reported: a level-symmetric impulse
        # (+-1 pp of GDP, unequal in logs) and a tenth of the unit shock.
        e_unit = P.share_to_log(shock, base["xgdpn"], base["ebfin"])
        a_unit = P.exante_ebfi(e_unit, coefs)
        asym = asym_of(a_unit)
        asym_tenth = asym_of(0.1 * a_unit)
        sp = drv.ask(P.frbus_job(key, base, coefs, invest_pp=-shock))
        dp = {v: np.asarray(sp["sim"][v]) - base[v] for v in ("rff", "xgap2")}
        asym_level = max(float(np.max(np.abs(dm[v] + dp[v])) / np.max(np.abs(dm[v])))
                         for v in dm)
        rff_nb = np.asarray(sm["sim"]["rff"])
        floor = float(rff_nb.min() + 0.5 * (rff_nb[0] - rff_nb.min()))
        sb = drv.ask(P.frbus_job(key, base, coefs, invest_pp=shock, rffmin=floor))
        rff_b = np.asarray(sb["sim"]["rff"])
        first = int(np.argmax(rff_nb < floor))
        pre = float(np.max(np.abs(rff_b[:first] - rff_nb[:first]))) if first > 0 else 0.0
        sfar = drv.ask(P.frbus_job(key, base, coefs, invest_pp=shock,
                                   rffmin=float(rff_nb.min() - 5)))
        nonbind = max(float(np.max(np.abs(np.asarray(sfar["sim"][v]) - np.asarray(sm["sim"][v]))))
                      for v in ("rff", "xgap2"))
        # H4a model and MCE timing (sensitivity runs)
        t1 = time.time()
        kl = P.frbus_key(c, c["frbus"]["dryrun_start"], learn=c["h4"]["learning"])
        bl = drv.baseline(kl)
        drv.ask(P.frbus_job(kl, bl, coefs, invest_pp=shock, lag_add={"ptr": 1.0}))
        t_learn = time.time() - t1
        mce = {}
        try:
            t2 = time.time()
            km = P.frbus_key(c, c["frbus"]["dryrun_start"], mce=c["frbus"]["expectations_sensitivity"])
            bm = drv.baseline(km)
            t3 = time.time()
            drv.ask(P.frbus_job(km, bm, coefs, invest_pp=shock))
            mce = {"setup_s": t3 - t2, "solve_s": time.time() - t3}
        except RuntimeError as e:  # reported, not fatal
            mce = {"error": str(e)[:300]}
    finally:
        drv.close()
    res = {"baseline_max_dev": dev0, "asymmetry": asym, "asymmetry_tenth_shock": asym_tenth,
           "asymmetry_level_symmetric_impulse": asym_level, "floor": floor,
           "min_rff_bound_run_minus_floor": float(rff_b.min() - floor),
           "first_binding_quarter": first, "pre_binding_max_diff": pre,
           "nonbinding_max_diff": nonbind, "solve_seconds": t_solve,
           "learning_setup_and_solve_s": t_learn, "mce": mce,
           "unit_shock_seen": {"gap_min": float(dm["xgap2"].min()),
                               "rff_dev_min": float(dm["rff"].min()),
                               "quarter_gap_min": int(np.argmin(dm["xgap2"]))}}
    # symmetry criterion at one tenth of the unit shock (author decision 2026-10-25); the
    # unit-shock asymmetry is reported as a property of the nonlinear model
    res["pass"] = bool(dev0 < 1e-6 and asym_tenth < 0.01 and rff_b.min() >= floor - 1e-9
                       and pre < 1e-9 and nonbind < 1e-9)
    return res


def check6_nk(c: dict, workdir) -> dict:
    """NK: econpizza without the bound against the analytical solutions (Gali closed form, no
    inertia, natural-rate shock; the stacked linear solution, inertial rule, a bust impulse):
    max error 1e-6. With the bound, econpizza against pydsge on the textbook natural-rate shock
    (no inertia; Gali's rule): duration within one quarter and cumulative gap within 5%."""
    from roomtocut.analysis import policy as P
    from roomtocut.measure import shock as S
    nk = c["nk"]
    m = P.NKModel(nk, 60)
    ts = nk["textbook_shock"]
    r0 = m.solve(shock_u=ts["size_annualised_pp"], rho_i=0.0)
    cf = P.nk_textbook_closed_form(nk, ts["rho"], ts["size_annualised_pp"], 60)
    e_cf = max(float(np.max(np.abs(r0[k] - cf[k]))) for k in ("gap", "pi", "i"))
    d = S.capex_path(2.0, 8, 4, 8, 60)
    r1 = m.solve(d=d, i_lag_dev=0.5)
    li = P.nk_linear(nk, d, i_lag_dev=0.5)
    e_lin = max(float(np.max(np.abs(r1[k] - li[k][:60]))) for k in ("gap", "pi", "i"))
    pw = {}
    ok_pw = True
    for size, lb in ((ts["size_annualised_pp"], -2.0), (2 * ts["size_annualised_pp"], -2.0),
                     (ts["size_annualised_pp"], -1.0)):
        e = m.solve(shock_u=size, rho_i=0.0, lb=lb)
        p = P.pydsge_textbook(nk, lb, size, ts["rho"], 60, workdir)
        qe, qp = P.spell(e["i"], lb)[0], P.spell(p["i"], lb)[0]
        ge, gp = float(np.sum(e["gap"])), float(np.sum(p["gap"]))
        rel = abs(ge - gp) / abs(gp)
        pw[f"shock{size:g}_lb{lb:g}"] = {"Q_econpizza": qe, "Q_pydsge": qp, "cum_gap_econpizza": ge,
                                         "cum_gap_pydsge": gp, "rel_gap_diff": rel}
        ok_pw &= abs(qe - qp) <= 1 and rel <= 0.05 and qe > 0
    t = time.time()
    for _ in range(5):
        m.solve(d=d, i_lag_dev=0.5, lb=-1.0)
    t_solve = (time.time() - t) / 5
    return {"max_err_closed_form": e_cf, "max_err_linear": e_lin, "pydsge": pw,
            "solve_seconds": t_solve, "pass": bool(e_cf < 1e-6 and e_lin < 1e-6 and ok_pw)}


def check7_rules_grid(c: dict) -> dict:
    """Rule paths against hand-computed values; [outside input] weights sum to one; changing the [outside input]
    probabilities leaves every per-cell (conditional) result unchanged."""
    from roomtocut.analysis import policy as P
    from roomtocut.measure import shock as S
    i = P.rule_path(np.array([-1.0, -2.0]), np.array([2.0, 2.0]), 1.0, 2.0, 0.5, 0.5, 4.0)
    hand = np.array([3.25, 2.625])
    i2 = P.rule_path(np.array([-4.0, -4.0, 0.0]), np.array([2.0, 2.0, 2.0]), 1.0, 2.0, 1.0, 0.0,
                     4.0, floor=0.125)
    hand2 = np.array([0.125, 0.125, 3.0])
    ok_rule = np.allclose(i, hand, atol=1e-12) and np.allclose(i2, hand2, atol=1e-12)
    cells = S.resolve_grid(c["grid"], 0.87, c["d2000"]["value"])
    rng = np.random.default_rng(3)
    w0 = P.scenario_weights(cells, None)
    draws1 = pd.DataFrame({"R": rng.beta(2, 2, 5000), "d": rng.uniform(0.1, 0.6, 5000)})
    draws2 = pd.DataFrame({"R": rng.beta(5, 1, 5000), "d": rng.uniform(0.3, 0.6, 5000),
                           "w": rng.choice([0, 0.5, 1], 5000)})
    w1 = P.scenario_weights(cells, {"draws": draws1})
    w2 = P.scenario_weights(cells, {"draws": draws2})
    sums = [float(w0.sum()), float(w1.sum()), float(w2.sum())]
    # conditional results do not depend on weights: per-cell C from the rules on fixed draws
    from roomtocut.analysis import analysis as A
    inp = {"policy": {"i0": 3.875, "i0_upper": 4.0, "rstar": {"a": 1.0}},
           "z1": {"W0_over_Y": 1.5}, "dbar": 0.4}
    dr = [{"draw": 0, "rho2001": 0.87, "A_AI": 1.0, "bh": -np.arange(1, 6.0), "bl": np.zeros(5),
           "rstar": 1.0}]
    tab = A.rules_block(cells, dr, c, inp, 60)["rows"]
    per_cell = tab.groupby("cell").C.median()
    tabw = tab.copy()
    v1 = A.verdicts(tab[(tab.i0 == "i0") & (tab.phi_y == 1.0) & (tab.inertia == 0.85)]
                    .reset_index(drop=True), pd.Series(w1, index=range(len(cells))), c, inp,
                    "rules")
    v2 = A.verdicts(tab[(tab.i0 == "i0") & (tab.phi_y == 1.0) & (tab.inertia == 0.85)]
                    .reset_index(drop=True), pd.Series(w2, index=range(len(cells))), c, inp,
                    "rules")
    unchanged = tab.equals(tabw) and per_cell.equals(tab.groupby("cell").C.median())
    return {"rule_paths_ok": bool(ok_rule), "weight_sums": sums,
            "P_bind_w1": v1["H2_tools0"]["P_bind"], "P_bind_w2": v2["H2_tools0"]["P_bind"],
            "conditional_unchanged": bool(unchanged),
            "pass": bool(ok_rule and all(abs(s - 1) < 1e-12 for s in sums) and unchanged)}


def check8_bands() -> dict:
    """The band code recovers known quantiles: N(1, 2^2) (equal weights, 200,000 draws), and a
    weighted two-point-free mixture where weights double half of a uniform sample."""
    from scipy import stats

    from roomtocut.analysis import policy as P
    rng = np.random.default_rng(5)
    x = rng.normal(1, 2, 200_000)
    b = P.band(x, np.ones_like(x))
    q = stats.norm(1, 2).ppf([0.05, 0.95])
    e1 = max(abs(b["lo"] - q[0]), abs(b["hi"] - q[1]))
    u = rng.uniform(0, 1, 200_000)
    w = np.where(u < 0.5, 2.0, 1.0)       # density 4/3 on [0, .5), 2/3 on [.5, 1]
    b2 = P.band(u, w)
    q2 = [0.05 * 0.75, 0.5 + (0.95 - 2 / 3) * 1.5]
    e2 = max(abs(b2["lo"] - q2[0]), abs(b2["hi"] - q2[1]))
    return {"err_normal": e1, "err_weighted": e2, "pass": bool(e1 < 0.03 and e2 < 0.005)}


def run_checks(c: dict) -> dict:
    out = {}
    for k, f in (("2_episodes", check2_episodes), ("3_imports", check3_imports),
                 ("4_h1", check4_h1), ("7_rules_grid", check7_rules_grid)):
        out[k] = f(c)
    out["8_bands"] = check8_bands()
    out["6_nk"] = check6_nk(c, OUT / "pydsge")
    out["5_frbus"] = check5_frbus(c)
    return out


def e2e(c: dict, draws: int, n_jobs: int, cells=None) -> dict:
    """run_all once on simulated inputs; timing per family and the projection to the frozen number
    of draws (section 12)."""
    from roomtocut.analysis import analysis as A
    rng = np.random.default_rng(c["seed"])
    inp = simulated_inputs(rng)
    t = time.time()
    res = A.run_all(inp, c, draws=draws, n_jobs=n_jobs, cells_subset=cells)
    res["wall_seconds"] = time.time() - t
    n = res["grid"]["n_cells"] * draws
    proj = {}
    for fam in ("nk", "frbus", "rules"):
        if fam in res["timing"]:
            per = res["timing"][fam] * n_jobs / n if fam != "rules" else res["timing"][fam] / n
            full = per * S.n_cells(c["grid"]) * c["mc"]["draws_per_cell"]
            proj[fam] = {"core_seconds_per_cell_draw": per, "core_hours_full": full / 3600,
                         "wall_hours_full_12_cores": full / 3600 / (12 if fam != "rules" else 1)}
    if "sensitivity" in res["timing"]:
        # point inputs only (every cell, one central draw), independent of the number of draws
        sc = res["timing"]["sensitivity"] * n_jobs * S.n_cells(c["grid"]) / res["grid"]["n_cells"]
        proj["sensitivity"] = {"core_hours_full": sc / 3600,
                               "wall_hours_full_12_cores": sc / 3600 / 12}
    if "credit_basis" in res["timing"]:
        proj["credit_basis"] = {"core_hours_full": res["timing"]["credit_basis"] / 3600,
                                "wall_hours_full_12_cores": res["timing"]["credit_basis"] / 3600}
    for fam, tab in res["_tables"].items():
        if fam != "rules" and "failed_runs" in tab:
            f = tab.failed_runs.fillna("").str.split(",").explode()
            res[f"{fam}_failed_runs_by_spec"] = f[f != ""].value_counts().to_dict()
            res[f"{fam}_n_pairs"] = len(tab)
    res["projection"] = proj
    res["projection_total_wall_hours_12_cores"] = sum(v["wall_hours_full_12_cores"]
                                                      for v in proj.values())
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["checks", "lp", "lpdiag", "e2e"])
    ap.add_argument("--reps", type=int, default=500)
    ap.add_argument("--draws", type=int, default=2)
    ap.add_argument("--jobs", type=int, default=12)
    args = ap.parse_args()
    from roomtocut.analysis import cpu
    c = cfg()
    # pinned to the measured fast-core set, one thread per worker (decision 2026-10-26, §12)
    pinned = cpu.pin(c)
    args.jobs = min(args.jobs, len(pinned["cores"]))
    OUT.mkdir(parents=True, exist_ok=True)
    t = time.time()
    if args.cmd == "checks":
        res = run_checks(c)
    elif args.cmd == "lp":
        df = lp_mc(c, args.reps, min(12, args.jobs))
        df.to_csv(OUT / "lp_mc.csv", index=False)
        res = lp_summary(df)
    elif args.cmd == "lpdiag":
        res = lp_diagnostic(c, args.reps, min(12, args.jobs))
    else:
        res = e2e(c, args.draws, min(12, args.jobs))
    res["seconds"] = time.time() - t
    res["pinned"] = pinned
    (OUT / f"{args.cmd}.json").write_text(json.dumps(plain(res), indent=1))
    print(json.dumps(plain({k: v for k, v in res.items() if k != "per_cell"}), indent=1)[:6000])


if __name__ == "__main__":
    main()
