"""Manuscript v3: write tables/v3_macros.tex from the deviation-3 outputs in
../analysis/v3/*.yaml (post-freeze). Presentation only. A run that has not produced its yaml yet gives
"[v3 run pending]".

Run from this directory: python v3_text.py
"""
from __future__ import annotations

from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
V3 = HERE.parent / "analysis" / "v3"
PEND = r"\tbd{v3 run pending}"


def ld(name):
    f = V3 / f"{name}.yaml"
    return yaml.safe_load(f.read_text()) if f.exists() else None


def n(x, d=2):
    if x is None:
        return "--"
    if abs(x) < 0.5 * 10 ** (-d):
        x = 0.0
    return f"{x:.{d}f}".replace("-", "$-$")


def lp(x, d=1):
    """A log ratio x as a percent change, 100(exp(x) - 1) (house rule: percent, not log points)."""
    import math
    return "--" if x is None else n(100 * (math.exp(x) - 1), d) + "\\%"


def pct(x):
    return "--" if x is None else f"{100 * x:.0f}\\%"


def macro(k, v):
    return f"\\newcommand{{\\{k}}}{{{v}}}\n"


def main() -> None:
    post, fitted, matched = ld("post"), ld("fitted"), ld("matched")
    calib, anch, decay, chan, fisc = ld("calib_post"), ld("anchored_post"), ld("decay"), ld("channels"), ld("fiscal_off")
    m = "% written by v3_text.py from ../analysis/v3/ (deviation 3, post-freeze)\n"
    m += macro("auMcond", n(post["credit_basis"]["condition_number"]) if post else PEND)
    if post:
        f = {k: post[k] for k in ("rules", "nk", "frbus")}
        lab = {"rules": "rules", "nk": "NK", "frbus": "FRB/US"}

        def mt(x):
            return "not reached by 3 pp" if x is None else f"{x:.2f} pp"
        m += macro("auVthreeTools",
                   "room to spare in at least 80\\% of scenarios (the frozen convention) needs "
                   + ", ".join(f"{mt(f[k]['min_tools_room_suffices_0.8'])} ({lab[k]})" for k in ("frbus", "rules", "nk"))
                   + "; at 2 pp the shares with room to spare are " + ", ".join(
                       f"{pct(f[k]['S_at']['2'])} ({lab[k]})" for k in ("frbus", "rules", "nk"))
                   + ". Binding in at most 10\\% of scenarios needs " + ", ".join(
                       f"{mt(f[k]['min_tools_exceedance_le_0.10'])} ({lab[k]})" for k in ("frbus", "rules", "nk"))
                   + "; at most 5\\% needs " + ", ".join(
                       f"{mt(f[k]['min_tools_exceedance_le_0.05'])} ({lab[k]})" for k in ("frbus", "rules", "nk"))
                   + f" (FRB/US binds in {pct(f['frbus']['B_at']['3'])} at 3 pp).")
    else:
        m += macro("auVthreeTools", PEND)
    if fitted:
        a5, t5 = fitted["fitted_a"]["y5"], fitted["target"]["y5"]
        a4 = fitted["fitted_a"]["y4"]
        m += macro("auVthreeFitted",
                   f"For scenarios with $w > 0$ the year-5 target is a median {n(t5['median'])} pp of GDP "
                   f"(5th--95th percentile {n(t5['p05'])} to {n(t5['p95'])}), and the fitted add-factor in "
                   f"years 4--5 has a median of about {n(a5['median'], 1)} pp of GDP at an annual rate "
                   f"(5th percentile {n(a4['p05'], 1)} to {n(a5['p05'], 1)}; extreme {n(min(a4['min'], a5['min']), 1)}), "
                   "several times the 0.44 pp investment run-up being reversed.")
    else:
        m += macro("auVthreeFitted", PEND)
    if calib:
        r = calib["max_abs_resid_pp"]
        m += macro("auVthreeCalibShort",
                   f"over {calib['pairs']:,} scenarios the largest annual residual has a median of "
                   f"{n(r['median'], 3)} pp (95th percentile {n(r['p95'], 3)}).")
        rr = calib["relative_resid"]
        y = calib["after_year5_mean_response_y6_10"]
        m += macro("auVthreeCalib",
                   "The basis fit is exact only in its linear approximation. Running FRB/US without the bound "
                   f"and without the historical term for every scenario with $w > 0$ ({calib['pairs']:,} solves) "
                   "and differencing against the full no-bound run gives the incremental output response the "
                   "nonlinear model actually delivers. Its gap from the historical target, in annual means for "
                   f"years 1--5, has a median largest error of {n(r['median'], 3)} pp of GDP (95th percentile "
                   f"{n(r['p95'], 3)}, maximum {n(r['max'], 3)}), or {pct(rr['median'])} of the largest target "
                   f"in the median scenario ({pct(rr['p95'])} at the 95th percentile). In years 6--10, after the "
                   f"add-factor has ended, the incremental response averages {n(y['median'], 2)} pp (5th--95th "
                   f"percentile {n(y['p05'], 2)} to {n(y['p95'], 2)}): the model's own propagation, not a held "
                   "target. The historical targets are real GDP per capita at annual horizons; the models match "
                   "annual means of the quarterly output gap, which treats per-capita GDP growth and potential "
                   "as unaffected by the bust.")
    else:
        m += macro("auVthreeCalibShort", PEND)
        m += macro("auVthreeCalib", PEND)
    if chan:
        g = {k: chan[k]["all"]["simulated_binding_share"] for k in chan if isinstance(chan[k], dict) and "all" in chan[k]}
        m += macro("auVthreeChannelsIntro",
                   "Removing channels one at a time on a quarter of the draws, where the full design binds in 26\\%, binding in FRB/US is "
                   f"{pct(g.get('no_historical'))} without the historical term, {pct(g.get('no_wealth'))} without the "
                   f"wealth channel and {pct(g.get('no_spread'))} without the spread channel; with the historical "
                   f"term alone (no wealth or spread channel) it is {pct(g.get('historical_only'))}.")
        m += macro("auVthreeChannelsSection",
                   "Removing channels one at a time (draws 0--49 of every cell\\dev) gives FRB/US binding shares of "
                   f"{pct(g.get('no_historical'))} without the historical term, {pct(g.get('no_wealth'))} without "
                   f"the wealth channel, {pct(g.get('no_spread'))} without the spread channel and "
                   f"{pct(g.get('historical_only'))} with the historical term alone (Section~\\ref{{sec:v3}}).")
        rows = []
        for k, lab in (("no_historical", "historical term removed"), ("no_wealth", "wealth channel removed"),
                       ("no_spread", "spread channel removed"), ("historical_only", "historical term only")):
            x = chan.get(k)
            if x:
                bw = x["by_w"]
                rows.append(f"{lab}: {pct(x['all']['simulated_binding_share'])} overall "
                            f"({pct(bw['0']['simulated_binding_share'])}, {pct(bw['0.5']['simulated_binding_share'])}, "
                            f"{pct(bw['1']['simulated_binding_share'])} at $w$ = 0, 0.5, 1)")
        m += macro("auVthreeChannels",
                   "FRB/US nobound and bound runs on draws 0--49 of every cell (5,400 scenarios each), with one "
                   "channel removed at a time, give binding shares of: " + "; ".join(rows) + ". On the same draws "
                   "the full design binds in 26\\% (0\\%, 23\\%, 57\\% at $w$ = 0, 0.5, 1). Removing the "
                   "historical term is the same as setting $w = 0$, where nothing binds; the comparison shows how "
                   "much of the remaining risk the explicit wealth and spread channels carry once the historical "
                   "term is present, which is the overlap the double-counting concern is about. A jointly "
                   "calibrated alternative that nets the explicit channels out of the historical target was not "
                   "attempted.")
    else:
        for k in ("auVthreeChannelsIntro", "auVthreeChannelsSection", "auVthreeChannels"):
            m += macro(k, PEND if k == "auVthreeChannels" else "")
    if decay:
        d = decay["decay"]
        rq = d.get("aud_rec_gap_q_binding") or {}
        m += macro("auVthreeDecay",
                   "The frozen design holds the equity drawdown and the BBB spread at their trough levels for "
                   "the whole horizon. Letting both decay after the trough with a half-life of 8 quarters (FRB/US, "
                   f"every scenario) gives a binding share of {pct(d['simulated_binding_share'])} (frozen 27\\%) and, "
                   f"where the bound binds, a median output recovery of {n(rq.get('median'), 0)} quarters "
                   f"(frozen design: 25), with {pct(d.get('aud_rec_gap_q_binding_censored'))} not recovered by "
                   "quarter 60. The difference between the two is the part of the slow recovery that the held "
                   "shocks build in, as distinct from the model's endogenous dynamics.")
    else:
        m += macro("auVthreeDecay", PEND)
    if anch:
        x, dd = anch["anchored_same_gap"], anch["learning_minus_anchored"]
        m += macro("auVthreeAnchored",
                   "The frozen de-anchoring case changes two things: expectations start 1 pp above target and "
                   "follow a learning rule. Starting 1 pp above target with anchored expectations (FRB/US, every "
                   f"scenario) raises the cumulative loss by {lp(x['median'])} (90\\% band "
                   f"{lp(x['lo'])} to {lp(x['hi'])}) against the bound run; the learning case raises it by a further "
                   f"{lp(dd['median'])} ({lp(dd['lo'])} to {lp(dd['hi'])}). The second number is the effect of "
                   "weaker anchoring itself.")
    else:
        m += macro("auVthreeAnchored", PEND)
    if fisc:
        b = fisc["binding_pairs_rule_on"]
        m += macro("auVthreeFiscal",
                   "Running the 1 pp purchase program with the tax rule off on every scenario allows a pair-by-pair "
                   "comparison instead of medians over different sets. Where the bound binds (rule on), the "
                   f"60-quarter output gain is {n(b['gain60_on']['median'])} pp-quarters with the rule on and "
                   f"{n(b['gain60_off']['median'])} with it off, a paired difference of "
                   f"{n(b['gain60_off_minus_on']['median'])} (90\\% band {n(b['gain60_off_minus_on']['p05'])} to "
                   f"{n(b['gain60_off_minus_on']['p95'])}); over 20 quarters the gains are "
                   f"{n(b['gain20_on']['median'])} and {n(b['gain20_off']['median'])}. Gradual or delayed "
                   "stabilization was not run, and none of this is a welfare comparison.")
    else:
        m += macro("auVthreeFiscal", PEND)
    if matched:
        def row(x):
            return (f"$\\\\Pnet$ {n(x['H2_tools0']['P_bind'])}, binding {n(x['share_binding'])}, "
                    f"median net cut {n(x['C_median'])}")
        m += macro("auVthreeMatched",
                   "The point-input sensitivities of Table~\\ref{tab:sens} had no matching primary run. On the same "
                   "central draw the primary specification gives: FRB/US "
                   + row(matched["frbus_primary"]) + "; rules " + row(matched["rules_primary"]) + "; NK "
                   + row(matched["nk_primary"]) + ". Each sensitivity is differenced against it in \\matchedtab{}.")
    else:
        m += macro("auVthreeMatched", PEND)
    tv, nkd, wl = ld("tools_verify"), ld("nk_diag"), ld("wealth")
    if tv:
        m += macro("auVthreeToolsVerify", "; ".join(
            f"at $T = {k[2:]}$ the constrained runs bind in {pct(v['simulated_binding'])} of "
            f"{v['pairs']:,} scenarios against {pct(v['gross_exceedance'])} on the unconstrained-path "
            f"measure ({v['disagreements']} scenarios disagree)" for k, v in tv.items()
            if isinstance(v, dict) and "pairs" in v) + ".")
    else:
        m += macro("auVthreeToolsVerify", PEND)
    if nkd:
        P_ = nkd["pairs"]
        def cnt(key, f):
            return sum(1 for r in P_ if isinstance(r.get(key), dict) and f(r[key]))
        npairs = len(P_)
        m += macro("auVthreeNKdiag",
                   f"On {npairs} sampled explosive runs, all of which start at the floor in quarter 0: with "
                   f"a 300-quarter solve horizon instead of 200, {cnt('horizon_300', lambda x: x.get('start') == 0)} "
                   f"still start at the floor in quarter 0 and {cnt('horizon_300', lambda x: x.get('min_gap', 0) < -10)} "
                   "remain explosive; with the shocks delayed by 8 quarters, "
                   f"{cnt('delayed_8q', lambda x: x.get('start') == 0)} start at the floor in quarter 0 and "
                   f"{cnt('delayed_8q', lambda x: x.get('min_gap', 0) < -10)} remain explosive; under sequential "
                   "revelation, where the shocks become known only as they occur, "
                   f"{cnt('sequential', lambda x: x.get('min_gap', 0) < -10)} are explosive and "
                   f"{cnt('sequential', lambda x: x.get('spell', 0) > 0)} reach the floor at all "
                   f"({cnt('sequential', lambda x: 'failed' in x)} failed to solve). "
                   "The explosive behavior therefore survives a longer horizon, a later start of the shocks "
                   "and sequential revelation (in which agents still expect the current shock to persist), so "
                   "it is not an artifact of the terminal horizon or of the starting conditions: it is the "
                   "model's response to a wedge expected to persist while the rate is at the floor, the "
                   "forward-guidance puzzle. That runs bind in quarter 0 even when the shocks start 8 quarters "
                   "later shows that foreseeing the wedge is enough. Sequential revelation carries only the "
                   "policy-rate lag between quarters, so it is a diagnostic, not an alternative solution. The "
                   "200-quarter solve carries the shocks for 60 quarters; after quarter 60 they are zero, and "
                   "all variables return to the steady state by quarter 200.")
    else:
        m += macro("auVthreeNKdiag", PEND)
    if wl:
        ex = wl["impulse_example"]
        r, k = wl["rules"], wl["nk_draws_0_49"]
        m += macro("auVthreeWealth",
                   "For a 40\\% drawdown over 8 quarters ($W_0/Y$ = " + n(wl["W0_over_Y"]) + "), the cumulative "
                   "spending effect over 60 quarters is " + ", ".join(
                       f"{n(ex[f]['cumulative_pp_gdp_years_60q'])} pp of GDP-years ({lab})" for f, lab in
                       (("one_time_total", "one-time, frozen"), ("decaying", "decaying, half-life 4 quarters"),
                        ("permanent_flow", "lasting flow"))) +
                   ". On identical draws the rules' binding share is " + ", ".join(
                       f"{pct(r[f]['binding'])} ({lab})" for f, lab in
                       (("one_time_total", "one-time"), ("decaying", "decaying"), ("permanent_flow", "lasting"))) +
                   "; the NK model's (draws 0--49, fragility diagnostic) is " + ", ".join(
                       f"{pct(k[f]['binding'])}" for f in ("one_time_total", "decaying", "permanent_flow")) + ".")
    else:
        m += macro("auVthreeWealth", PEND)
    m += macro("auSurvivalFigure", "../figures/v3_survival.pdf")
    (HERE / "tables" / "v3_macros.tex").write_text(m.replace("\\\\Pnet", "\\Pnet"))
    tab = "\\begin{tabular}{l}\\tbd{v3 run pending}\\\\\\end{tabular}\n"
    if matched:
        fz = yaml.safe_load((HERE.parent / "analysis" / "findings.yaml").read_text())["sensitivity"]
        lines = [r"\begin{tabular}{@{}lcccccc@{}}", r"\toprule",
                 r"Run & $\Pnet$ & Binding & Median net cut & $\Delta\Pnet$ & $\Delta$ binding & $\Delta$ median \\",
                 r"\midrule"]
        for fam, lab in (("frbus", "FRB/US"), ("rules", "Rules"), ("nk", "NK")):
            base = matched[f"{fam}_primary"]
            lines.append(f"{lab}, primary (matched) & {n(base['H2_tools0']['P_bind'])} & {n(base['share_binding'])} & "
                         f"{n(base['C_median'])} & & & \\\\")
            for k, v in fz.items():
                if k.startswith(fam + "_") and "H2_tools0" in v:
                    nm = k[len(fam) + 1:].replace("_", " ")
                    lines.append(f"\\quad {nm} & {n(v['H2_tools0']['P_bind'])} & {n(v['share_binding'])} & "
                                 f"{n(v['C_median'])} & {n(v['H2_tools0']['P_bind'] - base['H2_tools0']['P_bind'])} & "
                                 f"{n(v['share_binding'] - base['share_binding'])} & {n(v['C_median'] - base['C_median'])} \\\\")
        lines += [r"\bottomrule", r"\end{tabular}"]
        tab = "\n".join(lines) + "\n"
    (HERE / "tables" / "v3_matched.tex").write_text(tab)
    print("v3 macros written")


if __name__ == "__main__":
    main()
