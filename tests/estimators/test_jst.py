"""The paper local projections (src/roomtocut/analysis/jst.py): the numpy OLS, CR1 and wild
cluster bootstrap against pyfixest, recovery of planted effects, episode coding and peak dating.
The Monte Carlo coverage and size checks are in the dry run (dryrun lp)."""
import numpy as np
import pandas as pd
import pyfixest as pf
import pytest

from roomtocut.analysis import dryrun as D
from roomtocut.analysis import jst as J


@pytest.fixture(scope="module")
def c():
    return D.cfg()


@pytest.fixture(scope="module")
def frame(c):
    rng = np.random.default_rng(20261025)
    panel, ind, eff = D.simulate_jst(rng, 0.5, -3.0)
    f = J.lp_frame(panel, ind, 5, c["jst"]["lp"], c["jst"]["included_periods"])
    return f, eff


def _pf(f, contrast, vcov):
    y, X, names, k = J.design(f, contrast=contrast)
    d = pd.DataFrame(X[:, :k - 1], columns=names[:k - 1]).assign(
        dy=y, country=f.country.to_numpy(), year=f.year.to_numpy())
    fit = pf.feols("dy ~ " + " + ".join(names[:k - 1]) + " | country", data=d, vcov=vcov)
    return fit, y, X, names, k


def test_cr1_country_matches_pyfixest(frame, c):
    f, _ = frame
    fit, y, X, names, k = _pf(f, "gamma_hi_minus_gamma_lo", {"CRV1": "country"})
    b, u, XtXi = J.ols(y, X)
    V = J.cr1(X, u, XtXi, f.country.to_numpy(), k)
    j = names.index("eq_hi")
    np.testing.assert_allclose(b[j], fit.coef()["eq_hi"], rtol=1e-8)
    np.testing.assert_allclose(np.sqrt(V[j, j]), fit.se()["eq_hi"], rtol=1e-6)


def test_cr1_year_matches_pyfixest(frame):
    f, _ = frame
    fit, y, X, names, _k = _pf(f, "gamma_hi_minus_gamma_lo", {"CRV1": "year"})
    _b, u, XtXi = J.ols(y, X)
    V = J.cr1(X, u, XtXi, f.year.to_numpy(), X.shape[1])
    j = names.index("eq_hi")
    np.testing.assert_allclose(np.sqrt(V[j, j]), fit.se()["eq_hi"], rtol=1e-6)


def test_contrast_parametrisation(frame):
    f, _ = frame
    y, X, names, _ = J.design(f)
    b = J.ols(y, X)[0]
    yc, Xc, nc, _ = J.design(f, contrast="gamma_hi_minus_gamma_lo")
    bc = J.ols(yc, Xc)[0]
    np.testing.assert_allclose(bc[nc.index("eq_hi")], b[names.index("eq_hi")]
                               - b[names.index("eq_lo")], atol=1e-9)
    yd, Xd, nd, _ = J.design(f, contrast="including_delta")
    bd = J.ols(yd, Xd)[0]
    np.testing.assert_allclose(bd[nd.index("eq_hi")], b[names.index("eq_hi")]
                               - b[names.index("eq_lo")] + b[names.index("delta")], atol=1e-9)


def test_primary_contrast_se_from_full_covariance_equals_reparametrised(c):
    """The primary contrast (delta + gHi) - gLo (decided 2026-10-25): its SE from the full
    clustered covariance (c'Vc) equals the SE of the reparametrised coefficient, and the secondary
    contrast gHi - gLo is reported."""
    rng = np.random.default_rng(11)
    panel, ind, _ = D.simulate_jst(rng, 0.0, -3.0)
    est = J.lp_estimate(panel, ind, c["jst"], rng=rng, reps=99, checks=False)
    assert est["contrast"] == "including_delta"
    for r in est["by_h"].values():
        np.testing.assert_allclose(r["se_diff"], r["se_diff_reparam"], rtol=1e-10)
        np.testing.assert_allclose(r["diff"], r["high"] - r["low"], atol=1e-9)
        np.testing.assert_allclose(r["diff"], r["beta_delta"] + r["gamma_hi"] - r["gamma_lo"],
                                   atol=1e-9)
        assert r["secondary"]["contrast"] == "gamma_hi_minus_gamma_lo"
        np.testing.assert_allclose(r["secondary"]["diff"], r["gamma_hi"] - r["gamma_lo"],
                                   atol=1e-9)


