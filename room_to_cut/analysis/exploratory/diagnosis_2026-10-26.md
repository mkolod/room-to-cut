# Diagnosis of two anomalies in the frozen run (EXPLORATORY)

> **How to read this note (author decision 2026-10-26; see section 5).**
>
> - The NK runs in which the bound binds for long are explosive perfect-foresight equilibria (the
>   forward-guidance puzzle). They dominate these NK-only, reported quantities: the H4b difference
>   band, `H3_full_horizon`, `fiscal_rules_based` and the NK fiscal block.
> - No common verdict changes when those runs are excluded. Excluding them is selection on the
>   outcome, so **the frozen numbers stand as the record**; this is documented as a known
>   limitation in METHODS.md section 7.
> - The cut of the shock paths at quarter 60 is documented, not changed.
> - The FRB/US fiscal block with the fiscal rule off is an exploratory sensitivity (section 2.1).
> - There is no deviation 1.

**EXPLORATORY, 2026-10-26. Not preregistered.** Nothing in this note replaces or amends the
frozen result: `findings.yaml` and `findings_meta.json` (run of 2026-10-26 under tag
`prereg-v2`, branch `findings`) are the record and were not changed. No frozen path
(`run.FROZEN_PATHS`, the config, the preregistration) was edited. Every number computed is
reported below, whichever way it points. Any change to the analysis would be a logged deviation,
and that needs the author's approval.

Code: `src/roomtocut/analysis/diag.py` (not frozen). Tables beside this note:
`nk_report.json`, `nk_affected_pairs_by_cell.csv`, `nk_uniqueness_sample.csv`,
`frbus_fiscal_decomposition.csv`, `frbus_fiscal_rate_held.csv`, `frbus_fiscal_rule_off.yaml`.

## 0. Reproduction

`diag.setup` repeats `run_all` steps 1–3 on the real inputs with the same random stream
(seed 20261025, then `h1_block`, `jst_block` and `make_draws` in the same order). It then re-runs the
frozen NK block on all 21,600 (cell, draw) pairs with the same loop order and solver. The only
addition is that per-run diagnostics are kept. The run took 1,750 s on the runner's 12 pinned
cores, in tmux, with the log in `logs/`. Checks against the frozen record:

- FRB/US credit basis: max abs difference 5.7e-13.
- NK per-cell medians (all 30 columns of `per_cell.nk`): max abs difference 2.5e-8, with the same
  NaN pattern.
- `verdicts.nk` recomputed from the re-run table with the frozen `verdicts` function matches the
  record exactly: 3,056 pairs with a failed run; P<sub>bind</sub>, P<sub>room</sub> and the
  verdicts for H2 with 0 and 3 pp of tools; H3_Q share binding 0.1482; median full-horizon
  cumulative gap −2,986.8.
- FRB/US fiscal rows from `diag.frbus_fiscal_pairs` equal the frozen `frbus_block` rows
  exactly on 4 pairs (cells 8 and 26, draws 0–1: share filled, multiplier, bound cost).

So the pairs below are the frozen run's pairs.

## 1. NK model: extreme values

### 1.1 What produces them

No run that converged is wrong, and no failed run is used. The extreme values are **explosive
perfect-foresight paths that the solver found correctly**. They appear in every run in which the
bound binds for long, and they come from the model as specified, not from a numerical failure.

- **Where they are.** Count of runs whose minimum output gap over the 60 reported quarters is
  below −10% of potential, out of 21,600:

  | run | nobound | bound | tools | h4a_0 / 0.5 / 1 | fisc_1 | fisc_2 | h4b_35_full | h4b_73_half | h4b_73_withdrawn_after_4 |
  |---|---|---|---|---|---|---|---|---|---|
  | explosive (< −10) | 0 | 2,878 | 11 | 5 / 4 / 4 | 2,828 | 2,802 | 7,212 | 17,556 | 17,851 |

  The counts at thresholds of −5, −20 and −50 are in `nk_report.json`. They barely move: 2,898,
  2,837 and 2,773 bound runs.
