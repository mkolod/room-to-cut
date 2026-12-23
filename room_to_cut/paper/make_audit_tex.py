"""Write tables/audit_macros.tex and tables/audit_*.tex from the post-freeze
audit (deviation 1): ../analysis/audit/reproduction.json and audit_results.yaml. Presentation only;
nothing is estimated. Before the audit has run (or if its reproduction was not bit-identical) every
macro reads "[audit pending]" and the tables are placeholders.

Run from this directory: python make_audit_tex.py
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
AUD = HERE.parent / "analysis" / "audit"
TAB = HERE / "tables"
FAM = {"rules": "Rules", "nk": "NK", "frbus": "FRB/US"}
PENDING = r"\tbd{audit pending}"


def macro(name, body):
    return f"\\newcommand{{\\{name}}}{{{body}}}\n"


def pending() -> None:
    TAB.mkdir(exist_ok=True)
    m = "% written by make_audit_tex.py: the audit has not produced results yet\n"
    for n in ("audRecIntro", "auSimThreeR", "auSimThreeN", "auSimThreeF", "auReproSentence",
              "auCOneText", "auCTwoText", "auCThreeText", "auCFourText", "auCFiveText",
              "auInterpRoom", "auInterpRecovery", "auSuppText", "auPopRoom", "auPopRecovery",
              "auPopFigCaption"):
        m += macro(n, PENDING)
    m += macro("auToolsFigure", "../figures/h2_room.pdf")
    m += macro("auPopFigure", "../figures/h2_room.pdf")
    (TAB / "audit_macros.tex").write_text(m)
    for t in ("audit_c1", "audit_c3", "audit_c4", "audit_supp"):
        (TAB / f"{t}.tex").write_text("\\begin{tabular}{l}\\tbd{audit pending}\\\\\\end{tabular}\n")


def main() -> None:
    rep = AUD / "reproduction.json"
    res = AUD / "audit_results.yaml"
    tol = AUD / "reproduction_tolerance.json"
    ok = rep.exists() and (json.loads(rep.read_text()).get("bit_identical") or (
        tol.exists() and json.loads(tol.read_text()).get("accepted_under_deviation_2_revised")))
    if not ok or not res.exists():
        pending()
        print("audit pending: placeholders written")
        return
    from audit_text import write_all          # composed after the results were read
    r = json.loads(rep.read_text())
    if tol.exists():
        r["tolerance"] = json.loads(tol.read_text())
    write_all(r, yaml.safe_load(res.read_text()), TAB)
    print("audit tables and macros written")


if __name__ == "__main__":
    main()
