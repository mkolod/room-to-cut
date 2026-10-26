# Dry run on simulated and placeholder inputs

These results answer sections 11 and 12 of preregistration/room_to_cut.md. Every input was
simulated or a placeholder:

- JST-shaped panels;
- synthetic NIPA-like shares, input-output tables and HS trade with known import shares;
- placeholder values for i0, r*, W0/GDP, the DFA equity shares and the 2009–15 benchmark.

No series named in §15 was downloaded, read or printed, apart from what the author decided: the
grid value d<sub>2000</sub> = 0.468, computed from Shiller's monthly real S&P Composite (decision
2026-10-25), and the layout (not the values) of the Distributional Financial Accounts (decision
2026-10-26). FRB/US ran on its own illustrative LONGBASE in the demo window (2040Q1 onward), never
on history, and only deviations from that baseline were recorded. Code:
`src/roomtocut/analysis/dryrun.py`; methods: `../METHODS.md`.

Re-run on 2026-10-26 after the author decisions of 2026-10-25 and 2026-10-26 (the internal decision log),
on branch `decisions`, in tmux, logs in `logs/dryrun_*.log`. Outputs are in
`data/interim/dryrun/`: `checks.json`, `lp.json`, `lp_mc.csv`, `lpdiag.json` and `e2e.json`.

```
python -m roomtocut.analysis.dryrun checks
python -m roomtocut.analysis.dryrun lp --reps 500 --jobs 12
python -m roomtocut.analysis.dryrun lpdiag --reps 2000 --jobs 12
python -m roomtocut.analysis.dryrun e2e --draws 2 --jobs 12
```

Every command pins itself to config `mc.cpu_set` with one thread per worker (`cpu.pin`,
decision 2026-10-26): the machine's ten fast Cortex-X925 cores (5–9, 15–19) plus the slower
Cortex-A725 cores 0 and 1, 12 cores in all. The real-data runner pins itself the same way.

## Pass criteria (§11)

| Check | Criterion | Result | Pass |
|---|---|---|---|
| 1 Local projections | bias within simulation error; 90% wild-cluster-bootstrap intervals cover 85–95% at every h; size of the h = 5 test 3–8% (500 replications per design) | largest \|bias\|/sim. SE 2.2 (criterion 3); size 4.8% (corr 0) and 5.0% (corr 0.5); coverage 84.6–92.0% across h = 1..5, γ<sup>Hi</sup>, γ<sup>Lo</sup> and the contrast, all four designs: one of the 60 figures is below 85% (the primary contrast at h = 1, corr 0, planted −3 pp: 84.6%) | **FAILED** |
| 2 Episode coding | finds exactly the planted peaks | planted 1903, 1953, 1993; found the same; the uncorrected boom not coded; peak linking and credit split right on a toy panel | yes |
| 3 Import netting | known shares recovered to 1e-10; HS and end-use recover μ | max error 1.1e-16 (IO summary, IO scaled by the 2017 detail, HS, end-use) | yes |
| 4 H1 arithmetic | D, ρ<sub>2001</sub>, total impulse on synthetic series with known answers | D, ρ, A90, B, A_AI exact; D<sup>T</sup> error 4e-15; capex, wealth, credit, 2000–02 total exact | yes |
| 5 FRB/US | baseline reproduced < 1e-6; rate never below rffmin; ±shock symmetric within 1% at one tenth of the unit shock with rffmin = −100 (decision 2026-10-25); bound run differs from no-bound run only when the bound binds | baseline 2.3e-12; floor respected (rff − rffmin ≥ 1e-10); identical before the first binding quarter and when the floor never binds; asymmetry 0.26% at a tenth of the unit shock. At the unit shock it is 2.6%, reported as a property of the model (nonlinear in logs) | yes |
| 6 NK | no bound: econpizza = analytical solution (1e-6); with bound: econpizza and pydsge agree on duration (1 quarter) and gap (5%) | closed form error 4e-16, stacked linear 1e-15; pydsge: same duration (5, 9, 9 quarters) and cumulative gap (relative difference ≤ 2e-15) in three textbook shocks | yes |
| 7 Rules and grid | hand-computed rule paths; [outside input] weights sum to one; conditional results unchanged by [outside input] probabilities | paths exact; sums 1 on the 108-cell grid; per-cell results identical under two synthetic [outside input] outputs, P<sub>bind</sub> moves (0.20 vs 0.32) | yes |
| 8 Monte Carlo bands | known quantiles recovered | N(1, 4): error 0.008; weighted uniform: 0.0002 | yes |

