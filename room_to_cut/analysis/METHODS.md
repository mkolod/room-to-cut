# Methods as implemented

This file describes in plain English what the code does. It was written for the freeze of
`preregistration/room_to_cut.md` (decisions E1–E15 and the author's secondary H1 measure of
2026-10-25; the "checked before freeze" entries in the internal decision log; the author decisions on the
open items, "author decision 2026-10-25, before freeze"). Where this file and the preregistration
differ, the preregistration governs, and the difference is listed under "Open items" at the end.
Section numbers (§) refer to the preregistration.

Code:

- `src/roomtocut/measure/shock.py` (measurement and impulses, "S")
- `src/roomtocut/analysis/jst.py` (local projections, "J")
- `src/roomtocut/analysis/policy.py` (rules, FRB/US driver, NK model, decisions, "P")
- `src/roomtocut/analysis/frbus_worker.py` (FRB/US worker, runs in `.venv-frbus`)
- `src/roomtocut/analysis/analysis.py` (`run_all`, "A")
- `src/roomtocut/analysis/dryrun.py` (simulation, "D")
- `src/roomtocut/analysis/run.py` (real-data runner)
- `src/roomtocut/ingest/room_to_cut.py` (the Shiller pull for d<sub>2000</sub>; the DFA pull; after the
  freeze, the pulls of the section 15 series read by the loaders)
- `src/roomtocut/analysis/load.py` (real-data loaders, written after the `prereg-v1` freeze
  and frozen under `prereg-v2`; section 15 below)
- `src/roomtocut/analysis/cpu.py` (pinning to the measured core set)
- `config/prereg.yaml` (every number fixed in advance)
- `setup/frbus.sh`, `models/frbus/requirements.txt` (the FRB/US venv)

## 1. Blinding and freezing (§0)

- **Guarded loader.** `A.load(real=True)` raises `PermissionError` unless the tag `A.TAG` exists.
  The design was frozen under `prereg-v1`; the real-data loaders were written after it and
  are frozen under `prereg-v2`, which differs from v1 only by the loaders, their ingest code,
  their tests, the tag constant, the config's Z.1 block (the step "lines fixed in the config at
  ingestion" of §4.2) and the docs that describe them (author decision 2026-10-26). Once the tag
  exists, `A.load` returns `load.load_real(c)` (section 15). Writing the loaders met five
  choices that neither the preregistration nor the config fixed (O1–O5); the author decided them
  on 2026-10-26, after tag v1 and before tag v2, with no outcome seen (end of section 15). A
  future undecided step would raise `load.OpenItem`.
- **Runner.** `run.check_frozen` refuses unless all of these hold:
  - the tag exists;
  - the frozen paths have no diff against the tag. They are every module of this paper, `utils/io.py`, the
    FRB/US requirements, the config and the preregistration;
  - the config's sha256 equals that of the tagged config blob;
  - the preregistration's sha256 is logged in the internal decision log;
  - the FRB/US zips match the sha256 in the config.

  `--deviation k` runs a logged deviation.
- **Pinning.** `run.main` and `dryrun.main` first call `cpu.pin`: the process is
  restricted to config `mc.cpu_set` (the ten fast Cortex-X925 cores 5–9 and 15–19 plus the A725
  cores 0 and 1; at most `mc.max_cores` = 12) with one thread per worker (XLA, OpenMP, OpenBLAS,
  MKL; threadpoolctl). Child processes inherit both (author decision 2026-10-26). The number of
  workers is capped at the size of the set.
- **Shared code path.** The dry run and the runner call the same `A.run_all`. There is one dry-run
  hook, `inp["jst_ind_dryrun"]`: it feeds planted peak indicators so the simulated local
  projections have known effects. The runner never passes it.
- **Tests:**
  - `tests/unit/test_run.py`: tag (`A.TAG`, now `prereg-v2`) not yet created; loader
    refuses; runner refuses before the tag; frozen paths cover every module of this paper (`load.py`
    included); a throwaway clone with the tag refuses when the document hash is not logged (the
    clone's copy of the internal decision log has the hash logged at the v1 freeze removed) and when the
    config changes.
  - `tests/unit/test_cpu.py`: the core set is within the limit; `pin` sets the affinity and
    the thread variables in a child process; it refuses more than 12 cores; the runner's `main`
    and the dry run's `main` call it first (the runner is stopped right after, never run).

## 2. H1: the shock, net of imports (§4.1)

- **Import content μ.** Three variants, given equal weight; together they form the measurement
  set V.
  - **`S.mu_io` (primary).** Imported use over total use of the IT commodities, in the
    equipment-investment column F02E, by table year.
    - Each year's share applies to all four quarters.
    - The last table share is carried forward.
    - The 2017 detail benchmark scales the summary series (`combine`, decided 2026-10-25).
    - Years before 1997 use the first share (`before_first_year`, decided 2026-10-25).
  - **HS variant.** `S.hs_quarterly` and `S.mu_ratio`: HS imports of the code set over equipment
    investment E. Each GPU-code alternative is one element of V, and the three alternatives share
    the HS variant's third. HS data start in 2010, so the 1990s side of these elements uses the
    end-use share (`imports.hs.side_1990s`, decided 2026-10-25).
  - **End-use variant.** `S.mu_ratio`: B852RC over B935RC.
- **Aggregate.** `S.net_share`: A = 100 × ((1 − μ)E + S)/Y.
- **Run-ups.** `S.h1_measures` computes:
  - A90 = A(2000Q4) − A(1995Q1);
  - B = A(2000Q4) − min A over 2001Q1–2003Q4;
  - ρ2001 = B/A90;
  - A_AI = A(end) − A(2022Q4);
  - D = ρ2001 A_AI − B.
- **Trend measure D<sup>T</sup> (secondary).** `S.trend_line` and `S.trend_at` fit an OLS line on
  1985Q1–1994Q4 and on 2012Q1–2022Q4. Then A90<sup>T</sup> = A(2000Q4) − T90(2000Q4),
  A_AI<sup>T</sup> = A(end) − T_AI(end), and D<sup>T</sup> = (B/A90<sup>T</sup>) A_AI<sup>T</sup> − B.
  The IO tables start after 1985, so for the primary element D<sup>T</sup> is taken from the
  end-use variant on both sides, as §4.1 requires (`A.h1_block`).
- **Structures (secondary).** `S.structures_bounds` computes two measures:
  - the AI side plus the data-centre run-up against the same B, which is an upper bound;
  - both sides plus W003RC.
- **Band and verdict.** `A.h1_block`. The band is the weighted 5th–95th percentile of D over V.
  The verdict follows §2 with Δ1 = 0.25. The code flags when the variants disagree by more than
  2Δ1 (§12). Tipping points (§13): dD/dA_AI = ρ2001, and the A_AI at which D = ±Δ1.
- **Tests:**
  - `tests/estimators/test_shock.py`, covering check 3 (planted shares recovered to 1e-16),
    check 4 (D, ρ, A90, B, A_AI and D<sup>T</sup> exact) and the carry-forward and before-first
    rules;
  - dry-run checks 3 and 4.

## 3. Impulses: capex, wealth, credit, total (§§3, 4.2–4.4)

- **d<sub>2000</sub>.** `S.read_shiller_monthly` reads Shiller's ie_data.xls (sheet "Data",
  checked layout) and `S.d2000_from_shiller` computes 1 − real price at the trough ÷ real price at
  the peak: peak = highest month of 2000, trough = lowest month from the peak through 2003-12.
  Value 0.468 (August 2000 to February 2003), written into the config with the vintage. The pull
  is `python -m roomtocut.ingest.room_to_cut` (data/raw/shiller_ie_data/2026-10-25/, provenance logged).
