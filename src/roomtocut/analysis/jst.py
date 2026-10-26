"""Local projections on JST R6 for the credit channel (preregistration section 9).

Specification as in Jordà, Schularick & Taylor (2015), "Leveraged bubbles", Journal of Monetary
Economics 76(S): S1-S20 (NBER WP 21486), checked against the paper before the freeze
(the internal decision log):
  - peaks: Bry-Boschan on annual real GDP per capita (a year below the previous one is a recession
    year; the peak is the last expansion year), JST p. 13;
  - bubble episodes, equity and housing alike (JST pp. 9-10): log real price more than one
    country-specific standard deviation above its country-specific HP trend (lambda = 100); a run
    of such years is an episode; it is a bubble if in some year t of the episode
    p_{t+3} - p_t < -0.15 (log points);
  - a peak carries a bubble if a bubble episode overlaps its preceding expansion (JST p. 13);
  - credit (delta): bank loans/GDP, change per year over the expansion preceding the peak, above
    the country's mean of that measure over its expansions (JST pp. 17, 21; JST 2013 for the
    measure);
  - equation (5), JST pp. 23-24: country fixed effects, delta, equity x high, equity x low,
    housing x high, housing x low, and controls at the peak and one lag (real GDP per capita
    growth, real investment per capita growth, CPI inflation, short rate, long rate, current
    account/GDP); here plus one augmentation lag (Montiel Olea & Plagborg-Moller 2021).

Inference: country-clustered CR1 with fixest small-sample factors (FE nested in the cluster are not
counted), wild cluster bootstrap (restricted, Rademacher, p-values; unrestricted bootstrap-t,
intervals), peak-year clustering and Driscoll-Kraay on the panel version as checks, and the joint
clustered covariance of the high and low paths for the Monte Carlo. Numpy, validated against
pyfixest in tests/estimators/test_jst.py and R fixest in tests/crosscheck/test_fixest.py.
"""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd

# --- peaks, episodes, credit -------------------------------------------------------------------


def bb_peaks(panel: pd.DataFrame, var: str = "y") -> pd.DataFrame:
    """Annual Bry-Boschan peaks (JST p. 13): t is a peak if y_t >= y_{t-1} and y_{t+1} < y_t.
    Returns country, year, prev_trough (the last trough before the peak, or the first year)."""
    rows = []
    for c, g in panel.sort_values("year").groupby("country", sort=True):
        y = g[var].to_numpy(float)
        yr = g.year.to_numpy()
        trough = yr[0]
        for t in range(1, len(y) - 1):
            if y[t] < y[t - 1] and y[t + 1] >= y[t]:
                trough = yr[t]
            if y[t] >= y[t - 1] and y[t + 1] < y[t]:
                rows.append({"country": c, "year": int(yr[t]), "prev_trough": int(trough)})
    return pd.DataFrame(rows, columns=["country", "year", "prev_trough"])


def hp_trend(x: np.ndarray, lam: float) -> np.ndarray:
    """Hodrick-Prescott trend, two-sided (statsmodels); JST do not state one- or two-sided."""
    from statsmodels.tsa.filters.hp_filter import hpfilter
    return np.asarray(hpfilter(np.asarray(x, dtype=float), lamb=lam)[1])


def price_runs(years: np.ndarray, logp: np.ndarray) -> list[tuple[int, int]]:
    """Maximal runs of consecutive calendar years with an observed price, as (first, last)
    positions in the year-sorted arrays."""
    years, lp = np.asarray(years), np.asarray(logp, float)
    runs, i, n = [], 0, len(lp)
    while i < n:
        if np.isnan(lp[i]):
            i += 1
            continue
        j = i
        while j + 1 < n and not np.isnan(lp[j + 1]) and years[j + 1] == years[j] + 1:
            j += 1
        runs.append((i, j))
        i = j + 1
    return runs