**Check 1 is FAILED** (author decision 2026-10-26: the criterion and the method are kept). The
rerun reproduces the 2026-10-25 figures exactly (same seeds).

**Diagnostic (does not change the verdict or the method).** The failing cell (primary contrast,
h = 1, correlation 0, planted −3 pp) was run again with 2,000 fresh replications (seeds 100000 to
101999, disjoint from check 1's): coverage **89.5%**, simulation SE 0.69 points; bias 0.018 (SE
0.005). Coverage at h = 2..5 in the same runs: 89.6%, 88.3%, 89.75%, 88.35%. So the 84.6% in
check 1 is most likely Monte Carlo noise in 500 replications, but check 1 stays FAILED as
specified.

### Check 1 in detail (500 replications per design)

The simulated panels have 18 countries over 1870–2020, with Bry–Boschan peaks: about 220 peaks,
of which about 168 enter at h = 5 after JST's war windows. Equity bubbles occur at 40% of peaks,
housing bubbles at 25%, and high credit at 50%. GDP growth is AR(1). The short and long rates are
unit-root processes. The planted primary contrast (δ + γ<sup>Hi</sup>) − γ<sup>Lo</sup> at h = 5
is 0 or −3 pp. The cross-country correlation of the shocks is 0 or 0.5.

| Design | Coverage, min–max over h and parameters | Size at h = 5 | Power at h = 5 for −3 pp | SD of the h = 5 contrast | Mean clustered SE |
|---|---|---|---|---|---|
| corr 0, contrast 0 | 86.0–92.0% | 4.8% | — | 1.53 | 1.45 |
| corr 0, contrast −3 | 84.6–90.2% | — | 44.6% | 1.63 | 1.46 |
| corr 0.5, contrast 0 | 85.6–92.0% | 5.0% | — | 1.52 | 1.43 |
| corr 0.5, contrast −3 | 87.6–91.6% | — | 44.8% | 1.52 | 1.45 |

**Minimum detectable contrast at h = 5** (80% power, 5% two-sided) is 2.80 × the simulation SD:
4.3–4.6 pp across the four designs, about **4.4 pp**. It is larger than JST's published γ
contrasts (−2.34 and −1.32) and than the high-credit coefficient (−3.6), so a null result is the
likely outcome and says little. With α/3 at each of the three looks, the MDE is larger still. Run
time: 42 s on 12 cores for check 1 (2,000 replications, 999 bootstrap draws each for the primary
and the secondary contrast) and 42 s for the diagnostic.

## run_all end to end (§12 run time)

`run_all` ran once on simulated inputs:

- all **108 cells** (4 × 3 × 3 × 3; the loss dimension was dropped on 2026-10-26), 2 draws per
  cell;
- all three model families, 11 runs per (cell, draw) in FRB/US and the NK model;
- the credit impulse sized once in FRB/US and fed identically to the NK model;
- the drawdown-driven BBB spread (1.4 bp per pp of drawdown) in FRB/US and, with weight 0.5, in
  the NK IS curve;
- the sensitivity runs on point inputs (one central draw, every cell): FRB/US Taylor rule and
  model-consistent expectations; the lasting wealth flow and the Di Maggio gradient (rules and NK);
  the NK rule without smoothing; NK Okun −0.5; H4a with constant gains 0.02 and 0.145 (NK and
  FRB/US).

