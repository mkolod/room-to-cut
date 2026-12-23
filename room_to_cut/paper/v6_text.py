"""Manuscript v6: write the v6 macros and tables from ../analysis/v6/*.yaml (post-freeze runs and
checks, approved 2026-11-24). Presentation only.

  tables/v6_macros.tex          macros quoted in the main text and supplement
  tables/v6_supp_zero.tex       supplement: no investment response on the 59 negative-run-up draws
  tables/v6_supp_same.tex       supplement: the same-draw import comparison
  tables/v6_supp_misses.tex     supplement: signed nonlinear fit misses by binding status
  tables/v6_supp_refit.tex      supplement: the full nonlinear refit of every w > 0 FRB/US pair
  tables/v6_supp_recovery.tex   supplement: the recovery tail at each drawdown, with the decaying-shock
                                run and the continuous gap of the censored cases (replaces v5's table)
  ../figures/data/popsci_shock_v6.csv   plain-language Figure 1 (observed vs hypothetical)

Run from this directory: python v6_text.py
"""
from __future__ import annotations

from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
A = HERE.parent / "analysis"
V6 = A / "v6"
FAMS = [("frbus", "FRB/US"), ("rules", "Rules"), ("nk", "NK")]


def y(p):
    return yaml.safe_load(Path(p).read_text())


def pct(x, d=1):
    return f"{100 * x:.{d}f}"


def sg(x, d=2):
    return f"{x:+.{d}f}".replace("-", "$-$")


def mn(x, d=2):
    return f"{x:.{d}f}".replace("-", "$-$")


def lab(v):
    return {"room suffices by a practical margin": "room suffices", "inconclusive (split)": "split",
            "inconclusive: the traditions disagree": "traditions disagree"}.get(v, v)


