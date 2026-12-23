"""Manuscript v7: write tables/v7_macros.tex from ../analysis/v7/*.yaml (descriptive
statistics from stored outputs, logged before computing). Presentation
only.

Run from this directory: python v7_text.py
"""
from __future__ import annotations

from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
V7 = HERE.parent / "analysis" / "v7"
COMMIT = "b26087c3"  # the commit that adds roomtocut.analysis.v7 and analysis/v7 (set after it is made)


def y(p):
    return yaml.safe_load(Path(p).read_text())


def mn(x, d=2):
    return f"{x:.{d}f}".replace("-", "$-$")


def n(x):
    return f"{x:,}"


def main() -> None:
    f = y(V7 / "refit_fit.yaml")
    w = y(V7 / "within_pair.yaml")
    a, b, t, d = f["max_abs_miss_after"], f["max_abs_miss_before"], f["above_tol"], f["above_tol_detail"]
    st = f["by_step"]
    ex = f["example"]
    yr = d["largest_miss_year_counts"]
    m = {
        "vsevenCommit": COMMIT,
        "vsevenTol": f"{f['tolerance_pp']:.2f}",
        "vsevenAboveN": n(t["all"]),
        "vsevenAboveShare": f"{100 * t['share']:.1f}",
        "vsevenMaxAfter": f"{a['max']:.2f}",
        "vsevenFitText": (
            f"Four quasi-Newton steps cut the median largest annual miss from {st[0]['median']:.3f} pp to "
            f"{st[1]['median']:.3f}, {st[2]['median']:.4f}, {st[3]['median']:.4f} and {st[4]['median']:.4f} pp "
            f"and its 95th percentile from {st[0]['p95']:.3f} to {st[4]['p95']:.3f} pp (99th percentile "
            f"{a['p99']:.2f}); the maximum falls only from {b['max']:.2f} to {a['max']:.2f} pp. Against a fit "
            f"tolerance of {f['tolerance_pp']:.2f} pp, declared before the count was computed (the largest "
            f"output coefficient in the rules is 1, so a {f['tolerance_pp']:.2f} pp gap error moves a "
            f"prescribed rate by at most {f['tolerance_pp']:.2f} pp, a fifth of the 0.5 pp practical margin), "
            f"{n(t['all'])} of the {n(f['pairs'])} refit combinations ({100 * t['share']:.1f}\\%) remain "
            f"above it, against {n(f['above_tol_before'])} before the refit. All {n(t['all'])} still bind "
            f"after the refit (of {n(t['binding_after_n'])} binding), none of the nonbinding ones does. In a "
            f"description added after that count, every one of them still receives more loss than targeted, "
            f"in year 4 ({n(yr[3])}) or year 5 ({n(yr[4])}), in {d['cells']} cells; their median largest "
            f"miss is {d['max_abs_miss_median']:.2f} pp while their gross cut lies at least "
            f"{d['gross_beyond_floor_after']['min']:.2f} pp (median {d['gross_beyond_floor_after']['median']:.2f}) "
            f"beyond the floor. So the remaining misses all point toward more binding, and the refit's "
            f"binding share is if anything still slightly high; the misses are small beside those "
            f"combinations' distance to the floor."),
        "vsevenExample": (
            f"In the refit the same draw delivers {mn(ex['realized_after'][4])} in year 5 (a miss of "
            f"{mn(ex['realized_after'][4] - ex['target'][4])} pp; years 1--4 within "
            f"{max(abs(r - t_) for r, t_ in zip(ex['realized_after'][:4], ex['target'][:4])):.3f} pp) and still "
            f"binds, with its gross cut {ex['G_after']:.2f} pp beyond the floor instead of "
            f"{ex['G_before']:.2f}."),
        "vsevenWithin": (
            f"For the {n(w['both'])} combinations that bind under both designs (every combination that binds "
            f"with fading shocks also binds with held ones; {n(w['held_only'])} bind only with held shocks), "
            f"median output recovery is {w['median_held']:.0f} quarters with held shocks and "
            f"{w['median_fading']:.0f} with fading ones; the within-pair difference has a median of "
            f"{w['median_diff_held_minus_fading']:+.0f} quarters (5th--95th percentile {w['diff_p05']:.0f} to "
            f"{w['diff_p95']:.0f}, with the {n(w['held_censored_in_both'])} censored held values set to 60, "
            f"a lower bound), and the held design is slower in {100 * w['share_held_longer']:.1f}\\% of them, "
            f"never faster. So the gap between the population medians is a within-case effect of holding "
            f"the shocks, not a change of population."),
    }
    lines = ["% written by v7_text.py from ../analysis/v7/*.yaml (stored outputs only, 2026-11-26)"]
    lines += [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in m.items()]
    (HERE / "tables" / "v7_macros.tex").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