Wall time was 187 s. The verdicts it printed are simulation noise, not findings.

| Family | Core-seconds per (cell, draw) | Projected at 200 draws: core-hours | Wall-clock hours on 12 cores |
|---|---|---|---|
| Rules | 0.001 | under 0.01 | under 0.01 (one core) |
| NK (econpizza, 11 runs, iteration limit 200) | 1.52 | 9.1 | 0.76 |
| FRB/US (11 runs) | 2.12 | 12.7 | 1.06 |
| Sensitivities (point inputs, not per draw) | — | 0.4 | 0.03 |
| **Total** | | **22** | **1.9** |

The projected 1.9 hours is under the 4-hour limit of §12, so the draws stay at **200**. The grid
shrank from 324 to 108 cells, which cut the projection from 3.9 hours.

**Iteration limit (decision 2026-10-26).** Estimated beforehand: only runs that fail use more than
30 iterations, so at the failure rate of the 2026-10-25 run (12 of 648 pairs) the extra cost would
be under 0.1 core-hours. Measured: the NK cost rose from 0.37 to 1.52 core-seconds per (cell, draw),
because the failure rate also rose (38 of 216 pairs, below) and each failing run now takes 200
iterations. The estimate missed that change; the total is still well within the limit.

## Seen in the dry run (model properties, not data)

- **FRB/US unit shock.** The shock is −1 pp of GDP of investment for 8 quarters, primary inertial
  rule, VAR expectations, demo window. The output gap reaches −1.19% at quarter 2, and the funds
  rate falls by up to 0.84 pp.
- **Credit term.** The FRB/US basis responses are close to the identity (diagonal 0.995–1.023),
  so the investment impulse is about 1 times the JST target; the NK model receives the same impulse.
- **NK convergence with the iteration limit at 200.** 38 of 216 (cell, draw) pairs have failed
  runs, all of them H4a learning runs (38 at each starting gap, 0, 0.5 and 1.0). They are the cells
  with w = 1 and drawdowns of 40% or d<sub>2000</sub>, the largest impulses (demand impulse of
  −4.4 pp or lower, spread 56–66 bp). They diverge rather than stop near the tolerance (Newton errors of
  about 5 to 2e3 after 200 iterations). No bound, no-bound or fiscal run fails. FRB/US: no failed
  run. The 2026-10-25 run (324 cells, no NK spread, limit 30) had 12 of 648 pairs with failures.
- **Sensitivity failures (NK, point inputs, 108 pairs each).** No smoothing: 64 failed h4a runs
  (no failed bound runs now; there were 216 of 324 at the limit of 30). Constant gains 0.02 and
  0.145: 28 failed h4a runs each. Wealth, Di Maggio and Okun sensitivities: none.
- **NK H4 (reported, no verdict).** The NK model reports H4 as differences of cumulative losses.
  The share of pairs whose log ratio is undefined is 17.6% for H4a (the 38 pairs with failed runs)
  and 0% for H4b. FRB/US, which carries H4, has no undefined log ratio.
- **C net of C<sub>noshock</sub>.** Median C<sub>noshock</sub>: 0.67 pp in the rules and the NK
  model (the path from i0 to r* + π*), about 0 in FRB/US (the re-centred baseline is flat).
- **Di Maggio gradient** on the placeholder DFA shares: m = 3.6 cents (3.9 with the whole Next 40%
  at 0.068, 3.3 at 0.037). Placeholder shares, so the numbers only check the code.
- **Wealth form.** The MPC path enters the rules and the NK model only; FRB/US takes the drawdown
  through its own wealth channel (wpsn), so the wealth sensitivities do not run in FRB/US.
- **Fiscal.** A 1 pp federal-purchases stimulus for 8 quarters has a multiplier of about 0.7 in
  FRB/US over the stimulus quarters and about 0.24 in the NK model.
- **Inertial rule coefficients.** Read from model.xml: smoothing 0.85 and output-gap weight 1.0.
