"""Compose the audit macros and tables (called by make_audit_tex.py once the
audit reproduction is bit-identical). Presentation only: every number is read from
../analysis/audit/audit_results.yaml and reproduction.json. Also writes the tidy CSV that
../analysis/figures/make_figures.R draws as the tools curve (figures/data/audit_tools.csv).
"""
from __future__ import annotations

from pathlib import Path

FAM = {"rules": "Rules", "nk": "NK", "frbus": "FRB/US"}
FIG_DATA = Path(__file__).resolve().parents[1] / "figures" / "data"


def n(x, d=2):
    if x is None:
        return "--"
    s = f"{x:.{d}f}"
    return s.replace("-", "$-$")


def pct(x):
    return f"{100 * x:.0f}\\%"


def macro(name, body):
    return f"\\newcommand{{\\{name}}}{{{body}}}\n"


def q(d, k="median"):
    return d.get(k) if d else None


def rng(d):
    return f"{n(q(d))} \\ci{{{n(q(d, 'p05'))}}}{{{n(q(d, 'p95'))}}}" if d else "--"


def c1_table(res) -> str:
    rows = []
    for f, lab in FAM.items():
        c = res[f]["C1"]
        ct = {(r["net_exceeds"], r["gross_exceeds"], r["binds"]): r["pairs"]
              for r in c["crosstab_pairs"]}
        cnt = [ct.get(k, 0) for k in ((False, False, False), (False, False, True),
                                      (False, True, False), (False, True, True),
                                      (True, True, False), (True, True, True),
                                      (True, False, False), (True, False, True))]
        rows.append(f"{lab} & {n(c['net_exceedance_share'])} & {n(c['gross_exceedance_share'])} & "
                    f"{n(c['simulated_binding_share'])} & {n(c['corrected_room_suffices_share'])} & "
                    + " & ".join(f"{x:,}" for x in cnt) + r" \\")
    t3 = []
    for f, lab in FAM.items():
        c = res[f]["C1_tools3"]
        t3.append(f"{lab} & {n(c['net_exceedance_share'], 3)} & {n(c['gross_exceedance_share'], 3)} & "
                  f"{n(c['simulated_binding_share'], 3)} & {n(c['corrected_room_suffices_share'], 3)}"
                  r" & \multicolumn{8}{l}{} \\")
    head = (r"\begin{adjustbox}{max width=\textwidth}" "\n"
            r"\begin{tabular}{@{}lcccc|rrrrrrrr@{}}" "\n" r"\toprule" "\n"
            r" & $\Pnet$ & $\Pgross$ & $\Psim$ & Corrected & \multicolumn{8}{c}{Scenarios by (net exceeds, gross exceeds, binds)} \\"
            "\n"
            r"Approach & (frozen) & (corrected) & (simulated) & room suffices & FFF & FFT & FTF & FTT & TTF & TTT & TFF & TFT \\"
            "\n" r"\midrule" "\n" r"\multicolumn{13}{@{}l}{Conventional room, 3.75 pp} \\" "\n")
    mid = "\n" r"\addlinespace" "\n" r"\multicolumn{13}{@{}l}{With 3 pp of assumed tools (6.75 pp)} \\" "\n"
    return (head + "\n".join(rows) + mid + "\n".join(t3) + "\n" r"\bottomrule" "\n" r"\end{tabular}"
            "\n" r"\end{adjustbox}" "\n"
            r"\par\smallskip{\footnotesize Corrected room suffices: gross cut at least 0.5 pp below the room. "
            r"F/T: false/true. Net exceedance without gross exceedance would need a negative no-shock cut $C_0$. "
            r"Rules: binding from the rule path floored at the bound (no output feedback).}"
            "\n")