- **Capex.** `S.capex_path`: the level falls linearly to −R·A_AI over the speed, stays flat for 4
  quarters, then recovers linearly over 8 quarters. When R = ρ2001, the draw's ρ2001 is used,
  measured on the same element of V (`A.impulses`; `grid.rho2001_per_draw`, decided 2026-10-25).
- **Wealth.** `S.wealth_path`.
  - The drawdown d·W0 is spread evenly over the reversal quarters.
  - Primary (`response_form: one_time_total`, decided 2026-10-26, following the source): a
    one-time response within the year; each quarter's loss lowers spending by m times the loss in
    total, spread evenly over four quarters from the quarter of the loss.
  - Sensitivity (`response_form_sensitivity: permanent_flow`): each quarter's loss lowers the
    annual spending rate by m times the loss, phased in over four quarters and held for as long as
    wealth stays lower.
  - m = 3.2 cents is primary. The 1.5, 1 and 2 cent cases are config values for the separate
    reports.
  - **Di Maggio gradient (sensitivity, coded 2026-10-26).** `S.dfa_equity_shares` reads each DFA
    wealth group's share of household corporate equities and mutual fund shares in one quarter
    from dfa.zip (after the freeze); `S.dimaggio_group_mpcs` maps the DKM gradient onto the DFA
    groups (`wealth.dimaggio_gradient.dfa_map`: Bottom 50% 0.233; Next 40% half 0.068, half 0.037;
    Next 9% 5/9 at 0.027 and 4/9 at 0.028; Top 1% 0.028); `S.dimaggio_mpc` = Σ share × MPC.
    `A.run_all` reports m, the group MPCs and m with the whole Next 40% at 0.068 and at 0.037.
  - The wealth path enters the rules and the NK model. FRB/US takes the drawdown through its own
    wealth channel (wpsn), so the MPC and the response form do not enter it.
- **Credit.** The annual target is w·s·(β<sup>high</sup><sub>h</sub> − β<sup>low</sup><sub>h</sub>),
  with s = d/d̄_JST (`P.credit_target_annual`, `S.jst_scale`); β<sup>high</sup> = δ +
  γ<sup>Hi</sup>, β<sup>low</sup> = γ<sup>Lo</sup> (decided 2026-10-25). The quarterly path for the
  rules family is `S.credit_path`: the target is placed at the end of each year, interpolated
  linearly in between, and held after year 5 (`credit_after_year5`, decided 2026-10-25).
- **Total.** `S.total_path` gives the total impulse. `S.total_2000_02` gives the 2000–02 total
  (B plus m times the equity loss; the JST term is zero).
- **Spread.** `S.spread_path`: 0.014 pp of BBB spread per pp of drawdown (Collin-Dufresne,
  Goldstein & Martin 2001, Table III, Panel A, BBB, p. 2188) on the cumulative drawdown path
  (`frbus.spread_pp_per_pp_drawdown`, decided 2026-10-26). It enters FRB/US (rbbbp) and the NK model.
- **Grid.** `S.resolve_grid` builds the 4 × 3 × 3 × 3 = 108 cells (`S.n_cells`) with ρ2001 and
  d<sub>2000</sub> resolved; the loss dimension was dropped (decided 2026-10-26).
- **Tests:** `test_shock.py::test_capex_path_shape`, `::test_wealth_forms`,
  `::test_grid_has_108_cells_with_symbols_resolved`, `::test_spread_path_from_drawdown`,
  `::test_dimaggio_mpc_weights_group_mpcs_by_equity_shares`,
  `::test_dfa_equity_shares_on_a_synthetic_zip`, `::test_d2000_from_planted_real_series`,
  `::test_d2000_config_matches_the_pulled_shiller_file`; check 4.

## 4. Draws and weights (§§3, 10)

- **Draws.** `A.make_draws`. Each draw picks three things:
  - an element of V, by weight;
  - JST paths from N(mean, joint country-clustered covariance) (`J.draw_paths`);
  - an r* case, each with weight ½.

  The same draws are used in every cell (common random numbers). 200 draws per cell.
