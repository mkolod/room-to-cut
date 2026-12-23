"""Manuscript v5: write the v5 tables from ../analysis/v4/*.yaml and ../analysis/v5/checks.yaml
(post-freeze, decided 2026-11-23 and 2026-11-24). Presentation only.

  tables/v5_drawdown.tex        main text: drawdown robustness with the frozen labels, the frozen
                                common room label and the literal decision rule at each value
  tables/v5_supp_drawdown.tex   supplement: cell switches, matched pairs, Monte Carlo errors
  tables/v5_supp_recovery.tex   supplement: FRB/US recovery tail at each value, with its denominator
  tables/v5_supp_mc.tex         supplement: shares near the 80% convention with draw-clustered errors
  tables/v5_loo.tex             main text: the leave-1928-30-out FRB/US sensitivity (Table 11)
  tables/v5_loo_macros.tex      macros for the numbers of that sensitivity quoted in the text

Run from this directory: python v5_text.py
"""
from __future__ import annotations

from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
A = HERE.parent / "analysis"
DS = [("frozen", "46.8 (frozen)"), ("0.418", r"41.8 ($-5$ pp)"), ("0.518", r"51.8 ($+5$ pp)"),
      ("0.487", "48.7 (month-end)"), ("0.371", "37.1 (OECD index)")]
FAMS = [("frbus", "FRB/US"), ("rules", "Rules"), ("nk", "NK")]


def pct(x, d=1):
    return f"{100 * x:.{d}f}"


def sgn(x, d=1):
    return f"{x:+.{d}f}".replace("-", "$-$")


def lab(v):
    return {"room suffices by a practical margin": "suffices", "inconclusive (split)": "split",
            "inconclusive: the traditions disagree": "traditions disagree"}.get(v, v)


