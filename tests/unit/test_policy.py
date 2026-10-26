"""The paper policy calculations (src/roomtocut/analysis/policy.py)."""
import numpy as np
import pandas as pd
import pytest

from roomtocut.analysis import dryrun as D
from roomtocut.analysis import policy as P


def test_rule_path_hand_computed():
    i = P.rule_path(np.array([-1.0, -2.0]), np.array([2.0, 2.0]), 1.0, 2.0, 0.5, 0.5, 4.0)
    np.testing.assert_allclose(i, [3.25, 2.625])
    i2 = P.rule_path(np.array([-4.0, -4.0, 0.0]), np.full(3, 2.0), 1.0, 2.0, 1.0, 0.0, 4.0,
                     floor=0.125)
    np.testing.assert_allclose(i2, [0.125, 0.125, 3.0])


def test_room_and_cut():
    assert P.room(3.875, 0.125) == pytest.approx(3.75)
    assert P.room(3.875, 0.125, 3.0) == pytest.approx(6.75)
    assert P.room_neutral(1.0, 2.0, 0.125) == pytest.approx(2.875)
    assert P.needed_cut(4.0, np.array([3.0, -1.0, 2.0])) == pytest.approx(5.0)


def test_spell():
    assert P.spell(np.array([1, 0.125, 0.125, 1, 0.125, 0.125, 0.125, 2]), 0.125) == (3, 4)
    assert P.spell(np.array([1.0, 2.0]), 0.125) == (0, -1)


def test_h2_decision():
    G = np.array([1.0, 2.0, -1.0, 0.5, 0.1])
    r = P.h2_decision(G, np.ones(5), 0.5, 0.8)
    assert r["P_bind"] == pytest.approx(0.8) and r["verdict"] == "bound binds in most busts"
    r = P.h2_decision(-np.ones(5), np.ones(5), 0.5, 0.8)
    assert r["verdict"] == "room suffices by a practical margin"
    r = P.h2_decision(np.array([1, -1.0]), np.ones(2), 0.5, 0.8)
    assert r["verdict"] == "inconclusive (split)"


def test_band_decision_and_common():
    assert P.band_decision(0.1, 0.5, 0.25, "L", "S") == "L"
    assert P.band_decision(-0.5, -0.1, 0.25, "L", "S") == "S"
    assert P.band_decision(-0.2, 0.2, 0.25, "L", "S") == "no difference of practical size"
    assert P.band_decision(-0.2, 0.4, 0.25, "L", "S") == "inconclusive"
    assert P.common_verdict({"a": "x", "b": "x", "c": "not applicable"}) == "x"
    assert P.common_verdict({"a": "x", "b": "y"}) == "inconclusive: the traditions disagree"


def test_scenario_weights_sum_to_one_and_nearest_regions():
    from roomtocut.measure import shock as S
    c = D.cfg()
    cells = S.resolve_grid(c["grid"], 0.87, 0.5)
    w = P.scenario_weights(cells, {"draws": pd.DataFrame({"R": [0.3] * 10})})
    assert w.sum() == pytest.approx(1.0)
    # all mass in R = 0.25 cells (0.3 < midpoint 0.375), spread equally over the other dimensions
    assert w[[x["cell"] for x in cells if x["R"] == 0.25]].sum() == pytest.approx(1.0)
    assert np.allclose(w[:27], 1 / 27)


def test_fiscal_paths():
    np.testing.assert_allclose(P.fiscal_path(1.0, 8, 1, 12), [0] + [1] * 8 + [0] * 3)
    np.testing.assert_allclose(P.fiscal_path(1.0, 8, 1, 12, "half"), [0] + [0.5] * 8 + [0] * 3)
    np.testing.assert_allclose(P.fiscal_path(2.0, 8, 1, 12, "withdrawn_after_4"),
                               [0] + [2] * 4 + [0] * 7)
    r = P.fiscal_rules(-16.0, 1.0, 8, [0.8, 2.0])
    assert r[1]["share_filled"] == pytest.approx(1.0)
    assert r[0]["stimulus_needed_pp"] == pytest.approx(2.5)


def test_exante_addfactors_reproduce_target():
    """Simulating the ebfi and egfe equations forward with every other variable at baseline, the
    ex-ante add-factors move the log level by exactly the target."""
    c = {"y_ebfi_1": 0.07, "y_ebfi_2": 0.5, "y_ebfi_3": 0.3, "y_ebfi_5": 0.38,
         "y_egfe_2": -0.05, "y_egfe_3": 0.2, "y_egfe_4": 0.1}
    e = np.sin(np.arange(20)) * 0.01
    a = P.exante_ebfi(e, c)
    x = np.zeros(23)
    for t in range(3, 23):
        own = -c["y_ebfi_1"] * x[t - 1] + c["y_ebfi_2"] * (x[t - 1] - x[t - 2]) + \
            c["y_ebfi_3"] * (x[t - 2] - x[t - 3])
        x[t] = x[t - 1] + a[t - 3] + (1 - c["y_ebfi_5"]) * own
    np.testing.assert_allclose(x[3:], e, atol=1e-14)
    a = P.exante_egfe(e, c)
    x = np.zeros(23)
    for t in range(3, 23):
        own = c["y_egfe_2"] * x[t - 1] + c["y_egfe_3"] * (x[t - 1] - x[t - 2]) + \
            c["y_egfe_4"] * (x[t - 2] - x[t - 3])
        x[t] = x[t - 1] + a[t - 3] + own
    np.testing.assert_allclose(x[3:], e, atol=1e-14)
    tp = np.r_[np.zeros(2), np.full(5, 0.73)]
    a = P.exante_ar1(tp, 0.92)
    x = np.zeros(len(tp))
    for t in range(len(tp)):
        x[t] = (0.92 * x[t - 1] if t else 0) + a[t]
    np.testing.assert_allclose(x, tp, atol=1e-14)