- **Weights.** `P.scenario_weights`. Equal weights until [outside input] exists. With [outside input] draws:
  - each draw falls in the region nearest to one grid value on each dimension [outside input] reports;
  - dimensions [outside input] does not report keep equal weights;
  - the weights sum to one.

  Weights enter only the aggregates in `A.verdicts`. Per-cell results never depend on them.
- **Tests:**
  - `tests/unit/test_policy.py::test_scenario_weights_sum_to_one_and_nearest_regions`;
  - check 7.

## 5. Room, needed cut, rules (§§5.1, 5.2)

- **Room and needed cut.** `P.room`: room = i0 − i<sub>ELB</sub> + tools, with tools = 0 or 3.
  `P.room_neutral`: r* + π* − i<sub>ELB</sub>. `P.needed_cut`: C<sub>gross</sub> = i0 − min
  i<sup>u</sup>. C = C<sub>gross</sub> − C<sub>noshock</sub> (`room.needed_cut: net_of_noshock`,
  decided 2026-10-25; `A.net_cut`), where C<sub>noshock</sub> is the same cut on the path without
  the shock: the rule with a zero gap (rules), the baseline (FRB/US), a run with no impulse (NK).
  Gross C and C<sub>noshock</sub> are reported (`A.summarise`, `A.rules_block`, `A.verdicts`).
- **Rule.** `P.rule_path`: i<sup>rule</sup> = r* + π + 0.5(π − π*) + φ<sub>y</sub>y. Smoothing
  uses λ on the previous actual rate. A floor gives the bound path, and its spell is Q.
- **Model-free paths.** `P.model_free_paths`: y = total impulse, π = π*.
- **Variants.** `A.rules_block` computes every φ<sub>y</sub> (0.5, 1) × λ (0, 0.85) × i0 (midpoint,
  upper limit) combination. The verdict uses `rules.primary`, φ<sub>y</sub> 1.0 and λ 0.85
  (decided 2026-10-25): the Board's "inertial rule" (the balanced-approach rule with 0.85
  smoothing). The other variants are reported.
- **Tests:** `test_policy.py::test_rule_path_hand_computed`, `::test_room_and_cut`,
  `::test_c_is_net_of_the_no_shock_path`; check 7.

## 6. FRB/US (§5.3)

- **Setup.** pyfrbus 1.1.1 runs with LONGBASE in `.venv-frbus`. `frbus_worker.py` serves JSON
  jobs over stdin and stdout and caches the model and the tracked baseline (`init_trac`) per
  configuration. `P.FrbusDriver` runs up to 12 workers.
- **Policy settings.** The primary rule is the inertial Taylor rule (dmpintay), with every other
  monetary switch set to 0. The fiscal switches follow the shipped demo (dfpdbt 0, dfpsrp 1).
- **Shocks.** Shocks are ex-ante add-factors: the add-factor path that would move the variable by
  the target if every other right-hand-side variable stayed at baseline.
  - `P.exante_ebfi`: the investment impulse in pp of GDP, converted to a log target on the
    nominal baseline by `P.share_to_log`;
  - `P.exante_egfe`: federal purchases;
  - `P.exante_ar1`: term premium rg10p and corporate spread rbbbp;
  - wpsn: log(1 − drawdown).
- **Credit term.** `A.frbus_credit_basis`, `A.credit_invest` and `P.credit_basis_fit`. Five basis
  impulses are used, 1 pp of GDP in each quarter of year k. Their FRB/US no-bound responses of the
  annual-mean output gap (primary rule, VAR expectations) give a 5×5 matrix, computed once per run
  in `A.run_all`, and least squares sizes the investment impulse that matches the JST target. The
  identical impulse path enters the NK model and every sensitivity run (`frbus.credit_sizing`,
  decided 2026-10-25); there is no separate NK sizing.
- **Re-centring.** The funds rate is re-centred at i0 by a constant shift. The bound is
  rffmin = floor − shift. The worker nets rff's add-factor and tracking residual out of rffmin,
  quarter by quarter, so the floor applies to rff itself.
- **Expectations.** VAR expectations are primary. H4a replaces the ptr equation with
  ptr = ptr(−1) + (picxfe(−1) − ptr(−1))/cemp_k and appends the switching equation
  cemp_k = I·(cemp_k(−1) + 1) + (1 − I)/ḡ, I = 1 if |ptr(−1) − pitarg(−1)| ≤ threshold
  (`P.frbus_key(learn=)`; the CEMP rule of section 10 below). I is a ramp of width 1e-8 pp
  because pyfrbus 1.1.1's `ind_ltezero` fails in its numeric solver. The worker fills the new
  series (`new_series`: 1/ḡ before the start, then the decreasing-gain path) so that the tracked
  baseline is reproduced. The starting gap is added to ptr in the quarter before the start.
- **Spread.** The drawdown-driven BBB spread path (`S.spread_path`, 1.4 bp per pp of drawdown;
  decided 2026-10-26) enters as the ex-ante rbbbp add-factor (`P.exante_ar1`).
- **Sensitivity.** `A.sensitivity_block` on point inputs (`A.central_draw`) for every cell, no
  verdict (`A.sensitivity_summary`): the Taylor rule (dmptay), model-consistent expectations
  ("mcap+wp"), and H4a with constant gains 0.02 and 0.145. The wealth sensitivities (lasting flow,
  Di Maggio gradient) run in the rules and the NK model only.
- **Dry-run window.** The dry run uses the 2040Q1 demo window of the illustrative baseline. The
  real run starts in the first quarter after the cut-off.
- **Tests:**
  - `tests/unit/test_frbus.py`: check 5 (symmetry within 1% at one tenth of the unit shock;
    the unit-shock asymmetry recorded), and the inertial-rule coefficients match the config;
  - `tests/estimators/test_learning.py::test_frbus_implements_the_gain_law`;
  - `test_policy.py::test_exante_addfactors_reproduce_target`: forward simulation of the
    equations hits the target exactly.

## 7. NK model (§5.4)