def code_episodes(years: np.ndarray, logp: np.ndarray, ep: dict) -> pd.DataFrame:
    """Bubble episodes of one country and one asset (JST pp. 9-10).

    Each contiguous run of observed prices is detrended on its own and never across a gap (author
    decision 2026-10-26, after tag v1 and before tag v2): z = log real price - HP trend of the run
    (lambda = ep["hp_lambda"]). Runs shorter than ep["min_run_years"] (10) are not coded: their
    years get no bubble coding. Elevated years: z > k sd(z), k = ep["overvaluation_sd"], sd over
    the country's coded runs (JST's country-specific sd); an episode is a maximal run of elevated
    years within a price run; it is a bubble if some year t in it has p_{t+w} - p_t < -c (log
    points, t + w inside the price run), w = correction_window_years (3), c = correction_log
    (0.15), as in JST. drawdown (for d-bar, E15): 1 - exp(min p over [peak year, end + w], inside
    the price run, - max p in the episode). A series with no observed price gives no episode.
    The result's attrs hold the counts of coded and uncoded runs and of uncoded years."""
    o = np.argsort(years)
    years, lp = np.asarray(years)[o], np.asarray(logp, float)[o]
    cols = ["start", "end", "peak_year", "drawdown"]
    runs = price_runs(years, lp)
    m = int(ep["min_run_years"])
    coded = [r for r in runs if r[1] - r[0] + 1 >= m]
    short = [r for r in runs if r[1] - r[0] + 1 < m]
    info = {"runs_coded": len(coded), "runs_not_coded": len(short),
            "years_not_coded": int(sum(b - a + 1 for a, b in short))}
    z = np.full(len(lp), np.nan)
    for a, b in coded:
        z[a:b + 1] = lp[a:b + 1] - hp_trend(lp[a:b + 1], ep["hp_lambda"])
    out = []
    if np.count_nonzero(~np.isnan(z)) >= 2:
        sd = np.nanstd(z, ddof=1)
        elev = z > ep["overvaluation_sd"] * sd
        w = int(ep["correction_window_years"])
        cut = float(ep["correction_log"])
        for a, b in coded:
            i = a
            while i <= b:
                if not elev[i]:
                    i += 1
                    continue
                j = i
                while j + 1 <= b and elev[j + 1]:
                    j += 1
                corr = [t for t in range(i, j + 1) if t + w <= b and lp[t + w] - lp[t] < -cut]
                if corr:
                    k = i + int(np.argmax(lp[i:j + 1]))
                    dd = 1 - np.exp(np.min(lp[k:min(b, j + w) + 1]) - lp[k])
                    out.append({"start": int(years[i]), "end": int(years[j]),
                                "peak_year": int(years[k]), "drawdown": float(dd)})
                i = j + 1
    res = pd.DataFrame(out, columns=cols)
    res.attrs.update(info)
    return res


def countries_without_prices(panel: pd.DataFrame, var: str = "logp_eq") -> dict:
    """Countries whose price series has no observation at all; they are excluded from the JST
    panel (author decision 2026-10-26, after tag v1 and before tag v2: in R6, Canada and Ireland
    have no equity price data)."""
    has = panel.groupby("country")[var].apply(lambda s: bool(s.notna().any()))
    return {c: f"no {var} observations" for c in has.index[~has.to_numpy()]}


def credit_delta(peaks: pd.DataFrame, panel: pd.DataFrame, var: str = "loans_gdp") -> pd.Series:
    """delta = 1 if the change per year of bank loans/GDP over the expansion preceding the peak
    (prev_trough to peak) exceeds the country's mean of that measure over its expansions."""
    p = panel.set_index(["country", "year"])[var]
    g = []
    for r in peaks.itertuples(index=False):
        a, b = p.get((r.country, r.prev_trough), np.nan), p.get((r.country, r.year), np.nan)
        g.append((b - a) / max(r.year - r.prev_trough, 1))
    pk = peaks.assign(cg=g)
    dev = pk.cg - pk.groupby("country").cg.transform("mean")
    return (dev > 0).astype(int).rename("delta")