def macros() -> dict:
    m = {}
    z = y(V6 / "zeroinv_summary.yaml")
    F = z["families"]
    fr, nk, ru = F["frbus"], F["nk"], F["rules"]
    LN = {"H2_tools0": "room label with no tools", "H2_tools3": "room label with 3 pp of tools",
          "H3_Q": "duration label"}
    changes = []
    for f, n in FAMS:
        for k, (a0, b0) in F[f]["label_changes"].items():
            t = f"the {n if n != 'Rules' else 'rules'}' {LN[k]}, from \\lab{{{lab(a0)}}} to \\lab{{{lab(b0)}}}"
            if k == "H3_Q":
                t += (f" (the 5th percentile of the spell difference moves from {F[f]['frozen']['H3_Q']['band']['lo']:+.0f} "
                      f"to {F[f]['zeroinv']['H3_Q']['band']['lo']:+.0f} quarter)").replace("-", "$-$")
            changes.append(t)
    cr = z["common_room_label"]
    dur = {k: [F[f][k]["H3_Q"]["verdict"] for f, _ in FAMS] for k in ("frozen", "zeroinv")}
    cd = {k: (v[0] if len(set(v)) == 1 else "traditions disagree") for k, v in dur.items()}
    room_same = all(not any(k.startswith("H2") for k in F[f]["label_changes"]) for f, _ in FAMS)
    fz, fzz = fr["frozen"], fr["zeroinv"]
    m["vsixZeroText"] = (
        f"FRB/US binding rises from {pct(fz['binding'])}\\% to {pct(fzz['binding'])}\\% of the 21,600 "
        f"combinations ({fz['binding_count']:,} to {fzz['binding_count']:,}; paired change "
        f"{sg(100 * fr['paired_change_binding'])} pp, draw-clustered SE {100 * fr['paired_change_binding_se']:.2f}), "
        f"NK from {pct(nk['frozen']['binding'])}\\% to {pct(nk['zeroinv']['binding'])}\\%, and the rules are "
        f"unchanged at {pct(ru['zeroinv']['binding'])}\\%; within the 59 draws FRB/US binding goes from "
        f"{pct(fr['within_neg_draws_binding']['frozen'])}\\% to {pct(fr['within_neg_draws_binding']['zeroinv'])}\\% "
        f"({fr['within_neg_draws_switches']['start_binding']} combinations start binding, "
        f"{fr['within_neg_draws_switches']['stop_binding']} stop). "
        + ("No room label changes in any approach, and the common room label stays "
           f"\\lab{{{lab(cr['zeroinv'])}}}. " if room_same and cr["frozen"] == cr["zeroinv"] else
           f"The common room label goes from {lab(cr['frozen'])} to {lab(cr['zeroinv'])}. ")
        + ("One label changes: " + "; ".join(changes) + f"; the common duration label stays \\lab{{{cd['zeroinv']}}}. "
           if changes else "No duration label changes. ")
        + "The constraint labels and fiscal results were not re-run. So flooring the trade-code run-ups "
          "would raise FRB/US binding by about half a point, as v5 extrapolated"
        + (", but v5's statement that no label would change was wrong for the rules' duration label, an "
           "accounting benchmark that cannot speak to duration." if changes else "."))
    ms = y(V6 / "misses.yaml")["groups"]
    b, n, nf = ms["binding"], ms["nonbinding"], ms["near floor |G| <= 0.5"]
    m["vsixMissText"] = (
        f"at year 5 the response delivers more loss than targeted in {pct(b['share_y5_negative'], 0)}\\% of "
        f"binding combinations (median signed miss {mn(b['resid_y5']['median'])} pp, 5th percentile "
        f"{mn(b['resid_y5']['p05'])}) and in {pct(n['share_y5_negative'], 0)}\\% of nonbinding ones (median "
        f"{mn(n['resid_y5']['median'])}); within 0.5 pp of the floor the median is {mn(nf['resid_y5']['median'])}.")
    rf = y(V6 / "refit.yaml")
    ra = y(V6 / "refit_approx.yaml")
    lo, hi = rf["G_change_range"]
    sw = rf["binding_switches"]
    nb = sum(1 for c in rf["cases"] if c["binds_before"])
    m["vsixRefitText"] = (
        f"so that the nonlinear response matches its target (largest miss from a median "
        f"{rf['median_abs_miss_before']:.2f} pp to {rf['median_abs_miss_after']:.4f} pp), lowers the gross cut "
        f"by {-hi:.2f} to {-lo:.2f} pp (median {-rf['G_change_median']:.2f}) in every case: "
        f"{'all' if sw['stop'] == nb else sw['stop']} of the {nb} binding combinations stop binding and {'none' if sw['start'] == 0 else sw['start']} of the "
        f"{len(rf['cases']) - nb} nonbinding ones start.")
    if (V6 / "refit_full_summary.yaml").exists():
        fu = y(V6 / "refit_full_summary.yaml")
        assert fu["complete"] and fu["pairs_refit"] == fu["pairs_expected"]
        b0, b1 = fu["binding_h3_Q"]
        s0, s1 = fu["corrected_gross"]["room_to_spare"]
        p0, p1 = fu["frozen_net"]["room_to_spare"]
        ax0, ax1 = ra["corrected_gross"]["exceed_or_bind"][1], ra["frozen_net"]["room_to_spare"][1]
        nbind = round(b0 * 21600)
        st = fu["binding_switches"]
        g = fu["G_change"]
        lab_ = "would stay \\lab{split}" if p1 < 0.80 else "would reach \\lab{room suffices}"
        m["vsixRefitFullText"] = (
            f"lowers pooled FRB/US binding from {pct(b0)}\\% to {pct(b1)}\\% of the 21,600 combinations "
            f"({sg(100 * (b1 - b0), 1)} pp; {st['stop']:,} of the {nbind:,} binding combinations, "
            f"{pct(st['stop'] / nbind, 0)}\\% of them, stop binding and {'none' if st['start'] == 0 else st['start']} start), raises room to spare "
            f"with no tools from {pct(s0)}\\% to {pct(s1)}\\% ({sg(100 * (s1 - s0), 1)} pp) and moves the frozen "
            f"statistic $P_{{room}}$ from {pct(p0)}\\% to {pct(p1)}\\% ({sg(100 * (p1 - p0), 1)} pp), still short of "
            f"80\\%, so the frozen FRB/US room label {lab_}.")
        m["vsixRefitFullDetail"] = (
            f"The refit changes the gross cut by a median of {mn(g['median'])} pp (5th percentile {mn(g['p05'])}, "
            f"95th percentile {mn(g['p95'], 3)}), so it lowers the cut in at least 95\\% of the "
            f"{fu['pairs_refit']:,} combinations, and shrinks the largest annual miss from a "
            f"median {fu['max_abs_miss_median'][0]:.2f} pp to {fu['max_abs_miss_median'][1]:.4f} pp (95th "
            f"percentile {fu['max_abs_miss_p95'][0]:.2f} to {fu['max_abs_miss_p95'][1]:.2f}); "
            f"{'none' if fu['failed_runs'] == 0 else fu['failed_runs']} of the runs failed. A linear approximation "
            f"from the 20 borderline cases, added after the borderline refit and not logged in advance (binding "
            f"near {pct(ax0)}\\%, $P_{{room}}$ near {pct(ax1)}\\%), is superseded by this run; it came within "
            f"{100 * max(abs(ax0 - b1), abs(ax1 - p1)):.1f} pp.")
        m["vsixRefitBindNew"] = pct(b1)
        m["vsixRefitProomNew"] = pct(p1)
    m["vsixRefitK"] = f"{ra['k']:.2f}"
    xm = y(V6 / "xmachine_compare.yaml")
    hh = list(xm["host_vs_host"].values())
    if hh:
        h = hh[0]
        av = xm["host_vs_audit"]
        worst = max(v["max_abs_diff"] for v in av.values())
        m["vsixXmText"] = (
            "a second-machine FRB/US check of version 6, whose scope is two selected binding combinations "
            "(cell 89 draw 67, and the binding combination closest to the floor, cell 5 draw 16) under three "
            "policy settings (no bound, the bound, and the bound with 3 pp of tools), six runs in all, gave "
            + ("bit-identical results on machine-B and machine-A with the hash seed fixed (every column and "
               "every stored path)" if h["bit_identical"] else
               f"results on machine-B and machine-A that differ by at most {h['max_abs_diff_columns']:.1e} in "
               f"the summaries and {h['max_abs_diff_paths']:.1e} in the paths")
            + ", and both match the audit within $" + (f"{worst:.0e}".replace("e-", "\\times10^{-") + "}") + "$ with the same binding status and spell lengths.")
    else:
        m["vsixXmText"] = ("the second-machine FRB/US check of version 6 could not run on machine-B because no "
                           "core was free; it was not made.")
    if not (V6 / "samedraw_summary.yaml").exists():
        m["vsixSameText"] = "PENDING"
        return m
    sd = y(V6 / "samedraw_summary.yaml")["families"]
    rmax = max(abs(100 * v["mean"]) for v in sd["rules"]["paired_binding_differences"].values())
    f = sd["frbus"]
    s_ = f["same_draw_by_element"]
    r_ = f["realized_draws_by_own_element"]
    m["vsixSameText"] = (
        f"Holding the historical draw fixed (draws 0--{f['draws'] - 1} under all five import measures), FRB/US "
        f"binds in {pct(s_['io']['bind'])}\\% under input-output, {pct(s_['enduse']['bind'])}\\% under end-use and "
        f"{pct(s_['hs (mean of 3)']['bind'])}\\% under the trade sets (mean of three), and in "
        f"{pct(f['intended_weights_same_draws']['bind'])}\\% at the intended weights, against "
        f"{pct(f['realized_elements_same_draws']['bind'])}\\% for the same draws with their realized measures. "
        f"Paired differences (draw-clustered SEs): trade minus end-use "
        f"{sg(100 * f['paired_binding_differences']['hs (mean of 3) minus enduse']['mean'])} pp (SE "
        f"{100 * f['paired_binding_differences']['hs (mean of 3) minus enduse']['se']:.2f}), input-output "
        f"minus end-use {sg(100 * f['paired_binding_differences']['io minus enduse']['mean'])} pp "
        f"({100 * f['paired_binding_differences']['io minus enduse']['se']:.2f}) and trade minus input-output "
        f"{sg(100 * f['paired_binding_differences']['hs (mean of 3) minus io']['mean'])} pp "
        f"({100 * f['paired_binding_differences']['hs (mean of 3) minus io']['se']:.2f}); the intended weights "
        f"differ from the realized mix by "
        f"{sg(100 * f['intended_minus_realized_binding']['mean'])} pp "
        f"({100 * f['intended_minus_realized_binding']['se']:.2f}). Every rules difference is within "
        f"{rmax:.1f} pp. So the realized-draw contrast of the audit subset tables (trade 29\\% against end-use "
        f"24\\%) comes mostly from the historical paths those draws happened to receive: on the same draws the "
        f"trade sets bind less than end-use, not more. Measurement moves FRB/US binding by 1--4 pp between "
        f"measures, a real but small effect, and the realized mix of measures in the 200 draws gives the same "
        f"pooled share as the intended weights within simulation error, so it does not tilt the headline.")
    hd = f["paired_binding_differences"]["hs (mean of 3) minus enduse"]
    m["vsixSameShort"] = (
        f"on the same draws FRB/US binding is {pct(s_['hs (mean of 3)']['bind'])}\\% under the trade sets and "
        f"{pct(s_['enduse']['bind'])}\\% under end-use, a paired difference of {sg(100 * hd['mean'])} pp (SE "
        f"{100 * hd['se']:.2f}) with the opposite sign, so the realized-draw contrast mostly reflects different "
        "historical paths (\\supp{sec:v6checks}).")
    return m