- **Equations.** `P.nk_equations`, in deviations from i<sub>ss</sub> = r* + π*, with annualised
  rates and inflation. It has a Phillips curve with a long-run-expectations term, an IS curve with
  the spending share d (d − d′) and the term premium, an inertial Taylor rule on the previous
  actual rate, i = max(lb, i<sup>u</sup>), learning for H4a (ℓ = ℓ(−1) + learn·g·(Π(−1) − ℓ(−1)),
  with the switching gain g = cemp·[ḡ if |ℓ(−1)| > threshold, else g(−1)/(1 + g(−1))] + (1 −
  cemp)·g<sub>const</sub>; `P.learning_pars`), and a natural-rate shock for check 6.
- **Calibration.** Galí (2015, ch. 3) in the config, with smoothing 0.85 (decided 2026-10-25; no
  smoothing is a sensitivity, `nk.inertia_sensitivity`). κ comes from `P.nk_kappa`.
- **Solver.** `P.NKModel` uses econpizza 0.6.10. The demand and term-premium paths are passed as
  full shock series, known at quarter 0 (perfect foresight). `NKModel._stack` reproduces
  econpizza's representative-agent `find_path`, with the same compiled functions and the same
  `newton_for_tridiag_jac`; the only changes are that it passes the whole shock series and that
  the iteration limit is `nk.maxit` = 200 (econpizza's default 30; decided 2026-10-26). Runs are
  grouped by parameter set, because econpizza recompiles when lb or the gain changes.
- **Failures.** Runs that fail to converge are recorded in `failed_runs`, not dropped silently.
- **Analytical checks.**
  - `P.nk_textbook_closed_form`: Galí's closed form, no smoothing, AR(1) natural-rate shock;
  - `P.nk_linear`: the stacked linear system solved exactly.
- **Cross-check.** `P.pydsge_textbook` runs pydsge 0.2.6 with the piecewise-linear bound on the
  textbook model.
- **Other mappings.** The demand impulse is capex + wealth + the credit impulse sized once in
  FRB/US (`A.credit_invest`). The corporate spread sp (the FRB/US path) enters the IS curve as
  `w_sp`·sp with `nk.spread_weight` = 0.5 (Cúrdia & Woodford's π<sub>b</sub>, NBER WP 15289, eqs.
  1.15 and 1.22; decided 2026-10-26). Unemployment comes from Okun's law with `nk.okun` = −0.41
  (Ball, Leigh & Loungani 2017, Table 1; decided 2026-10-26); −0.5 is a sensitivity
  (`nk.okun_sensitivity`), as is no smoothing.
- **Tests:**
  - `tests/estimators/test_nk.py`: κ, closed form, stacked linear, bound respected,
    pydsge agreement, learning, the spread in the IS curve (equal to the stacked linear solution
    with the spread, and to a term premium of half its size), the iteration limit;
  - `tests/estimators/test_learning.py::test_nk_implements_the_gain_law`;
  - check 6.

## 8. H2 (§2)

- **Decision.** `P.h2_decision`:
  - P<sub>bind</sub> = weighted share with G > 0;
  - P<sub>room</sub> = weighted share with G < −Δ2;
  - "bound binds" if P<sub>bind</sub> ≥ 0.8, "room suffices" if P<sub>room</sub> ≥ 0.8, else
    split.
- **Where.** `A.verdicts` decides H2 with tools = 0 and tools = 3, and reports the band of G and
  of C and the neutral-room definition.
- **Across models.** `P.common_verdict` gives the common verdict when every family agrees.
  Otherwise the result is "inconclusive: the traditions disagree".
- **Tests:** `test_policy.py::test_h2_decision`, `::test_band_decision_and_common`.

## 9. H3 (§6)

- **Per run.** `P.spell` finds the longest run at the floor. `P.h3_run` then computes:
  - Q;
  - the cumulative output and unemployment gaps over the spell (`h3.gap_window: spell`, decided
    2026-10-25), both in total and minus the no-bound run;
  - the same sums over the full horizon (`h3_horizon_*`), reported in `H3_full_horizon` with no
    verdict.
- **Duration.** ΔQ = Q − 28 over binding (cell, draw) pairs, weighted. It gets a band and a
  verdict with Δ3 = 4.
- **Gaps.** Gap ratios against the 2009–15 benchmark (an input after the freeze) are log ratios.
  Their band is compared with log 0.8 and log 1.25.
- **When nothing binds.** H3 is "not applicable" for a model in which no pair binds.
- **Rules family.** It gives Q only: the model-free rules have no feedback from rates to output,
  so H3 gaps and H4 are not applicable to them (decided 2026-10-25).
- **Tests:** `test_policy.py::test_spell`.

## 10. H4 and fiscal (§7)

- **Model runs.** `A.run_specs` defines them: no bound; bound; tools; H4a with starting gaps 0,
  0.5 and 1.0 (learning); fiscal 1 and 2 pp; H4b at +35 bp with full stimulus, and at +73 bp with
  the stimulus halved or withdrawn after four quarters.
- **H4a.** Log ratio of the cumulative output loss over the horizon (`P.cum_loss`, `P.log_ratio`)
  against the anchored bound run. The learning rule is the endogenous gain switching of Carvalho,
  Eusepi, Moench & Preston (2023; `h4.learning`, decided 2026-10-25), with their posterior means
  (CAMA WP 25/2020, Table 1): ḡ 0.145, θ̄ 0.029, γ 0.128, Γ 0.891, σ<sub>ε</sub> 0.084,
  σ<sub>μ</sub> 0.359. `P.cemp_threshold` converts their criterion |(1 − γ)(Γ − 1)π̄| ≤ θ̄σ<sub>η</sub>
  to a threshold on the annualised gap of long-run expectations from target, 4θ̄σ<sub>η</sub>/|(1 −
  γ)(Γ − 1)| = 0.45 pp. The gain before the start is ḡ. `P.cemp_gain_path` is the reference gain
  law. Constant gains 0.02 and 0.145 are sensitivities (`h4.gain_sensitivity`).
- **H4b.** The same log ratio against the bound run with the full 1 pp stimulus.
- **Who carries H4 (decided 2026-10-26).** FRB/US carries the H4a and H4b verdicts
  (`decision.h4_verdict_models`), metric unchanged; `A.run_all` forms the common H4 verdict from
  those families only. The NK model reports H4 as differences of cumulative losses (`dl_*` in
  `A.summarise`, pp-quarters) with their band, and the share of pairs whose log ratio is undefined
  (`A.verdicts`); it carries no H4 verdict.
- **Verdict scenarios.** Set in `h4.verdict_scenario` (decided 2026-10-25: H4a starting gap 1.0;
  H4b +73 bp with half stimulus against the full 1 pp); the other scenarios are reported. The loss
  window is the horizon (`h4.cum_gap_window`, decided 2026-10-25).
- **Fiscal (descriptive).** The model multiplier is the cumulative gap gain divided by total
  stimulus, together with the share of the bound-induced gap filled (`A.summarise`).
  `P.fiscal_rules` gives the rules-based shares filled and stimulus needed for multipliers 0.8,
  1.5, 2.3 and 3.7.
- **Tests:** `test_policy.py::test_fiscal_paths`, `::test_run_specs_cover_sections_5_to_7`,
  `::test_sensitivity_settings_cover_the_decisions`; `tests/estimators/test_learning.py`: the
  threshold from the published parameters, the gain law's regimes on simulated paths (the switch
  triggers outside the threshold, the gain stays at ḡ while outside and decreases as 1/(k + 1)
  inside), and the NK and FRB/US gains equal the reference law on their solved paths;
  `test_policy.py::test_h4_verdict_carried_by_frbus_and_nk_reports_differences`.

