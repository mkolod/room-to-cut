"""The paper NK model (policy): econpizza against the analytical solutions without the bound and
against pydsge with the bound (preregistration section 11, check 6)."""
import numpy as np
import pytest

from roomtocut.analysis import dryrun as D
from roomtocut.analysis import policy as P
from roomtocut.measure import shock as S


@pytest.fixture(scope="module")
def c():
    return D.cfg()


@pytest.fixture(scope="module")
def model(c):
    # econpizza (and jax) come with the optional nk extra, which CI does not install
    pytest.importorskip("econpizza", reason="optional nk extra (econpizza) not installed")
    return P.NKModel(c["nk"], 60)


def test_kappa_gali_values(c):
    # Gali (2015) ch. 3: Theta = 1/4, lambda = 0.25 x 0.25 x 0.2575 / 0.75 ... kappa ~ 0.1717
    np.testing.assert_allclose(P.nk_kappa(c["nk"]), 0.17166666666666666, rtol=1e-9)


def test_econpizza_matches_closed_form(c, model):
    ts = c["nk"]["textbook_shock"]
    r = model.solve(shock_u=ts["size_annualised_pp"], rho_i=0.0)
    cf = P.nk_textbook_closed_form(c["nk"], ts["rho"], ts["size_annualised_pp"], 60)
    for k in ("gap", "pi", "i"):
        np.testing.assert_allclose(r[k], cf[k], atol=1e-6)


def test_econpizza_matches_stacked_linear(c, model):
    d = S.capex_path(1.5, 8, 4, 8, 60)
    tp = np.full(60, 0.35)
    r = model.solve(d=d, tp=tp, i_lag_dev=0.7)
    li = P.nk_linear(c["nk"], d, tp, i_lag_dev=0.7)
    for k in ("gap", "pi", "i"):
        np.testing.assert_allclose(r[k], li[k][:60], atol=1e-6)


def test_bound_respected_and_binds(model):
    d = S.capex_path(3.0, 4, 4, 8, 60)
    r = model.solve(d=d, lb=-1.0, i_lag_dev=0.0)
    assert r["i"].min() >= -1.0 - 1e-9
    assert P.spell(r["i"], -1.0)[0] > 0


def test_pydsge_agrees_with_bound(c, model, tmp_path):
    pytest.importorskip("pydsge", reason="optional nk extra (pydsge) not installed")
    ts = c["nk"]["textbook_shock"]
    e = model.solve(shock_u=ts["size_annualised_pp"], rho_i=0.0, lb=-2.0)
    p = P.pydsge_textbook(c["nk"], -2.0, ts["size_annualised_pp"], ts["rho"], 60, tmp_path)
    assert abs(P.spell(e["i"], -2.0)[0] - P.spell(p["i"], -2.0)[0]) <= 1
    assert abs(e["gap"].sum() - p["gap"].sum()) <= 0.05 * abs(p["gap"].sum())


def test_learning_raises_inflation_path(model):
    d = S.capex_path(1.0, 8, 4, 8, 60)
    a = model.solve(d=d, lb=-1.0)
    b = model.solve(d=d, lb=-1.0, learn={"rule": "constant", "gain": 0.05}, ell0=1.0)
    assert b["pi"][:8].mean() > a["pi"][:8].mean()


def test_spread_enters_is_curve_with_curdia_woodford_weight(c, model):
    """Author decision 2026-10-26: the spread sp enters the IS curve as w_sp sp with w_sp = 0.5
    (Curdia & Woodford): econpizza equals the stacked linear solution with the spread, and a spread
    path is equivalent to a term-premium path of half its size."""
    assert c["nk"]["spread_weight"] == 0.5
    d = S.capex_path(1.5, 8, 4, 8, 60)
    sp = S.spread_path(0.4, 8, 60, c["frbus"]["spread_pp_per_pp_drawdown"])
    r = model.solve(d=d, sp=sp, i_lag_dev=0.7)
    li = P.nk_linear(c["nk"], d, i_lag_dev=0.7, sp=sp)
    for k in ("gap", "pi", "i"):
        np.testing.assert_allclose(r[k], li[k][:60], atol=1e-6)
    r_tp = model.solve(d=d, tp=0.5 * sp, i_lag_dev=0.7)
    for k in ("gap", "pi", "i"):
        np.testing.assert_allclose(r[k], r_tp[k], atol=1e-9)
    assert r["gap"].sum() < model.solve(d=d, i_lag_dev=0.7)["gap"].sum()


def test_iteration_limit_from_config(c):
    assert c["nk"]["maxit"] == 200
