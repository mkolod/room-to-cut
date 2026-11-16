# Reporting under the 2026-10-26 standard

A logged **reporting change, not an analysis change** (author decision 2026-10-26, "size before
significance"; [internal file] rules 8 and 3a; the internal decision log). The frozen
record is unchanged: `findings.yaml` and `findings_meta.json` (tag `prereg-v2`, run
2026-10-26), the preregistration, the config and every frozen path. The exploratory diagnosis
(exploratory/diagnosis_2026-10-26.md) is unchanged too. Every number and label below is read from
`findings.yaml` or the diagnosis as stored, except where a row says "computed": those are mechanical
transformations of stored values (no new estimation, no model run, no data read). Rounded.

**What the numbers are.** H1–H4 are model calculations on measured inputs. Their 90% bands are the
5th–95th percentiles of a fixed Monte Carlo over the measurement set, the JST coefficients and r\*
(preregistration section 10). In the frozen text's words, "their tail shares are not p-values and
Holm does not apply" (lines 611–612). So for H1–H4 the "continuous evidence" column is the share of draws
on each side of 0, reported as a description. No MDE exists for them: band width reflects
measurement and model disagreement, not sampling. The JST contrast is the paper's only sampling
test.

**Margins.**
- **Preregistered (frozen text, lines 148–151):**
  - Δ<sub>1</sub> = 0.25 pp of GDP (H1);
  - Δ<sub>2</sub> = 0.5 pp of policy rate, two 25 bp moves, with the probability threshold 0.8 (H2);
  - Δ<sub>3</sub> = 4 quarters, or a gap ratio outside [0.8, 1.25], i.e. ±0.223 in logs (H3);
  - Δ<sub>4</sub> = log 1.25 = 0.223 (H4).
- **Reference values from the frozen text, applied after the run** (rule 8.6; not margins of the
  preregistered rule):
  - the gross 2000–02 fall of "about 1 pp" of GDP (line 284), for H1;
  - JST's published year-5 values (lines 581–583), for the JST contrast, which had no margin: the γ
    contrasts −2.34 (Table 5) and −1.32 (Table 6), and the high-credit coefficient −3.60.
- **No other margin is added.**

## 1. H1, shock size D (pp of GDP)

| | Value |
|---|---|
| D, primary variant (IO) | −0.48 |
| 90% band (stored) | [−1.08, −0.43] |
| 95% band (computed) | [−1.08, −0.43]: the frozen `wquantile` on the five stored variant values and weights (1/3, 1/3, 1/9 × 3). The extreme variants each carry ≥ 1/9 of the weight, so the 2.5% and 97.5% points are the same extremes as the 5% and 95% points |
| Share of draws < 0 | 1.00 |
| Position vs ±Δ<sub>1</sub> = ±0.25 | excludes 0; lies wholly beyond −0.25 |
| Position vs the frozen-text reference of about 1 pp (applied after the run) | inside (−1, 0) except the HS1 variant (−1.08); not wholly beyond −1 |
| Variants | IO −0.48, end-use −0.43, HS1 −1.08, HS2 −0.99, HS3 −0.93 |
| Variants disagree by more than 2Δ<sub>1</sub> (frozen guard, line 671) | yes |
| Preregistered label | *smaller detected* |
| Preregistered consequence (lines 177–182) | "If H1 is *smaller detected* … the liquidity-trap route as stated fails for this boom" |

D<sup>T</sup>, the above-trend secondary measure, carries no verdict: −0.59, band [−0.86, −0.59]
(95% computed the same way: identical). See section 6(b) for the fallback it depends on.

## 2. H2, room to cut (Δ<sub>2</sub> = 0.5 pp; threshold 0.8)

G is the cut needed minus the room. The bound binds where G > 0, and room suffices by a practical
margin where G < −Δ<sub>2</sub>.

| Model | Tools | P<sub>bind</sub> | P<sub>room</sub> | G 90% band (median) | Position vs ±0.5 | Preregistered label |
|---|---|---|---|---|---|---|
| rules | 0 | 0.09 | 0.88 | [−3.43, 0.97] (−2.57) | straddles 0 | room suffices by a practical margin |
| NK | 0 | 0.07 | 0.89 | [−3.04, 0.23] (−1.98) | straddles 0 | room suffices by a practical margin |
| FRB/US | 0 | 0.18 | 0.75 | [−3.13, 2.37] (−2.03) | straddles 0 | inconclusive (split) |
| **common** | 0 | | | | | **inconclusive: the traditions disagree** |
| rules | 3 | 0.004 | 0.99 | [−6.43, −2.03] (−5.57) | wholly beyond −0.5 | room suffices by a practical margin |
| NK | 3 | 0.000 | 1.00 | [−6.04, −2.77] (−4.98) | wholly beyond −0.5 | room suffices by a practical margin |
| FRB/US | 3 | 0.04 | 0.95 | [−6.13, −0.63] (−5.03) | wholly beyond −0.5 | room suffices by a practical margin |
| **common** | 3 | | | | | **room suffices by a practical margin** |

95% bands for H2–H4 are not stored, and they cannot be computed from stored values without
re-running the Monte Carlo, so none is given.

## 3. H3, duration at the bound and gaps

| Model | Quantity | 90% band (median) | Share < 0 | Δ | Position | Preregistered label |
|---|---|---|---|---|---|---|
| rules | ΔQ, quarters vs 2009–15 (28) | [−1, 20] (15) | 0.05 | 4 quarters | straddles 0 | inconclusive |
| NK | ΔQ | [−24, −8] (−9) | 1.00 | 4 | wholly beyond −4 | shorter detected |
| FRB/US | ΔQ | [−27, −17] (−23) | 1.00 | 4 | wholly beyond −4 | shorter detected |
| **common** | ΔQ | | | | | **inconclusive: the traditions disagree** |
| NK | cumulative output gap, log ratio | [−3.49, 5.26] (3.68) | 0.12 | 0.223 | straddles 0 | inconclusive |
| NK | cumulative unemployment gap, log ratio | [−4.46, 4.29] (2.71) | 0.14 | 0.223 | straddles 0 | inconclusive |
| FRB/US | cumulative output gap, log ratio | [−2.88, 0.32] (−0.96) | 0.87 | 0.223 | straddles 0 | inconclusive |
| FRB/US | cumulative unemployment gap, log ratio | [−3.47, −0.33] (−1.56) | 0.98 | 0.223 | wholly beyond −0.223 | smaller detected |

Only ΔQ has a common verdict. Shares binding: rules 0.16, NK 0.15, FRB/US 0.27.

## 4. H4, constraints (FRB/US carries the verdict; Δ<sub>4</sub> = 0.223)

| | 90% band of the log ratio (median) | Share > 0 | Position vs ±0.223 | Preregistered label |
|---|---|---|---|---|
| H4a de-anchoring (scenario lr_h4a_1) | [0.084, 0.587] (0.296) | 1.00 | excludes 0; not wholly beyond +0.223 | constraint worsens |
| H4b term premium (lr_h4b_73_half) | [0.165, 0.447] (0.238) | 1.00 | excludes 0; not wholly beyond +0.223 | constraint worsens |

Both FRB/US bands exclude 0 but reach below Δ<sub>4</sub>. A "worsening" smaller than the
preregistered practical size is therefore not excluded. The NK model reports H4 as differences in
pp-quarters, with no verdict and no margin: H4a [−0.51, −0.15], H4b [6.8, 18,628]. The H4b band is
dominated by explosive equilibria (METHODS.md section 7; diagnosis section 1.2).

## 5. JST local projection: the only sampling test (secondary, outside the H1–H4 family)

The contrast is (β<sup>5</sup> + γ<sub>5</sub><sup>eq,Hi</sup>) − γ<sub>5</sub><sup>eq,Lo</sup>,
at a horizon of 5 years, in pp.

| | Estimate | SE | 90% interval, wild cluster bootstrap-t (stored) | 90% / 95% t(15) intervals (computed) | p (WCR) | Adjusted p | Design |
|---|---|---|---|---|---|---|---|
| Primary contrast | −3.64 | 1.86 | [−6.91, −0.38] | [−6.89, −0.39] / [−7.60, 0.31] | 0.096 | 0.096 (one test in its family) | MDE 4.4 pp; power 45% against −3 pp; size 4.8–5.0% (lines 658–663) |
| γ<sup>Hi</sup> − γ<sup>Lo</sup> (reported, no test in the family) | −3.95 | 2.06 | [−7.53, −0.38] | [−7.57, −0.33] / [−8.35, 0.45] | 0.105 | — | first dry run MDE 5.3 pp |

**Computed:** the stored intervals are wild-bootstrap-t intervals at 90% only. The t(G − 1)
intervals (G = 16 countries) use the stored SE. They are shown so that the 95% interval has a
stated method; they are not the frozen method.

**Preregistered label:** `reject_5pct: false`, `reject_per_look: false`.

**Reference values from the frozen text, applied after the run:**
- JST's published γ contrasts, −2.34 and −1.32, both lie inside the primary contrast's 90%
  interval.
- Ours at the high and low ends are −2.03 and +1.61, against JST's −3.60 and −1.26 (Table 5).
- The frozen text said in advance (lines 662–663) that the MDE exceeds the published contrasts, "so a null
  result is the likely outcome of the test and says little".

## 6. Pretest-dependent findings (ES rule 3a)

This is the review of each flagged finding (rule 3a(6)). The classifications use the frozen margins
and are made after the run under the 2026-10-26 rule, so they are labelled post hoc. They change
no label.

**(a) NK convergence filter.**
- **Flag.** "Depends on: Newton convergence of each NK run (failed runs are dropped before use),
  outcome: 3,056 of 21,600 pairs have a failed run."
- **Which runs fail.** All failures are in the H4a learning runs: h4a_0 3,029, h4a_0.5 3,015,
  h4a_1 3,029 (nk_report.json). No bound, no-bound, tools, fiscal or H4b run fails.
- **What depends on it.** In the frozen run, only the NK H4a difference band. It is reported only,
  with no verdict and no margin, since FRB/US carries H4. NK H2 and H3 do not pass through the
  filter.
- **The other branch is not feasible.** A diverged run has no solution to report: Newton's final
  max error is 0.0036 to 9.8e9, median 285.
- **Classification of the NK H4a band: unclassified.** There is no margin for the NK differences,
  and only one branch exists.
- **The comparison in the diagnosis the review named.** It excludes every pair with a failed run from all
  NK quantities (diagnosis section 1.3, row "any failed run", 18,544 pairs kept). It is not the
  filter's other branch. It removes the largest-shock pairs, which the author ruled selection on
  the outcome on 2026-10-26, decision (a). It is shown here as a sensitivity:

| NK quantity | Frozen | Pairs with a failed run excluded (diagnosis) | Δ | Rule 3a(4), post hoc | Label, frozen → excluded | Common verdict |
|---|---|---|---|---|---|---|
| H3_Q, ΔQ band (median) | [−24, −8] (−9) | [−27, −23] (−25) | 4 quarters | **matters** (median moves 16, upper end 15) | shorter detected → shorter detected | unchanged (traditions disagree) |
| H2, tools 0: P<sub>bind</sub> / P<sub>room</sub> | 0.068 / 0.893 | 0.000 / 1.000 | 0.5 pp; 0.8 | unclassified (the G band under exclusion is not in the diagnosis) | room suffices → room suffices | unchanged (traditions disagree) |
| H2, tools 3: P<sub>bind</sub> / P<sub>room</sub> | 0.000 / 0.99995 | 0.000 / 1.000 | 0.5 pp; 0.8 | unclassified (as above) | room suffices → room suffices | unchanged (room suffices) |

- **Scrutiny for the "matters" row.** The NK duration band depends on which pairs are kept, because
  the explosive equilibria (2,878 of 3,201 binding pairs) sit in exactly the pairs this exclusion
  drops (diagnosis section 1.1).
- **No common verdict hinges on it.** The rules and FRB/US already disagree with each other on
  H3_Q.

**(b) H1 import-table fallback (a data-path rule, not a test).**
- **Flag.** "Depends on: whether the BEA input-output tables reach back to 1985, outcome: they do
  not, so the end-use variant is used for both trends of the IO variant." It is recorded in
  `findings.yaml`, `H1.by_variant[io].trend_fallback`.
- **What depends on it.** Only D<sup>T</sup>, the secondary measure, which carries no verdict: the
  IO variant's D<sup>T</sup> equals the end-use variant's (−0.59). The confirmatory D does not use
  the 1990s trend.
- **The other branch is not feasible**, because the tables do not exist for those years.
- **Classification: unclassified.** Only one branch exists. D<sup>T</sup>'s band [−0.86, −0.59] is
  wholly beyond −Δ<sub>1</sub> under the branch that exists.

**Not pretests.**
- The explosive NK equilibria are a property of the model as specified. They are documented in
  METHODS.md section 7; there is no deviation.
- The JST projection uses lag-augmented local projections, valid under persistence, with no
  unit-root pretest. Its low power is flagged in section 5 instead.

## 7. Interpretation (scaffold; the author writes this section)

Every result above, with its label beside it. The statements are only what each band says relative
to its margin. They are not readings of the economics.

- **H1 (label: *smaller detected*; preregistered consequence: the route "as stated fails for this
  boom").**
  - The band lies wholly below −Δ<sub>1</sub>: by every import variant, the AI capex run-up is
    smaller than the 1990s one by more than a quarter of the 2000–02 fall.
  - The band is a measurement band, not sampling uncertainty.
  - The variants disagree by more than 2Δ<sub>1</sub>, from −0.43 to −1.08.
  - Against the frozen text's "about 1 pp" (applied after the run), the shortfall is about 0.4 to
    1.1 times the 2000–02 fall, depending on the variant.
- **H2 (labels: *inconclusive: the traditions disagree* without new tools; *room suffices by a
  practical margin* with 3 pp of tools).**
  - Without new tools, every model's G band straddles 0. P<sub>bind</sub> is 0.07–0.18.
  - With tools, every band lies wholly beyond −Δ<sub>2</sub>.
- **H3 (label: *inconclusive: the traditions disagree*).**
  - The NK and FRB/US bands lie wholly beyond −4 quarters; the rules band straddles 0.
  - The NK band depends on the explosive pairs (section 6a).
  - Of the gap ratios, only FRB/US unemployment lies beyond −0.223.
- **H4a, H4b (label: *constraint worsens*).**
  - Both bands exclude 0 but reach below log 1.25. A worsening smaller than the practical size is
    not excluded.
- **JST contrast (label: not rejected at 5%).**
  - The estimate is −3.64 pp, with a 90% interval of [−6.9, −0.4] that excludes 0. The 95% t
    interval [−7.6, 0.3] does not exclude 0.
  - JST's −2.34 and −1.32 lie inside the 90% interval.
  - With an MDE of 4.4 pp, a non-rejection is uninformative, as the frozen text said in advance.
- **Descriptive and reported-only quantities** carry no verdict or margin. They are in
  `findings.yaml`:
  - D<sup>T</sup>, structures, total impulse, C bands, rule variants, NK H4 differences,
    `H3_full_horizon`;
  - the fiscal blocks, including the negative FRB/US share filled. The rule-off sensitivity for it
    is exploratory.

  They are described, not judged against Δ.