def peak_indicators(peaks: pd.DataFrame, episodes: dict[str, pd.DataFrame],
                    delta: pd.Series) -> pd.DataFrame:
    """For each peak: delta and, per asset a in episodes (country, start, end), the bubble dummy
    d^a = 1 if a bubble episode overlaps the preceding expansion [prev_trough + 1, peak]; then the
    four treatment dummies eq_hi = d^eq delta, eq_lo = d^eq (1 - delta), hp_hi, hp_lo."""
    out = peaks[["country", "year"]].copy()
    out["delta"] = delta.to_numpy()
    for a, e in episodes.items():
        d = []
        for r in peaks.itertuples(index=False):
            ee = e[(e.country == r.country) & (e.start <= r.year) & (e.end >= r.prev_trough + 1)]
            d.append(int(len(ee) > 0))
        out[f"d_{a}"] = d
        out[f"{a}_hi"] = out[f"d_{a}"] * out.delta
        out[f"{a}_lo"] = out[f"d_{a}"] * (1 - out.delta)
    return out


# --- design ------------------------------------------------------------------------------------

def in_periods(t0: int, t1: int, periods: list[list[int]]) -> bool:
    return any(a <= t0 and t1 <= b for a, b in periods)


def lp_frame(panel: pd.DataFrame, ind: pd.DataFrame, h: int, lp: dict,
             periods: list[list[int]], all_years: bool = False) -> pd.DataFrame:
    """Rows for horizon h: dy = y_{t+h} - y_t; controls x_{t-l} for l in lp["control_lags"] plus
    the augmentation lag; rows kept only if [t - max lag, t + h] lies inside one included period
    (JST: 1870-1909, 1920-1935, 1948-; 5-year windows around the world wars excluded).
    all_years=True: every country-year (the panel version), with a peak dummy."""
    lags = list(lp["control_lags"]) + [max(lp["control_lags"]) + lp["lag_augmentation"]]
    out = []
    for c, g in panel.groupby("country", sort=True):
        g = g.set_index("year").sort_index()
        f = pd.DataFrame({"country": c, "year": g.index, "dy": g.y.shift(-h) - g.y})
        f.index = g.index
        for v in lp["controls"]:
            for lag in lags:
                f[f"x_{v}_l{lag}"] = g[v].shift(lag)
        out.append(f.reset_index(drop=True))
    f = pd.concat(out, ignore_index=True)
    f = f.merge(ind.assign(peak=1), on=["country", "year"], how="left")
    tcols = [c for c in ind.columns if c not in ("country", "year")]
    f[tcols + ["peak"]] = f[tcols + ["peak"]].fillna(0)
    if not all_years:
        f = f[f.peak == 1]
    keep = [in_periods(t - max(lags), t + h, periods) for t in f.year]
    f = f[np.array(keep, dtype=bool)]
    xc = [c for c in f.columns if c.startswith("x_")]
    return f.dropna(subset=["dy", *xc]).reset_index(drop=True)


TREAT = ["delta", "eq_hi", "eq_lo", "hp_hi", "hp_lo"]


def design(f: pd.DataFrame, contrast: str | None = None, all_years: bool = False):
    """y, X, names, k. Columns: the treatment dummies (in the contrast parametrisation if asked),
    the peak dummy (panel version), controls, then a full set of country dummies (no constant).
    contrast:
      None                       eq_hi, eq_lo as estimated (gamma^Hi, gamma^Lo);
      "gamma_hi_minus_gamma_lo"  eq_hi, S = eq_hi + eq_lo: coefficient on eq_hi = gHi - gLo;
      "including_delta"          (delta - eq_hi), eq_hi, S: coefficient on eq_hi = b_delta + gHi
                                 - gLo (the high-credit equity bubble path against a low-credit
                                 one, including the credit main effect)."""
    f = f.copy()
    if contrast is None:
        tr = TREAT
    elif contrast == "gamma_hi_minus_gamma_lo":
        f["S"] = f.eq_hi + f.eq_lo
        tr = ["delta", "eq_hi", "S", "hp_hi", "hp_lo"]
    elif contrast == "including_delta":
        f["S"] = f.eq_hi + f.eq_lo
        f["delta_m"] = f.delta - f.eq_hi
        tr = ["delta_m", "eq_hi", "S", "hp_hi", "hp_lo"]
    else:
        raise ValueError(contrast)
    cols = tr + (["peak"] if all_years else []) + [c for c in f.columns if c.startswith("x_")]
    cc = pd.get_dummies(f.country, prefix="fe", dtype=float)
    X = np.column_stack([f[cols].to_numpy(float), cc.to_numpy()])
    # k for the small-sample factor when the cluster nests the country FE: the slopes plus one, as
    # fixest counts it (ssc fixef.K = "nested"), checked against pyfixest in tests/estimators
    return f.dy.to_numpy(float), X, cols + list(cc.columns), len(cols) + 1