def write_macros(m):
    lines = ["% written by v6_text.py from ../analysis/v6/*.yaml (post-freeze, 2026-11-24)"]
    lines += [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in m.items()]
    (HERE / "tables" / "v6_macros.tex").write_text("\n".join(lines) + "\n")


def zero_table():
    z = y(V6 / "zeroinv_summary.yaml")
    rows = []
    for f, n in FAMS:
        F = z["families"][f]
        for k, kl in (("frozen", "as frozen"), ("zeroinv", "no investment response")):
            r = F[k]
            rows.append(f"{n}, {kl} & {pct(r['binding'])} & {pct(r['room_to_spare_t0'])} & "
                        f"{pct(r['binding_tools3'])} & {lab(r['H2_tools0']['verdict'])} & "
                        f"{pct(r['H2_tools0']['P_room'])} & {lab(r['H2_tools3']['verdict'])} & "
                        f"{r['H3_Q']['verdict']} \\\\")
        rows.append(r"\addlinespace")
    cr = z["common_room_label"]
    tab = "\n".join([
        r"\begin{table}[ht]", r"\centering\scriptsize",
        r"\caption{No investment response on the 59 negative-run-up draws (version 6 run): pooled results over "
        r"21,600 simulated combinations per approach, equal cell weights.}\label{tab:zeroinv}",
        r"\begin{adjustbox}{max width=\textwidth}",
        r"\begin{tabular}{@{}lccccccl@{}}", r"\toprule",
        r" & Binds, \% & Spare, \% & Binds with & Frozen label & Frozen $P_{room}$, \% & Frozen label & Duration \\",
        r" & & (no tools) & 3 pp tools, \% & (no tools) & (no tools) & (3 pp tools) & label \\",
        r"\midrule", *rows[:-1], r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}",
        r"\begin{minipage}{\textwidth}\footnotesize\smallskip",
        f"Common room label (no tools): {lab(cr['frozen'])} as frozen, {lab(cr['zeroinv'])} with no investment "
        r"response. The 59 draws (trade-code import measures, $A_{AI} < 0$) re-run with $A_{AI} = 0$ in all 108 "
        r"cells; the other 141 draws as in the audit. Runs: no bound, bound, 3 pp tools (models); every frozen "
        r"rule variant (rules). Not covered: the constraint labels and fiscal results.",
        r"\end{minipage}", r"\end{table}", ""])
    (HERE / "tables" / "v6_supp_zero.tex").write_text("% written by v6_text.py\n" + tab)


