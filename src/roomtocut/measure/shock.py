"""The demand shock of an AI bust (preregistration/room_to_cut.md, section 4).

Pure functions on quarterly pandas Series (PeriodIndex, freq "Q"). Shares of GDP are in percent
(pp of GDP). Demand impulses are signed: a fall in demand is negative.

  - import content mu: BEA input-output (primary), Census HS, BEA end-use (section 4.1, V);
  - A_t = ((1 - mu_t) E_t + S_t) / Y_t, net of imports;
  - run-ups A90, B, rho2001 = B / A90, A_AI and D = rho2001 A_AI - B (confirmatory H1);
  - the trend-based D^T (secondary): run-ups above linear trends fitted on 1985Q1-1994Q4 and
    2012Q1-2022Q4;
  - structures upper bounds (secondary);
  - the bust impulse paths: capex reversal, wealth effect, JST credit term, total (section 4.4).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def q(s: str) -> pd.Period:
    return pd.Period(s, freq="Q")


# --- import content (section 4.1, E7) ----------------------------------------------------------

def mu_io_annual(tables: pd.DataFrame, codes: list[str], column: str, level: str) -> pd.Series:
    """Import share of the IT commodities in the equipment-investment column, by table year.

    `tables` is long: year, table ("use" total use incl. imports, or "import" imported use),
    level ("summary" or "detail"), commodity, user, value. mu = sum of imported use over sum of
    total use, over `codes`, in column `column`.
    """
    t = tables[(tables.level == level) & (tables.user == column)
               & tables.commodity.astype(str).isin([str(c) for c in codes])]
    g = t.groupby(["year", "table"]).value.sum().unstack("table")
    return (g["import"] / g["use"]).rename("mu").sort_index()


def mu_io(tables: pd.DataFrame, cfg_io: dict, quarters: pd.PeriodIndex) -> pd.Series:
    """Quarterly mu from the input-output tables: the annual share for every quarter of its year
    (within_year = step), carried forward from the last table year at the last share and, before
    the first table year, handled by cfg_io["before_first_year"]. cfg_io["combine"]:
      summary                         the summary-level share of the summary codes;
      summary_scaled_by_2017_detail   summary share x (detail share / summary share) in 2017;
      detail_2017_constant            the 2017 detail share in every year."""
    col = cfg_io["final_use_column"]
    summ = mu_io_annual(tables, cfg_io["summary_codes"], col, "summary")
    how = cfg_io["combine"]
    if how == "summary":
        ann = summ
    else:
        yb = int(cfg_io["detail_benchmark_year"])
        det = mu_io_annual(tables, cfg_io["detail_codes"], col, "detail")
        if how == "summary_scaled_by_2017_detail":
            ann = summ * (det.loc[yb] / summ.loc[yb])
        elif how == "detail_2017_constant":
            ann = pd.Series(det.loc[yb], index=summ.index)
        else:
            raise ValueError(f"unknown combine {how}")
    return annual_to_quarters(ann, quarters, cfg_io.get("before_first_year", "hold_first_share"))


def annual_to_quarters(ann: pd.Series, quarters: pd.PeriodIndex, before: str) -> pd.Series:
    y0, y1 = int(ann.index.min()), int(ann.index.max())
    out = []
    for p in quarters:
        y = p.year
        if y > y1:
            out.append(ann.loc[y1])                      # carry forward the last table share
        elif y < y0:
            if before == "hold_first_share":
                out.append(ann.loc[y0])
            elif before == "missing":
                out.append(np.nan)
            else:
                raise ValueError(f"unknown before_first_year {before}")
        else:
            out.append(ann.loc[y])
    return pd.Series(out, index=quarters, name="mu", dtype=float)


def mu_ratio(imports_q: pd.Series, base_q: pd.Series) -> pd.Series:
    """HS variant (imports of the HS code set over equipment investment E) and end-use variant
    (B852RC over B935RC): a ratio on common quarters, capped to [0, 1]."""
    m = imports_q.index.intersection(base_q.index)
    return (imports_q.loc[m] / base_q.loc[m]).clip(0.0, 1.0).rename("mu")


def hs_quarterly(monthly: pd.DataFrame, codes: list[str]) -> pd.Series:
    """Sum monthly HS imports (columns month as Period[M], hs, value) over the code set and the
    months of each quarter; only complete quarters are kept. Codes are matched exactly (a 4-digit
    heading and its 6-digit subheading are both listed when both are in the set, as in DT)."""
    t = monthly[monthly.hs.astype(str).isin([str(c) for c in codes])].copy()
    t["quarter"] = t.month.dt.asfreq("Q")
    g = t.groupby("quarter").agg(v=("value", "sum"), n=("month", "nunique"))
    return g.v[g.n == 3].rename("hs_imports")


# --- the aggregate and the run-ups (section 4.1) -----------------------------------------------

def net_share(E: pd.Series, S: pd.Series, Y: pd.Series, mu: pd.Series) -> pd.Series:
    """A_t in percent of GDP: ((1 - mu_t) E_t + S_t) / Y_t x 100, on common quarters."""
    idx = E.index.intersection(S.index).intersection(Y.index).intersection(mu.dropna().index)
    return (100 * ((1 - mu.loc[idx]) * E.loc[idx] + S.loc[idx]) / Y.loc[idx]).rename("A")


def trend_line(A: pd.Series, window: tuple[str, str]) -> tuple[float, float]:
    """OLS line through A over the window; returns (intercept at the window start, slope per
    quarter). Time is counted in quarters from the window start."""
    a, b = q(window[0]), q(window[1])
    s = A.loc[a:b].dropna()
    t = np.array([(p - a).n for p in s.index], dtype=float)
    X = np.column_stack([np.ones_like(t), t])
    coef, *_ = np.linalg.lstsq(X, s.to_numpy(), rcond=None)
    return float(coef[0]), float(coef[1])


def trend_at(A: pd.Series, window: tuple[str, str], at: str) -> tuple[float, float]:
    c0, c1 = trend_line(A, window)
    return c0 + c1 * (q(at) - q(window[0])).n, c1


def h1_measures(A: pd.Series, cfg_h1: dict, end: str) -> dict:
    """Confirmatory D and the secondary D^T, with every input (section 4.1).

    A90 = A(peak) - A(base); B = A(peak) - min A over the trough window; rho = B / A90;
    A_AI = A(end) - A(2022Q4); D = rho A_AI - B. Trend version: A90^T = A(peak) - T90(peak),
    A_AI^T = A(end) - T_AI(end), rho^T = B / A90^T, D^T = rho^T A_AI^T - B."""
    r90, fb, rai = cfg_h1["runup_90"], cfg_h1["fall_B"], cfg_h1["runup_ai"]
    peak = q(fb["peak"])
    a90 = float(A.loc[q(r90["peak"])] - A.loc[q(r90["base"])])
    tw = fb["trough_window"]
    win = A.loc[q(tw[0]):q(tw[1])]
    B = float(A.loc[peak] - win.min())
    rho = B / a90 if a90 != 0 else np.nan
    a_ai = float(A.loc[q(end)] - A.loc[q(rai["base"])])
    D = rho * a_ai - B
    out = {"A90": a90, "B": B, "rho2001": rho, "A_AI": a_ai, "D": D,
           "trough_quarter": str(win.idxmin()), "end": end}
    w90, wai = cfg_h1["trend_90"]["window"], cfg_h1["trend_ai"]["window"]
    if A.index.min() <= q(w90[0]):
        t90, s90 = trend_at(A, w90, r90["peak"])
        tai, sai = trend_at(A, wai, end)
        a90t = float(A.loc[q(r90["peak"])] - t90)
        aait = float(A.loc[q(end)] - tai)
        rhot = B / a90t if a90t != 0 else np.nan
        out.update({"A90_T": a90t, "A_AI_T": aait, "rho2001_T": rhot,
                    "D_T": rhot * aait - B, "slope_90": s90, "slope_AI": sai})
    return out


def structures_bounds(h1: dict, A: pd.Series, Y: pd.Series, dc: pd.Series, w003: pd.Series,
                      cfg_h1: dict, end: str) -> dict:
    """Secondary H1 measures (section 4.1, structures).

    ub_dc: the AI side plus data-centre structures (current $, share of GDP) against the same B:
    D_dc = rho (A_AI + dc share run-up) - B, with the data-centre run-up from its first quarter (data
    start 2020Q1 lies before 2022Q4, so the run-up is dc(end) - dc(2022Q4)). An upper bound.
    both_w003: both sides plus power and communication structures W003RC, i.e. the whole
    measure recomputed on A + W003/Y."""
    base_ai = q(cfg_h1["runup_ai"]["base"])
    dcs = 100 * dc / Y.reindex(dc.index)
    dc_run = float(dcs.loc[q(end)] - dcs.loc[base_ai])
    out = {"dc_runup": dc_run, "D_dc_upper": h1["rho2001"] * (h1["A_AI"] + dc_run) - h1["B"]}
    m = A.index.intersection(w003.index)
    A2 = A.loc[m] + 100 * w003.loc[m] / Y.reindex(m)
    h2 = h1_measures(A2, {**cfg_h1, "trend_90": {"window": ["1800Q1", "1800Q1"]}}, end)
    out["both_w003"] = {k: h2[k] for k in ("A90", "B", "rho2001", "A_AI", "D")}
    return out


# --- impulse paths (sections 3, 4.2-4.4) -------------------------------------------------------

def capex_path(size: float, speed: int, flat: int, linear: int, nq: int) -> np.ndarray:
    """Level of investment relative to the pre-bust share, pp of GDP (negative): falls linearly to
    -size over `speed` quarters (reaching it in quarter speed - 1), stays there `flat` quarters,
    then returns linearly to zero over `linear` quarters."""
    p = np.zeros(nq)
    for t in range(nq):
        if t < speed:
            p[t] = -size * (t + 1) / speed
        elif t < speed + flat:
            p[t] = -size
        elif t < speed + flat + linear:
            p[t] = -size * (1 - (t - speed - flat + 1) / linear)
    return p


def drawdown_path(d: float, speed: int, nq: int) -> np.ndarray:
    """Cumulative equity drawdown (share of W0) over the reversal quarters, then held."""
    t = np.arange(nq)
    return d * np.minimum((t + 1) / speed, 1.0)


def wealth_path(d: float, w0_over_y: float, mpc: float, speed: int, nq: int,
                form: str = "one_time_total", resp_q: int = 4) -> np.ndarray:
    """Consumption change, pp of GDP at annual rate (section 4.2): dC = m dW, dW = d W0.

    The loss is spread evenly over the reversal quarters. one_time_total: each quarter's loss l_q
    lowers spending by m l_q in total, spread evenly over four quarters from the quarter of the
    loss; at an annual rate that is m l_q / Y in each of the four quarters. permanent_flow: each
    quarter's loss lowers the annual spending rate by m l_q / Y, phased in evenly over four
    quarters and held. w0_over_y is W0 / annual GDP (a ratio, not percent)."""
    loss = np.diff(np.concatenate([[0.0], drawdown_path(d, speed, nq)])) * w0_over_y
    out = np.zeros(nq)
    for s, lq in enumerate(loss):
        if lq == 0:
            continue
        for k in range(resp_q):
            if s + k < nq:
                out[s + k] -= 100 * mpc * lq if form == "one_time_total" else 0.0
        if form == "permanent_flow":
            for t in range(s, nq):
                out[t] -= 100 * mpc * lq * min((t - s + 1) / resp_q, 1.0)
        elif form != "one_time_total":
            raise ValueError(f"unknown wealth response form {form}")
    return out


def read_shiller_monthly(path) -> pd.DataFrame:
    """Shiller's ie_data.xls, sheet "Data": monthly rows with the nominal S&P Composite price P, the
    CPI and the real price (column "Real Price"), indexed by Period[M]. Dates are written as
    year.month (1871.01, ..., 2026.1 for October); rows without a price are dropped."""
    import xlrd
    sh = xlrd.open_workbook(str(path)).sheet_by_name("Data")
    head = [str(x).strip() for x in sh.row_values(7)]
    if head[:2] != ["Date", "P"] or head[7] != "Price" or str(sh.row_values(6)[7]).strip() != "Real":
        raise ValueError(f"unexpected ie_data.xls layout: {head[:8]}")
    rows = []
    for r in range(8, sh.nrows):
        v = sh.row_values(r)
        if not isinstance(v[0], float) or not isinstance(v[7], float):
            continue
        y = int(v[0])
        m = round((v[0] - y) * 100)
        rows.append({"month": pd.Period(year=y, month=m, freq="M"), "P": v[1], "CPI": v[4],
                     "real_price": v[7]})
    return pd.DataFrame(rows).set_index("month")


def d2000_from_shiller(real_price: pd.Series, peak_window: tuple[str, str],
                       trough_end: str) -> dict:
    """d2000 (author decision 2026-10-25): 1 - real price at the monthly trough after the 2000 peak
    / real price at the 2000 peak, on Shiller's real price column. The peak is the highest month in
    peak_window (calendar 2000); the trough is the lowest month from the peak through trough_end
    (2003-12, the end of the window for the 2000-02 fall B, section 4.1)."""
    s = real_price.dropna()
    pw = s.loc[pd.Period(peak_window[0], "M"):pd.Period(peak_window[1], "M")]
    pk = pw.idxmax()
    tw = s.loc[pk:pd.Period(trough_end, "M")]
    tr = tw.idxmin()
    return {"value": float(1 - s.loc[tr] / s.loc[pk]), "peak_month": str(pk),
            "trough_month": str(tr), "real_peak": float(s.loc[pk]), "real_trough": float(s.loc[tr])}


def dimaggio_group_mpcs(grad: dict) -> dict:
    """MPC for each DFA wealth group from the Di Maggio, Kermani & Majlesi (2020) gradient (Table
    III; percentile groups of financial wealth 5-50, 50-70, 70-90, 90-95, 95-100), mapped onto the
    DFA's net-worth groups by grad["dfa_map"]: {DFA group: [[DKM group, weight], ...]} (weights
    sum to one within a DFA group)."""
    out = {}
    for g, parts in grad["dfa_map"].items():
        w = sum(float(x[1]) for x in parts)
        if abs(w - 1) > 1e-12:
            raise ValueError(f"dfa_map weights for {g} sum to {w}")
        out[g] = sum(float(x[1]) * float(grad["by_group"][x[0]]) for x in parts)
    return out


def dimaggio_mpc(equity_shares: dict, grad: dict) -> float:
    """§4.2 sensitivity: the Di Maggio gradient weighted by equity-holding shares from the DFA,
    m = sum_g share_g m_g, with share_g each group's share of household corporate equities and
    mutual fund shares (they sum to one) and m_g from dimaggio_group_mpcs."""
    mg = dimaggio_group_mpcs(grad)
    tot = sum(equity_shares.values())
    if abs(tot - 1) > 1e-6:
        raise ValueError(f"equity shares sum to {tot}")
    return float(sum(equity_shares[g] * mg[g] for g in mg))


def dfa_equity_shares(path, quarter: str, column: str = "Corporate equities and mutual fund shares"
                      ) -> dict:
    """Shares of household corporate equities and mutual fund shares by DFA wealth group in one
    quarter ("YYYY:Qn"), from dfa.zip (dfa-networth-levels.csv: Date, Category, levels by
    instrument). Used after the freeze (the last quarter before it); before the freeze only the
    file's layout was read."""
    import io as _io
    import zipfile
    with zipfile.ZipFile(path) as z:
        df = pd.read_csv(_io.BytesIO(z.read("dfa-networth-levels.csv")))
    q_ = df[df.Date == quarter]
    if q_.empty:
        raise ValueError(f"quarter {quarter} not in the DFA file")
    v = q_.set_index("Category")[column].astype(float)
    return (v / v.sum()).to_dict()