def test_band_recovers_quantiles():
    r = D.check8_bands()
    assert r["pass"], r


def test_credit_basis_fit_exact_when_square():
    rng = np.random.default_rng(0)
    M = np.eye(5) + 0.1 * rng.normal(size=(5, 5))
    a = np.arange(1.0, 6.0)
    np.testing.assert_allclose(P.credit_basis_fit(M, M @ a), a)


def test_run_specs_cover_sections_5_to_7():
    from roomtocut.analysis import analysis as A
    sp = A.run_specs(D.cfg())
    assert {"nobound", "bound", "tools", "h4a_0", "h4a_0.5", "h4a_1", "fisc_1", "fisc_2",
            "h4b_35_full", "h4b_73_half", "h4b_73_withdrawn_after_4"} == set(sp)
    assert sp["nobound"]["floor"] is None and sp["tools"]["floor"] == -3.0


def test_c_is_net_of_the_no_shock_path():
    """C = C_gross - C_noshock (decided 2026-10-25); gross and C_noshock reported."""
    from roomtocut.analysis import analysis as A
    c = D.cfg()
    nq = 12
    z = np.zeros(nq)
    runs = {"noshock": {"i": np.linspace(3.875, 3.0, nq)},
            "nobound": {"i": np.linspace(3.875, 1.0, nq), "gap": z, "u_gap": z},
            "bound": {"i": np.linspace(3.875, 1.0, nq), "gap": z, "u_gap": z}}
    row = A.summarise((0, 0), runs, c, {"policy": {"i0": 3.875}})
    assert row["C_gross"] == pytest.approx(2.875) and row["C_noshock"] == pytest.approx(0.875)
    assert row["C"] == pytest.approx(2.0)


def test_sensitivity_settings_cover_the_decisions():
    from roomtocut.analysis import analysis as A
    c = D.cfg()
    st = {s["name"]: s for s in A.sensitivity_settings(c)}
    assert set(st) == {"taylor_var", "inertial_mce", "wealth_permanent_flow", "nk_no_smoothing",
                       "okun_0.5", "gain_const_0.02", "gain_const_0.145"}
    assert st["wealth_permanent_flow"]["cfg"]["wealth"]["response_form"] == "permanent_flow"
    assert c["wealth"]["response_form"] == "one_time_total"
    assert st["okun_0.5"]["cfg"]["nk"]["okun"] == -0.5 and c["nk"]["okun"] == -0.41
    shares = {"Bottom50": 0.1, "Next40": 0.2, "Next9": 0.3, "RemainingTop1": 0.2, "TopPt1": 0.2}
    st2 = {s["name"]: s for s in A.sensitivity_settings(c, {"dfa_equity_shares": shares})}
    from roomtocut.measure import shock as S
    m = S.dimaggio_mpc(shares, c["wealth"]["dimaggio_gradient"])
    assert st2["dimaggio_gradient"]["cfg"]["wealth"]["mpc_primary"] == pytest.approx(m)
    assert st["nk_no_smoothing"]["cfg"]["nk"]["inertia"] == 0.0 and c["nk"]["inertia"] == 0.85
    assert st["gain_const_0.145"]["cfg"]["h4"]["learning"] == {"rule": "constant", "gain": 0.145}
    assert c["h4"]["learning"]["rule"] == "cemp"


def test_h4_verdict_carried_by_frbus_and_nk_reports_differences():
    """Author decision 2026-10-26: FRB/US carries H4; NK reports differences of cumulative losses
    and the share of undefined log ratios."""
    from roomtocut.analysis import analysis as A
    c = D.cfg()
    assert c["decision"]["h4_verdict_models"] == ["frbus"]
    n = 40
    rng = np.random.default_rng(0)
    tab = pd.DataFrame({"cell": np.arange(n) % 4, "draw": np.arange(n) // 4,
                        "C": rng.normal(3, 1, n), "h3_Q": rng.integers(0, 10, n),
                        "lr_h4a_1": np.where(np.arange(n) < 10, np.nan, 0.3),
                        "dl_h4a_1": np.linspace(-1, 1, n),
                        "lr_h4b_73_half": 0.1, "dl_h4b_73_half": 0.5,
                        "bound_cost_cum_gap": -1.0})
    w = pd.Series(0.25, index=range(4))
    inp = {"policy": {"i0": 3.875, "rstar": {"a": 1.0}}}
    nk = A.verdicts(tab, w, c, inp, "nk")
    assert nk["H4a"]["verdict"].startswith("reported only")
    assert nk["H4a"]["share_log_ratio_undefined"] == pytest.approx(0.25)
    assert nk["H4a"]["difference_band"]["lo"] < 0 < nk["H4a"]["difference_band"]["hi"]
    fr = A.verdicts(tab, w, c, inp, "frbus")
    assert fr["H4a"]["verdict"] in {"constraint worsens", "constraint eases",
                                    "no difference of practical size", "inconclusive"}