def main() -> None:
    s4 = yaml.safe_load((A / "v4" / "summary.yaml").read_text())["families"]
    cor = yaml.safe_load((A / "v4" / "summary_corrected.yaml").read_text())
    ck = yaml.safe_load((A / "v5" / "checks.yaml").read_text())
    pr, mc, rule = ck["pairs"], ck["mc"], ck["rule"]["values"]

    # main table
    rows = []
    for k, lb in DS:
        cells = [lb]
        for fam, _ in FAMS:
            p = pr[fam][k]
            aff = p["d2000_cells_binding_share"] if k == "frozen" else p["affected_cells_binding"][1]
            pool = p["pooled_binding"][1] if k != "frozen" else s4[fam]["frozen"]["simulated_binding_share"]
            c = cor[f"{fam}_{k}"]
            cells += [f"{pct(pool)} ({pct(aff)})",
                      f"{pct(c['corr_room_suffices_t0'])} / {pct(c['corr_room_suffices_t1'])}",
                      lab(s4[fam][k]["H2_tools0"]["verdict"])]
        r = rule[k]
        cells += [lab(r["common_room_label"]),
                  ("both clauses" if r["room_clause_fires"] else "investment clause")]
        rows.append(" & ".join(cells) + r" \\")
    tab = "\n".join([
        r"\begin{table}[t]", r"\centering\scriptsize",
        r"\caption{Does the exact drawdown matter? Robustness (post-freeze): the 36 $\dtwo$ cells re-run with "
        r"another drawdown; the other 72 cells, every draw and the equal cell weights unchanged.}\label{tab:drawdown}",
        r"\begin{adjustbox}{max width=\textwidth}",
        r"\begin{tabular}{@{}lccl|ccl|ccl|ll@{}}", r"\toprule",
        r" & \multicolumn{3}{c|}{FRB/US} & \multicolumn{3}{c|}{Rules$^a$} & \multicolumn{3}{c|}{NK$^b$} & "
        r"\multicolumn{2}{c}{Frozen rule, post-freeze input$^c$} \\",
        r"Drawdown, \% & Binds, \% & Spare 0 / 1 pp & Frozen & Binds, \% & Spare 0 / 1 pp & Frozen & "
        r"Binds, \% & Spare 0 / 1 pp & Frozen & Common room label & Literal rule fires by \\",
        r"\midrule", *rows, r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}",
        r"\begin{minipage}{\textwidth}\footnotesize\smallskip",
        r"Binds: share of the 21,600 scenarios reaching the floor, pooled over the grid; in parentheses, "
        r"within the 36 $\dtwo$ cells, the only cells that change. Spare: corrected share with the gross cut at least "
        r"0.5 pp below the room, with 0 / 1 pp of assumed tools. Frozen: the frozen H2 statistic ($\Pnet$, $P_{room}$) "
        r"and its label. $^a$Accounting benchmark, no output feedback. $^b$Fragility diagnostic. $^c$Each drawdown "
        r"other than 46.8\% is a post-freeze input evaluated under the original, frozen rule: the common label needs "
        r"all three approaches to agree, and the route ``as stated fails'' if the shock is \lab{smaller detected} "
        r"(investment clause) or the room suffices in all three approaches with conventional room (room clause). "
        r"Every duration label is unchanged at every value (\supp{sec:drawdownfull}).",
        r"\end{minipage}", r"\end{table}", ""])
    (HERE / "tables" / "v5_drawdown.tex").write_text("% written by v5_text.py\n" + tab)

    # supplement: switches, matched pairs, MC errors of the binding share
    rows = []
    for fam, name in FAMS:
        for k, lb in DS:
            p = pr[fam][k]
            m = mc[fam][k]["binding"]
            dq = s4[fam][k]["H3_Q"]
            if k == "frozen":
                rows.append(f"{name} & {lb} & -- & {p['cells_ge_half']} / {p['cells_gt_half']} & -- & -- & "
                            f"{pct(m['share'])} ({pct(m['se'])}) & -- & {sgn(dq['mean'])} \\\\")
            else:
                rows.append(f" & {lb} & {len(p['switching_cells_ge_half'])} / {len(p['switching_cells_gt_half'])} & "
                            f"{p['cells_ge_half']} / {p['cells_gt_half']} & {p['pairs_gain_binding']} / "
                            f"{p['pairs_lose_binding']} & {p['switching_cells_gain']} / {p['switching_cells_lose']} & "
                            f"{pct(m['share'])} ({pct(m['se'])}) & {sgn(100 * m['paired_change'])} "
                            f"({pct(m['paired_change_se'])}) & {sgn(dq['mean'])} \\\\")
        if fam != "nk":
            rows.append(r"\addlinespace")
    tab = "\n".join([
        r"\begin{table}[ht]", r"\centering\scriptsize",
        r"\caption{Drawdown robustness in detail: cell switches, matched pairs and Monte Carlo error.}"
        r"\label{tab:drawdowndetail}",
        r"\begin{adjustbox}{max width=\textwidth}",
        r"\begin{tabular}{@{}llccccccc@{}}", r"\toprule",
        r"Approach & Drawdown, \% & Cells switching & Cells binding & Pairs gaining / & In switching & "
        r"Binding, \% & Paired change, & $\Delta Q$ \\",
        r" & & ($\ge$ / $>$ half) & ($\ge$ / $>$ half) & losing binding & cells: gain / lose & (MC SE) & pp (MC SE) & \\",
        r"\midrule", *rows, r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}",
        r"\begin{minipage}{\textwidth}\footnotesize\smallskip",
        r"A cell binds ``at least half'' if 100 or more of its 200 draws bind and ``more than half'' if 101 or more; "
        r"the two counts differ only through cells with exactly 100 binding draws (FRB/US frozen: 2; NK: 4). Pairs: the "
        r"7,200 (cell, draw) pairs of the $\dtwo$ cells, matched on the draw. MC SE: the binding indicator is averaged "
        r"over the 108 cells within each of the 200 draw IDs, and the SD across IDs is divided by $\sqrt{200}$; the "
        r"paired change is the same on the per-ID difference from the frozen calibration. These errors are conditional "
        r"on the grid and are not the 5th--95th percentile bands. Every $\Delta Q$ label is unchanged (rules "
        r"inconclusive; NK and FRB/US shorter detected).",
        r"\end{minipage}", r"\end{table}", ""])
    (HERE / "tables" / "v5_supp_drawdown.tex").write_text("% written by v5_text.py\n" + tab)

    # supplement: FRB/US recovery tail with denominators
    rows = []
    for k, lb in DS:
        p = pr["frbus"][k]
        rows.append(f"{lb} & {pct(s4['frbus'][k]['simulated_binding_share'])} & "
                    f"{pct(cor['frbus_' + k]['corr_room_suffices_t0'])} & {p['binding_count']:,} & "
                    f"{p['not_recovered_q60_count']:,} & {pct(p['not_recovered_q60_share'], 0)} & "
                    f"{p['recovery_median_q']:.0f} \\\\")
    tab = "\n".join([
        r"\begin{table}[ht]", r"\centering\small",
        r"\caption{FRB/US at the five drawdowns: binding, room to spare and the quarter-60 recovery tail, with "
        r"the binding scenarios behind each recovery share.}\label{tab:recoverytail}",
        r"\begin{tabular}{@{}lcccccc@{}}", r"\toprule",
        r"Drawdown, \% & Binds, \% & Spare, \% & Binding & Not recovered & Share, \% & Median recovery \\",
        r" & & (0 pp tools) & scenarios & by quarter 60 & & (quarters) \\",
        r"\midrule", *rows, r"\bottomrule", r"\end{tabular}",
        r"\begin{minipage}{\textwidth}\footnotesize\smallskip",
        r"Recovery: the first quarter from which the output gap stays within 0.5 pp of its no-shock path; censored "
        r"at 60. The share is over binding scenarios, a population that changes with the drawdown. At the frozen "
        r"calibration every censored scenario is in a $\dtwo$ cell (644 at $w = 0.5$, 297 at $w = 1$), and its gap in "
        r"quarter 59 lies between $-0.54$ and $-0.50$ pp: just short of the threshold, not deep below it.",
        r"\end{minipage}", r"\end{table}", ""])
    (HERE / "tables" / "v5_supp_recovery.tex").write_text("% written by v5_text.py\n" + tab)

    # supplement: shares near 80% with draw-clustered errors
    sel = [("frbus", "frozen", "spare_t1", "FRB/US, room to spare with 1 pp of tools, 46.8\\%"),
           ("frbus", "0.371", "frozen_P_room", "FRB/US, frozen $P_{room}$, 37.1\\%"),
           ("frbus", "0.371", "spare_t0", "FRB/US, room to spare, 37.1\\%"),
           ("rules", "0.371", "spare_t0", "Rules, room to spare, 37.1\\%"),
           ("nk", "0.371", "spare_t0", "NK, room to spare, 37.1\\%"),
           ("frbus", "frozen", "frozen_P_room", "FRB/US, frozen $P_{room}$, 46.8\\%"),
]
    rows = []
    for fam, k, st, nm in sel:
        m = mc[fam][k][st]
        rows.append(f"{nm} & {pct(m['share'], 2)} & {pct(m['se'], 2)} & {m['z_vs_0.8']:+.2f}".replace("-", "$-$")
                    + r" \\")
    tab = "\n".join([
        r"\begin{table}[ht]", r"\centering\small",
        r"\caption{Shares near the 80\% convention with Monte Carlo errors clustered by draw ID.}\label{tab:mc80}",
        r"\begin{tabular}{@{}lccc@{}}", r"\toprule",
        r"Statistic & Share, \% & MC SE, pp & (share $-$ 80) / SE \\", r"\midrule", *rows, r"\bottomrule",
        r"\end{tabular}",
        r"\begin{minipage}{\textwidth}\footnotesize\smallskip",
        f"The binomial standard error would be "
        f"{pct(mc['frbus']['binomial_se_if_independent_binding'], 2)} pp if all 21,600 pairs were independent. "
        f"Accounting for the reuse of 200 draws gives {pct(mc['frbus']['frozen']['binding']['se'], 2)} pp for "
        r"FRB/US binding. This measures Monte Carlo precision conditional on the chosen grid.",
        r"\end{minipage}", r"\end{table}", ""])
    (HERE / "tables" / "v5_supp_mc.tex").write_text("% written by v5_text.py\n" + tab)
    loo()
    print("v5 tables written")


