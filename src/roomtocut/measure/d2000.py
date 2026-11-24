"""Post-freeze (author decision 2026-11-23, the internal decision log): d2000 from the Economic
Report of the President and BLS CPI-U, and the drawdown robustness values.

The peak/trough rule is the frozen one (roomtocut.measure.shock.d2000_from_shiller, which works
on any monthly real price series): the peak is the highest real month of calendar 2000, the trough
the lowest real month from the peak through 2003-12. The frozen module and config are not edited;
the frozen grid value (config d2000.value, computed from Shiller's file) stays as it is.
"""
from __future__ import annotations

import json
import re

import pandas as pd

from roomtocut.measure.shock import d2000_from_shiller as peak_trough_drawdown

MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "june": 6, "jun": 6, "july": 7,
          "jul": 7, "aug": 8, "sept": 9, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
PEAK_WINDOW = ("2000-01", "2000-12")
TROUGH_END = "2003-12"


def read_erp_b95_sp500(path) -> pd.Series:
    """Monthly S&P 500 (monthly average of daily closes, 1941-43 = 10) from an ERP Table B-95 xls:
    the column headed "Standard & Poor's composite index"; month rows read "2000: Jan", "    Feb",
    ... (the year carried from the last "YYYY:" label)."""
    import xlrd
    sh = xlrd.open_workbook(str(path)).sheet_by_index(0)
    col = None
    for r in range(8):
        for j, v in enumerate(sh.row_values(r)):
            if "standard & poor" in str(v).lower():
                col = j
    if col is None:
        raise ValueError(f"no S&P column in {path}")
    out, year = {}, None
    for r in range(sh.nrows):
        lab = str(sh.cell_value(r, 0)).strip()
        m = re.match(r"^(\d{4}):\s*(\w+)$", lab)
        if m:
            year, mon = int(m.group(1)), m.group(2)
        elif year is not None and lab.lower().rstrip(".") in MONTHS:
            mon = lab
        else:
            if re.match(r"^\d{4}$", lab):
                year = None          # an annual row ends a monthly block
            continue
        v = sh.cell_value(r, col)
        if isinstance(v, float):
            out[pd.Period(year=year, month=MONTHS[mon.lower().rstrip(".")], freq="M")] = v
    return pd.Series(out, name="sp500_monthly_avg").sort_index()


def read_fred_json(path) -> pd.Series:
    """FRED/ALFRED observations JSON -> monthly Series (missing "." dropped)."""
    obs = json.loads(open(path).read())["observations"]
    s = {pd.Period(o["date"][:7], "M"): float(o["value"]) for o in obs if o["value"] != "."}
    return pd.Series(s).sort_index()


def read_sec_month_end(path) -> pd.Series:
    """Month-end S&P 500 closes from the UBS 424(b)(2) text (rows "m/d/yyyy  level  return%")."""
    out = {}
    for line in open(path, errors="replace"):
        m = re.match(r"^\s*(\d{1,2})/(\d{1,2})/(\d{4})\s+([\d.]+)\s+-?[\d.]+%\s*$", line)
        if m:
            out[pd.Period(year=int(m.group(3)), month=int(m.group(1)), freq="M")] = float(m.group(4))
    return pd.Series(out, name="sp500_month_end").sort_index()


def drawdown(nominal: pd.Series, cpi: pd.Series) -> dict:
    """1 - real trough / real peak under the frozen rule; nominal and CPI levels reported."""
    real = (nominal / cpi.reindex(nominal.index)).dropna()
    r = peak_trough_drawdown(real, PEAK_WINDOW, TROUGH_END)
    pk, tr = pd.Period(r["peak_month"], "M"), pd.Period(r["trough_month"], "M")
    r.update({"nominal_peak": float(nominal[pk]), "nominal_trough": float(nominal[tr]),
              "cpi_peak": float(cpi[pk]), "cpi_trough": float(cpi[tr]),
              "first_month": str(real.index.min()), "last_month": str(real.index.max())})
    return r


def d2000_from_erp(erp2002, erp2004, cpi: pd.Series) -> dict:
    """d2000 from ERP Table B-95: the 2002 edition for 2000-2001, the 2004 edition for 2002-2003."""
    a, b = read_erp_b95_sp500(erp2002), read_erp_b95_sp500(erp2004)
    sp = pd.concat([a[a.index.year <= 2001], b[b.index.year >= 2002]]).sort_index()
    return drawdown(sp, cpi)