- **The two groups do not overlap.** Of the 3,201 pairs whose bound run binds, 2,878 are
  explosive. Every one of those starts at the bound in quarter 0 and stays 15–20 quarters (Q = 19:
  1,166; Q = 20: 1,081). Their minimum gap ranges from −10.0 to −7,336 (median −1,242). The other
  323 binding pairs are mild: minimum gap −0.8 to −9.9 (median −1.9), with spells mostly of 1–6
  quarters starting near quarter 12–15. No run falls between the two groups.
- **The solver is right.** I wrote an independent solver (`diag.nk_regime`) that stacks the
  linear model for a given set of quarters at the bound and solves it exactly. On econpizza's own
  regime it reproduces econpizza's path to at most 2.3e-12 and verifies the regime
  (i<sup>u</sup> ≤ lb inside the spell, > lb outside). I checked this on 36 sampled pairs, 24
  explosive and 12 mild (`nk_uniqueness_sample.csv`). Among all single-spell regimes (start before
  quarter 40, length up to 60, plus never binding), the econpizza path was the **only** verified
  equilibrium in every sampled pair. So Newton did not pick a "bad" equilibrium among several
  single-spell ones.
- **Mechanism.** With the rate stuck at the bound, the IS and Phillips curves solved backward from
  the exit date give (x<sub>t</sub>, Π<sub>t</sub>) = M (x<sub>t+1</sub>, Π<sub>t+1</sub>) + wedge
  terms, with

  ```math
  M = \begin{pmatrix} 1 & \tfrac{1}{4\sigma} \\ \kappa_4 & \beta + \tfrac{\kappa_4}{4\sigma} \end{pmatrix},
  \qquad \kappa_4 = 4\kappa = 0.687,\ \sigma = 1,\ \beta = 0.99
  ```

  Its largest eigenvalue is 1.503 per quarter, so a spell of Q quarters amplifies the wedges by
  about 1.5<sup>Q</sup>: 2,300 at Q = 19 and 11,700 at Q = 23. This is the forward-guidance
  puzzle of the perfect-foresight NK model (Del Negro, Giannoni & Patterson; Carlstrom, Fuerst &
  Paustian 2015; McKay, Nakamura & Steinsson 2016). The Galí calibration makes it severe, because
  κ = 0.172 per quarter is a steep Phillips curve.
- **What triggers it.** The wedge that persists is the drawdown-driven BBB spread. It is held at
  its trough value (0.28–0.66 pp, entering with weight 0.5) for all 60 quarters, and agents
  foresee it. For pair (cell 8, draw 1):

  | bound run | spells found |
  |---|---|
  | as frozen | binds from q0 for 19 quarters, min gap −131 |
  | without the spread | never binds, min gap −2.2 |
  | spread held to q199 instead of being cut at q60 | binds from q0 for 19 quarters, min gap −234 |

  The H4b runs add a term premium of 0.35 or 0.73 pp held for 60 quarters. That makes the bound
  bind from q0 for 20–23 quarters in 17,556 of 21,600 pairs (h4b_73_half), including pairs whose
  bound run never binds. If the term premium is held to q199, the h4b runs have **no**
  single-spell equilibrium at all (pairs 8/1 and 8/3).
- **The change is a jump, not a slope.** Scaling a pair's impulse and spread by 0.9 or 1.1 flips
  the outcome. Pair (8, 3): the frozen impulse gives a 2-quarter spell (min gap −1.6); ×1.05 gives
  a 17-quarter spell from q0 (−38); ×1.1 gives −183. Pair (104, 175): mild (−1.7) at ×1.0 and −269
  at ×1.1. Pair (40, 51): explosive (−50) at ×1.0 and never binding at ×0.9. Past a threshold
  shock size the mild solution stops existing, and the only solution left is the long,
  explosive spell.
- **Which pairs.** Explosive bound runs occur only where the impulse is large: the minimum demand
  impulse is −3.8 to −10.6 pp (median −5.7), against −3.6 to −6.2 for mild binding pairs and
  −0.2 to −5.8 for non-binding pairs. By grid dimension, the share of pairs with an explosive
  bound run is:

  | dimension | value: share |
  |---|---|
  | financing w | 0: 0%; 0.5: 3.7%; 1: 36.3% |
  | drawdown d | 0.2: 0%; 0.4: 15.5%; d<sub>2000</sub>: 24.5% |
  | speed | 4: 12.4%; 8: 13.1%; 12: 14.4% |
  | reversal R | 13.2–13.5% at every value |

  Per-cell counts are in `nk_affected_pairs_by_cell.csv`.