def pc(b):
    """100 x log difference -> percent, 100[exp(b/100) - 1]."""
    import math
    return 100 * (math.exp(b / 100) - 1)


def loo() -> None:
    """The leave-1928-30-out sensitivity (decided 2026-11-24): ../analysis/v4/loo_summary.yaml
    (frozen and leave-out FRB/US summaries from the same code) and ../analysis/v4/loo_est.yaml."""
    import math
    S = yaml.safe_load((A / "v4" / "loo_summary.yaml").read_text())
    E = yaml.safe_load((A / "v4" / "loo_est.yaml").read_text())
    ck = yaml.safe_load((A / "v5" / "checks.yaml").read_text())
    rule = ck["rule"]["values"]["frozen"]
    assert S["chunks_found"] == 24 and not S["cells_missing"]
    f, l = S["frozen"], S["loo"]
    assert f["pairs"] == l["pairs"] == 21600
    se_f = ck["mc"]["frbus"]["frozen"]["binding"]["se"]
    W = ("0.0", "0.5", "1.0")
    D = ("0.2", "0.4", "d2000")
    lb = {"room suffices by a practical margin": "room suffices", "inconclusive (split)": "split"}

    def col(r, se):
        h0 = r["H2_frozen_stat_tools0"]
        return [" / ".join(pct(r["binding_by_w"][k]) for k in W),
                " / ".join(pct(r["binding_by_d"][k]) for k in D),
                f"{pct(r['binding'])} ({pct(se, 2)})",
                pct(r["binding_tools3"]),
                f"{r['cells_ge_half']}",
                " / ".join(pct(r[f"room_to_spare_t{k}"]) for k in (0, 1, 2, 3)),
                f"{pct(h0['P_room'])} ({lb[h0['verdict']]})",
                sgn(r["dQ_mean"]),
                f"{r['binding_count']:,}; {r['recovery_median_q']:.0f}",
                f"{r['not_recovered_by_q60_count']:,} ({pct(r['not_recovered_by_q60_share'])})"]
    names = [r"Binding by $w$ = 0 / 0.5 / 1, \%",
             r"Binding by drawdown 20 / 40 / 46.8\%, \%",
             r"Binding, pooled, \% (MC SE, pp)",
             r"Binding with 3 pp of tools, \%",
             r"Cells with at least half of draws binding",
             r"Room to spare, 0 / 1 / 2 / 3 pp of tools, \%",
             r"Frozen statistic $P_{room}$, \% (frozen-rule label)",
             r"Mean $\Delta Q$ of binding scenarios, quarters",
             r"Binding scenarios; median recovery, quarters",
             r"Not recovered by quarter 60 (\% of binding)"]
    rows = [f"{n} & {a} & {b} \\\\" for n, a, b in zip(names, col(f, se_f), col(l, S["mc_se_binding_loo"]))]
    tab = "\n".join([
        r"\begin{table}[ht]", r"\centering\small",
        r"\caption{FRB/US with the historical path re-estimated without the 1928--30 peaks (sensitivity, "
        r"post-freeze; the frozen results stay primary). 21,600 scenarios in each column; the 36 $w = 0$ cells "
        r"are the same in both.}\label{tab:loo}",
        r"\begin{tabular}{@{}lcc@{}}", r"\toprule",
        r" & Frozen calibration & Without 1928--30 \\",
        r"\midrule", *rows, r"\bottomrule", r"\end{tabular}",
        r"\begin{minipage}{\textwidth}\footnotesize\smallskip",
        r"Frozen calibration: the corrected audit outcome. Binding and room to spare are the corrected measures "
        r"of Section~\ref{sec:h2}; $P_{room}$ is the frozen H2 statistic (net cut at least 0.5 pp below the room, "
        r"80\% threshold), shown only to read the frozen rule descriptively. MC SE clustered by draw ID; the paired "
        f"change in binding is {sgn(100 * S['paired_change_binding'])} pp (SE {pct(S['paired_change_binding_se'])}). "
        r"Recovery: first quarter from which the output gap stays within 0.5 pp of its no-shock path, censored "
        r"at 60; the share is over binding scenarios, whose number differs between the columns.",
        r"\end{minipage}", r"\end{table}", ""])
    (HERE / "tables" / "v5_loo.tex").write_text("% written by v5_text.py\n" + tab)

    bh, fh = E["by_h"], E["frozen_by_h"]
    H = sorted(bh, key=int)
    sp = lambda r: f"{sgn(pc(r['diff']), 2)}\\%"
    dse = lambda r: r["se_diff"] * math.exp(r["diff"] / 100)      # delta method, percent
    m = {"lBind": pct(l["binding"]), "fBind": pct(f["binding"]),
         "lBindN": f"{l['binding_count']:,}", "fBindN": f"{f['binding_count']:,}",
         "lBindSE": pct(S["mc_se_binding_loo"], 2), "fBindSE": pct(se_f, 2),
         "lChg": sgn(100 * S["paired_change_binding"]), "lChgSE": pct(S["paired_change_binding_se"]),
         "lWhalf": pct(l["binding_by_w"]["0.5"]), "lWone": pct(l["binding_by_w"]["1.0"]),
         "fWhalf": pct(f["binding_by_w"]["0.5"]), "fWone": pct(f["binding_by_w"]["1.0"]),
         "lDtwo": pct(l["binding_by_d"]["d2000"]), "fDtwo": pct(f["binding_by_d"]["d2000"]),
         "lDforty": pct(l["binding_by_d"]["0.4"]), "fDforty": pct(f["binding_by_d"]["0.4"]),
         "lSpareZero": pct(l["room_to_spare_t0"]), "lSpareOne": pct(l["room_to_spare_t1"]),
         "lSpareThree": pct(l["room_to_spare_t3"]),
         "fSpareZero": pct(f["room_to_spare_t0"]), "fSpareOne": pct(f["room_to_spare_t1"]),
         "fSpareThree": pct(f["room_to_spare_t3"]),
         "lToolsThree": pct(l["binding_tools3"]), "fToolsThree": pct(f["binding_tools3"]),
         "lCells": str(l["cells_ge_half"]), "fCells": str(f["cells_ge_half"]),
         "lProom": pct(l["H2_frozen_stat_tools0"]["P_room"]), "fProom": pct(f["H2_frozen_stat_tools0"]["P_room"]),
         "lRecN": f"{l['not_recovered_by_q60_count']:,}", "fRecN": f"{f['not_recovered_by_q60_count']:,}",
         "lRecShare": pct(l["not_recovered_by_q60_share"]), "fRecShare": pct(f["not_recovered_by_q60_share"]),
         "lRecMed": f"{l['recovery_median_q']:.0f}",
         "lDQ": sgn(l["dQ_mean"]), "fDQ": sgn(f["dQ_mean"]),
         "lPeaks": str(E["peaks_dropped"]),
         "lContrast": ", ".join(sp(bh[h]) for h in H[:4]) + " and " + sp(bh[H[4]]),
         "fContrast": ", ".join(sp(fh[h]) for h in H[:4]) + " and " + sp(fh[H[4]]),
         "lContrastSE": f"{min(dse(bh[h]) for h in H):.2f} to {max(dse(bh[h]) for h in H):.2f}",
         "lFive": sp(bh[H[4]]), "lFiveSE": f"{dse(bh[H[4]]):.2f}", "fFive": sp(fh[H[4]]),
         "fLabel": lb[f["H2_frozen_stat_tools0"]["verdict"]],
         "lLabel": lb[l["H2_frozen_stat_tools0"]["verdict"]]}
    assert rule["labels"]["frbus"] == f["H2_frozen_stat_tools0"]["verdict"]
    txt = "% written by v5_text.py from ../analysis/v4/loo_summary.yaml and loo_est.yaml (sensitivity, 2026-11-24)\n"
    txt += "".join(f"\\newcommand{{\\loo{k}}}{{{v}}}\n" for k, v in m.items())
    (HERE / "tables" / "v5_loo_macros.tex").write_text(txt)


if __name__ == "__main__":
    main()