# --- estimators --------------------------------------------------------------------------------

def ols(y: np.ndarray, X: np.ndarray):
    XtXi = np.linalg.pinv(X.T @ X)
    b = XtXi @ (X.T @ y)
    return b, y - X @ b, XtXi


def ssc(n: int, k: int, G: int) -> float:
    """fixest default small-sample factor: G/(G-1) x (n-1)/(n-k)."""
    return G / (G - 1) * (n - 1) / (n - k)


def cr1(X: np.ndarray, u: np.ndarray, XtXi: np.ndarray, groups: np.ndarray, k: int) -> np.ndarray:
    """CR1 covariance; k is the parameter count used in the small-sample factor (fixest: fixed
    effects nested in the cluster variable are not counted)."""
    _, gi = np.unique(groups, return_inverse=True)
    G = gi.max() + 1
    S = np.zeros((G, X.shape[1]))
    np.add.at(S, gi, X * u[:, None])
    return ssc(len(u), k, G) * XtXi @ (S.T @ S) @ XtXi


def _boot_t(y_star, X, XtXi, gi, G, j, c, center):
    B_ = XtXi @ (X.T @ y_star)
    U = y_star - X @ B_
    xa = X @ XtXi[j]
    S = np.zeros((G, y_star.shape[1]))
    np.add.at(S, gi, xa[:, None] * U)
    return (B_[j] - center) / np.sqrt(c * (S ** 2).sum(axis=0))


def rademacher(G: int, reps: int, rng) -> np.ndarray:
    """G x B Rademacher weights; full enumeration when 2^G <= reps (as wildboottest)."""
    if 2 ** G <= reps:
        return np.array(list(itertools.product([-1.0, 1.0], repeat=G))).T
    return rng.choice([-1.0, 1.0], size=(G, reps))


def wild_test(y, X, groups, j, k, reps, rng, h0: float = 0.0) -> dict:
    """Restricted wild cluster bootstrap (WCR, Rademacher) p-value for beta_j = h0, symmetric:
    share of |t*| >= |t| (Cameron, Gelbach & Miller 2008; MacKinnon & Webb 2017)."""
    _, gi = np.unique(groups, return_inverse=True)
    G = gi.max() + 1
    c = ssc(len(y), k, G)
    b, u, XtXi = ols(y, X)
    t = (b[j] - h0) / np.sqrt(cr1(X, u, XtXi, groups, k)[j, j])
    keep = [i for i in range(X.shape[1]) if i != j]
    Xr = X[:, keep]
    br, ur, _ = ols(y - h0 * X[:, j], Xr)
    fit_r = Xr @ br + h0 * X[:, j]
    W = rademacher(G, reps, rng)
    tb = _boot_t(fit_r[:, None] + ur[:, None] * W[gi], X, XtXi, gi, G, j, c, h0)
    return {"t": float(t), "p": float(np.mean(np.abs(tb) >= abs(t) - 1e-12)), "reps": W.shape[1]}


def wild_ci(y, X, groups, j, k, reps, rng, level: float = 0.90) -> tuple[float, float]:
    """Unrestricted wild cluster bootstrap-t interval (WCU, Rademacher, symmetric):
    b_j -/+ q_level(|t*|) se_j, t* = (b*_j - b_j) / se*_j."""
    _, gi = np.unique(groups, return_inverse=True)
    G = gi.max() + 1
    c = ssc(len(y), k, G)
    b, u, XtXi = ols(y, X)
    se = np.sqrt(cr1(X, u, XtXi, groups, k)[j, j])
    W = rademacher(G, reps, rng)
    tb = _boot_t((X @ b)[:, None] + u[:, None] * W[gi], X, XtXi, gi, G, j, c, b[j])
    qv = np.quantile(np.abs(tb), level)
    return float(b[j] - qv * se), float(b[j] + qv * se)


