"""Post-freeze (author decision 2026-11-23): d2000 from ERP Table B-95 and CPI-U NSA, and
the drawdown robustness values (src/roomtocut/measure/d2000.py). The raw-data tests are skipped
where the gitignored raw pulls are absent (python -m roomtocut.ingest.d2000)."""
import numpy as np
import pandas as pd
import pytest

from roomtocut.analysis import dryrun as Dr
from roomtocut.measure import d2000 as D
from roomtocut.utils import io

DAY = "2026-11-23"


def _raw(*p):
    f = io.paths()["raw"].joinpath(*p)
    if not f.exists():
        pytest.skip(f"raw pull not present: {f}")
    return f


@pytest.fixture(scope="module")
def cpi():
    return D.read_fred_json(_raw("fred_d2000", DAY, "CPIAUCNS.json"))


def test_drawdown_rule_on_planted_series():
    """Peak = highest real month of 2000; trough = lowest from the peak through 2003-12; a lower
    month before the peak or after 2003 is ignored."""
    idx = pd.period_range("1999-01", "2004-12", freq="M")
    nom = pd.Series(100.0, index=idx)
    nom[pd.Period("1999-06", "M")] = 10.0
    nom[pd.Period("2000-05", "M")] = 150.0
    nom[pd.Period("2002-10", "M")] = 60.0
    nom[pd.Period("2004-03", "M")] = 5.0
    r = D.drawdown(nom, pd.Series(1.0, index=idx))
    assert (r["peak_month"], r["trough_month"]) == ("2000-05", "2002-10")
    np.testing.assert_allclose(r["value"], 0.6)


def test_erp_d2000_matches_printed_endpoints_and_config(cpi):
    e = _raw("erp_b95_sp500", DAY, "ERP-2002-table95.xls").parent
    r = D.d2000_from_erp(e / "ERP-2002-table95.xls", e / "ERP-2004-table95.xls", cpi)
    assert (r["peak_month"], r["trough_month"]) == ("2000-08", "2003-02")
    assert (r["nominal_peak"], r["nominal_trough"]) == (1485.46, 837.62)
    assert (r["cpi_peak"], r["cpi_trough"]) == (172.8, 183.1)
    np.testing.assert_allclose(r["value"], 0.46784, atol=5e-6)
    c = Dr.cfg()["d2000"]                     # the frozen value (Shiller's file) is unchanged
    assert round(r["value"], 3) == round(c["value"], 3) == 0.468
    assert (c["peak"], c["trough"]) == (r["peak_month"], r["trough_month"])


def test_robustness_values(cpi):
    me = D.drawdown(D.read_sec_month_end(_raw("sec_sp500_month_end", DAY, "y92714e424b2.txt")), cpi)
    assert (me["peak_month"], me["trough_month"], round(me["value"], 3)) == ("2000-08", "2002-09", 0.487)
    assert (me["nominal_peak"], me["nominal_trough"]) == (1517.68, 815.28)
    oe = D.drawdown(D.read_fred_json(_raw("fred_d2000", DAY, "SPASTT01USM661N.json")), cpi)
    assert (oe["peak_month"], oe["trough_month"], round(oe["value"], 3)) == ("2000-08", "2003-03", 0.371)