- **Failed runs.** All 3,056 pairs with a failed run fail only in the H4a learning runs: h4a_0
  fails 3,029 times, h4a_0.5 3,015 times and h4a_1 3,029 times. No other run fails. Newton's final
  max error is 0.0036 to 9.8e9 (median 285), so these runs diverge rather than stop near the
  tolerance. They are a superset of the explosive pairs: all 2,878 pairs with an explosive bound
  run also have failed H4a runs. The other 178 pairs fail H4a with a mild or no-binding bound run
  (76% bind; minimum gap −0.4 to −9.9). The frozen `summarise` drops failed runs (`None`) before
  any use, so **no failed run's output enters any number**. The 3,056 count is reported correctly.
- **Units and scaling** were checked against the code: impulses in pp of GDP, rates annualised and
  divided by 4σ in the IS curve, κ<sub>4</sub> = 4κ on annualised inflation, and the term premium
  as bp/100. They are consistent. The independent stacked solver, written from the equations in
  `nk_equations`, gives the same paths.

### 1.2 What the extreme values feed

- `H3_full_horizon` (reported, no verdict): median −2,987. This is the full-horizon sum over
  binding pairs, 90% of which are explosive. Without the 2,878 explosive pairs (diagnostic only):
  cumulative gap band −22.4 to −1.8 (median −4.2); cost of the bound −18.7 to −0.02 (median −0.6);
  unemployment gap 0.7 to 9.2 (median 1.7).
- `H3_cum_gap_logratio` (NK only; not a common verdict). Frozen: inconclusive, median log ratio
  +3.68. Without the explosive pairs: band −4.72 to −1.53 (median −3.47), "smaller detected".
- `H4b` difference band (reported only; FRB/US carries H4). Frozen: 6.8 to 18,628 (median 2,845).
  Keeping only the 4,044 pairs whose h4b_73_half run is not explosive: 6.8 to 27.8 (median 7.9).
- `fiscal_rules_based`. It divides by the median bound cost over binding pairs, which is
  explosive, hence the frozen 100–466 pp. Without the explosive pairs the stimulus needed is
  0.02–0.09 pp and the share filled is 10.8 to 50.0. That bound cost is tiny (the mild pairs cost
  about 0.6 pp-quarters), so neither figure is informative.
- NK `fiscal` share filled. Frozen: 0.015 and 0.031. Without the explosive pairs: 1.46 (fisc_1)
  and 2.82 (fisc_2). The multiplier, 0.240, is unchanged.

### 1.3 Are the NK inputs to the common verdicts contaminated?

The NK model enters the common verdicts H2_tools0, H2_tools3 and H3_Q. H4 is carried by FRB/US
alone (`decision.h4_verdict_models`).

- **H2 (C, from the no-bound run): not contaminated.** No no-bound run fails or explodes (0 of
  21,600 below −5). The no-bound model is linear and has no bound, and C ranges from 0.43 to 6.25.
  The affected pairs are, however, exactly the pairs with the largest shocks. All 1,464 pairs with
  G > 0 (C above the room of 3.75 pp) have an explosive bound run. Excluding the affected pairs
  therefore removes exactly the pairs where the bound binds by H2's own measure. That is
  selection on the outcome, not a correction. The numbers are reported because they were asked
  for.
- **H3_Q (from the bound run): heavily affected.** 2,878 of the 3,201 binding pairs are explosive,
  so the frozen NK Q band (Q − 28 from −24 to −8, median −9, share binding 0.148) is mostly the
  15–20-quarter explosive spells.

Recomputed with the frozen `verdicts` and `common_verdict` functions. Rules and FRB/US are as
frozen. This is a diagnostic, not a result.