def jst_scale(d: float, dbar_jst: float) -> float:
    """E15: s = d / mean JST episode drawdown (both as positive fractions)."""
    return d / dbar_jst


def credit_path(w: float, s: float, beta_high: np.ndarray, beta_low: np.ndarray,
                nq: int) -> np.ndarray:
    """JST credit term as an output path, pp of GDP (section 4.3): w s (b_h^high - b_h^low) at the
    end of year h (quarter 4h - 1), linear between (zero before the bust), held at the year-5 value
    after year 5."""
    ann = w * s * (np.asarray(beta_high) - np.asarray(beta_low))
    knots_q = np.concatenate([[-1.0], 4.0 * np.arange(1, len(ann) + 1) - 1])
    knots_v = np.concatenate([[0.0], ann])
    t = np.arange(nq, dtype=float)
    return np.interp(t, knots_q, knots_v, right=ann[-1])


def total_path(capex: np.ndarray, wealth: np.ndarray, credit: np.ndarray) -> np.ndarray:
    """Section 4.4: total demand impulse = capex reversal + wealth effect + credit channel."""
    return capex + wealth + credit


def total_2000_02(B: float, mpc: float, equity_loss_2000: float, y_2000: float) -> float:
    """Section 4.4: the 2000-02 total built the same way: B + m x household equity loss from
    2000Q1 to its trough (Z.1, current $) over annual GDP, in pp; the JST term is zero (w = 0)."""
    return B + 100 * mpc * equity_loss_2000 / y_2000