def test_wild_restricted_imposes_the_null_on_the_combination(frame):
    """WCR on the reparametrised coefficient equals a restricted bootstrap written directly on the
    estimated form with the linear restriction (delta + gHi - gLo = 0) imposed by restricted least
    squares: the restricted fitted values coincide, so the bootstrap samples (restricted fit plus
    sign-flipped restricted residuals) are the same."""
    f, _ = frame
    y, X, names, k = J.design(f)
    g = f.country.to_numpy()
    yc, Xc, nc, _ = J.design(f, contrast="including_delta")
    j = nc.index("eq_hi")
    # restricted fit on the estimated form: R b = 0 with R = e_delta + e_hi - e_lo
    R = np.zeros(X.shape[1])
    R[names.index("delta")], R[names.index("eq_hi")], R[names.index("eq_lo")] = 1, 1, -1
    b, _, XtXi = J.ols(y, X)
    br = b - XtXi @ R * (R @ b) / (R @ XtXi @ R)
    keep = [i for i in range(Xc.shape[1]) if i != j]
    bcr, _, _ = J.ols(yc, Xc[:, keep])
    np.testing.assert_allclose(X @ br, Xc[:, keep] @ bcr, atol=1e-8)
    assert 0 <= J.wild_test(yc, Xc, g, j, k, 199, np.random.default_rng(5))["p"] <= 1


def test_wild_restricted_matches_pyfixest_full_enumeration(frame):
    """8 clusters: 2^8 = 256 <= reps, so both enumerate every sign vector and the p-values agree
    exactly. Without FE (pyfixest's wild bootstrap takes dummies as regressors)."""
    f, _ = frame
    g8 = f[f.country < 8].reset_index(drop=True)
    y, X, names, k = J.design(g8, contrast="gamma_hi_minus_gamma_lo")
    Xs = X[:, :k - 1]
    d = pd.DataFrame(Xs, columns=names[:k - 1]).assign(dy=y, country=g8.country.to_numpy())
    fit = pf.feols("dy ~ " + " + ".join(names[:k - 1]), data=d, vcov={"CRV1": "country"})
    pr = fit.wildboottest(param="eq_hi", reps=999, cluster="country",
                          weights_type="rademacher", seed=1)
    Xc = np.column_stack([np.ones(len(y)), Xs])
    mine = J.wild_test(y, Xc, g8.country.to_numpy(), 1 + names.index("eq_hi"), Xc.shape[1], 999,
                       np.random.default_rng(0))
    assert mine["reps"] == 256
    np.testing.assert_allclose(mine["p"], float(pr["Pr(>|t|)"]), atol=1e-12)
    np.testing.assert_allclose(mine["t"], float(pr["t value"]), rtol=1e-6)


def test_wild_ci_contains_estimate_and_widens_with_level(frame):
    f, _ = frame
    y, X, names, k = J.design(f, contrast="gamma_hi_minus_gamma_lo")
    j = names.index("eq_hi")
    b = J.ols(y, X)[0][j]
    lo90, hi90 = J.wild_ci(y, X, f.country.to_numpy(), j, k, 999, np.random.default_rng(1), 0.90)
    lo95, hi95 = J.wild_ci(y, X, f.country.to_numpy(), j, k, 999, np.random.default_rng(1), 0.95)
    assert lo95 <= lo90 < b < hi90 <= hi95


def test_recovers_planted_contrast_in_a_large_panel(c):
    """60 countries: the h = 1..5 contrasts are within 3 SE of the planted -3 h / 5."""
    rng = np.random.default_rng(7)
    panel, ind, eff = D.simulate_jst(rng, 0.0, -3.0, n_c=60)
    est = J.lp_estimate(panel, ind, c["jst"], rng=rng, reps=199, checks=False)
    for h, r in est["by_h"].items():
        assert abs(r["diff"] - (-3.0 * h / 5)) < 3 * r["se_diff"]
        assert abs(r["low"] - eff["eq_lo"][h - 1]) < 3 * r["se_low"]


def test_joint_covariance_diagonal_matches_cr1(frame, c):
    rng = np.random.default_rng(3)
    panel, ind, _ = D.simulate_jst(rng, 0.0, 0.0)
    est = J.lp_estimate(panel, ind, c["jst"], rng=rng, reps=99, checks=False)
    diag = np.sqrt(np.diag(est["joint_cov"]))
    for k, h in enumerate(est["by_h"]):
        np.testing.assert_allclose(diag[2 * k], est["by_h"][h]["se_high"], rtol=1e-8)
        np.testing.assert_allclose(diag[2 * k + 1], est["by_h"][h]["se_low"], rtol=1e-8)
    bh, _bl = J.draw_paths(est, 20000, np.random.default_rng(0))
    np.testing.assert_allclose(bh.mean(0), est["joint_mean"][0::2], atol=0.1)