def high_low_rows(names: list[str], contrast: str) -> tuple[np.ndarray, np.ndarray]:
    """Linear maps from the coefficient vector (estimated form) to the high and low paths used in
    the credit term: gamma_hi_minus_gamma_lo -> high = gHi, low = gLo; including_delta ->
    high = b_delta + gHi, low = gLo."""
    hi, lo = np.zeros(len(names)), np.zeros(len(names))
    hi[names.index("eq_hi")] = 1
    lo[names.index("eq_lo")] = 1
    if contrast == "including_delta":
        hi[names.index("delta")] = 1
    return hi, lo


def secondary_contrast(con: str) -> str | None:
    """The contrast reported beside the primary one (author decision 2026-10-25: primary
    (delta + gHi) - gLo, secondary gHi - gLo)."""
    return {"including_delta": "gamma_hi_minus_gamma_lo",
            "gamma_hi_minus_gamma_lo": "including_delta"}.get(con)


def lp_estimate(panel: pd.DataFrame, ind: pd.DataFrame, cfg_jst: dict, rng=None,
                reps: int | None = None, checks: bool = True, level: float = 0.90,
                horizons=None) -> dict:
    """Every horizon: gamma^Hi, gamma^Lo, the high and low paths, the contrast (config
    jst.lp.contrast; primary (delta + gHi) - gLo) with its country-CR1 SE from the full covariance
    (c'Vc, equal to the SE of the reparametrised coefficient), WCR p-value with the null imposed on
    the combination and WCU interval; the secondary contrast; the checks (peak-year CR1,
    Driscoll-Kraay on the panel version); and the joint clustered covariance of the (high_h,
    low_h) paths for the Monte Carlo draws."""
    rng = rng or np.random.default_rng(0)
    lp = cfg_jst["lp"]
    con = lp["contrast"]
    periods = cfg_jst["included_periods"]
    reps = reps or cfg_jst["inference"]["wild_bootstrap"]["reps"]
    res, scores = {}, []
    for h in horizons or cfg_jst["horizons"]:
        f = lp_frame(panel, ind, h, lp, periods)
        g = f.country.to_numpy()
        y, X, names, ks = design(f)
        b, u, XtXi = ols(y, X)
        V = cr1(X, u, XtXi, g, ks)
        hi, lo = high_low_rows(names, con)
        yc, Xc, namesc, _ = design(f, contrast=con)
        j = namesc.index("eq_hi")
        bc, uc, XtXic = ols(yc, Xc)
        Vc = cr1(Xc, uc, XtXic, g, ks)
        r = {"n": len(f), "G": len(np.unique(g)), "n_eq_hi": int(f.eq_hi.sum()),
             "n_eq_lo": int(f.eq_lo.sum()),
             "gamma_hi": b[names.index("eq_hi")], "gamma_lo": b[names.index("eq_lo")],
             "beta_delta": b[names.index("delta")],
             "high": float(hi @ b), "low": float(lo @ b),
             "se_high": float(np.sqrt(hi @ V @ hi)), "se_low": float(np.sqrt(lo @ V @ lo)),
             "diff": float(bc[j]), "se_diff": float(np.sqrt((hi - lo) @ V @ (hi - lo))),
             "se_diff_reparam": float(np.sqrt(Vc[j, j]))}
        r["ci_gamma_hi"] = wild_ci(y, X, g, names.index("eq_hi"), ks, reps, rng, level)
        r["ci_gamma_lo"] = wild_ci(y, X, g, names.index("eq_lo"), ks, reps, rng, level)
        r["ci_diff"] = wild_ci(yc, Xc, g, j, ks, reps, rng, level)
        # WCR on the reparametrised coefficient: the restricted model drops its column, which
        # imposes the null on the linear combination itself
        r["p_diff_wcr"] = wild_test(yc, Xc, g, j, ks, reps, rng)["p"]
        sec = secondary_contrast(con)
        if sec is not None:
            # the other contrast, reported (secondary; no test in the family)
            ys, Xs, ns, _ = design(f, contrast=sec)
            js = ns.index("eq_hi")
            bs, _, _ = ols(ys, Xs)
            hs, ls = high_low_rows(names, sec)
            r["secondary"] = {"contrast": sec, "diff": float(bs[js]),
                              "se_diff": float(np.sqrt((hs - ls) @ V @ (hs - ls))),
                              "ci": wild_ci(ys, Xs, g, js, ks, reps, rng, level),
                              "p_wcr": wild_test(ys, Xs, g, js, ks, reps, rng)["p"]}
        if checks:
            # peak-year clusters: the country FE are not nested, so they count in k
            r["se_diff_year"] = float(np.sqrt(cr1(Xc, uc, XtXic, f.year.to_numpy(),
                                                  Xc.shape[1])[j, j]))
            r["se_diff_dk"] = dk_panel(panel, ind, h, cfg_jst)
        res[h] = r
        _, gi = np.unique(g, return_inverse=True)
        Sg = np.zeros((gi.max() + 1, X.shape[1]))
        np.add.at(Sg, gi, X * u[:, None])
        infl = Sg @ XtXi.T * np.sqrt(ssc(len(y), ks, gi.max() + 1))
        scores.append(pd.DataFrame(np.column_stack([infl @ hi, infl @ lo]), index=np.unique(g),
                                   columns=[f"high_{h}", f"low_{h}"]))
    sc = pd.concat(scores, axis=1).fillna(0.0)
    mean = np.concatenate([[res[h]["high"], res[h]["low"]] for h in res])
    return {"by_h": res, "joint_mean": mean, "joint_cov": sc.to_numpy().T @ sc.to_numpy(),
            "joint_names": list(sc.columns), "contrast": con}