| NK pairs excluded | pairs kept | H2_tools0 P<sub>bind</sub> / P<sub>room</sub> (NK verdict) | H2_tools3 P<sub>bind</sub> / P<sub>room</sub> (NK verdict) | H3_Q NK: share binding, band of Q − 28 (verdict) | common H2_tools0 / H2_tools3 / H3_Q |
|---|---|---|---|---|---|
| none (frozen) | 21,600 | 0.068 / 0.893 (room suffices) | 0.000 / 0.99995 (room suffices) | 0.148, −24 to −8, median −9 (shorter) | inconclusive (traditions disagree) / room suffices / inconclusive (traditions disagree) |
| any failed run (3,056) | 18,544 | 0.000 / 1.000 (room suffices) | 0.000 / 1.000 (room suffices) | 0.018, −27 to −23, median −25 (shorter) | same as frozen |
| explosive bound run, gap < −5 (2,898) | 18,702 | 0.000 / 1.000 | 0.000 / 1.000 | 0.028, −27 to −15, median −24 (shorter) | same as frozen |
| explosive bound run, < −10 (2,878) | 18,722 | 0.000 / 1.000 | 0.000 / 1.000 | 0.029, −27 to −12, median −24 (shorter) | same as frozen |
| explosive bound run, < −20 (2,837) | 18,763 | 0.000 / 1.000 | 0.000 / 1.000 | 0.032, −27 to −10, median −24 (shorter) | same as frozen |
| explosive bound run, < −50 (2,773) | 18,827 | 0.000 / 1.000 | 0.000 / 1.000 | 0.037, −27 to −10, median −23 (shorter) | same as frozen |
| failed or explosive bound run (= any failed run) | 18,544 | as row 2 | as row 2 | as row 2 | same as frozen |
| any explosive run of any kind, < −10 (17,851; 47 cells lose every pair) | 3,749 | 0.000 / 1.000 | 0.000 / 1.000 | no pair binds (not applicable) | same as frozen |

**No common verdict changes under any exclusion.** The reasons:

- H2_tools0 and H3_Q are already "inconclusive: the traditions disagree" without the NK model.
  Rules give "room suffices" / "inconclusive", and FRB/US gives "inconclusive (split)" /
  "shorter detected". The NK verdict cannot change them.
- For H2_tools3 all three families say "room suffices", and the NK P<sub>room</sub> only rises,
  from 0.99995 to 1.000.
- The NK model's own H2 verdicts and its H3_Q verdict ("shorter detected") also hold in every row.

## 2. FRB/US fiscal "share filled" is negative

The definition (frozen `summarise`) is: share filled = (Σ<sub>t</sub> gap<sup>fisc</sup> −
Σ<sub>t</sub> gap<sup>bound</sup>) / −(Σ<sub>t</sub> gap<sup>bound</sup> −
Σ<sub>t</sub> gap<sup>nobound</sup>), summed over the 60 quarters, over pairs where the bound
costs output.

- **Not a sign convention.** The multiplier over the stimulus quarters is +0.69 (fisc_1) and
  +0.63 (fisc_2), as in the frozen record.
- **Not a baseline-netting error.** The fiscal run and the bound run use the same tracked
  baseline, and the ratio is a difference of levels. The shock is delivered as intended: log
  federal purchases rise by 0.202 (1 pp of GDP) and 0.370 (2 pp) over the 8 stimulus quarters
  and return to baseline afterwards (−0.0003).
- **It is a genuine model result: crowding out after the stimulus.** The sample is every cell,
  draws 0–1 (216 pairs; 44 where the bound costs output). Medians over those 44 pairs, in
  pp-quarters of output gap:

  | closure | gain in stimulus quarters | gain after (q9–q59) | net gain over horizon | share filled (median, 5–95%) |
  |---|---|---|---|---|
  | frozen: surplus-ratio rule dfpsrp = 1, inertial Taylor rule; fisc_1 | +5.55 | −6.19 | −0.64 | −0.14 (−1.37 to −0.06) |
  | frozen; fisc_2 | +10.12 | −11.79 | −1.65 | −0.37 (−4.09 to −0.17) |
  | fiscal rule off (dfpsrp = 0); fisc_1 | +6.02 | −2.64 | +3.36 | +0.80 (0.39 to 24.5) |
  | fiscal rule off; fisc_2 | +11.06 | −4.83 | +6.18 | +1.49 (0.73 to 45.3) |

  In all 44 binding pairs the frozen closure gives a negative share and the rule-off closure a
  positive one. The frozen run's own medians over all 200 draws are −0.09 and −0.23; this sample
  gives −0.14 and −0.37.