def test_dk_runs_on_panel_version(c):
    rng = np.random.default_rng(4)
    panel, ind, _ = D.simulate_jst(rng, 0.5, 0.0)
    se = J.dk_panel(panel, ind, 5, c["jst"])
    assert np.isfinite(se) and se > 0


def test_episode_coding_finds_planted_peaks(c):
    r = D.check2_episodes(c)
    assert r["found"] == r["planted"]
    assert r["pass"]


def test_bb_peaks():
    p = pd.DataFrame({"country": 0, "year": range(10), "y": [0, 1, 2, 1, 2, 3, 4, 3, 3, 5]})
    pk = J.bb_peaks(p)
    assert pk.year.tolist() == [2, 6]
    assert pk.prev_trough.tolist() == [0, 3]


# --- price runs, gaps and excluded countries (author decision 2026-10-26, before tag v2) --------

def _planted(n, starts, rng):
    """A gently trending log real price with strong planted bubbles (run-up of 0.6, fall of 0.5
    within three years) at the given positions; returns the series and the planted peak positions."""
    lp = 0.015 * np.arange(n) + rng.normal(0, 0.01, n)
    for s0 in starts:
        lp[s0:s0 + 4] += np.array([0.15, 0.30, 0.45, 0.60])
        lp[s0 + 4:s0 + 7] += np.array([0.40, 0.20, 0.10])
    return lp, [s0 + 3 for s0 in starts]


def test_all_missing_series_gives_no_episodes(c):
    e = J.code_episodes(np.arange(1870, 2021), np.full(151, np.nan), c["jst"]["episodes"])
    assert e.empty and e.attrs == {"runs_coded": 0, "runs_not_coded": 0, "years_not_coded": 0}


def test_level_jump_across_a_gap_codes_as_two_separate_segments(c):
    ep = c["jst"]["episodes"]
    rng = np.random.default_rng(3)
    yrs = np.arange(1870, 2020)
    a, pa = _planted(70, [20, 45], rng)
    b, pb = _planted(75, [25, 50], rng)
    gap = np.full(5, np.nan)
    flat = np.r_[a, gap, b]
    jump = np.r_[a, gap, b + 3.0]                 # planted level jump across the gap
    e_flat = J.code_episodes(yrs, flat, ep)
    e_jump = J.code_episodes(yrs, jump, ep)
    sep = sorted(J.code_episodes(yrs[:70], a, ep).peak_year.tolist()
                 + J.code_episodes(yrs[75:], b + 3.0, ep).peak_year.tolist())
    planted = sorted([int(yrs[p]) for p in pa] + [int(yrs[75 + p]) for p in pb])
    assert e_jump.peak_year.tolist() == sep == planted
    pd.testing.assert_frame_equal(e_jump, e_flat)
    assert e_jump.attrs["runs_coded"] == 2 and e_jump.attrs["runs_not_coded"] == 0


def test_runs_shorter_than_the_minimum_are_not_coded(c):
    ep = c["jst"]["episodes"]
    assert ep["min_run_years"] == 10
    rng = np.random.default_rng(5)
    yrs = np.arange(1870, 2020)
    long_, _ = _planted(130, [], rng)
    short, _ = _planted(9, [0], rng)              # a full planted bubble inside a 9-year run
    lp = np.r_[long_, np.full(11, np.nan), short + 2.0]
    e = J.code_episodes(yrs, lp, ep)
    assert e.empty or (e.peak_year < yrs[141]).all()
    assert (e.attrs["runs_coded"], e.attrs["runs_not_coded"], e.attrs["years_not_coded"]) == \
        (1, 1, 9)
    e10 = J.code_episodes(yrs[:10], np.r_[short, short[-1] + 0.01], ep)
    assert e10.attrs["runs_coded"] == 1


def test_country_without_equity_prices_is_excluded_from_the_jst_block(c):
    from roomtocut.analysis import analysis as A
    rng = np.random.default_rng(9)
    panel = D.simulated_inputs(rng)["jst_panel"]
    gone = sorted(panel.country.unique())[:2]
    panel.loc[panel.country.isin(gone), "logp_eq"] = np.nan
    assert J.countries_without_prices(panel) == {g: "no logp_eq observations" for g in gone}
    out = A.jst_block(panel, c, np.random.default_rng(1), reps=19)
    assert set(out["excluded_countries"]) == set(gone)
    assert not out["ind"].country.isin(gone).any()
    assert out["est"]["by_h"][5]["n"] > 0