## 11. JST local projections (§9)

- **Peaks.** `J.bb_peaks`: annual Bry–Boschan on real GDP per capita.
- **Excluded countries.** `J.countries_without_prices`: a country with no equity price
  observation at all is excluded from the JST panel before peaks, episodes and projections, and
  `A.jst_block` records it with the reason (`excluded_countries` in the results). On R6 this
  removes Canada and Ireland, so the projections use 16 countries (author decision 2026-10-26,
  after tag v1 and before tag v2, no outcome seen).
- **Episodes.** `J.code_episodes`:
  - each contiguous run of observed prices (`J.price_runs`) is HP-filtered on its own, never across
    a gap (λ = 100, two-sided); runs shorter than `jst.episodes.min_run_years` = 10 are not coded
    (their years get no bubble coding) and `A.jst_block` reports the counts of coded and uncoded
    runs and uncoded years by asset (`price_runs`) (author decision 2026-10-26, after tag v1 and
    before tag v2);
  - the sd is country-specific, over the country's coded runs (one run: as before);
  - an episode is a run of years more than 1 sd above trend, inside one price run;
  - it is a bubble if p<sub>t+3</sub> − p<sub>t</sub> < −0.15 from some year of the episode, with
    t + 3 in the same price run;
  - drawdown runs from the episode's highest price to the lowest price within 3 years after the
    episode ends, inside the price run, which gives d̄ (E15);
  - a series with no observation gives no episode (no error).
- **Credit split.** `J.credit_delta`: the change per year in loans/GDP over the expansion before
  the peak, compared with the country's mean.
- **Linking.** `J.peak_indicators`: a peak carries a bubble if an episode overlaps its preceding
  expansion.
- **Regression.** `J.lp_frame` and `J.design` implement JST's equation 5:
  - country fixed effects;
  - δ, eq_hi, eq_lo, hp_hi and hp_lo;
  - the six controls at lags 0 and 1, plus augmentation lag 2;
  - only rows whose span [t − 2, t + h] lies inside 1870–1909, 1920–1935 or 1948–2020;
  - the contrast parametrisation (S = eq_hi + eq_lo): the primary contrast (δ + γ<sup>Hi</sup>) −
    γ<sup>Lo</sup> (`jst.lp.contrast: including_delta`, decided 2026-10-25) is the coefficient on
    eq_hi with regressors (δ − eq_hi), eq_hi, S; the secondary γ<sup>Hi</sup> − γ<sup>Lo</sup>
    with δ, eq_hi, S (`J.secondary_contrast`).
- **Estimator.** `J.ols` and `J.cr1`, with fixest small-sample factors. With the FE nested in the
  country cluster, k counts the slopes plus one.
- **Bootstrap.** Rademacher weights, with full enumeration when 2^G ≤ reps.
  - `J.wild_test`: restricted bootstrap (WCR), giving p-values; on the reparametrised coefficient
    the restricted fit equals restricted least squares on the linear combination, so the null is
    imposed on the combination itself;
  - `J.wild_ci`: unrestricted bootstrap-t (WCU), giving symmetric intervals.
- **Checks.** Peak-year clustering, and `J.dk_panel`, Driscoll–Kraay on the panel version via
  pyfixest.
- **Contrast SE.** `J.lp_estimate`: from the full clustered covariance, c′Vc with c = e<sub>δ</sub>
  + e<sub>Hi</sub> − e<sub>Lo</sub>; equal to the SE of the reparametrised coefficient.
- **Joint covariance.** `J.lp_estimate` builds it from the per-country influence functions.
- **Test of the contrast.** `A.jst_block` runs it at 5% and at α/3 per look, beside JST's
  published coefficients.
- **Tests:**
  - `tests/estimators/test_jst.py`:
    - CR1 equals pyfixest by country and by year;
    - the contrast parametrisations;
    - the primary contrast's SE from the full covariance equals the reparametrised SE, and the
      secondary contrast is reported;
    - WCR on the reparametrised coefficient imposes the null on the combination (same restricted
      fit as restricted least squares);
    - WCR equals pyfixest's wildboottest exactly under full enumeration;
    - interval nesting;
    - recovery in a 60-country panel;
    - the joint covariance diagonal equals CR1;
    - DK runs;
    - episode coding; an all-missing series gives no episode; a planted level jump across a gap
      gives the same episodes as coding the two segments separately; a run under 10 years is not
      coded; a country without equity prices is excluded from `A.jst_block`;
    - Bry–Boschan dating;
  - `tests/crosscheck/test_fixest.py`: R fixest reproduces both contrasts as linear
    combinations of its estimates, with SEs from its full clustered covariance;
  - check 1 (Monte Carlo).

