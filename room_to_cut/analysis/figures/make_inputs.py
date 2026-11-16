"""Tidy inputs for the figures, read from the stored record only.

Presentation only ([internal file]): no estimation, no model run, no data read.

Preregistered (frozen record, tag prereg-v2, run 2026-10-26): `findings.yaml`. H1-H4 bands are
the stored 5th-95th percentiles (90%) and medians of the Monte Carlo; no 50% or 95% band and no
draws are stored, so none is drawn (the per-draw table was not saved; see FIGURES in METHODS.md).
H1 is the exception: its band is a weighted quantile over the five stored import variants, which
are written here as its full distribution.

JST contrast: stored estimate, SE, 90% wild-cluster-bootstrap-t interval and p. The t(G - 1)
intervals (G = 16 countries) at 50/90/95% are computed from the stored SE, as in
reporting_2026-10-26.md section 5 ("computed", not the frozen method).

Exploratory (kept apart, file names start with `exploratory_`):
`analysis/exploratory/frbus_fiscal_rule_off.yaml` (FRB/US fiscal rule off; not preregistered).

Usage (repo root): python room_to_cut/analysis/figures/make_inputs.py [out_dir]
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yaml
from scipy import stats

ROOT = Path(__file__).resolve().parents[4]
PAPER = ROOT / "room_to_cut"
FINDINGS = PAPER / "analysis" / "findings.yaml"
RULE_OFF = PAPER / "analysis" / "exploratory" / "frbus_fiscal_rule_off.yaml"
MODELS = {"rules": "Rules", "nk": "NK", "frbus": "FRB/US"}
VARIANTS = {"io": "IO (primary)", "enduse": "End-use", "hs1": "HS1", "hs2": "HS2", "hs3": "HS3"}
LEVELS = (0.5, 0.9, 0.95)


def band(b: dict, **extra) -> dict:
    return {**extra, "lower_0.9": b["lo"], "median": b["median"], "upper_0.9": b["hi"],
            "share_pos": b["share_pos"], "share_neg": b["share_neg"]}


def build(out: Path) -> dict[str, pd.DataFrame]:
    d = yaml.safe_load(FINDINGS.read_text())
    v = d["verdicts"]
    t: dict[str, pd.DataFrame] = {}

    # H1: the five import variants with their weights, and the stored bands.
    h1 = d["H1"]
    t["h1_variants"] = pd.DataFrame([
        {"variant": VARIANTS[r["name"]], "key": r["name"], "weight": r["w"], "D": r["D"],
         "D_T": r["D_T"]} for r in h1["by_variant"]])
    t["h1_bands"] = pd.DataFrame([
        band(h1["band"], quantity="D", primary=h1["D_primary"], verdict=h1["verdict"]),
        band(h1["D_T"]["band"], quantity="D_T", primary=h1["D_T"]["primary"],
             verdict="secondary, no verdict")])

    # H2: G = needed cut - room, by model and tools.
    t["h2"] = pd.DataFrame([
        band(v[m][f"H2_tools{k}"]["G_band"], model=MODELS[m], tools=k,
             P_bind=v[m][f"H2_tools{k}"]["P_bind"], P_room=v[m][f"H2_tools{k}"]["P_room"],
             verdict=v[m][f"H2_tools{k}"]["verdict"], common=d["common"][f"H2_tools{k}"])
        for k in (0, 3) for m in MODELS])

    # H3: ΔQ by model; cumulative-gap log ratios (NK, FRB/US).
    rows = [band(v[m]["H3_Q"]["band"], model=MODELS[m], quantity="dQ",
                 verdict=v[m]["H3_Q"]["verdict"], share_binding=v[m]["H3_Q"]["share_binding"],
                 common=d["common"]["H3_Q"]) for m in MODELS]
    for m in ("nk", "frbus"):
        for q in ("H3_cum_gap_logratio", "H3_cum_u_gap_logratio"):
            rows.append(band(v[m][q]["band"], model=MODELS[m], quantity=q,
                             verdict=v[m][q]["verdict"], share_binding=None, common=None))
    t["h3"] = pd.DataFrame(rows)

    # H4: FRB/US carries the verdict; other scenarios are reported only.
    rows = []
    for h in ("H4a", "H4b"):
        x = v["frbus"][h]
        rows.append(band(x["band"], hypothesis=h, scenario=x["scenario"], verdict=x["verdict"],
                         role="verdict scenario", common=d["common"][h]))
        for s, b in x["other_scenarios"].items():
            rows.append(band(b, hypothesis=h, scenario=s, verdict="reported only",
                             role="other scenario", common=None))
    t["h4"] = pd.DataFrame(rows)

    # JST: contrasts by horizon. Stored: estimate, SE, 90% WCR interval, p. Computed: t(G-1).
    rows = []
    for h, x in d["JST"]["by_h"].items():
        for kind, est, se, ci90, p in (
                ("primary", x["diff"], x["se_diff"], x["ci_diff"], x["p_diff_wcr"]),
                ("secondary", x["secondary"]["diff"], x["secondary"]["se_diff"],
                 x["secondary"]["ci"], x["secondary"]["p_wcr"])):
            r = {"h": int(h), "contrast": kind, "estimate": est, "se": se, "G": x["G"],
                 "wcr_lower_0.9": ci90[0], "wcr_upper_0.9": ci90[1], "p_wcr": p}
            for lv in LEVELS:
                q = stats.t.ppf(1 - (1 - lv) / 2, x["G"] - 1)
                r[f"lower_{lv}"] = est - q * se
                r[f"upper_{lv}"] = est + q * se
            rows.append(r)
    t["jst"] = pd.DataFrame(rows)
    test = d["JST"]["test"]
    pub = test["published_5y"]
    t["jst_reference"] = pd.DataFrame([
        {"source": "JST Table 5 (no controls)", "contrast": "γ contrast",
         "value": round(pub["table5_no_controls"][0] - pub["table5_no_controls"][1], 2),
         "high": pub["table5_no_controls"][0], "low": pub["table5_no_controls"][1]},
        {"source": "JST Table 6 (controls)", "contrast": "γ contrast",
         "value": round(pub["table6_controls"][0] - pub["table6_controls"][1], 2),
         "high": pub["table6_controls"][0], "low": pub["table6_controls"][1]}])
    t["jst_test"] = pd.DataFrame([{"diff_5": test["diff_5"], "se": test["se"],
                                   "p_wcr": test["p_wcr"], "reject_5pct": test["reject_5pct"]}])

    # EXPLORATORY: FRB/US fiscal block with the fiscal rule off vs the frozen record.
    ro = yaml.safe_load(RULE_OFF.read_text())
    rows = []
    for k in ("fisc_1", "fisc_2"):
        for q in ("share_filled", "multiplier"):
            fz = ro["frozen"]["fiscal"][f"{k}_{q}"]
            if abs(fz - v["frbus"]["fiscal"][f"{k}_{q}"]) > 1e-12:
                raise ValueError("rule-off file's frozen values differ from findings.yaml")
            b = ro["rule_off"]["bands_unweighted_5_95"][f"{k}_{q}"]
            rows.append({"package": k, "quantity": q, "setting": "Frozen record (rule on)",
                         "value": fz, "lower_0.9": None, "upper_0.9": None, "n": None})
            rows.append({"package": k, "quantity": q, "setting": "Rule off (exploratory)",
                         "value": ro["rule_off"]["fiscal"][f"{k}_{q}"], "lower_0.9": b["lo"],
                         "upper_0.9": b["hi"], "n": b["n"]})
    t["exploratory_frbus_rule_off"] = pd.DataFrame(rows)
    rows = []
    for setting, block in (("Frozen record (rule on)", ro["frozen"]["fiscal_rules_based"]),
                           ("Rule off (exploratory)", ro["rule_off"]["fiscal_rules_based"])):
        rows += [{"setting": setting, **r} for r in block]
    t["exploratory_frbus_rule_off_rules_based"] = pd.DataFrame(rows)

    out.mkdir(parents=True, exist_ok=True)
    for name, df in t.items():
        df.to_csv(out / f"{name}.csv", index=False, float_format="%.10g")
    return t


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else PAPER / "figures" / "data"
    for name, df in build(out).items():
        print(f"{name}: {len(df)} rows")