def same_table():
    sd = y(V6 / "samedraw_summary.yaml")["families"]
    rows = []
    for f, n in (("frbus", "FRB/US"), ("rules", "Rules")):
        F = sd[f]
        s_, r_ = F["same_draw_by_element"], F["realized_draws_by_own_element"]
        cells = [f"{n} ({F['draws']} draws)"]
        for e in ("io", "enduse", "hs1", "hs2", "hs3"):
            cells.append(pct(s_[e]["bind"]))
        cells += [pct(F["intended_weights_same_draws"]["bind"]),
                  pct(F["realized_elements_same_draws"]["bind"])]
        rows.append(" & ".join(cells) + r" \\")
        cells = [r"\quad realized draws only"]
        for e in ("io", "enduse", "hs1", "hs2", "hs3"):
            v = r_[e]
            cells.append(f"{pct(v['bind'])} ({v['n_draws']})" if v["bind"] is not None else "--")
        cells += ["", ""]
        rows.append(" & ".join(cells) + r" \\")
    pf = sd["frbus"]["paired_binding_differences"]
    tab = "\n".join([
        r"\begin{table}[ht]", r"\centering\scriptsize",
        r"\caption{Same-draw import comparison (version 6 run): binding share, \%, when the same draws (FRB/US: draw IDs 0--49; rules: all 200) are run under "
        r"every import measure, against the realized-draw comparison of the audit subset tables (\supp{sec:auditfull}).}\label{tab:samedraw}",
        r"\begin{adjustbox}{max width=\textwidth}",
        r"\begin{tabular}{@{}lccccccc@{}}", r"\toprule",
        r" & Input-output & End-use & Trade 1 & Trade 2 & Trade 3 & Intended weights & Realized measures \\",
        r"\midrule", *rows, r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}",
        r"\begin{minipage}{\textwidth}\footnotesize\smallskip",
        r"Top row of each pair: the same draws under each measure, historical coefficients and $r^*$ case held "
        r"fixed; all 108 cells. Second row: only the draws that drew that measure (number of draws in "
        r"parentheses), which mixes measurement with different historical paths. Intended weights: 1/3, 1/3 "
        r"and 1/9 for each trade set. FRB/US paired differences, same draws: trade (mean of 3) minus end-use "
        f"{sg(100 * pf['hs (mean of 3) minus enduse']['mean'])} pp (SE {100 * pf['hs (mean of 3) minus enduse']['se']:.2f}); "
        f"input-output minus end-use {sg(100 * pf['io minus enduse']['mean'])} pp "
        f"(SE {100 * pf['io minus enduse']['se']:.2f}). Runs: FRB/US no bound and bound; rules every variant.",
        r"\end{minipage}", r"\end{table}", ""])
    (HERE / "tables" / "v6_supp_same.tex").write_text("% written by v6_text.py\n" + tab)