- **Two channels, each large enough on its own.**
  - **Surplus-ratio fiscal rule (dfpsrp = 1, `frbus.fiscal_switches`, the shipped demo
    setting).** The deficit raises the personal tax-rate trend trpt. The average tax rate trp
    rises by up to 0.0087, about 0.9 pp on a base of 0.149 (0.002 with the rule off, from the
    automatic xgap2 term).
  - **The inertial Taylor rule.** It raises the funds rate by up to 0.50 pp once the economy is
    off the floor.
  - **Decomposition** on pair (cell 8, draw 0), fisc_1 (`frbus_fiscal_rate_held.csv`), with the
    rate held at the bound run's path (dmpex with an add-factor; the held bound run reproduces the
    bound run exactly):

    | | rate free | rate held |
    |---|---|---|
    | fiscal rule on | −0.68 | +4.23 |
    | fiscal rule off | +3.47 | +11.72 |

    With the rule on and the rate held, the post-stimulus loss is −2.33. Over the 24 pairs of the
    rate-held sample (mostly non-binding), the net gain is +0.31 to +0.34 with the rate free and
    +4.3 to +5.1 with it held.
- **Why the ratio is so sensitive.** The FRB/US bound cost is small (median −4.6 pp-quarters in
  the sample, as small as −0.07). A net gain near zero divided by it gives very variable shares,
  from −6.5 to −0.06 in the sample.

So the negative share is crowding out under the preregistered closure: the surplus-ratio tax rule
and the inertial rule together claw back more than the stimulus adds. It is not a coding error.

### 2.1 Sensitivity: FRB/US fiscal block with the fiscal rule off (EXPLORATORY; author decision 2026-10-26)

- **Setting.** The frozen `frbus_block` was run unchanged with config `frbus.fiscal_switches`
  set to dfpdbt 0, dfpsrp 0 (`diag.frbus_rule_off`). The personal tax-rate trend then follows
  its baseline. Every other setting is as frozen.
- **Runs and coverage.** The runs were no-bound, bound, fisc_1 and fisc_2, over all 108 cells ×
  200 draws (21,600 pairs, the full grid).
- **Runtime.** The estimate from 48 timed pairs was 25 min. The run took 1,143 s on the runner's
  12 pinned cores, in tmux, with the log in `logs/`.
- **Summary.** It is the frozen `verdicts()` summary (medians over pairs and `fiscal_rules_based`)
  plus unweighted 5–95% bands. The frozen record holds medians only. Share filled is defined where
  the bound costs output: 6,075 pairs with the rule off; the frozen share binding is 0.268, about
  5,790 pairs.
- **Results.** Full numbers in `frbus_fiscal_rule_off.yaml`.

  | | frozen (dfpsrp 1), median | rule off (dfpsrp 0), median | rule off, 5–95% band |
  |---|---|---|---|
  | fisc_1 multiplier | 0.691 | 0.749 | 0.743 to 0.755 |
  | fisc_1 share filled | −0.090 | +0.518 | 0.101 to 9.20 (none negative) |
  | fisc_2 multiplier | 0.630 | 0.688 | 0.683 to 0.693 |
  | fisc_2 share filled | −0.230 | +0.950 | 0.183 to 16.9 (none negative) |

  `fiscal_rules_based` (stimulus needed, pp of GDP, for 8 quarters):

  | multiplier | frozen | rule off |
  |---|---|---|
  | 0.8 | 1.211 | 1.037 |
  | 1.5 | 0.646 | 0.553 |
  | 2.3 | 0.421 | 0.361 |
  | 3.7 | 0.262 | 0.224 |

  The share filled for these multipliers is 0.83 / 1.55 / 2.37 / 3.82 frozen against 0.96 /
  1.81 / 2.77 / 4.46 with the rule off. The median bound cost is smaller with the rule off.