def ci_cover(est: dict, j_name: str, truth: float) -> bool:
    lo, hi = est[j_name]
    return lo <= truth <= hi


def dk_panel(panel: pd.DataFrame, ind: pd.DataFrame, h: int, cfg_jst: dict) -> float:
    """Driscoll-Kraay SE of the contrast on the country-year panel version (every year, a peak
    dummy, country FE), pyfixest vcov="DK" with the configured lag."""
    import pyfixest as pf
    lp = cfg_jst["lp"]
    f = lp_frame(panel, ind, h, lp, cfg_jst["included_periods"], all_years=True)
    f = f.assign(S=f.eq_hi + f.eq_lo)
    if lp["contrast"] == "including_delta":
        f = f.assign(delta_m=f.delta - f.eq_hi)
        tr = ["delta_m", "eq_hi", "S", "hp_hi", "hp_lo"]
    else:
        tr = ["delta", "eq_hi", "S", "hp_hi", "hp_lo"]
    xc = [c for c in f.columns if c.startswith("x_")]
    f["cid"] = pd.factorize(f.country)[0]
    fit = pf.feols("dy ~ " + " + ".join(tr + ["peak"] + xc) + " | cid", data=f, vcov="DK",
                   vcov_kwargs={"lag": cfg_jst["inference"]["dk_lags"], "time_id": "year",
                                "panel_id": "cid"})
    return float(fit.se()["eq_hi"])


def draw_paths(est: dict, n: int, rng) -> tuple[np.ndarray, np.ndarray]:
    """Monte Carlo draws of (high_h, low_h), h = 1..H, from N(mean, joint clustered covariance)
    (section 10). Returns two arrays n x H."""
    z = rng.multivariate_normal(est["joint_mean"], est["joint_cov"], size=n,
                                check_valid="ignore", method="eigh")
    return z[:, 0::2], z[:, 1::2]


def mean_drawdown(episodes: pd.DataFrame) -> float:
    """d-bar_JST: the average peak-to-trough real equity fall over the equity bubble episodes (E15)."""
    return float(episodes.drawdown.mean())
