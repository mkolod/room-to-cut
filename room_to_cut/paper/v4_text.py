"""Manuscript v4: write tables/v4_drawdown.tex (the drawdown robustness table) and
tables/v4_macros.tex from ../analysis/v4/*.yaml (post-freeze, decided 2026-11-23).
Presentation only; a family whose runs have not been made shows "not yet run".

Run from this directory: python v4_text.py
"""
from __future__ import annotations

from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
V4 = HERE.parent / "analysis" / "v4"
LAB = {"rules": "Rules", "nk": "NK", "frbus": "FRB/US"}
DS = [("frozen", r"46.8 (frozen)"), ("0.418", r"41.8 ($-5$ pp)"), ("0.518", r"51.8 ($+5$ pp)"),
      ("0.487", r"48.7 (month-end)"), ("0.371", r"37.1 (OECD index)")]


def pct(x, d=1):
    return f"{100 * x:.{d}f}"


def n(x, d=1):
    return f"{x:.{d}f}".replace("-", "$-$")


def main() -> None:
    s = yaml.safe_load((V4 / "summary.yaml").read_text())
    d2 = yaml.safe_load((V4 / "d2000.yaml").read_text())
    cor = yaml.safe_load((V4 / "summary_corrected.yaml").read_text())
    rows = []
    for fam in ("rules", "nk", "frbus"):
        fo = s["families"][fam]
        for k, lab in DS:
            r = fo.get(k)
            name = LAB[fam] if k == "frozen" else ""
            if not isinstance(r, dict):
                rows.append(f"{name} & {lab} & \\multicolumn{{7}}{{l}}{{not run}} \\\\")
                continue
            cr = cor[f"{fam}_{k}"]
            sw = "--" if k == "frozen" else str(r["cells_switching_status"]["n"])
            h3 = r["H3_Q"]
            rows.append(f"{name} & {lab} & {sw} & {r['cells_at_least_half_bind']} & "
                        f"{pct(r['simulated_binding_share'])} & {pct(cr['corr_room_suffices_t0'])} / "
                        f"{pct(cr['corr_room_suffices_t1'])} & {n(h3.get('mean', float('nan')))} & "
                        f"{h3['verdict'].replace(' detected', '')} & {r['H2_tools0']['verdict'].replace(' by a practical margin', '').replace('inconclusive (split)', 'split').replace('room suffices', 'suffices')} \\\\")
        if fam != "frbus":
            rows.append(r"\addlinespace")
    tab = "\n".join([
        r"\begin{table}[t]", r"\centering\scriptsize",
        r"\caption{Robustness (post-freeze): the 36 $\dtwo$ cells re-run with another drawdown, the other 72 "
        r"cells and every draw unchanged, equal cell weights. Switches: $\dtwo$ cells whose lower-bound "
        r"status (at least half of the cell's 200 draws bind) changes; cells binding: of 108. Binding: share "
        r"of the 21,600 scenarios reaching the floor. Room to spare: corrected share with the gross cut at least "
        r"0.5 pp below the room, with 0 / 1 pp of assumed tools. $\Delta Q$: mean spell minus 28 quarters where "
        r"the bound binds, with its preregistered label (shorter: shorter detected). Room label: the frozen H2 statistic and label. "
        r"The frozen rows reproduce the frozen record and the audit.}\label{tab:drawdown}",
        r"\begin{tabular}{@{}llccccccl@{}}", r"\toprule",
        r"Approach & Drawdown, \% & Switches & Cells & Binding, \% & Room to spare, \% & $\Delta Q$ & $\Delta Q$ label & Room label \\",
        r"\midrule", *rows, r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    (HERE / "tables" / "v4_drawdown.tex").write_text("% written by v4_text.py from ../analysis/v4/\n" + tab)
    e, sh = d2["erp_b95"], d2["shiller_frozen"]
    m = "% written by v4_text.py from ../analysis/v4/ (post-freeze, 2026-11-23)\n"
    m += f"\\newcommand{{\\vfERP}}{{{100 * e['value']:.2f}\\%}}\n"
    m += f"\\newcommand{{\\vfShiller}}{{{100 * sh['config_value']:.2f}\\%}}\n"
    (HERE / "tables" / "v4_macros.tex").write_text(m)
    print("v4 tables written")


if __name__ == "__main__":
    main()