- **Reading.** Turning the surplus-ratio tax rule off reverses the sign of the FRB/US share filled,
  which goes positive in every binding pair. That matches the decomposition above. The multiplier
  over the stimulus quarters rises by about 0.06. This is a sensitivity only: the frozen closure
  (dfpsrp 1) and its negative shares remain the record.

## 3. Frozen-code bugs

The author decided points 1–3 below on 2026-10-26; the decisions are in section 5.

I found **no coding bug** behind either anomaly.

- The NK paths are correct solutions of the specified model, verified independently.
- Failed runs are excluded and counted as designed.
- The FRB/US fiscal arithmetic, shock delivery and netting are correct.

Points for the author. Each would be a design deviation, none was applied, and none changes a
common verdict on the numbers above.

1. **NK spells that explode** (design, not code). The preregistered NK model, under perfect
   foresight with a 60-quarter spread and term premium, has no mild solution past a threshold
   shock. A minimal response would be a deviation that flags any NK run whose minimum gap falls
   below a fixed bound (say −10% of potential, a natural break: no bound run lies between −9.92 and
   −10.03) as "explosive equilibrium". It would be counted and reported like a failed run and kept
   out of the NK bands.
   - Expected effect: the numbers in sections 1.2 and 1.3. The NK H3_Q stays "shorter detected",
     NK H2 is unaffected, and no common verdict changes. The NK H4b difference band falls to a
     median of 7.9, but only 4,044 pairs remain.
   - The alternatives change the model more: a discounted IS curve, a less persistent spread, or
     model-consistent but bounded-rationality expectations.
2. **Truncation of the NK shocks at q60** (implementation detail, not documented). `nk_cell_runs`
   passes 60-quarter paths (spread held, term premium `np.full(nq, …)`) into a 200-quarter
   perfect-foresight solve. So agents foresee that the spread and the term premium vanish at q60.
   Section 7.2 says "persistent over the episode", which does not settle it.
   - Holding them to q199 instead makes things worse: the bound run goes from −131 to −234, and
     the h4b runs have no single-spell equilibrium.
   - Minimal change, if the author wants the intent explicit: document the q60 cut in METHODS.md.
     No code change is proposed.
3. **FRB/US fiscal closure.** dfpsrp = 1 follows the shipped demo (METHODS §6). The share filled
   depends on it in sign. A sensitivity with dfpsrp = 0 would be a new, logged analysis, not a
   bug fix.

An observation outside the two anomalies: some draws have A<sub>AI</sub> < 0 (for example, V =
hs1 gives −0.71), so their capex "reversal" is an investment *increase*. That follows from H1's
negative D and is by design, but the author may want to know.

## 4. Scope and limits

- The uniqueness check covers single-spell regimes only. A path with two separate spells at the
  bound was not searched.
- The FRB/US fiscal decomposition uses draws 0–1 of every cell (216 pairs) and, for the
  rate-held runs, every ninth of those pairs (24). These are not the 200 draws of the frozen run.
- Every figure here is exploratory and does not replace a frozen number.

## 5. Author decisions (2026-10-26)

Logged in the internal decision log, "2026-10-26: The paper diagnosis, author decisions". There is no
deviation 1, and the frozen record is unchanged.

- **(a) Explosive NK equilibria: documented, no deviation.** METHODS.md section 7 has a "Known
  limitation" subsection: the mechanism, the threshold, the NK-only quantities affected, that no
  common verdict changes, and that exclusion is selection. The frozen numbers stand.
- **(b) The shock paths cut at quarter 60: documented only.**
  - **NK.** `nk_cell_runs` passes the 60-quarter paths into the 200-quarter perfect-foresight
    solve. The spread and the term premium therefore end at quarter 60, foreseen by agents.
    Holding them to quarter 199 makes the explosive runs larger (bound run −131 to −234; h4b with
    no single-spell equilibrium; section 1.1).
  - **FRB/US.** The 60-quarter paths equal the solve window, so nothing after quarter 59 enters.
  - Both are recorded in METHODS.md sections 6 and 7. No code changes.
- **(c) FRB/US fiscal rule off: exploratory sensitivity, run in full** (section 2.1). It is
  reported beside the frozen values and replaces none of them.