GRID_DIMS = ("reversal_R", "speed_quarters", "drawdown_d", "financing_w")


def resolve_grid(cfg_grid: dict, rho2001: float, d2000: float) -> list[dict]:
    """The 4 x 3 x 3 x 3 = 108 cells (section 3; the loss dimension was dropped by author decision
    2026-10-26), with the symbols rho2001 and d2000 resolved."""
    import itertools
    sub = {"rho2001": rho2001, "d2000": d2000}
    cells = []
    for i, (R, sp, d, w) in enumerate(itertools.product(*(cfg_grid[k] for k in GRID_DIMS))):
        cells.append({"cell": i, "R": float(sub.get(R, R) if isinstance(R, str) else R),
                      "speed": int(sp), "d": float(sub.get(d, d) if isinstance(d, str) else d),
                      "w": float(w), "R_label": R, "d_label": d})
    return cells


def n_cells(cfg_grid: dict) -> int:
    """Number of grid cells (108 since 2026-10-26)."""
    return int(np.prod([len(cfg_grid[k]) for k in GRID_DIMS]))


def spread_path(d: float, speed: int, nq: int, pp_per_pp: float) -> np.ndarray:
    """Corporate (BBB) spread channel driven by the drawdown (author decision 2026-10-26):
    pp_per_pp pp of spread per pp of equity drawdown (Collin-Dufresne, Goldstein & Martin 2001,
    Table III, BBB: 0.014, i.e. 1.4 bp per pp), on the cumulative drawdown path (held after the
    reversal). Returns pp of spread."""
    return pp_per_pp * 100 * drawdown_path(d, speed, nq)
