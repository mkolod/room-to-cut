"""The paper shock measurement (src/roomtocut/measure/shock.py): recovery of planted import
shares and of H1 quantities on synthetic series (preregistration section 11, checks 3 and 4)."""
import numpy as np
import pandas as pd
import pytest

from roomtocut.analysis import dryrun as D
from roomtocut.measure import shock as S


@pytest.fixture(scope="module")
def c():
    return D.cfg()


def test_import_netting_recovers_planted_shares(c):
    r = D.check3_imports(c)
    assert r["pass"], r


def test_h1_arithmetic(c):
    r = D.check4_h1(c)
    assert r["pass"], r


def test_io_carry_forward_and_before_first(c):
    io_t = D.synthetic_io({1997: 0.3, 1998: 0.4}, 0.5)
    q = pd.period_range("1995Q1", "2001Q4", freq="Q")
    cio = {**c["imports"]["io"], "combine": "summary"}
    m = S.mu_io(io_t, cio, q)
    assert m.loc["1995Q3"] == pytest.approx(0.3)
    assert m.loc["1998Q2"] == pytest.approx(0.4)
    assert m.loc["2001Q4"] == pytest.approx(0.4)
    with pytest.raises(KeyError):
        S.mu_io(io_t, {**cio, "combine": "summary_scaled_by_2017_detail"}, q)


def test_grid_has_108_cells_with_symbols_resolved(c):
    """4 x 3 x 3 x 3 = 108 cells: the loss dimension was dropped (author decision 2026-10-26)."""
    cells = S.resolve_grid(c["grid"], 0.87, 0.5)
    assert len(cells) == 108 == S.n_cells(c["grid"])
    assert "loss" not in cells[0]
    assert {x["R"] for x in cells} == {0.25, 0.5, 0.87, 1.0}
    assert {x["d"] for x in cells} == {0.2, 0.4, 0.5}
    assert sum(x["R_label"] == "rho2001" for x in cells) == 27
    assert sum(x["d_label"] == "d2000" for x in cells) == 36
    assert len({(x["R"], x["speed"], x["d"], x["w"]) for x in cells}) == 108


def test_capex_path_shape():
    p = S.capex_path(2.0, 4, 4, 8, 30)
    np.testing.assert_allclose(p[:4], [-0.5, -1.0, -1.5, -2.0])
    np.testing.assert_allclose(p[4:8], -2.0)
    np.testing.assert_allclose(p[15], 0.0, atol=1e-12)
    assert (p[16:] == 0).all()


def test_wealth_forms():
    a = S.wealth_path(0.4, 1.5, 0.032, 4, 40, "one_time_total")
    b = S.wealth_path(0.4, 1.5, 0.032, 4, 40, "permanent_flow")
    np.testing.assert_allclose(a.sum() / 4, -100 * 0.032 * 0.4 * 1.5)
    np.testing.assert_allclose(b[-1], -100 * 0.032 * 0.4 * 1.5)


def test_trend_measure_exact_on_linear_series(c):
    r = D.check4_h1(c)
    assert r["abs_error"]["D_T"] < 1e-10 and r["abs_error"]["slope_90"] < 1e-12


def test_d2000_from_planted_real_series():
    """d2000 (decided 2026-10-25): peak = highest month of 2000, trough = lowest month from the
    peak through 2003-12; a later, deeper low (2008-09) and an earlier high (1999) are ignored."""
    m = pd.period_range("1998-01", "2010-12", freq="M")
    x = pd.Series(100.0, index=m)
    x["1999-06"] = 130.0                     # outside the 2000 peak window
    x["2000-03"], x["2000-08"] = 120.0, 125.0
    x["2001-01":"2003-12"] = 90.0
    x["2002-10"], x["2003-02"] = 70.0, 62.5
    x["2009-03"] = 40.0                      # after the trough window
    r = S.d2000_from_shiller(x, ("2000-01", "2000-12"), "2003-12")
    assert r["peak_month"] == "2000-08" and r["trough_month"] == "2003-02"
    np.testing.assert_allclose(r["value"], 1 - 62.5 / 125.0, rtol=1e-15)


def test_d2000_config_matches_the_pulled_shiller_file(c):
    """The config value is recomputed from the dated raw pull (skipped where the gitignored raw file
    is absent)."""
    from roomtocut.utils import io
    f = io.paths()["raw"] / "shiller_ie_data" / "2026-10-25" / "ie_data.xls"
    if not f.exists():
        pytest.skip("raw Shiller pull not present (python -m roomtocut.ingest.room_to_cut)")
    d = c["d2000"]
    r = S.d2000_from_shiller(S.read_shiller_monthly(f).real_price, tuple(d["peak_window"]),
                             d["trough_window_end"])
    assert (r["peak_month"], r["trough_month"]) == (d["peak"], d["trough"])
    np.testing.assert_allclose(r["value"], d["value"], rtol=1e-12)


def test_spread_path_from_drawdown(c):
    """1.4 bp of BBB spread per pp of drawdown (Collin-Dufresne, Goldstein & Martin 2001, Table
    III): a 20% drawdown over 4 quarters gives 7, 14, 21, 28 bp, then held."""
    p = S.spread_path(0.2, 4, 10, c["frbus"]["spread_pp_per_pp_drawdown"])
    np.testing.assert_allclose(p[:4], [0.07, 0.14, 0.21, 0.28], atol=1e-12)
    np.testing.assert_allclose(p[4:], 0.28, atol=1e-12)


def test_dimaggio_mpc_weights_group_mpcs_by_equity_shares(c):
    gr = c["wealth"]["dimaggio_gradient"]
    mg = S.dimaggio_group_mpcs(gr)
    np.testing.assert_allclose(mg["Bottom50"], 0.233)
    np.testing.assert_allclose(mg["Next40"], (0.068 + 0.037) / 2)
    np.testing.assert_allclose(mg["Next9"], 5 / 9 * 0.027 + 4 / 9 * 0.028)
    np.testing.assert_allclose(mg["TopPt1"], 0.028)
    sh = {"Bottom50": 0.1, "Next40": 0.2, "Next9": 0.3, "RemainingTop1": 0.2, "TopPt1": 0.2}
    m = S.dimaggio_mpc(sh, gr)
    np.testing.assert_allclose(m, sum(sh[g] * mg[g] for g in sh), rtol=1e-15)
    # all equity in one group gives that group's MPC
    np.testing.assert_allclose(S.dimaggio_mpc({**dict.fromkeys(sh, 0.0), "Bottom50": 1.0}, gr),
                               0.233)
    with pytest.raises(ValueError):
        S.dimaggio_mpc({**sh, "TopPt1": 0.5}, gr)


def test_dfa_equity_shares_on_a_synthetic_zip(tmp_path):
    import zipfile
    rows = ["Date,Category,Net worth,Corporate equities and mutual fund shares"]
    for q, vals in (("2026:Q1", (1, 2, 3, 4)), ("2026:Q2", (10, 30, 40, 20))):
        for g, v in zip(("Bottom50", "Next40", "Next9", "TopPt1"), vals):
            rows.append(f"{q},{g},0,{v}")
    f = tmp_path / "dfa.zip"
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("dfa-networth-levels.csv", "\n".join(rows) + "\n")
    sh = S.dfa_equity_shares(f, "2026:Q2")
    assert sh == pytest.approx({"Bottom50": 0.1, "Next40": 0.3, "Next9": 0.4, "TopPt1": 0.2})
    with pytest.raises(ValueError):
        S.dfa_equity_shares(f, "2020:Q1")
