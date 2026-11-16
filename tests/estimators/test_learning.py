"""The paper H4a learning rule (author decision 2026-10-25): the endogenous gain-switching rule of
Carvalho, Eusepi, Moench & Preston (2023) on simulated paths. The switch triggers when the belief
gap leaves the threshold; the gain then stays at the constant gain while the gap is outside and
decreases (1/(k + 1)) once it is back inside. The NK and FRB/US implementations reproduce the
reference gain law on their own solved paths."""
import numpy as np
import pytest

from roomtocut.analysis import dryrun as D
from roomtocut.analysis import policy as P
from roomtocut.measure import shock as S
from roomtocut.utils import io


@pytest.fixture(scope="module")
def learn():
    return D.cfg()["h4"]["learning"]


def test_threshold_from_published_parameters(learn):
    # 4 x 0.029 x sqrt(0.084^2 + 0.359^2) / ((1 - 0.128)(1 - 0.891)) = 0.44997
    s_eta = np.sqrt(0.084 ** 2 + 0.359 ** 2)
    np.testing.assert_allclose(P.cemp_threshold(learn),
                               4 * 0.029 * s_eta / (0.872 * 0.109), rtol=1e-12)
    assert 0.3 < P.cemp_threshold(learn) < 0.8     # CEMP text: 0.3-0.8% in annual terms


def test_gain_law_regimes():
    gbar, thr = 0.145, 0.45
    ell = np.array([0.0, 0.1, 0.2, 0.6, 0.7, 0.5, 0.3, 0.2, 0.1, 0.0])   # ell[0] = ell_{-1}
    g = P.cemp_gain_path(ell, gbar, thr, g0=gbar)
    # inside: decreasing gain 1/(k + 1) from k0 = 1/gbar
    np.testing.assert_allclose(g[:3], [1 / (1 / gbar + 1), 1 / (1 / gbar + 2),
                                       1 / (1 / gbar + 3)], rtol=1e-12)
    # |ell_2| = 0.6 > thr switches g_3 to the constant gain; it stays there while outside
    np.testing.assert_allclose(g[3:6], gbar, rtol=1e-12)
    # back inside (ell_5 = 0.3): decreasing again, restarting from the constant gain
    np.testing.assert_allclose(g[6:], [1 / (1 / gbar + k) for k in range(1, 4)], rtol=1e-12)
    assert np.all(np.diff(g[6:]) < 0) and np.all(np.diff(g[:3]) < 0)


def test_gain_switches_on_negative_gap_and_never_exceeds_constant_gain():
    rng = np.random.default_rng(0)
    ell = np.cumsum(rng.normal(0, 0.2, 400))
    g = P.cemp_gain_path(ell, 0.145, 0.45, 0.145)
    out = np.abs(ell[:-1]) > 0.45
    np.testing.assert_allclose(g[out], 0.145)
    assert np.all(g[~out] < 0.145) and np.all(g > 0)


def test_learning_pars():
    assert P.learning_pars(None)["learn"] == 0.0
    c = P.learning_pars({"rule": "constant", "gain": 0.02})
    assert c["cemp"] == 0.0 and c["gconst"] == 0.02 and c["g0"] == 0.02
    with pytest.raises(ValueError):
        P.learning_pars({"rule": "other"})


@pytest.mark.parametrize("ell0", [0.0, 1.0])
def test_nk_implements_the_gain_law(learn, ell0):
    pytest.importorskip("econpizza", reason="optional nk extra (econpizza) not installed")
    m = P.NKModel(D.cfg()["nk"], 60)
    r = m.solve(d=S.capex_path(1.0, 8, 4, 8, 60), lb=-1.0, ell0=ell0, learn=learn)
    thr = P.cemp_threshold(learn)
    g = P.cemp_gain_path(np.concatenate([[ell0], r["ell"]]), learn["gbar"], thr, learn["gbar"])
    np.testing.assert_allclose(r["g"][:len(g)], g, atol=1e-12)
    if ell0 > thr:     # starts outside: constant gain first, then decreasing once inside
        assert r["g"][0] == pytest.approx(learn["gbar"])
        inside = int(np.argmax(np.abs(r["ell"]) <= thr))
        assert inside > 0 and np.all(np.diff(r["g"][inside + 1:inside + 10]) < 0)


@pytest.mark.skipif(not P.FrbusDriver.available(io.ROOT),
                    reason="FRB/US venv or data not installed (setup/frbus.sh)")
def test_frbus_implements_the_gain_law(learn):
    c = D.cfg()
    drv = P.FrbusDriver(io.ROOT, 1)
    try:
        coefs = drv.coeffs()
        k = P.frbus_key(c, c["frbus"]["dryrun_start"], learn=learn)
        b = drv.ask({"op": "baseline", "key": k, "vars": ["ptr", "pitarg", "rff", "xgap2"]})
        base = drv.baseline(k)
        shock = np.zeros(60)
        shock[:8] = -1.0
        j = P.frbus_job(k, base, coefs, invest_pp=shock, lag_add={"ptr": 1.0})
        j["vars"] = P.FRBUS_OUT_CEMP
        s = drv.ask(j)["sim"]
        s0 = drv.ask(P.frbus_job(k, base, coefs))["sim"]
    finally:
        drv.close()
    gap = np.asarray(s["ptr"]) - np.asarray(s["pitarg"])
    ell = np.concatenate([[b["lag"]["ptr"] + 1.0 - b["lag"]["pitarg"]], gap])
    thr = P.cemp_threshold(learn)
    g = P.cemp_gain_path(ell, learn["gbar"], thr, learn["gbar"])
    np.testing.assert_allclose(1 / np.asarray(s["cemp_k"])[:len(g)], g, atol=1e-12)
    assert 1 / s["cemp_k"][0] == pytest.approx(learn["gbar"])     # starts outside: switch
    for v in ("rff", "xgap2"):                                     # baseline reproduced
        assert np.max(np.abs(np.asarray(s0[v]) - base[v])) < 1e-6