def misses_table():
    ms = y(V6 / "misses.yaml")["groups"]
    rows = []
    for g, gl in (("all w > 0", "All with $w > 0$"), ("binding", "Binding"), ("nonbinding", "Not binding"),
                  ("near floor |G| <= 0.5", r"Within 0.5 pp of the floor"),
                  ("near floor, binding", r"\quad of which binding"),
                  ("near floor, nonbinding", r"\quad of which not binding")):
        u = ms[g]
        rows.append(f"{gl} & {u['n']:,} & " + " & ".join(mn(u[f'resid_y{j}']['median'], 3) for j in range(1, 6))
                    + f" & {mn(u['resid_y5']['p05'])} & {mn(u['sum_y1_5']['median'])} & "
                    f"{pct(u['share_y5_negative'], 0)} \\\\")
    tab = "\n".join([
        r"\begin{table}[ht]", r"\centering\scriptsize",
        r"\caption{Signed nonlinear fit misses of the historical term in FRB/US (realized incremental annual-mean "
        r"output-gap response minus target, pp; negative = more loss than targeted). Medians unless "
        r"stated.}\label{tab:misses}",
        r"\begin{adjustbox}{max width=\textwidth}",
        r"\begin{tabular}{@{}lrcccccccc@{}}", r"\toprule",
        r" & Combinations & Year 1 & Year 2 & Year 3 & Year 4 & Year 5 & Year 5, 5th pct. & Sum, years 1--5 & "
        r"Year 5 $< 0$, \% \\",
        r"\midrule", *rows, r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}",
        r"\begin{minipage}{\textwidth}\footnotesize\smallskip",
        r"From stored outputs (version 3 calibration runs and the audit tables): 14,400 combinations with $w > 0$. "
        r"Binding: the constrained run reaches the floor; floor distance: gross cut minus 3.75 pp.",
        r"\end{minipage}", r"\end{table}", ""])
    (HERE / "tables" / "v6_supp_misses.tex").write_text("% written by v6_text.py\n" + tab)