## 12. Bands and verdicts (§§2, 10)

- **Bands.** `P.band` and `P.wquantile`: the weighted 5th–95th percentiles. The shares on each
  side of zero are descriptions, not p-values.
- **Decision.** `P.band_decision` applies the §2 rule.
- **What is not pooled.** Models, MPC cases and room definitions are kept apart.
- **Tests:** check 8; `test_policy.py::test_band_recovers_quantiles`.

## 13. Dry run (§11)

`D.run_checks` runs checks 2–8. `D.lp_mc` and `D.lp_summary` run check 1, with the primary
contrast planted at 0 and −3 pp at h = 5 (`D.planted`). `D.lp_diagnostic` reruns the one failing
check-1 cell with 2,000 fresh replications, as a diagnostic that does not change check 1's verdict
or method (decided 2026-10-26). `D.e2e` runs `run_all` end to end on simulated inputs, including
placeholder DFA equity shares. The results and run times are in
`dryrun/README.md` and §12.

## 14. Real data touched before the freeze

- None of the series in §15 was downloaded, read or printed.
- The FRB/US model file was read for variable names and coefficients.
- FRB/US was solved only in the 2040Q1+ demo window of the illustrative LONGBASE. Only deviations
  from that baseline, and the unit-shock responses (model properties), were recorded.
- Published papers were read for d<sub>2000</sub>, JST and the Carvalho et al. gain (§0.2 lists
  the numbers seen).
- Shiller's monthly stock market data were pulled and read for d<sub>2000</sub> only (author
  decision 2026-10-25; §0.2 lists what was seen). It is a grid input, not a outcome.
- Papers were read for the decided parameters and the spread mapping (§0.2).
- The DFA file was pulled on 2026-10-26; only its file names, column names, group labels,
  definitions and date range were read (author decision 2026-10-26; §0.2).

## 15. Real-data loaders (after the freeze; frozen under `prereg-v2`)

`roomtocut.analysis.load` ("L") builds every input of `A.run_all` with the structure of
`D.simulated_inputs` (`L.INPUT_KEYS`; the dry-run hook `jst_ind_dryrun` is never set). Raw files
come from `python -m roomtocut.ingest.room_to_cut <source>` (data/raw/<source>/2026-10-26/); `L.checked`
refuses a file whose sha256 is not in data/provenance.jsonl. The API keys are sent as request
parameters only; the logged URLs have no key, and the BEA UserID that BEA echoes in its response is
replaced before the file is written.