def c3_table(res) -> str:
    c3 = res["frbus"]["C3"]
    lines = [r"\begin{adjustbox}{max width=\textwidth}", r"\begin{tabular}{@{}lll@{}}", r"\toprule",
             r"Quantity & All scenarios & Binding scenarios \\", r"\midrule"]
    lab = [("aud_rec_gap_q", "Quarters until the output gap stays within 0.5 pp"),
           ("aud_rec_u_q", "Quarters until the unemployment gap stays within 0.25 pp"),
           ("aud_loss20_bound", "Output loss, 20 quarters, bound run (pp-quarters)"),
           ("aud_loss60_bound", "Output loss, 60 quarters, bound run"),
           ("aud_loss60_nobound", "Output loss, 60 quarters, no-bound run"),
           ("aud_fiscgain20_1", "Gain from 1 pp purchases, 20 quarters"),
           ("aud_fiscgain60_1", "Gain from 1 pp purchases, 60 quarters"),
           ("aud_fiscgain60_2", "Gain from 2 pp purchases, 60 quarters")]
    for k, txt in lab:
        a = c3.get("all_pairs", {}).get(k)
        b = c3.get("binding_pairs", {}).get(k)
        dd = 0 if k.startswith("aud_rec") else 2

        def fmt(x):
            if not x:
                return "--"
            med = n(q(x), dd)
            if k.startswith("aud_rec") and q(x) is not None and q(x) >= 60:
                med = "not reached within 60 q"
            hi = n(q(x, 'p95'), dd)
            hi2 = n(q(x, 'p975'), dd)
            if k.startswith("aud_rec"):
                hi = "$\\ge$60" if q(x, 'p95') >= 60 else hi
                hi2 = "$\\ge$60" if q(x, 'p975') >= 60 else hi2
            return f"{med} \\ci{{{n(q(x, 'p05'), dd)}}}{{{hi}}} \\ci{{{n(q(x, 'p025'), dd)}}}{{{hi2}}}"
        r1, r2 = fmt(a), fmt(b)
        lines.append(f"{txt} & {r1} & {r2} \\\\")
    cen = [c3.get(s, {}).get("aud_rec_gap_q_censored_share") for s in ("all_pairs", "binding_pairs")]
    cu = [c3.get(s, {}).get("aud_rec_u_q_censored_share") for s in ("all_pairs", "binding_pairs")]
    lines += [r"\midrule",
              f"Output recovery censored at 60 quarters (share) & {n(cen[0])} & {n(cen[1])} \\\\",
              f"Unemployment recovery censored at 60 quarters (share) & {n(cu[0])} & {n(cu[1])} \\\\",
              f"Scenarios & {c3.get('all_pairs', {}).get('n', 0):,} & "
              f"{c3.get('binding_pairs', {}).get('n', 0):,} \\\\",
              r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}"]
    return "\n".join(lines) + "\n"