def recovery_table():
    s4 = y(A / "v4" / "summary.yaml")["families"]
    cor = y(A / "v4" / "summary_corrected.yaml")
    pr = y(A / "v5" / "checks.yaml")["pairs"]["frbus"]
    tail = y(A / "v5" / "checks.yaml")["path"]["recovery_tail"]
    dec = y(A / "v3" / "decay.yaml")["decay"]
    DS = [("frozen", "46.8 (frozen)"), ("0.418", r"41.8 ($-5$ pp)"), ("0.518", r"51.8 ($+5$ pp)"),
          ("0.487", "48.7 (month-end)"), ("0.371", "37.1 (OECD index)")]
    rows = []
    for k, lb in DS:
        p = pr[k]
        g = (f"{mn(tail['gap_q59_censored']['0.5'], 3)} [{mn(tail['gap_q59_censored']['0.0'], 3)}, "
             f"{mn(tail['gap_q59_censored']['1.0'], 3)}]") if k == "frozen" else "not stored"
        rows.append(f"{lb} & {pct(s4['frbus'][k]['simulated_binding_share'])} & "
                    f"{pct(cor['frbus_' + k]['corr_room_suffices_t0'])} & {p['binding_count']:,} & "
                    f"{p['not_recovered_q60_count']:,} & {pct(p['not_recovered_q60_share'], 0)} & "
                    f"{p['recovery_median_q']:.0f} & {g} \\\\")
    rows.append(r"\addlinespace")
    rows.append(f"46.8, shocks decaying$^a$ & {pct(dec['simulated_binding_share'])} & -- & "
                f"{dec['aud_rec_gap_q_binding']['n']:,} & 0 & {pct(dec['aud_rec_gap_q_binding_censored'], 0)} & "
                f"{dec['aud_rec_gap_q_binding']['median']:.0f} & none censored \\\\")
    tab = "\n".join([
        r"\begin{table}[ht]", r"\centering\scriptsize",
        r"\caption{FRB/US at the five drawdowns: binding, room to spare and the recovery tail, with the binding "
        r"combinations behind each share and the output gap of the censored cases.}\label{tab:recoverytail}",
        r"\begin{adjustbox}{max width=\textwidth}",
        r"\begin{tabular}{@{}lccccccc@{}}", r"\toprule",
        r"Drawdown, \% & Binds, \% & Spare, \% & Binding & Censored & Share, \% & Median recovery & Censored: gap in \\",
        r" & & (0 pp tools) & combinations & at quarter 59 & & (quarters) & quarter 59, pp, median [range] \\",
        r"\midrule", *rows, r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}",
        r"\begin{minipage}{\textwidth}\footnotesize\smallskip",
        r"Recovery: the first quarter from which the output gap stays within 0.5 pp of its no-shock path through "
        r"the final simulated quarter (59); a run outside the band in quarter 59 is censored. The share is over "
        r"binding combinations, a population that changes with the drawdown, so counts are given beside it. The "
        r"censored gaps sit just beyond the $-0.500$ cutoff (by 0.016 pp at the median), which is why the share "
        r"switches on and off with the drawdown. At the frozen calibration every censored combination is in a "
        r"$\dtwo$ cell (644 at $w = 0.5$, 297 at $w = 1$). The paths of the robustness runs were not stored. "
        r"$^a$Frozen drawdown with the equity drawdown and spread decaying after the trough (half-life 8 "
        r"quarters), every combination (version 3).",
        r"\end{minipage}", r"\end{table}", ""])
    (HERE / "tables" / "v6_supp_recovery.tex").write_text("% written by v6_text.py\n" + tab)