- **Cut-off (§0.1, step 4).** The last BEA third estimate published before the tag (2026-10-26):
  the GDP third estimate for 2026Q2, published 2026-09-30, read from BEA's full-year release
  schedule (archived as `bea_release_schedule`; the next GDP release is the 2026Q3 advance estimate,
  2026-10-29). `L.CUTOFF`: BEA series as published on 2026-09-30 (ALFRED real-time date; the BEA
  API table note "LastRevised: September 30, 2026"); other FRED series as published on 2026-10-25,
  the last day before the tag. `end` = 2026Q2 (the last quarter of the data; read as "the last
  quarter before the freeze" for A<sub>AI</sub>, W<sub>0</sub> and the DFA shares) and
  `frbus_start` = 2026Q3 (config `frbus.start: first_quarter_after_cutoff`).
- **`L.nipa`.** E (Y034RC1Q027SBEA), S (B985RC1Q027SBEA), Y (GDP), `enduse_imp`
  (B852RC1Q027SBEA), `comp_inv` (B935RC1Q027SBEA) from FRED/ALFRED, billions SAAR; `dc` (LA001282)
  and `w003` (W003RC) from BEA Table 5.4.5U (the quarterly underlying-detail table; Table 5.4.5
  is annual only), converted from millions to billions with BEA's UNIT_MULT so that they share
  GDP's units. Quarters 1985Q1 (the earliest H1 window) to 2026Q2; `dc` from 2020Q1. Same columns
  as `D.synthetic_nipa`.
- **`L.io_tables`.** The final-use column F02E (config `imports.io.final_use_column`) of the use
  table before redefinitions at producers' prices (total use) and of the import matrix before
  redefinitions (imported use), for every commodity: summary 1997–2023, detail 2017. Long format
  as `D.synthetic_io` (year, table, level, commodity, user, value) plus `reported`. Detail tables
  label the column F02E00 (same title, "Nonresidential private fixed investment in equipment");
  BEA's blank and "..." cells are zero ("Selected data with zero values are not shown"). The
  import matrices are static BEA files, not the BEA API: the API's InputOutput dataset has no
  import matrices.
- **`L.hs_monthly`.** Monthly GEN_VAL_MO, total for all countries, for the six codes of
  `imports.hs.codes_main`, 2010-01 on, as `D.synthetic_hs` (month, hs, value). `value` =
  GEN_VAL_MO × 4 / 10<sup>9</sup>, billions of dollars at an annual rate, so that the quarterly sum
  in `S.hs_quarterly` is in E's units and `S.mu_ratio` is imports over investment in the same
  quarter (not seasonally adjusted, as the config's "GEN_VAL_MO, summed to quarters").
- **`L.dfa_equity_shares`.** The frozen `S.dfa_equity_shares` on the `fed_dfa` pull, quarter
  2026:Q2, column `wealth.dimaggio_gradient.dfa_column`.
- **`L.policy`.** i0 = midpoint and i0_upper = upper limit of the target range in force on
  2026-10-25 (DFEDTARL, DFEDTARU), the range set at the last FOMC meeting before the freeze;
  `L.rstar`: both cases of `rules.rstar` take the US one-sided HLW r* at the final data point
  (2026Q2) of the last vintage before the freeze (O5). **The two cases coincide by construction:**
  the workbook publishes one-sided estimates only, and at the final data point a two-sided
  (Kalman-smoothed) estimate equals the one-sided (filtered) one.
- **`L.bench`.** Σ 100 (GDPC1 − GDPPOT)/GDPPOT over 2009Q1–2015Q4 (`L.bench_cum_gap`; GDPC1 as
  published 2026-09-30, GDPPOT as published 2026-10-25) and Σ (UNRATE − NROU) in pp-quarters, with
  UNRATE taken to quarters as the mean of its three months (O4).
- **`L.z1`.** Config `z1` (O2, O3): W<sub>0</sub>/Y = Z.1 LM153064475.Q (table S1M.e.b, line 15,
  households and nonprofits, directly and indirectly held corporate equities; millions, read in
  billions) in 2026Q2 over nominal GDP SAAR in 2026Q2; the 2000–02 loss = W(2000Q1) − min W over
  2000Q1–2003Q4, over GDP SAAR in 2000Q1. Ratios, not percent. Z.1 (households and nonprofits)
  is the headline W<sub>0</sub>; the DFA (households only) serves the gradient sensitivity only.
- **`L.jst_panel`.** `L.read_jst` checks the R6 file (sha256 prefix of the config, 18 countries,
  1870–2020, the columns needed); the panel follows JST (2015) (O1; `L.JST_MAP`, pages of NBER WP
  21486; [unverified] where the paper does not say):

  | Panel column | From R6 | JST (2015) |
  |---|---|---|
  | y | 100 log `rgdpbarro` | "100 times the log of output per capita", p. 20; series not named; controls from Maddison and Barro–Ursúa, fn. 2, p. 3 [unverified: `rgdpbarro`] |
  | `gdppc_growth` | 100 Δ log `rgdpbarro` | "the growth rate of real GDP per capita", p. 24 [unverified: log difference] |
  | `invpc_growth` | 100 Δ log(`iy` × `rgdpbarro`) | "the growth rate in investment per capita", p. 24 [unverified: R6 has no real investment] |
  | `cpi_inflation` | 100 Δ log `cpi` | "the CPI inflation rate", p. 24 [unverified: log difference] |
  | `short_rate` | `stir` | "usually measured as the 3-month rate on government securities", p. 24 |
  | `long_rate` | `ltrate` | "usually measured as the 5-year rate on government securities", p. 24 [unverified: R6 maturity] |
  | `ca_gdp` | 100 `ca`/`gdp` | "the current account to GDP ratio", p. 24 [unverified: percent; a rescaled control leaves the other coefficients unchanged] |
  | `loans_gdp` | `tloans`/`gdp` | total loans to the nonfinancial private sector by the banking sector, ratio to GDP, Figure 1 notes p. 5, Table 1 p. 4 |
  | `logp_hp` | log(`hpnom`/`cpi`) | "Nominal house price index divided by consumer price index", Figure 2 notes, p. 7 |
  | `logp_eq` | log of the index cumulated from `eq_capgain`, minus log `cpi` | "Nominal equity price index divided by consumer price index", Figure 3 notes, p. 8 [unverified: R6 has no index level; a gap in `eq_capgain` breaks the level, no interpolation, a new run starts at level 1] |

  The WP's appendix covers house prices only (Table 8, p. 34); the series above are from the text
  and figure notes. Growth rates are differences of consecutive years within a country.
- **`L.load_real`.** Runs every loader; any `OpenItem` would make it refuse as a whole, so the
  runner cannot start on partial inputs. It now returns every input.
- **Tests** (`tests/unit/test_load.py`; schema, counts, coverage, ids, vintages and
  missingness only, never values; the real-data tests skip where the raw pulls are absent):
  - structure: `::test_input_keys_match_the_dry_run`, `::test_cutoff_constants`;
  - cut-off: `::test_cutoff_is_the_last_third_estimate_before_the_tag` (on the archived schedule),
    `::test_fred_pulls_are_the_cutoff_vintages`, `::test_bea_structures_table_is_the_cutoff_release`;
  - provenance and secrets: `::test_checked_refuses_a_file_not_logged`,
    `::test_bea_userid_is_removed_before_saving`, `::test_raw_pulls_and_provenance_hold_no_api_key`;
  - `L.nipa`: `::test_nipa_schema_coverage_and_missingness` (columns of the dry run, 1985Q1–2026Q2,
    166 quarters, no gaps, `dc` from 2020Q1);
  - `L.io_tables`: `::test_io_tables_schema_years_codes_and_missingness` (27 summary years, the
    summary code 334 reported in both tables every year, the seven detail codes present; 334413 is
    blank, i.e. zero, in column F02E of both the 2017 use table and import matrix, all other detail
    cells reported);
  - `L.hs_monthly`: `::test_hs_monthly_schema_and_coverage` (six codes, 200 months each,
    2010-01–2026-08, no missing or negative values);
  - `L.dfa_equity_shares`: `::test_dfa_shares_have_the_config_groups`;
  - `L.policy`: `::test_target_range_upper_limit_is_the_published_figure` (the only value check:
    the upper limit equals 4.00, the figure for 25 October 2026 already listed in §0.2),
    `::test_hlw_vintage_and_rstar_cases_coincide` (the two r* cases are equal),
    `::test_policy_and_bench_schema`;
  - `L.bench_cum_gap`: `::test_bench_cum_gap_formula_on_planted_series` (planted 2% gap);
  - `L.z1`: `::test_z1_schema_and_config_line`;
  - `L.jst_panel`: `::test_jst_file_is_r6`, `::test_equity_level_breaks_at_gaps` (planted capital
    gains), `::test_jst_panel_schema_and_missingness` (the dry-run columns, 18 × 151 rows, no
    infinite values, `logp_eq` missing throughout for Canada and Ireland only);
  - `L.load_real`: `::test_load_real_returns_every_input_with_the_dry_run_types`.

**Decided by the author (2026-10-26, after tag v1 and before tag v2, no outcome seen).**

- **O1, JST panel:** follow JST (2015); where it is silent, the proposal (table above).
- **O2, W<sub>0</sub>:** Z.1 LM153064475.Q in 2026Q2 over 2026Q2 GDP SAAR; written into the config
  (`z1`), the step §4.2 describes ("lines fixed in the config at ingestion").
- **O3, 2000–02 loss:** the same line; trough searched over 2000Q1–2003Q4; over 2000Q1 GDP SAAR
  (config `z1.loss2000`).
- **O4:** UNRATE to quarters as the mean of the three months.
- **O5:** both r* cases at the one-sided HLW 2026Q2 value, the final data point confirmed as the r*
  quarter; the cases coincide by construction. No deviation.

**Found while finishing the loaders; decided by the author 2026-10-26 (after tag v1, before tag
v2, no outcome seen) and implemented in `jst` and `A.jst_block` (section 11).**

- R6 has no equity data for Canada and Ireland (`eq_capgain`, `eq_tr`, `eq_dp`, `eq_div_rtn` are
  empty). The old `J.code_episodes` failed on a country with no price observation. Now a country
  with no equity price observation is excluded from the JST panel by a general rule and recorded;
  on R6 it removes exactly Canada and Ireland (`tests/unit/test_load.py`).
- `eq_capgain` has interior gaps for Japan (1946–47), the Netherlands (1918–49), Portugal
  (1988–2004) and Switzerland (1926–59), and house prices have gaps too. The old coder HP-filtered
  across gaps, joining runs at an arbitrary level. Now each run is coded on its own and runs under
  10 years are not coded.
- **Shape check without outcomes** (`tests/unit/test_shape.py`): a synthetic panel with the
  real panel's country-year rows and missingness mask, filled with simulated values, runs through
  `A.jst_block` (episodes and local projections; also once with the config's 999 bootstrap
  replications), and a synthetic input with the real ids and missingness of every input runs
  through `A.run_all` with the rules family (H1, JST, grid, draws, rules, sensitivities on three
  cells). On the real mask, 20 equity and 21 house-price runs are coded and none is shorter than
  10 years.
- **FRB/US and NK at the real start** (`tests/unit/test_frbus_start.py`, skipped without
  `.venv-frbus`): with the dry run's unit shocks and synthetic inputs (no real D, μ, W<sub>0</sub>
  or r*), at `frbus_start` = 2026Q3 on LONGBASE the baseline is reproduced, the bound run equals the
  no-bound run before the floor binds and when it never binds, the learning and MCE models solve,
  the 5 × 5 credit basis is finite and of full rank, and `run_all` with the NK and FRB/US families
  completes on two cells with no failed pair. The floor holds to 10<sup>−6</sup> pp: at 2026Q3 three
  quarters sit between 10<sup>−9</sup> and 10<sup>−6</sup> pp below it (solver precision; at 2040Q1
  none), so check 5's strict 10<sup>−9</sup> floor criterion fails at 2026Q3; `P.spell` counts the
  floor within 10<sup>−6</sup>, so the spell is unaffected. In the NK model only the H4a learning
  runs failed, in the cell with w = 1 and a 12-quarter reversal, as in the dry run. Frozen logic not
  changed.
- Dry-run checks: check 1 (Monte Carlo of the projections) uses planted peak indicators and not
  the episode coder, so it is unaffected and was not re-run; check 2 (planted episodes on one
  150-year run with no gap) codes the same as before and still passes
  (`test_jst.py::test_episode_coding_finds_planted_peaks`). The dry-run README is unchanged.

**Readings stated for confirmation (implemented).** The HS units (× 4 / 10<sup>9</sup>) and the
NIPA structures units (millions to billions) follow from the ratios being of like quantities; the
import matrices come from BEA's static files although E14 named the API (the API lacks them; same
BEA tables); F02E00 is read as F02E; blank cells are zero, as BEA states; `end` = 2026Q2 is used
for A<sub>AI</sub>, W<sub>0</sub> and the DFA shares; the target range is the one in force on
2026-10-25. Not loaded because the frozen code does not read them: the Census Value Put in Place
data-centre cross-check (§4.1), the SEP longer-run alternative for r* (§5.2), ACM and Kim–Wright
term premia, and the expectations series.