def wd_table(res, fam="frbus") -> str:
    g = res[fam]["C4_C5"]["by_w_and_d"]
    ds = sorted({k.split("d=")[1] for k in g}, key=lambda s: (s == "d2000", s))
    ws = sorted({k.split(",")[0] for k in g})
    lines = [r"\begin{tabular}{@{}l" + "c" * len(ds) + "@{}}", r"\toprule",
             " & " + " & ".join(f"$d = {d}$" if d != "d2000" else r"$d = \dtwo$" for d in ds)
             + r" \\", r"\midrule"]
    for w in ws:
        cells = []
        for d in ds:
            s = g.get(f"{w}, d={d}", {})
            nb = round(s.get("simulated_binding_share", 0) * s.get("pairs", 0))
            cells.append(f"{n(s.get('simulated_binding_share'))} / {n(s.get('gross_exceedance_share'))}"
                         f" / {nb:,}")
        lines.append(f"${w.replace('w=', 'w = ')}$ & " + " & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def supp_tables(res) -> str:
    out = []
    for f, lab in FAM.items():
        cc = res[f]["C4_C5"]
        rows = [("All", cc["all"]), ("Without the $\\dtwo$ cells", cc["without_d2000_cells"])]
        for dim, nm in (("by_w", "credit weight $w$"), ("by_d_label", "drawdown $d$"),
                        ("by_R_label", "reversal $R$"), ("by_speed", "speed")):
            for k, v in cc[dim].items():
                rows.append((f"{nm} = {k}", v))
        for k, v in cc["by_measurement"].items():
            rows.append((f"import measure: {k.replace('_', ' ')}", v))
        lines = [r"\begin{table}[ht]", r"\centering\small",
                 f"\\caption{{{lab}: outcomes by subset of the 21,600 scenarios (equal cell weights)\\dev."
                 r"}", r"\begin{tabular}{@{}lrrcccc@{}}", r"\toprule",
                 r"Subset & Scenarios & Cells & $\Psim$ & $\Pgross$ & $\Pnet$ & Median gross cut \\",
                 r"\midrule"]
        for nm, v in rows:
            if not v.get("pairs"):
                continue
            lines.append(f"{nm} & {v['pairs']:,} & {v['cells']} & {n(v['simulated_binding_share'])} & "
                         f"{n(v['gross_exceedance_share'])} & {n(v['net_exceedance_share'])} & "
                         f"{n(v['C_gross_median'])} \\\\")
        lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
        out.append("\n".join(lines))
    # C3 for NK (outside its credible domain) and failures
    nk = res["nk"]["C3"].get("binding_pairs", {})
    out.append(r"\noindent NK recovery and losses among binding scenarios are outside the model's credible "
               r"domain and are reported only for completeness: median output recovery "
               f"{n(q(nk.get('aud_rec_gap_q')), 0)} quarters; median 60-quarter loss "
               f"{n(q(nk.get('aud_loss60_bound')), 1)} pp-quarters.\n")
    fr = res["nk"].get("failures", {})
    if fr:
        out.append(r"\noindent NK failed runs by type: " + ", ".join(
            f"{k.replace('h4a_', 'de-anchoring from ').replace('_', ' ')} pp {v:,}" for k, v in fr.get("by_run", {}).items()) +
            f"; scenarios with any failed run {fr.get('pairs_with_any_failed_run', 0):,}.\n")
    return "\n".join(out)


def h2_corrected_csv(res) -> None:
    lines = ["model,tools,median,lower_0.9,upper_0.9,P_sim,P_room,label"]
    for f, lab in FAM.items():
        for key, tl in (("C1", 0), ("C1_tools3", 3)):
            c = res[f][key]
            b = c["corrected_G_band"]
            ps, pr = c["simulated_binding_share"], c["corrected_room_suffices_share"]
            v = ("bound binds in most busts" if ps >= 0.8 else
                 "room suffices by a practical margin" if pr >= 0.8 else "intermediate (split)")
            lines.append(f"{lab},{tl},{b['median']},{b['lo']},{b['hi']},{ps},{pr},{v}")
    (FIG_DATA / "h2_corrected.csv").write_text("\n".join(lines) + "\n")


def tools_csv(res) -> None:
    lines = ["model,tools_pp,gross_exceedance_share,room_suffices_share"]
    for f, lab in FAM.items():
        for r in res[f]["C2"]:
            lines.append(f"{lab},{r['tools_pp']},{r['gross_exceedance_share']},{r['room_suffices_share']}")
    (FIG_DATA / "audit_tools.csv").write_text("\n".join(lines) + "\n")


def write_all(rep: dict, res: dict, tab: Path) -> None:
    tools_csv(res)
    h2_corrected_csv(res)
    c1 = {f: res[f]["C1"] for f in FAM}
    t3 = {f: res[f]["C1_tools3"] for f in FAM}
    c2 = {f: {r["tools_pp"]: r for r in res[f]["C2"]} for f in FAM}
    fr3 = res["frbus"]["C3"]
    fa, fb = fr3.get("all_pairs", {}), fr3.get("binding_pairs", {})

    def first_ok(f, thr=0.05):
        for t in sorted(c2[f]):
            if c2[f][t]["gross_exceedance_share"] <= thr:
                return t
        return None

    m = "% written by make_audit_tex.py / audit_text.py from ../analysis/audit/\n"
    m += macro("auSimThreeR", n(t3["rules"]["simulated_binding_share"], 3))
    m += macro("auSimThreeN", n(t3["nk"]["simulated_binding_share"], 3))
    m += macro("auSimThreeF", n(t3["frbus"]["simulated_binding_share"], 3))
    t = rep.get("tolerance", {})
    m += macro("auReproSentence",
               f"the run ({rep['seconds'] / 3600:.1f} hours on cores {min(rep['cores'])}--{max(rep['cores'])}) "
               f"was not bit-identical: {rep['n_differences']:,} of {t.get('n_numbers', 0):,} stored numbers "
               "differ in the last digits, starting from the FRB/US credit basis at about $10^{-13}$ relative. "
               "Under the tolerance the author then fixed (deviation 2: $|\\Delta| \\le "
               "\\max(10^{-8}|\\text{frozen}|, 10^{-9})$, with every preregistered label, $\\Pnet$, "
               "$P_{room}$, binding share, $\\Delta Q$ mean and failure count identical), all "
               f"{t.get('n_numbers', 0):,} numbers reproduce and no label or count differs. "
               "FRB/US itself is not bit-reproducible from run to run (\\supp{sec:repro}).")
    xt = {f: {(r["net_exceeds"], r["gross_exceeds"], r["binds"]): r["pairs"]
              for r in c1[f]["crosstab_pairs"]} for f in FAM}
    m += macro("auCOneText",
               "The corrected measure and simulated binding coincide scenario by scenario in all three "
               "approaches: no scenario crosses the floor without binding or binds without crossing it. "
               "The frozen net measure misses " + ", ".join(
                   f"{xt[f].get((False, True, True), 0):,}" for f in FAM)
               + " binding scenarios (rules, NK, FRB/US). "
               "Correcting the room accounting therefore raises the exceedance shares: the gross cut exceeds the "
               "conventional room in " + ", ".join(
                   f"{pct(c1[f]['gross_exceedance_share'])} ({FAM[f]})" for f in FAM)
               + " of scenarios, against frozen net-cut shares of " + ", ".join(
                   pct(c1[f]["net_exceedance_share"]) for f in FAM)
               + " and simulated binding shares of " + ", ".join(
                   pct(c1[f]["simulated_binding_share"]) for f in FAM)
               + ". On the corrected measure, the share of scenarios with at least half a point of room "
               "to spare is " + ", ".join(pct(c1[f]["corrected_room_suffices_share"]) for f in FAM)
               + ", so " + ("every approach is below" if all(
                   c1[f]["corrected_room_suffices_share"] < 0.8 for f in FAM) else
                   "not every approach reaches") + " the 0.8 convention of the frozen design. "
               "With 3 pp of assumed tools the gross exceedance falls to " + ", ".join(
                   n(t3[f]["gross_exceedance_share"], 3) for f in FAM)
               + " and simulated binding to " + ", ".join(
                   n(t3[f]["simulated_binding_share"], 3) for f in FAM) + ".")
    ok = {f: first_ok(f) for f in FAM}
    m += macro("auCTwoText",
               "On the corrected measure, the share of scenarios short of room falls steadily as the "
               "assumed tools grow; it first drops to 5\\% or less at " + ", ".join(
                   (f"{ok[f]:g} pp ({FAM[f]})" if ok[f] is not None else
                    f"not until 3 pp, where it is {pct(c2[f][3.0]['gross_exceedance_share'])} ({FAM[f]})")
                   for f in FAM)
               + ". At 1.5 pp, half of Bernanke's figure, the shares are " + ", ".join(
                   pct(c2[f][1.5]["gross_exceedance_share"]) for f in FAM) + ".")
    m += macro("auToolsFigure", "../figures/audit_tools.pdf")
    m += macro("auCThreeText",
               "Leaving the floor is not recovering. In FRB/US, among scenarios where the bound binds, the "
               f"output gap takes a median of {n(q(fb.get('aud_rec_gap_q')), 0)} quarters (5th--95th "
               f"percentile {n(q(fb.get('aud_rec_gap_q'), 'p05'), 0)}--{n(q(fb.get('aud_rec_gap_q'), 'p95'), 0)}) "
               "to return within half a point of its no-shock path and stay there, against a median spell "
               f"at the bound of about 5 quarters; in {pct(fb.get('aud_rec_gap_q_censored_share', 0))} of them it "
               "has not done so by quarter 60. The unemployment gap has not settled within 0.25 pp by quarter 60 in "
               f"{pct(fb.get('aud_rec_u_q_censored_share', 0))} of binding scenarios. Part of this persistence is "
               "built in: the equity drawdown and the BBB spread are held at their trough levels for the rest "
               "of the horizon (a frozen design choice), so recovery to the no-shock path is bounded by that "
               "assumption, not only by policy. Over a "
               f"common 60-quarter horizon the median output loss is {n(q(fb.get('aud_loss60_bound')), 1)} "
               f"pp-quarters in binding scenarios ({n(q(fa.get('aud_loss60_bound')), 1)} over all scenarios), "
               f"against {n(q(fb.get('aud_loss60_nobound')), 1)} without the bound. In absolute terms, 1 pp of "
               f"purchases adds a median {n(q(fb.get('aud_fiscgain20_1')), 1)} pp-quarters of output over 20 "
               f"quarters but {n(q(fb.get('aud_fiscgain60_1')), 1)} over 60 in binding scenarios, under the "
               "shipped fiscal closure (Table~\\ref{tab:audit_c3}).")
    w = res["frbus"]["C4_C5"]["by_w"]
    dd = res["frbus"]["C4_C5"]["by_d_label"]
    m += macro("auCFourText",
               "In FRB/US the simulated binding share is " + ", ".join(
                   f"{pct(v['simulated_binding_share'])} at $w = {k}$" for k, v in w.items())
               + "; by drawdown it is " + ", ".join(
                   f"{pct(v['simulated_binding_share'])} at $d = {k if k != 'd2000' else chr(92) + 'dtwo'}$"
                   for k, v in dd.items())
               + ". Without the $\\dtwo$ cells it is "
               + pct(res["frbus"]["C4_C5"]["without_d2000_cells"]["simulated_binding_share"])
               + ". Credit adjustments of zero, partial and full size are the grid's $w = 0$, 0.5 and 1.")
    meas = res["frbus"]["C4_C5"]["by_measurement"]
    m += macro("auCFiveText",
               "Restricting FRB/US to the input-output measure gives a simulated binding share of "
               f"{pct(meas['io']['simulated_binding_share'])} and a gross exceedance of "
               f"{pct(meas['io']['gross_exceedance_share'])}; the end-use measure alone gives "
               f"{pct(meas['enduse']['simulated_binding_share'])} and "
               f"{pct(meas['enduse']['gross_exceedance_share'])}; the trade measures, whose negative run-ups "
               f"turn a reversal into a rise in net investment, give "
               f"{pct(meas['hs']['simulated_binding_share'])} and {pct(meas['hs']['gross_exceedance_share'])}. "
               "The tables below give the same for the other approaches.")
    m += macro("auInterpRoom",
               "the corrected room measure gives the same shares, scenario by scenario, while the frozen "
               "net-cut statistic understates them.")
    m += macro("auInterpRecovery",
               f"in FRB/US output takes a median of {n(q(fb.get('aud_rec_gap_q')), 0)} quarters to return near "
               "its no-shock path where the bound binds, partly because the equity and spread shocks are held by design.")
    m += macro("audRecIntro",
               f"in the post-freeze audit, output takes a median of {n(q(fb.get('aud_rec_gap_q')), 0)} "
               "quarters to return to within half a point of its no-shock path, partly because the equity "
               "and spread shocks are held for the whole horizon by design.")
    m += macro("auSuppText",
               "Post-freeze deviations 1 and 2; every number below is from the audit, which first reproduced "
               "the frozen record within the tolerance of deviation 2 (\\supp{sec:repro}). Shares use equal cell weights.")
    m += macro("auPopFigure", "../figures/popsci_room.pdf")
    m += macro("auPopFigCaption",
               "Share of the 108 stress scenarios (each run 200 ways) in which the cut the Fed would need "
               "exceeds its room, by how much stimulus bond buying and guidance are assumed to provide.")
    m += macro("auPopRoom",
               "Counting the cut the Fed would make anyway on both sides of the ledger, the needed cut "
               "exceeds the room in about " + ", ".join(
                   pct(c1[f]["gross_exceedance_share"]) for f in ("rules", "nk"))
               + " and " + pct(c1["frbus"]["gross_exceedance_share"]) + " of scenarios, depending on "
               "the model.")
    m += macro("auPopRecovery",
               f"output takes a median of about {n(q(fb.get('aud_rec_gap_q')), 0)} quarters to get back "
               "near its no-bust path in those scenarios, partly because the study holds the stock-market fall "
               "and the credit spread in place once they occur.")
    (tab / "audit_macros.tex").write_text(m)
    (tab / "audit_c1.tex").write_text(c1_table(res))
    (tab / "audit_c3.tex").write_text(c3_table(res))
    (tab / "audit_c4.tex").write_text(wd_table(res))
    (tab / "audit_supp.tex").write_text(supp_tables(res))