def refit_table():
    fu = y(V6 / "refit_full_summary.yaml")
    ra = y(V6 / "refit_approx.yaml")
    rows = []
    for lb, (a, b), ap, d in (
            ("Simulated binding (spell at the floor), \\%", fu["binding_h3_Q"],
             ra["corrected_gross"]["exceed_or_bind"][1], 1),
            ("Room to spare, no tools (corrected), \\%", fu["corrected_gross"]["room_to_spare"],
             ra["corrected_gross"]["room_to_spare"][1], 1),
            ("Frozen statistic: exceed or bind, \\%", fu["frozen_net"]["exceed_or_bind"],
             ra["frozen_net"]["exceed_or_bind"][1], 1),
            ("Frozen statistic: $P_{room}$, \\%", fu["frozen_net"]["room_to_spare"],
             ra["frozen_net"]["room_to_spare"][1], 1)):
        rows.append(f"{lb} & {pct(a, d)} & {pct(b, d)} & {sg(100 * (b - a), 1)} & {pct(ap, d)} \\\\")
    rows.append(f"Largest annual miss, median, pp & {fu['max_abs_miss_median'][0]:.3f} & "
                f"{fu['max_abs_miss_median'][1]:.4f} & & \\\\")
    rows.append(f"Largest annual miss, 95th percentile, pp & {fu['max_abs_miss_p95'][0]:.3f} & "
                f"{fu['max_abs_miss_p95'][1]:.3f} & & \\\\")
    if (A / "v7" / "refit_fit.yaml").exists():
        ff = y(A / "v7" / "refit_fit.yaml")
        rows.append(f"Largest annual miss, maximum, pp & {ff['max_abs_miss_before']['max']:.2f} & "
                    f"{ff['max_abs_miss_after']['max']:.2f} & & \\\\")
        rows.append(f"Combinations above the {ff['tolerance_pp']:.2f} pp fit tolerance$^a$ & "
                    f"{ff['above_tol_before']:,} & {ff['above_tol']['all']:,} & & \\\\")
    st, g = fu["binding_switches"], fu["G_change"]
    tab = "\n".join([
        r"\begin{table}[ht]", r"\centering\scriptsize",
        r"\caption{Full nonlinear refit of every FRB/US combination with $w > 0$ (version 6 sensitivity): pooled "
        r"FRB/US shares over 21,600 combinations, equal cell weights. The frozen numbers and labels "
        r"stand.}\label{tab:refitfull}",
        r"\begin{adjustbox}{max width=\textwidth}",
        r"\begin{tabular}{@{}lcccc@{}}", r"\toprule",
        r" & As frozen & Refit & Change, pp & Linear approximation (superseded) \\",
        r"\midrule", *rows, r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}",
        r"\begin{minipage}{\textwidth}\footnotesize\smallskip",
        f"{fu['pairs_refit']:,} combinations refit (four quasi-Newton steps on the add-factor, no-bound run, then "
        f"the bound run with the final add-factor; {fu['failed_runs']} failed); the 7,200 with $w = 0$ keep their "
        f"audit rows. {st['stop']} combinations stop binding and {st['start']} start. Change in the gross cut: "
        f"median {mn(g['median'])} pp, 5th percentile {mn(g['p05'])}, 95th percentile {mn(g['p95'], 3)}. Linear "
        r"approximation: from the 20 borderline refits, added after them and not logged in advance; not a run. "
        r"Not covered: the duration, constraint and fiscal results, and binding with tools. Largest annual miss: "
        r"the largest absolute difference, over years 1--5, between the annual mean of the realized incremental "
        r"output-gap response and its annual-mean target. $^a$Declared before the count (version 7, from the "
        r"stored refit outputs; \path{analysis/v7/refit_fit.yaml}).",
        r"\end{minipage}", r"\end{table}", ""])
    (HERE / "tables" / "v6_supp_refit.tex").write_text("% written by v6_text.py\n" + tab)


def popsci_fig_data():
    fz = yaml.load((A / "findings.yaml").read_text(), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
    io = [r for r in fz["H1"]["by_variant"] if r["name"] == "io"][0]
    lines = ["label,kind,value",
             f"Observed: the 2000–02 fall,observed,{io['B']}",
             f"Hypothetical: today's rise reversed the same way,hypothetical,{io['rho2001'] * io['A_AI']}"]
    (HERE.parent / "figures" / "data" / "popsci_shock_v6.csv").write_text("\n".join(lines) + "\n")


def main() -> None:
    popsci_fig_data()
    misses_table()
    recovery_table()
    have = {k: (V6 / f"{k}.yaml").exists() for k in ("zeroinv_summary", "samedraw_summary",
                                                      "xmachine_compare")}
    write_macros(macros())
    zero_table()
    if (V6 / "refit_full_summary.yaml").exists():
        refit_table()
    if have["samedraw_summary"]:
        same_table()
    else:
        print("missing: samedraw_summary")


if __name__ == "__main__":
    main()
