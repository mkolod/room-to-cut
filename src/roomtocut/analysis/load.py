"""Real-data loaders (preregistration/room_to_cut.md, sections 0.1, 4-6, 9, 15).

Written after the freeze (tag prereg-v1) and frozen under the tag prereg-v2 (author decision
2026-10-26; the internal decision log, "2026-10-26: The paper, real-data loaders before tag v2").
`analysis.load(c, real=True)` calls `load_real` only once the tag exists; before it, it refuses.

Each loader reads one raw pull (data/raw/<source>/<date>/, written by `roomtocut.ingest.room_to_cut`),
checks the file's sha256 against data/provenance.jsonl, and returns the structure that
`dryrun.simulated_inputs` builds for the dry run. Every choice comes from the preregistration
or config/prereg.yaml. The choices that neither fixed (O1-O5) were decided by the author on
2026-10-26, after tag v1 and before tag v2, with no outcome seen (METHODS.md section 15); a future
undecided step would raise `OpenItem` instead of choosing.

Cut-off (section 0.1, step 4): the last BEA third estimate published before the tag (2026-10-26)
is the GDP third estimate for 2026Q2, published 2026-09-30 (BEA full-year release schedule,
`bea_release_schedule`; the next GDP release, the 2026Q3 advance estimate, is dated 2026-10-29).
BEA series are therefore read as published on 2026-09-30 (ALFRED real-time date; the BEA API
table note "LastRevised: September 30, 2026"), and the last quarter of the data is 2026Q2.

Units: every NIPA series is in billions of dollars at a seasonally adjusted annual rate, as GDP.
Census HS imports (dollars per month, not seasonally adjusted, summed to quarters as the config
says) are put in the same units as E (billions of dollars at an annual rate), so that the
frozen ratio shock.mu_ratio(hs_quarterly(...), E) is imports over investment in the same
quarter.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from roomtocut.measure import shock as S
from roomtocut.utils import io

# --- cut-off and pulls -------------------------------------------------------------------------

CUTOFF = {
    "bea_release": "2026-09-30",     # GDP third estimate, 2026Q2 (BEA schedule); ALFRED date
    "quarter": "2026Q2",             # last quarter of the data; `end` of run_all
    "pre_tag_day": "2026-10-25",     # last day before the tag: vintage of the non-BEA series
    "tag_v1_day": "2026-10-26",
}
END = CUTOFF["quarter"]
FRBUS_START = str(pd.Period(END, "Q") + 1)   # config frbus.start: first quarter after the cut-off
PULL = "2026-10-26"                  # date directory of every pull read here

# config h1.series -> nipa column (the dry-run names)
FRED_NIPA = {"E": "equipment_E", "S": "software_S", "Y": "gdp_Y",
             "enduse_imp": "enduse_imports", "comp_inv": "computer_investment"}
BEA_NIPA = {"dc": "data_centres", "w003": "power_comm_structures"}
BEA_STRUCTURES_TABLE = "U50405_Q.json"   # Table 5.4.5U, the only quarterly table with LA001282
BEA_UNIT_TO_BILLIONS = {"6": 1e-3, "9": 1.0}   # BEA UNIT_MULT (10^k dollars) -> billions


class OpenItem(NotImplementedError):
    """A loader step that needs a choice the preregistration and the config do not fix."""


# --- raw files ---------------------------------------------------------------------------------

def raw_path(source: str, fname: str, date: str = PULL) -> Path:
    p = io.paths()["raw"] / source / date / fname
    if not p.exists():
        raise FileNotFoundError(f"{p} missing: run python -m roomtocut.ingest.room_to_cut {source}")
    return p


def logged_sha256(path: Path, log: Path | None = None) -> set[str]:
    """sha256 values logged in data/provenance.jsonl for this raw file."""
    rel = str(path.relative_to(io.ROOT)) if path.is_relative_to(io.ROOT) else str(path)
    out = set()
    for line in (log or io.PROVENANCE_LOG).read_text().splitlines():
        r = json.loads(line)
        if r.get("file") == rel:
            out.add(r["sha256"])
    return out


def checked(source: str, fname: str, date: str = PULL) -> Path:
    """The raw file, after checking that its bytes are the ones logged at the pull."""
    p = raw_path(source, fname, date)
    if io.sha256_file(p) not in logged_sha256(p):
        raise ValueError(f"{p}: sha256 not in data/provenance.jsonl (file changed or not logged)")
    return p


# --- NIPA (section 4.1) ------------------------------------------------------------------------

def read_fred(path: Path, realtime: str) -> pd.Series:
    """One ALFRED JSON pull: observations as published on `realtime` ("." is missing)."""
    j = json.loads(path.read_text())
    if (j["realtime_start"], j["realtime_end"]) != (realtime, realtime):
        raise ValueError(f"{path.name}: vintage {j['realtime_start']} is not {realtime}")
    o = pd.DataFrame(j["observations"])
    v = pd.to_numeric(o.value.replace(".", np.nan))
    return pd.Series(v.to_numpy(), index=pd.DatetimeIndex(o.date), name=path.stem)


def to_quarters(s: pd.Series) -> pd.Series:
    """Quarterly FRED series dated on the first day of the quarter -> PeriodIndex (freq Q)."""
    if not ((s.index.day == 1) & s.index.month.isin([1, 4, 7, 10])).all():
        raise ValueError(f"{s.name}: not quarterly")
    return pd.Series(s.to_numpy(), index=s.index.to_period("Q"), name=s.name)


def read_bea_api(path: Path) -> tuple[pd.DataFrame, list[dict]]:
    """A BEA API GetData JSON: the Data rows and the Notes."""
    res = json.loads(path.read_text())["BEAAPI"]["Results"]
    res = res[0] if isinstance(res, list) else res
    if not res.get("Data"):
        raise ValueError(f"{path.name}: empty Data list")
    return pd.DataFrame(res["Data"]), res.get("Notes", [])


def bea_series(df: pd.DataFrame, code: str) -> pd.Series:
    """One series code of a BEA API table, quarterly, in billions of dollars."""
    d = df[df.SeriesCode == code]
    if d.empty:
        raise ValueError(f"{code} not in the BEA table")
    mult = set(d.UNIT_MULT.astype(str))
    if len(mult) != 1 or next(iter(mult)) not in BEA_UNIT_TO_BILLIONS:
        raise ValueError(f"{code}: unexpected UNIT_MULT {mult}")
    v = pd.to_numeric(d.DataValue.str.replace(",", ""), errors="raise")
    idx = pd.PeriodIndex(list(d.TimePeriod), freq="Q")
    s = pd.Series(v.to_numpy() * BEA_UNIT_TO_BILLIONS[next(iter(mult))], index=idx, name=code)
    if s.index.duplicated().any():
        raise ValueError(f"{code}: duplicated periods")
    return s.sort_index()


def nipa(c: dict) -> pd.DataFrame:
    """Quarterly E, S, Y, enduse_imp, comp_inv (FRED/ALFRED, vintage 2026-09-30) and dc, w003 (BEA
    Table 5.4.5U, "LastRevised: September 30, 2026"), billions of dollars SAAR, from the earliest
    quarter of the config's H1 windows (1985Q1) to the cut-off quarter. dc is missing before 2020Q1
    (BEA has data centres from 2020Q1), as in the dry run."""
    ids = c["h1"]["series"]
    cols = {}
    for col, key in FRED_NIPA.items():
        f = checked("fred_bea", f"{ids[key]}.json")
        cols[col] = to_quarters(read_fred(f, CUTOFF["bea_release"]))
    df, notes = read_bea_api(checked("bea_structures", BEA_STRUCTURES_TABLE))
    head = next(n["NoteText"] for n in notes if n["NoteRef"] == "U50405")
    if "LastRevised: September 30, 2026" not in head or "annual rates" not in head:
        raise ValueError(f"BEA Table 5.4.5U is not the cut-off vintage at annual rates: {head}")
    for col, key in BEA_NIPA.items():
        cols[col] = bea_series(df, ids[key])
    h = c["h1"]
    start = min(S.q(x) for x in (h["trend_90"]["window"][0], h["runup_90"]["base"],
                                 h["trend_ai"]["window"][0], h["runup_ai"]["base"]))
    q = pd.period_range(start, END, freq="Q")
    out = pd.DataFrame({k: v.reindex(q) for k, v in cols.items()}, index=q)
    need = [k for k in out.columns if k != "dc"]
    if out[need].isna().any().any():
        raise ValueError("a NIPA series is missing inside the H1 range")
    if out.dc.loc[S.q("2020Q1"):].isna().any():
        raise ValueError("data centres missing after 2020Q1")
    return out


# --- import content mu: BEA input-output (section 4.1, E7) --------------------------------------

IO_ZIP = "AllTablesIO.zip"
IO_USE = {"summary": "IOUse_Before_Redefinitions_PRO_1997-2023_Summary.xlsx",
          "detail": "IOUse_Before_Redefinitions_PRO_2017_Detail.xlsx"}
IO_IMPORT = {"summary": "ImportMatrices_Before_Redefinitions_SUM_1997-2023.xlsx",
             "detail": "ImportMatrices_Before_Redefinitions_DET_2017.xlsx"}
IO_TITLES = {("use", "summary"): "The Use of Commodities by Industries, Before Redefinitions "
                                 "(Producers' Prices) - Summary",
             ("use", "detail"): "Use Table, Before Redefinitions, Producers' Value",
             ("import", "summary"): "Import Matrix, Before Redefinitions",
             ("import", "detail"): "Import Matrix, Before Redefinitions"}


def io_column(code: str) -> str:
    """Detail tables label final-use columns with two more digits (F02E00 is the summary F02E,
    "Nonresidential private fixed investment in equipment" in both); summary codes unchanged."""
    return code[:-2] if code.startswith("F") and len(code) == 6 and code.endswith("00") else code


def read_io_sheet(ws, column: str, table: str, level: str, year: int) -> pd.DataFrame:
    """Every commodity row of one final-use column of a BEA use table or import matrix sheet, in
    millions of dollars. BEA leaves zero cells blank or "..." ("Selected data with zero values are
    not shown"); both are read as 0, with `reported` False."""
    rows = list(ws.iter_rows(values_only=True))
    title = str(rows[0][0])
    if not title.startswith(IO_TITLES[(table, level)]) or "Millions of" not in str(rows[1][0]):
        raise ValueError(f"unexpected {table} {level} {year} sheet: {title!r}")
    hdr = next(i for i, r in enumerate(rows[:10]) if any(io_column(str(x)) == column for x in r))
    j = next(k for k, x in enumerate(rows[hdr]) if io_column(str(x)) == column)
    out = []
    for r in rows[hdr + 1:]:
        code = r[0]
        if code is None or (isinstance(code, str) and (" " in code.strip() or code in ("IOCode",
                                                                                       "Code"))):
            continue
        v = r[j]
        reported = not (v is None or (isinstance(v, str) and v.strip() == "..."))
        if not reported:
            v = 0.0
        if not isinstance(v, (int, float)):
            raise TypeError(f"non-numeric cell {v!r} at {code} in {table} {level} {year}")
        out.append({"year": year, "table": table, "level": level, "commodity": str(code),
                    "user": column, "value": float(v), "reported": reported})
    return pd.DataFrame(out)


def io_tables(c: dict) -> pd.DataFrame:
    """Long table (year, table "use"/"import", level "summary"/"detail", commodity, user, value)
    for shock.mu_io: the use table before redefinitions at producers' prices (total use,
    domestic plus imported) and the import matrix before redefinitions (the imported part), in the
    final-use column of the config (F02E), for every commodity; summary years from the config
    (1997-2023), detail for the 2017 benchmark. Millions of dollars."""
    import io as _io

    import openpyxl
    ci = c["imports"]["io"]
    col = ci["final_use_column"]
    y0, y1 = (int(x) for x in ci["summary_years"])
    yd = int(ci["detail_benchmark_year"])
    z = zipfile.ZipFile(checked("bea_io_import", IO_ZIP))
    parts = []
    for level, years in (("summary", range(y0, y1 + 1)), ("detail", [yd])):
        books = {"use": openpyxl.load_workbook(_io.BytesIO(z.read(IO_USE[level])), read_only=True),
                 "import": openpyxl.load_workbook(checked("bea_io_import", IO_IMPORT[level]),
                                                  read_only=True)}
        for table, wb in books.items():
            for y in years:
                parts.append(read_io_sheet(wb[str(y)], col, table, level, y))
    return pd.concat(parts, ignore_index=True)


# --- import content mu: Census HS (section 4.1, variant 2) ---------------------------------------

def read_census_hs(path: Path) -> pd.DataFrame:
    """One Census API pull: month, hs, GEN_VAL_MO (dollars), total for all countries."""
    j = json.loads(path.read_text())
    h = j[0]
    d = pd.DataFrame(j[1:], columns=range(len(h)))
    if set(d[h.index("CTY_NAME")]) != {"TOTAL FOR ALL COUNTRIES"}:
        raise ValueError(f"{path.name}: not the all-country total")
    return pd.DataFrame({"month": pd.PeriodIndex(d[h.index("time")], freq="M"),
                         "hs": d[h.index("I_COMMODITY")].astype(str),
                         "gen_val_mo": pd.to_numeric(d[h.index("GEN_VAL_MO")], errors="raise")})


def hs_monthly(c: dict) -> pd.DataFrame:
    """Monthly general imports (GEN_VAL_MO) of every HS code of imports.hs.codes_main, total for
    all countries, from 2010-01 (config imports.hs.first_quarter). `value` is in billions of
    dollars at an annual rate (GEN_VAL_MO x 4 / 1e9), so that its quarterly sum
    (shock.hs_quarterly) is in the units of E (billions SAAR): the ratio mu_ratio(hs, E) is
    then imports over investment in the same quarter. Months after the cut-off quarter have no
    effect (mu_ratio keeps the quarters of E)."""
    codes = [str(x) for x in c["imports"]["hs"]["codes_main"]]
    parts = [read_census_hs(checked("census_hs", f"{cd}.json")) for cd in codes]
    d = pd.concat(parts, ignore_index=True)
    first = S.q(c["imports"]["hs"]["first_quarter"]).asfreq("M", "s")
    if d.month.min() != first:
        raise ValueError(f"HS data start {d.month.min()}, config says {first}")
    d["value"] = d.gen_val_mo * 4 / 1e9
    return d[["month", "hs", "value"]].sort_values(["hs", "month"]).reset_index(drop=True)


# --- wealth (section 4.2) ----------------------------------------------------------------------

def dfa_equity_shares(c: dict) -> dict:
    """Each DFA wealth group's share of household corporate equities and mutual fund shares in
    the last quarter before the freeze (the cut-off quarter, 2026Q2), by the frozen
    shock.dfa_equity_shares on the fed_dfa pull of 2026-10-26."""
    p = checked("fed_dfa", "dfa.zip")
    qq = S.q(END)
    return S.dfa_equity_shares(p, f"{qq.year}:Q{qq.quarter}",
                               c["wealth"]["dimaggio_gradient"]["dfa_column"])


def z1_series(c: dict) -> pd.Series:
    """The config's Z.1 line (z1.series in z1.file of the 2026-09-11 release), quarterly, billions
    of dollars (Z.1 is in millions)."""
    import io as _io
    cz = c["z1"]
    z = zipfile.ZipFile(checked(cz["source"], "z1_csv_files.zip"))
    d = pd.read_csv(_io.BytesIO(z.read(cz["file"])), dtype=str).set_index("date")
    v = pd.to_numeric(d[cz["series"]], errors="coerce")
    idx = pd.PeriodIndex([x.replace(":", "") for x in d.index], freq="Q")
    return pd.Series(v.to_numpy() / 1e3, index=idx, name=cz["series"])


def gdp_saar(quarter: str) -> float:
    """Nominal GDP, billions SAAR, in one quarter, as published on 2026-09-30."""
    y = to_quarters(read_fred(checked("fred_bea", "GDP.json"), CUTOFF["bea_release"]))
    return float(y.loc[S.q(quarter)])


def z1(c: dict) -> dict:
    """Sections 4.2 and 4.4, config z1 (author decision 2026-10-26, after tag v1 and before tag v2):
    W0_over_Y = Z.1 LM153064475.Q (households and nonprofits, directly and indirectly held corporate
    equities) in 2026Q2 / GDP SAAR in 2026Q2; loss2000_over_Y2000 = (W(2000Q1) - min W over
    2000Q1-2003Q4) / GDP SAAR in 2000Q1. Ratios, not percent."""
    cz = c["z1"]
    w = z1_series(c)
    lo = cz["loss2000"]
    a, b = (S.q(x) for x in lo["trough_window"])
    win = w.loc[a:b]
    if len(win) != (b - a).n + 1 or win.isna().any() or pd.isna(w.get(S.q(cz["W0_quarter"]))):
        raise ValueError("Z.1 line incomplete in the windows of the config")
    for d in (cz["W0_denominator"], lo["denominator"]):
        if (d["series"], d["form"]) != ("GDP", "saar"):
            raise ValueError(f"unsupported denominator {d}")
    w0 = float(w.loc[S.q(cz["W0_quarter"])])
    loss = float(w.loc[S.q(lo["start"])] - win.min())
    return {"W0_over_Y": w0 / gdp_saar(cz["W0_denominator"]["quarter"]),
            "loss2000_over_Y2000": loss / gdp_saar(lo["denominator"]["quarter"])}


# --- policy (sections 5.1, 5.2) ----------------------------------------------------------------

def target_range(day: str = CUTOFF["pre_tag_day"]) -> tuple[float, float]:
    """The federal funds target range in force on `day` (the last day before the tag): the range
    set at the last FOMC meeting before the freeze (DFEDTARL, DFEDTARU as published that day)."""
    lo = read_fred(checked("fred_other", "DFEDTARL.json"), CUTOFF["pre_tag_day"])
    hi = read_fred(checked("fred_other", "DFEDTARU.json"), CUTOFF["pre_tag_day"])
    t = pd.Timestamp(day)
    return float(lo.loc[:t].dropna().iloc[-1]), float(hi.loc[:t].dropna().iloc[-1])


def read_hlw(path: Path) -> pd.DataFrame:
    """HLW current-estimates workbook, sheet "HLW Estimates": quarterly one-sided estimates; the
    US natural rate column."""
    import openpyxl
    rows = list(openpyxl.load_workbook(path, read_only=True)["HLW Estimates"].iter_rows(
        values_only=True))
    if not any("All estimates are one-sided" in str(x) for x in rows[2]):
        raise ValueError("HLW workbook: one-sided note not found")
    top = [str(x) if x is not None else "" for x in rows[4]]
    sub = [str(x) if x is not None else "" for x in rows[5]]
    j = top.index("Natural Rate (r*)")
    if sub[j] != "US" or sub[0] != "Date":
        raise ValueError("HLW workbook: unexpected header")
    d = [(r[0], r[j]) for r in rows[6:] if r[0] is not None and hasattr(r[0], "year")]
    idx = pd.PeriodIndex([pd.Timestamp(x[0]) for x in d], freq="Q")
    return pd.DataFrame({"rstar_us_one_sided": [float(x[1]) for x in d]}, index=idx)


def hlw_final_quarter(path: Path) -> str:
    import openpyxl
    rows = list(openpyxl.load_workbook(path, read_only=True)["HLW Estimates"].iter_rows(
        max_row=3, values_only=True))
    txt = str(rows[2][0])
    if not txt.startswith("Final data point: "):
        raise ValueError(f"HLW workbook: {txt!r}")
    return txt.removeprefix("Final data point: ").strip()


def rstar(c: dict) -> dict:
    """r* cases of config rules.rstar from the last HLW vintage before the freeze (the 2026-08-28
    release, final data point 2026Q2 = the cut-off quarter, confirmed by the author 2026-10-26).
    The workbook publishes one-sided estimates only. At the final data point a two-sided (smoothed)
    estimate equals the one-sided (filtered) one by construction of the Kalman smoother, so both
    cases take the US one-sided value at 2026Q2 (author decision 2026-10-26, O5); they coincide."""
    p = checked("nyfed_hlw", "Holston_Laubach_Williams_current_estimates.xlsx")
    if hlw_final_quarter(p) != END:
        raise ValueError("HLW final data point is not the cut-off quarter")
    v = float(read_hlw(p).rstar_us_one_sided.loc[S.q(END)])
    out = {}
    for case in c["rules"]["rstar"]:
        if case not in ("hlw_one_sided", "hlw_two_sided"):
            raise ValueError(f"unknown r* case {case}")
        out[case] = v
    return out


def policy(c: dict) -> dict:
    """i0 = midpoint of the target range at the last FOMC meeting before the freeze; i0_upper = its
    upper limit (E8); r* by case."""
    lo, hi = target_range()
    return {"i0": (lo + hi) / 2, "i0_upper": hi, "rstar": rstar(c)}


# --- H3 benchmark (section 6) ------------------------------------------------------------------

def bench(c: dict) -> dict:
    """2009Q1-2015Q4 benchmark (section 6): cumulative output gap (bench_cum_gap) and cumulative
    unemployment gap, sum of (UNRATE - NROU) in pp-quarters, with UNRATE (monthly, as published
    2026-10-25) taken to quarters as the mean of the three months (author decision 2026-10-26, O4)
    and NROU (CBO, quarterly, as published 2026-10-25)."""
    a, b = (S.q(x) for x in c["h3"]["benchmark_window"])
    ids = c["h3"]["benchmark_series"]
    u = read_fred(checked("fred_other", f"{ids['u']}.json"), CUTOFF["pre_tag_day"])
    um = pd.Series(u.to_numpy(), index=u.index.to_period("M"))
    uq = um.groupby(um.index.asfreq("Q")).agg(["mean", "count"])
    un = to_quarters(read_fred(checked("fred_other", f"{ids['nairu']}.json"),
                               CUTOFF["pre_tag_day"])).loc[a:b]
    uq = uq.loc[a:b]
    if len(uq) != c["h3"]["benchmark_quarters"] or (uq["count"] != 3).any() \
            or not uq.index.equals(un.index):
        raise ValueError("unemployment benchmark window incomplete")
    return {"cum_gap": bench_cum_gap(c), "cum_u_gap": float((uq["mean"] - un).sum())}


def bench_cum_gap(c: dict) -> float:
    """The output-gap half of the H3 benchmark (fixed by section 6)."""
    a, b = (S.q(x) for x in c["h3"]["benchmark_window"])
    ids = c["h3"]["benchmark_series"]
    y = to_quarters(read_fred(checked("fred_bea", f"{ids['gdp']}.json"),
                              CUTOFF["bea_release"])).loc[a:b]
    yp = to_quarters(read_fred(checked("fred_other", f"{ids['potential']}.json"),
                               CUTOFF["pre_tag_day"])).loc[a:b]
    if len(y) != c["h3"]["benchmark_quarters"] or not y.index.equals(yp.index):
        raise ValueError("benchmark window incomplete")
    return float((100 * (y - yp) / yp).sum())


# --- JST (section 9) ---------------------------------------------------------------------------

JST_FILE = "JSTdatasetR6.xlsx"
JST_COLUMNS = ["year", "country", "rgdpbarro", "gdp", "iy", "cpi", "ca", "stir", "ltrate", "hpnom",
               "tloans", "eq_capgain"]
# JST (2015) = Jordà, Schularick & Taylor, "Leveraged bubbles", NBER WP 21486, printed pages
# (author decision 2026-10-26, O1: follow JST 2015; where it is silent, the proposal of METHODS
# section 15). [unverified] = the paper does not state it.
JST_MAP = {
    "y": "100 log rgdpbarro: 'y is 100 times the log of output per capita' (p. 20); the series is "
         "not named; their macro controls come from Maddison and Barro-Ursua (fn. 2, p. 3) "
         "[unverified: rgdpbarro]",
    "gdppc_growth": "100 diff log rgdpbarro: 'the growth rate of real GDP per capita' (p. 24) "
                    "[unverified: log difference]",
    "invpc_growth": "100 diff log(iy x rgdpbarro): 'the growth rate in investment per capita' "
                    "(p. 24) [unverified: R6 has no real investment series; iy x real GDP per "
                    "capita]",
    "cpi_inflation": "100 diff log cpi: 'the CPI inflation rate' (p. 24) [unverified: log "
                     "difference]",
    "short_rate": "stir: 'the short-term interest rate (usually measured as the 3-month rate on "
                  "government securities)' (p. 24)",
    "long_rate": "ltrate: 'the long-term interest rate (usually measured as the 5-year rate on "
                 "government securities)' (p. 24) [unverified: R6's ltrate maturity]",
    "ca_gdp": "100 ca / gdp: 'the current account to GDP ratio' (p. 24) [unverified: percent]",
    "loans_gdp": "tloans / gdp: total loans to the nonfinancial private sector from the banking "
                 "sector as a ratio to GDP (Figure 1 and notes, p. 5; Table 1, p. 4)",
    "logp_hp": "log(hpnom / cpi): 'Nominal house price index divided by consumer price index' "
               "(Figure 2 notes, p. 7; text p. 6)",
    "logp_eq": "log real equity price: 'Nominal equity price index divided by consumer price "
               "index' (Figure 3 notes, p. 8); R6 has no equity price level, so the nominal index "
               "is cumulated from eq_capgain and divided by cpi; a gap in eq_capgain breaks the "
               "level: no interpolation, a new segment starts after the gap at log level 0 "
               "[unverified: construction]",
}


def read_jst(c: dict) -> pd.DataFrame:
    """JST R6 as pulled (sha256 prefix fixed in the config): 18 countries, 1870-2020."""
    p = checked("jst_macrohistory", JST_FILE)
    if not io.sha256_file(p).startswith(c["jst"]["sha256_prefix"]):
        raise ValueError("JST file is not the R6 release fixed in the config")
    d = pd.read_excel(p)
    miss = [x for x in JST_COLUMNS if x not in d.columns]
    if miss:
        raise ValueError(f"JST columns missing: {miss}")
    y0, y1 = c["jst"]["years"]
    if d.country.nunique() != c["jst"]["countries"] or (d.year.min(), d.year.max()) != (y0, y1):
        raise ValueError("JST panel is not 18 countries x 1870-2020")
    return d


def equity_log_level(years: np.ndarray, capgain: np.ndarray) -> np.ndarray:
    """Log nominal equity price index from the annual capital gain (a fraction): within each run
    of consecutive years with a capital gain, log p_t = sum of log(1 + g) from the run's first
    year to t (the level before the run is 1); years without one are missing. A gap breaks the
    level and the next run starts again from 1: no interpolation (author decision 2026-10-26)."""
    o = np.argsort(years)
    g = np.asarray(capgain, float)[o]
    out = np.full(len(g), np.nan)
    acc = None
    for k in range(len(g)):
        if np.isnan(g[k]):
            acc = None
            continue
        acc = (0.0 if acc is None else acc) + np.log1p(g[k])
        out[k] = acc
    res = np.empty_like(out)
    res[o] = out
    return res


def jst_panel(c: dict) -> pd.DataFrame:
    """country, year, y, the six controls (config jst.lp.controls), loans_gdp, logp_eq, logp_hp, as
    dryrun builds them, by JST_MAP. Growth rates are differences of consecutive years within a
    country (missing when either year is missing). Countries with no eq_capgain in R6 (Canada,
    Ireland) have logp_eq missing throughout."""
    d = read_jst(c).sort_values(["country", "year"]).reset_index(drop=True)
    g = d.groupby("country", sort=False)
    y = 100 * np.log(d.rgdpbarro)
    inv = 100 * np.log(d.iy * d.rgdpbarro)
    lcpi = 100 * np.log(d.cpi)
    out = pd.DataFrame({"country": d.country, "year": d.year.astype(int), "y": y,
                        "gdppc_growth": y - y.groupby(d.country).shift(1),
                        "invpc_growth": inv - inv.groupby(d.country).shift(1),
                        "cpi_inflation": lcpi - lcpi.groupby(d.country).shift(1),
                        "short_rate": d.stir, "long_rate": d.ltrate,
                        "ca_gdp": 100 * d.ca / d.gdp, "loans_gdp": d.tloans / d.gdp,
                        "logp_hp": np.log(d.hpnom / d.cpi)})
    leq = pd.Series(np.nan, index=d.index)
    for _, gg in g:
        leq.loc[gg.index] = equity_log_level(gg.year.to_numpy(), gg.eq_capgain.to_numpy())
    out["logp_eq"] = leq - np.log(d.cpi)
    if set(c["jst"]["lp"]["controls"]) - set(out.columns):
        raise ValueError("a JST control of the config is not built")
    return out


# --- all inputs --------------------------------------------------------------------------------

INPUT_KEYS = ("nipa", "io_tables", "hs_monthly", "jst_panel", "z1", "dfa_equity_shares", "policy",
              "end", "bench", "frbus_start", "scenario_probs")


def load_real(c: dict) -> dict:
    """Every input of run_all, as dryrun.simulated_inputs builds it, from the real pulls.
    Refuses (OpenItem) while any open item is undecided, naming all of them."""
    out: dict = {"end": END, "frbus_start": FRBUS_START, "scenario_probs": None}
    steps = {"nipa": nipa, "io_tables": io_tables, "hs_monthly": hs_monthly,
             "jst_panel": jst_panel, "z1": z1, "dfa_equity_shares": dfa_equity_shares,
             "policy": policy, "bench": bench}
    open_items = []
    for k, f in steps.items():
        try:
            out[k] = f(c)
        except OpenItem as e:
            open_items.append(f"{k}: {e}")
    if open_items:
        raise OpenItem("real inputs incomplete; author decisions needed:\n  "
                       + "\n  ".join(open_items))
    return out