## Open items

The open items of the first version were decided by the author on 2026-10-25 and 2026-10-26
before the freeze (the internal decision log, "author decision 2026-10-25, before freeze" and "author
decision 2026-10-26, before freeze"). Check 1 is reported as FAILED (84.6% coverage in one of 60
cells; criterion and method kept). What remains:

1. **Di Maggio gradient mapping.** The DFA groups are by net worth and DKM's by financial wealth;
   the DFA's Next 40% (50th–90th) spans DKM's 50–70 and 70–90 groups. The equal split is an
   implementer assumption; m with the whole group at 0.068 and at 0.037 is reported beside it.
   **Decided by the author 2026-10-26: kept as built.**
2. **NK learning runs that do not converge.** With the drawdown-driven spread in the NK IS curve
   and the iteration limit at 200, H4a learning runs still fail in the cells with w = 1 and
   drawdowns of 40% or d<sub>2000</sub> (dry-run README); they diverge (Newton errors of about 5 to 2e3)
   rather than stop just short of the tolerance. They are counted and reported; the NK model
   carries no H4 verdict. **Decided by the author 2026-10-26: reported, no solver change.**
3. **Readings flagged for the author:** the rule φ<sub>y</sub> 1.0, λ 0.85 is the Board's "inertial
   rule", not the MPR's balanced-approach rule; the Carvalho et al. AEJ text was not accessible
   (working-paper numbers), and the quarterly scale of their π̄ is inferred; the CGM units (pp of
   spread per % of return) are inferred from the paper's own reading, not stated.
