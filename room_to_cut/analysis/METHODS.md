# Methods as implemented

This file describes in plain English what the code does. It was written for the freeze of
`preregistration/room_to_cut.md` (decisions E1–E15, the secondary H1 measure and the open items, all decided by
2026-10-25). Where this file and the preregistration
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
  ingestion" of §4.2) and the documentation (decided 2026-10-26). Once the tag
  exists, `A.load` returns `load.load_real(c)` (section 15). Writing the loaders met five
  choices that neither the preregistration nor the config fixed (O1–O5); the author decided them
  on 2026-10-26, after tag v1 and before tag v2, with no outcome seen (end of section 15). A
  future undecided step would raise `load.OpenItem`.
- **Runner.** `run.check_frozen` refuses unless all of these hold:
  - the tag exists;
  - the frozen paths have no diff against the tag. They are every module of this paper, `utils/io.py`, the
    FRB/US requirements, the config and the preregistration;
  - the config's sha256 equals that of the tagged config blob;
  - the preregistration's sha256 is logged in the author's internal decision log, which isn't in this repository;
  - the FRB/US zips match the sha256 in the config.

  `--deviation k` runs a logged deviation.
- **Pinning.** `run.main` and `dryrun.main` first call `cpu.pin`: the process is
  restricted to config `mc.cpu_set` (the ten fast Cortex-X925 cores 5–9 and 15–19 plus the A725
  cores 0 and 1; at most `mc.max_cores` = 12) with one thread per worker (XLA, OpenMP, OpenBLAS,
  MKL; threadpoolctl). Child processes inherit both (decided 2026-10-26). The number of
  workers is capped at the size of the set.
- **Shared code path.** The dry run and the runner call the same `A.run_all`. There is one dry-run
  hook, `inp["jst_ind_dryrun"]`: it feeds planted peak indicators so the simulated local
  projections have known effects. The runner never passes it.
- **Tests:**
  - `tests/unit/test_run.py`: tag (`A.TAG`, now `prereg-v2`) not yet created; loader
    refuses; runner refuses before the tag; frozen paths cover every module of this paper (`load.py`
    included); a throwaway clone with the tag refuses when the document hash is not logged and when the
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
  **Source replaced after the run (decided 2026-11-23; section 18):** d<sub>2000</sub> is now
  documented from the Economic Report of the President, Table B-95 (2002 and 2004 editions), deflated
  by CPI-U NSA, which gives 0.46784 with the same months; the frozen config value (0.46822, Shiller)
  rounds to the same 0.468 and is left unchanged, so no frozen number changes.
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
  `::test_d2000_config_matches_the_pulled_shiller_file`; check 4. Post-freeze source check:
  `tests/estimators/test_d2000.py` (section 18).

## 4. Draws and weights (§§3, 10)

- **Draws.** `A.make_draws`. Each draw picks three things:
  - an element of V, by weight;
  - JST paths from N(mean, joint country-clustered covariance) (`J.draw_paths`);
  - an r* case, each with weight ½.

  The same draws are used in every cell (common random numbers). 200 draws per cell.
- **Weights.** `P.scenario_weights`. Equal weights. With outside scenario probabilities (the plan's section 3), which this paper doesn't have:
  - each draw falls in the region nearest to one grid value on each dimension they cover;
  - dimensions they don't cover keep equal weights;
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
- **Length of the shock paths (documented 2026-10-26; no change).** Every shock
  path is `frbus.horizon_quarters` = 60 quarters long, the same as the solve window. The spread
  and the term premium are held at their levels to quarter 59, and the simulation ends there. With
  VAR expectations, nothing after quarter 59 enters the solution. See the NK counterpart in
  section 7 and the [diagnosis note](exploratory/diagnosis_2026-10-26.md), section 5.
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
- **Length of the shock paths (documented 2026-10-26; no change).**
  `A.nk_cell_runs` passes the 60-quarter paths (`nk.horizon_quarters`) of the demand impulse, the
  spread (held after the reversal) and the term premium (`np.full(nq, tp)`) into a
  `nk.pf_horizon` = 200-quarter perfect-foresight solve. So the spread and the term premium drop to
  zero at quarter 60, and agents foresee it. Section 7.2's "persistent over the episode" does not
  settle the point. The exploratory diagnosis found that holding them to quarter 199 instead makes
  the explosive runs below larger: one bound run goes from a minimum gap of −131 to −234, and the
  h4b runs then have no single-spell equilibrium ([diagnosis note](exploratory/diagnosis_2026-10-26.md), section 1.1). The cut at
  quarter 60 is kept.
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

### Known limitation: explosive NK equilibria at the bound (documented 2026-10-26; no deviation)

Source: the exploratory diagnosis of the frozen run ([diagnosis note](exploratory/diagnosis_2026-10-26.md)). That note reproduces
the frozen NK block exactly and changes nothing in the record.

- **Mechanism (the forward-guidance puzzle).** While the rate is held at the bound, the IS and
  Phillips curves solved backward from the exit date give

  ```math
  \begin{pmatrix} x_t \\ \Pi_t \end{pmatrix} = M \begin{pmatrix} x_{t+1} \\ \Pi_{t+1} \end{pmatrix} + \text{wedges},
  \qquad M = \begin{pmatrix} 1 & \tfrac{1}{4\sigma} \\ \kappa_4 & \beta + \tfrac{\kappa_4}{4\sigma} \end{pmatrix}
  ```

  With the Galí calibration (κ<sub>4</sub> = 0.687, σ = 1, β = 0.99), the largest eigenvalue of M
  is 1.503 per quarter. A spell of Q quarters at the bound therefore amplifies the foreseen
  wedges, mainly the spread held for 60 quarters and, in H4b, the term premium, by about
  1.5<sup>Q</sup>: about 2,300 at Q = 19. See Carlstrom, Fuerst & Paustian (2015) and McKay,
  Nakamura & Steinsson (2016).
- **Threshold.** Below a threshold shock size, the solution has a short spell late in the episode
  (minimum gap about −1 to −10% of potential). Above it, that solution no longer exists. The only
  single-spell perfect-foresight equilibrium left starts at the bound in quarter 0 and lasts 15–20
  quarters, with gaps from −10 to −7,336% of potential.
  - The switch is a jump: scaling one pair's impulse by 1.05 takes its minimum gap from −1.6 to −38.
  - No bound run has a minimum gap between −9.92 and −10.03.
  - econpizza solves these runs correctly. An independent piecewise-linear solver reproduces its
    paths to 2e-12, and on a sample of 36 pairs it is the only verified single-spell equilibrium.
- **Extent in the frozen run.**
  - 2,878 of the 3,201 binding bound runs are explosive (minimum gap < −10).
  - The h4b runs are explosive in up to 17,851 of 21,600 pairs, and the fiscal runs in about 2,800.
  - Explosive bound runs occur in the large-impulse cells: 36% of pairs at w = 1, 0% at w = 0;
    24.5% at d<sub>2000</sub>, 0% at d = 0.2.
  - All 2,878 pairs also have failed H4a runs. The frozen code drops the failed runs before use.
- **NK-only quantities they dominate (reported, no verdict):**
  - the H4b difference band (frozen median 2,845);
  - `H3_full_horizon` (median −2,987);
  - `fiscal_rules_based` (stimulus needed 100–466 pp);
  - the NK fiscal block (share filled 0.015 and 0.031);
  - and the NK-only `H3_cum_gap_logratio`.
- **Common verdicts: unchanged.**
  - NK enters H2 through C, from the no-bound run, which never explodes. It enters H3_Q through
    the bound run.
  - Excluding the affected pairs leaves every common verdict as frozen, at every exclusion rule
    tried (diagnosis note, section 1.3).
  - That exclusion is selection on the outcome, not a correction: all 1,464 pairs with C above the
    room are explosive pairs.
  - **The frozen numbers stand as the record.** Read the NK quantities listed above with this
    limitation in mind.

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
- **FRB/US fiscal closure (exploratory sensitivity, decided 2026-10-26).** The frozen
  closure is the shipped demo's surplus-ratio rule (dfpsrp 1). Under it, the FRB/US share filled
  is negative: after the stimulus the tax-rate trend rises and the inertial rule raises the funds
  rate, which together claw back more than the stimulus adds. An exploratory run of the FRB/US
  fiscal block with the fiscal rule off (dfpdbt 0, dfpsrp 0) is reported in
  `exploratory/frbus_fiscal_rule_off.yaml` and in the [diagnosis note](exploratory/diagnosis_2026-10-26.md), section 2.1. It
  replaces no frozen number.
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
  removes Canada and Ireland, so the projections use 16 countries (decided 2026-10-26,
  after tag v1 and before tag v2, no outcome seen).
- **Episodes.** `J.code_episodes`:
  - each contiguous run of observed prices (`J.price_runs`) is HP-filtered on its own, never across
    a gap (λ = 100, two-sided); runs shorter than `jst.episodes.min_run_years` = 10 are not coded
    (their years get no bubble coding) and `A.jst_block` reports the counts of coded and uncoded
    runs and uncoded years by asset (`price_runs`) (decided 2026-10-26, after tag v1 and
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
- Shiller's monthly stock market data were pulled and read for d<sub>2000</sub> only (decided
  2026-10-25; §0.2 lists what was seen). It is a grid input, not a outcome.
- Papers were read for the decided parameters and the spread mapping (§0.2).
- The DFA file was pulled on 2026-10-26; only its file names, column names, group labels,
  definitions and date range were read (decided 2026-10-26; §0.2).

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

## 16. Figures (presentation only, added 2026-10-27)

Drawn from the stored record in the house style (the house figure style). Nothing is estimated and
no model is run. The figure step runs `figures/make_inputs.py` (stored values to tidy CSVs in
`../figures/data/`) and `figures/make_figures.R` (PDF, light and dark PNG, JSON sidecar in
`../figures/`). Labels appear only beside the numbers, never as the headline.

Common to H2–H4: the bars are the stored 90% bands, the cell-weighted 5th–95th percentiles of the
Monte Carlo over 108 grid cells × 200 draws (§12), with the median as a dot. These are
model-calculation bands, not sampling intervals. The 50% and 95% bands and the draws themselves
are not stored (`findings.yaml` keeps bands, medians and per-cell medians, and no per-draw table
was saved under data/), so they are **not drawn**. The halfeyes and quantile dotplots of the draws
**need saved draws**. Margins: preregistration §2, lines 148–151.

1. **`h1_shock`**: D (confirmatory) and D<sup>T</sup> (secondary, no label) by import
   variant. The dots are the five stored variant values, with area proportional to weight (1/3,
   1/3, 1/9 × 3); the bar is their weighted 5th–95th percentile. The 95% band, computed with the
   frozen `wquantile` (reporting note §1), is the same, so it is not drawn separately. Gray:
   ±Δ<sub>1</sub> = 0.25 pp of GDP. Dashed: the 2000–02 fall of "about 1 pp" (frozen text, line
   284), a reference value applied after the run, not a margin.
2. **`h2_room`**: G = cut needed − room, for each tradition (rules, NK, FRB/US), with 0 and
   3 pp of new tools. The right column gives P<sub>bind</sub>, P<sub>room</sub> and each model's
   label; the strip gives the common label. Gray: ±Δ<sub>2</sub> = 0.5 pp; threshold 0.8.
3. **`h3_duration`**: ΔQ (quarters at the bound minus 28, the 2009–15 spell), for each
   tradition, against ±Δ<sub>3</sub> = 4 quarters, with the share binding. Below it: the
   cumulative output and unemployment gap log ratios (NK, FRB/US) against ±log 1.25. The NK ΔQ
   band is dominated by explosive equilibria (§7).
4. **`h4_constraints`**: the FRB/US log ratios that carry H4. The verdict scenarios are H4a
   (starting gap 1.0) and H4b (+73 bp, stimulus halved). The other preregistered scenarios are
   shown lighter and are reported only. Gray: ±Δ<sub>4</sub> = 0.223. The NK H4 differences carry
   no label and are not drawn.
5. **`jst_contrast`**: the primary contrast (β<sup>h</sup> + γ<sub>h</sub><sup>eq,Hi</sup>) −
   γ<sub>h</sub><sup>eq,Lo</sup> and γ<sup>Hi</sup> − γ<sup>Lo</sup> at h = 1–5 (100 × log real
   GDP per capita; 16 countries, n 204–234). Blue: 50/90/95% intervals from the stored SE with
   t(15). These are computed, as in reporting note §5, and are not the frozen method. Gray,
   offset: the stored 90% wild-cluster-bootstrap-t interval (the frozen method). Dashed: JST's
   published year-5 γ contrasts, −2.34 (Table 5) and −1.32 (Table 6), reference values from the
   frozen text (lines 581–583) applied after the run. **No margin Δ was preregistered for this
   contrast, so none is drawn.** MDE 4.4 pp; power 45% at −3 pp (dry run).
6. **`exploratory_frbus_fiscal_rule_off`**: **EXPLORATORY, not preregistered; it replaces
   no frozen result** (decided 2026-10-26; diagnosis §2.1). It shows the FRB/US share
   filled by fiscal packages 1 and 2, and the rules-based stimulus needed by assumed multiplier,
   frozen record (rule on, dfpsrp 1; medians only, no band stored) against rule off (dfpdbt =
   dfpsrp = 0). The rule-off bands are the unweighted 5th–95th percentiles over the 6,075 pairs
   where the bound costs output (of 21,600). No margin applies. Source:
   `exploratory/frbus_fiscal_rule_off.yaml`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../figures/h2_room-dark.png">
  <img alt="H2: room to cut by tradition, 90% bands against ±0.5 pp" src="../figures/h2_room-light.png" width="800">
</picture>

## 17. Not frozen: reporting, diagnosis, descriptive breakdown and manuscript

Everything below reads the frozen record or reproduces it; none of it is a frozen path or changes a
frozen number.

| What | Code | Check or test | Output |
|---|---|---|---|
| Reporting under the size-before-significance rule (2026-10-26) | none (mechanical transformations of stored values; marked "computed") | the H1 95% band uses the frozen `shock` weighted quantile | `reporting_2026-10-26.md` |
| Exploratory diagnosis (explosive NK equilibria; negative FRB/US fiscal share; FRB/US fiscal rule off) | `src/roomtocut/analysis/diag.py` (listed as `NOT_FROZEN` in `tests/unit/test_run.py`) | no unit test; its built-in check is the reproduction of the frozen record (NK per-cell medians to 2.5e-8, FRB/US credit basis to 5.7e-13) and an independent stacked NK solver (to 2.3e-12) | `exploratory/` (`diagnosis_2026-10-26.md`, `frbus_fiscal_rule_off.yaml`, CSVs, `nk_report.json`) |
| FRB/US breakdown by grid dimension (descriptive, 2026-10-29) | `descriptive/frbus_by_grid.py` | `tests/unit/test_frbus_breakdown.py` (grid order matches `resolve_grid`, planted cells, CSV matches findings) | `descriptive/frbus_by_grid_dimension.csv` |
| Figures (section 16) | `figures/make_inputs.py`, `figures/make_figures.R` | presentation only; the JSON sidecars record the vector/raster rule | `../figures/` |
| Post-freeze audit, deviation 1 (2026-11-16; logged before it ran) | `src/roomtocut/analysis/audit.py` (`run`: check_frozen, re-run of `run_all` with read-only hooks, exact comparison with findings.yaml, then C1–C5; `post`; `smoke`) | `tests/unit/test_audit.py` (hooks return the frozen row unchanged; recovery quarter, C1 cross-tab, C2 curve and the exact comparison on planted values); the run stops unless the reproduction is bit-identical | `audit/reproduction.json`, `audit/audit_results.yaml`, `audit/import_shares_by_element.csv`; per-draw tables and paths in `data/interim/audit/` |
| Post-freeze runs for manuscript v3, deviation 3 (2026-11-16; logged before each run) | `src/roomtocut/analysis/v3.py` (post, fitted, matched, calib, calib_post, anchored, anchored_post, decay, channels, fiscal_off, wealth, tools_verify, nk_diag, jst_loo, bridge, post2, windows, survival) | frozen functions with read-only wrappers changing one stated input; audit hooks keep paths; no unit test beyond `tests/unit/test_audit.py` | `v3/*.yaml`; tables in `data/interim/v3/` |
| Manuscript v3 macros | `../paper/v3_text.py` | presentation only | `../paper/tables/v3_*.tex` |
| Manuscript tables from the audit | `../paper/make_audit_tex.py` | presentation only; placeholders until the audit is bit-identical | `../paper/tables/audit_*.tex` |
| Manuscripts v1 and v2 (2026-11-16) | `../paper/paper.tex`, `../paper/supplement.tex`, `../popsci/popsci.tex` (tectonic; build lines in each file's header) | every number is read from the outputs above or `findings.yaml`; nothing re-estimated | PDFs |

Manuscript v1 changed only figure titles and the H4 row labels in `make_figures.R` (internal labels
removed, the clipped H4 axis title shortened); the plotted values are unchanged.

## 18. Post-freeze, v4: d<sub>2000</sub> source and drawdown robustness (decided 2026-11-23)

Logged on 2026-11-23, before any change. Not frozen; nothing replaces a frozen
number. The frozen paths (ingest.room_to_cut, measure.shock, config/prereg.yaml) are not edited.

- **Sources.** `src/roomtocut/ingest/d2000.py` (`python -m roomtocut.ingest.d2000`), using the
  frozen fetchers and provenance log: `erp_b95_sp500` (ERP 2002 and 2004 Table B-95, xls and pdf,
  GovInfo), `fred_d2000` (CPIAUCNS, SPASTT01USM661N; ALFRED 2026-11-23), `sec_sp500_month_end`
  (UBS AG 424(b)(2) of 2004-01-02, month-end S&P 500 closes; sec.gov needs the SEC_USER_AGENT of
  .env, `ingest.sec`). Raw files in data/raw/<source>/2026-11-23/, sha256 in data/provenance.jsonl.
  Permissions: README.md (Data) (Shiller row superseded).
- **d<sub>2000</sub>.** `src/roomtocut/measure/d2000.py`: `read_erp_b95_sp500` (S&P column of
  Table B-95, month rows), `read_fred_json`, `read_sec_month_end`, `drawdown` (the frozen rule,
  `shock.d2000_from_shiller`, on nominal / CPI), `d2000_from_erp` (2002 edition for 2000–01, 2004
  edition for 2002–03). Results in `analysis/v4/d2000.yaml`: ERP 0.46784 (2000-08 1,485.46 / 172.8;
  2003-02 837.62 / 183.1), month-end 0.48715 (2000-08 to 2002-09), OECD 0.37080 (2000-08 to
  2003-03), Shiller 0.46822 (frozen config, unchanged; rounds to the same 0.468).
- **Robustness.** `src/roomtocut/analysis/v4.py`. `robust --fam F --d X`: the 36 d2000 cells with
  d = X (0.418, 0.518, 0.487, 0.371), all 200 draws of the frozen random stream, the audit's saved
  credit basis and audit hooks (`v3.setup`); the rules and NK central-draw sensitivities on the
  same cells. `summary`: the other 72 cells are taken from the audit's per-(cell, draw) tables, the
  spliced table goes through the frozen `verdicts` with the frozen equal cell weights; a cell's
  lower-bound status is "at least half of its draws bind" (rules Q_t0 > 0, models h3_Q > 0).
  `timing`: a reproduction check at the frozen d2000 (rules 200 pairs and NK 4 pairs: every numeric
  column equal to the audit's). Outputs `analysis/v4/*.yaml`; tables `data/interim/v4/`.
  Text: `paper/v4_text.py` writes `tables/v4_drawdown.tex`.
- **Runs:** rules, all four values, on machine-A (about a minute each). NK and FRB/US, all four
  values, on machine-B (approved 2026-11-23), one process per core free on that machine, `taskset`, from a copy of this repository; a reproduction check there (`timing --fam nk --n 2`) equalled the audit table exactly.
  Wall times: NK 0.4–2.6 h and FRB/US 2.8–7.2 h per value on one core; scheduler log
  `logs/v4_machineB_sched.log` (not committed). Corrected statistics (room to spare with 0–3 pp of
  tools, gross exceedance, binding with 3 pp, binding by w): `analysis/v4/summary_corrected.yaml`,
  computed by the same splice from the saved tables.
- **Hash seed.** pyfrbus orders equations by Python string hashing, so with `PYTHONHASHSEED` unset two FRB/US runs on the same requests differ by up to about 1e-10 in the solved paths (the source of the about 1e-12 to 1.5e-9 differences against the audit; found by profiling); from 2026-11-24 every FRB/US run sets `PYTHONHASHSEED=0` (`v3.frbus_run` sets it before spawning the workers; the frozen entry points `run` and `audit` are launched with it in the environment), and the existing results stand.
- **House rule (percent, not log points).** Ratios are reported as 100(exp(x) − 1); the ±log 1.25
  margins become −20% and +25% (labels unchanged: the map is monotone). JST coefficients (100 × log
  GDP per capita) are reported as 100(exp(b/100) − 1), standard errors by the delta method
  (SE·exp(b/100)). Figures: h3 and h4 on a log-ratio axis labelled in percent; JST in percent.
- **Tests:** `tests/estimators/test_d2000.py` (planted series for the rule; ERP value, months and
  levels; config unchanged; month-end and OECD values).

## 19. Post-freeze, v5: checks from stored outputs and the leave-1928–30-out sensitivity (decided 2026-11-24)

- **Checks** (`src/roomtocut/analysis/v5.py all`, output `analysis/v5/checks.yaml`; pure post-processing of
  the audit's `tables.pkl` and `paths_*.npz`, v3's `fitted.pkl` and `calib_nocredit_paths.pkl`, v4's robustness
  tables; no model is re-solved):
  - `s8`: the NK exclusion table from the run IDs (explosive = bound-run minimum gap below −10 over 60
    quarters); counts, unweighted and equal-cell-weighted binding shares, duration bands. Finding: v4's 0.029 is
    the equal-cell-weighted share; the count ratio is 323 / 18,722 = 0.017.
  - `mc`: Monte Carlo error clustered by draw ID: an indicator is averaged over the cells within each of the
    200 draw IDs (equal cell weights), and SE = SD across IDs / √200; differences use the per-ID paired change.
    Indicators: binding, corrected room to spare at 0 and 1 pp of tools, frozen P_room and P_net.
  - `pairs`: per drawdown value, binding within the 36 d2000 cells, matched (cell, draw) gains and losses of
    binding, cells binding at ≥ 100 and > 100 of 200 draws, switching cells under both, and (models) the
    binding count and quarter-60 censoring behind the recovery share.
  - `rule`: the literal preregistered rule (investment clause OR room clause on the frozen labels) at the
    frozen calibration and each drawdown, with the frozen common room label (`policy.common_verdict`).
  - `path`: one high-stress FRB/US scenario (cell 89; the median-recovery binding input-output draw, a fixed
    rule): historical target, add-factor, fitted response (no-bound run minus the no-historical-term run),
    no-bound and bound paths (`figures/data/v5_path.csv`, figure `v5_path`); the quarter-60 recovery tail
    (gap in quarter 59 of censored and recovered binding scenarios).
  - `signed`: the sign of the investment impulse (`shock.capex_path` keeps it), a traced draw, binding by R
    within negative-run-up draws and the slope used for the flooring estimate.
  - `units`: ERP endpoints (46.7841%) against the configuration (0.468216), OECD drawdown from FRED levels and
    CPI-U, JST contrast in 100 × log and percent.
- **Sensitivity (approved before it ran)**: `v4.py` commands `loo_est` (the frozen `lp_estimate` with the
  1928–30 peaks removed; `analysis/v4/loo_est.yaml`), `loo --chunk k --chunks K` (FRB/US, the 72 cells with
  w > 0, every K-th from k, runs nobound / bound / tools; `setup_loo` substitutes only the mean and
  covariance passed to `jst.draw_paths`, so the same standard normals and every other draw field are
  kept, checked against the audit's draws at start) and `loo_summary` (splices the audit's w = 0 cells).
  Launcher `analysis/v5/launch_loo.py` (one chunk per given core, `taskset`, claims by exclusive file,
  `PYTHONHASHSEED=0`). Smoke test on machine-A core 0: a w = 0 pair equals the audit to 1e-12; 12 pairs took
  35 s (about 2.9 s per pair with three runs). Tests: `tests/unit/test_v5.py`.
- **Text**: `paper/v5_text.py` writes `tables/v5_*.tex`.

## 20. Post-freeze, v6: four sensitivity runs and checks (approved 2026-11-24)

Logged before any run; all results reported. Not frozen; nothing
replaces a frozen number; no frozen code path is edited. Module `src/roomtocut/analysis/v6.py`
(main venv, `PYTHONPATH=src`, `RTC_AUDIT_RAW=<checkout>/data/raw`, `PYTHONHASHSEED=0`), launcher
`analysis/v6/launch.py` (claim files, one task per given core, `taskset`, MemAvailable ≥ 40 GB). Every
run goes through `v4.setup` (= `v3.setup` with the audit hooks: frozen inputs, frozen random
stream, the audit's saved credit basis).

- **B1 `zeroinv --fam F`** (rules, nk, frbus): the 59 draws with A_AI < 0 (trade-code elements) with
  A_AI set to 0 in the draw dictionary, so `capex_path` gives a zero investment impulse; all 108 cells;
  rules every frozen variant, models runs `nobound`, `bound`, `tools`. `zeroinv_summary` splices the rows
  into the audit tables (those (cell, draw) rows replaced) and recomputes, with the frozen `verdicts` and
  equal cell weights, the H2 labels (0 and 3 pp tools), H3 labels, corrected binding, room to spare at
  0–3 pp, binding with 3 pp tools, cell counts, recovery, the common room label, and the paired change
  with the draw-clustered SE. Not covered: H4 labels and fiscal results.
- **B2 `samedraw --fam F`** (rules, frbus): each draw re-run under every import element it was not drawn
  with (`V`, `A_AI`, `rho2001` replaced from `h1["_rows"]`; historical coefficients and r* kept); rules all
  200 draws, FRB/US draws 0–49, runs `nobound`, `bound`; the draw's own element comes from the audit.
  `samedraw_summary`: binding and room by element on the same draws, the intended weights (1/3, 1/3,
  1/9 × 3) on the same draws against the realized elements, paired element differences with SEs across
  draws.
- **B3 `misses`** (stored outputs only): signed annual misses (v3 `calib_residuals.pkl`, realized minus
  target) by binding status and within 0.5 pp of the floor (gross cut − 3.75), and the refit selection (10
  binding pairs with the smallest positive distance, 10 nonbinding with the largest negative distance).
  **`refit`**: four quasi-Newton steps a ← a + M⁻¹(target − realized) on the no-bound run (the realized
  response is the no-bound gap minus the stored no-historical-term no-bound gap), then the bound run;
  the add-factor override enters through read-only wrappers of `impulses` and `credit_invest` that are
  restored afterwards. **`refit_approx`** (added after the refit, descriptive, not a run): ΔG ≈ k × the
  summed five-year miss, k fitted through the origin on the 20 cases, applied to every pair.
- **B4 `xmachine --host H`**: cell 89 draw 67 and the binding pair closest to the floor (cell 5, draw 16),
  runs `nobound`, `bound`, `tools`, one FRB/US worker, on machine-A core 0 and on one idle core of
  machine-B (a copy of this repository, the v4/v5 copy with `v4.py`, `v5.py` and `v6.py` synced; a watcher
  waited for an idle core). `xmachine_compare`: every numeric column and every stored path across hosts,
  and each host against the audit.
- **Text:** `paper/v6_text.py` writes `tables/v6_*.tex` and `figures/data/popsci_shock_v6.csv`; the
  figure script draws JST's published interaction contrasts only on the interaction panel and redraws the
  two plain-language figures (presentation only).
- **Windows (no new run):** `v3 windows` uses rolling 14-quarter windows for the 1990s (start
  1994Q1–1997Q2) and, for the AI side, a fixed 2026Q2 end with starts 2021Q4–2023Q4 (10–18 quarters);
  v6 reports the exact 14-quarter AI value (0.44) as the equal-length comparison and the other starts as
  a timing check.

## Open items

The open items of the first version were decided by the author on 2026-10-25 and 2026-10-26
before the freeze. Check 1 is reported as FAILED (84.6% coverage in one of 60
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

## Paper-text notes (decided 2026-10-28, prior-art audit)

Source: an internal prior-art audit (its items AD2 to AD4). These are lines for the paper text only. No model is re-run, no frozen number,
band or verdict changes, and nothing here is a deviation. The citation slips in the frozen text
(AD1) are listed in
[preregistration/errata/room_to_cut.md](../../preregistration/errata/room_to_cut.md).

- **AD2: the traditions' disagreement as known model properties.** In the discussion of H2
  without tools and H3, one paragraph states that FRB/US outcomes at the bound are known to depend
  on the fiscal-stabilisation rule and on model-consistent versus VAR expectations, and that
  NK-type models have an explosive region at the bound. Sources:
  - Chung, H., Jones, C., Lepetit, A. & Martin, F. M., "Implications of Inflation Dynamics for
    Monetary Policy Strategies", FEDS 2025-072 (22 Aug 2025), doi
    [10.17016/FEDS.2025.072](https://doi.org/10.17016/FEDS.2025.072), App. A.1.3: with gfsrt =
    0.01 explosive paths are avoided; at 0.005 "a non-negligible fraction of draws" enter the
    explosive region; under model-consistent expectations, mean inflation under FIT falls from
    1.83 to 1.50 and the 95th-percentile unemployment rate rises from 9.76 to 15.32.
  - Chung, Gagnon, Nakata, Paustian, Schlusche, Trevino, Vilán & Zheng (2019), FEDS 2019-003,
    App. II.

  This is what the exploratory FRB/US fiscal-rule-off run (section 10;
  `exploratory/frbus_fiscal_rule_off.yaml`) and the explosive NK equilibria (section 7, "Known
  limitation") show. Cite them as documented model properties, not as new findings; the negative
  FRB/US share filled and the NK–FRB/US disagreement are then not artifacts of this study. No verdict
  changes.
- **AD3: r\* caveat on the neutral room.** The neutral room (`P.room_neutral`, section 5) uses
  the one-sided HLW 2026Q2 real-time estimate (O5, section 15), an implied r\* of about 1.0 from
  `room_neutral` = 2.88. State in the text that many US r\* estimates "have risen roughly 1
  percentage point since 2020" and that fiscal, AI and monetary news do not explain the rise, so
  its cause is unresolved (Christensen, J. H. E. & Rudebusch, G. D., "Can Fiscal, AI, or Monetary
  News Explain the Rise in r\*?", FRBSF WP 2026-19, 27 Aug 2026, doi
  [10.24148/wp2026-19](https://doi.org/10.24148/wp2026-19)). In Caballero (2026) AI optimism
  raises the equilibrium real rate, so a bust may lower r\* and the neutral room with it
  (Caballero, R. J., "Speculative Growth and the AI 'Bubble'", NBER w34722, 26 Jan 2026). Text
  only, no recomputation; the update rule (preregistration §13) re-reads r\* at each look.
- **AD4: wealth MPC context.** In the H1 total-impulse discussion, state that the primary
  m = 3.2 cents (section 3; Chodorow-Reich, Nenov & Simsek 2021) is above the Fed staff's
  post-2012 aggregate estimate of 2.7 cents (3.3 cents before 2012, about −20%, explained by
  wealth concentration among top-income households), so the wealth channel is if anything
  overstated. This bears on the direction of any bias in the *smaller detected* H1 reading. The
  1.5-cent low case and the Di Maggio/DFA gradient already cover the direction. Source: Beach, S.,
  Gamber, W. & Moran, P., "Wealth Heterogeneity and Consumer Spending", FEDS Notes, 5 Aug 2025,
  doi [10.17016/2380-7172.3838](https://doi.org/10.17016/2380-7172.3838).

**Class-1 works the paper text should cite** (same or close hypothesis; audit, "Missed work"),
with the agree/differ line for each:

| Citation | Agree / differ |
|---|---|
| Romer, C. D. & Romer, D. H. (2018), "Why Some Times Are Different: Macroeconomic Policy and the Aftermath of Financial Crises", *Economica* 85(337): 1–40, doi [10.1111/ecca.12258](https://doi.org/10.1111/ecca.12258); NBER w23931 | The closest empirical statement of this paper's question (output decline "less than 1 percent" with monetary and fiscal space, "almost 10 percent" with neither), but unconditional on the shock's source, measured after financial distress rather than an equity/capex bust, and cross-country. Cite in §1 as the empirical reason room matters. this paper's "room suffices with tools / split without" is a statement about space, not about outcomes. |
| Romer, C. D. & Romer, D. H. (2019), "Fiscal Space and the Aftermath of Financial Crises: How It Matters and Why", *BPEA* 2019(1): 239–331, doi [10.1353/eca.2019.0003](https://doi.org/10.1353/eca.2019.0003); NBER w25768 | Supports modelling H4b's limit on fiscal space as a choice (stimulus halved, or withdrawn after four quarters) as well as a market-access constraint (term premium); this paper's H4b combines both, and R&R's decomposition gives weight to the choice channel. |
| Caballero, R. J. & Simsek, A. (2020), "A Risk-Centric Model of Demand Recessions and Speculation", *QJE* 135(3): 1493–1566, doi [10.1093/qje/qjaa008](https://doi.org/10.1093/qje/qjaa008); NBER w23614 | The theory behind this paper's chain (equity drawdown, demand fall, binding bound). Differs: this paper's drawdown is exogenous, so the asset-price–demand feedback through which the bound amplifies the equity fall is absent. State as a limit. |
| Chung, H., Jones, C., Lepetit, A. & Martin, F. M. (2025), FEDS 2025-072, doi [10.17016/FEDS.2025.072](https://doi.org/10.17016/FEDS.2025.072) | Not comparable as numbers: its 15–30% of quarters at the ELB is unconditional, this paper's FRB/US share binding (0.27) and H3 durations are conditional on a bust (mirror the §14 Kiley–Roberts row). Agrees on mechanism: ELB outcomes hinge on the fiscal rule and on expectations (AD2). |

## Paper-text notes (decided 2026-10-28, follow-up search)

Source: an internal follow-up literature search (its items D1 to D3). Like the notes above, these are
lines for the paper text only. No model is re-run, no frozen number, band or verdict changes, and
nothing here is a deviation. All figures below are read from `findings.yaml` as stored
(rounded) or from this file and the frozen config.

- **D1: ELB incidence depends on the rule.** In the H2 and H3 discussion, one paragraph:
  - *What the numbers are conditional on.* Every primary policy path in the frozen run uses a
    rule with 0.85 weight on the lagged rate: the rules family's primary rule (φ<sub>y</sub> 1.0, λ 0.85),
    the NK smoothing 0.85, and FRB/US's inertial Taylor rule (dmpintay; section 6). The stored
    "share binding" (rules 0.16, NK 0.15, FRB/US 0.27; `H3_Q.share_binding`) and the fiscal
    "share filled" (FRB/US −0.09 for 1 pp and −0.23 for 2 pp of stimulus, `fiscal`; section 10
    traces the negative sign partly to the inertial rule raising the funds rate after the
    stimulus) are therefore conditional on that inertia.
  - *Why a lower share binding is not less damage.* In the Fed staff's June 2018 FRB/US scenario
    "Financial Correction with Return to Effective Lower Bound", the funds rate follows the
    non-inertial Taylor rule from the onset of the recession and reaches the bound; footnote 3
    (p. 81) says that with the inertial Taylor rule "the federal funds rate would not reach the
    effective lower bound and economic outcomes would be worse; the unemployment rate would be ½
    percentage point higher at its peak, and real GDP growth would be ¾ percentage point lower
    at its trough" (Federal Reserve Board, Tealbook A, 1 Jun 2018, FOMC meeting of 12–13 Jun
    2018). Garga, Herbst, McKay, Nicolò & Paustian (FEDS 2025-074, doi
    [10.17016/FEDS.2025.074](https://doi.org/10.17016/FEDS.2025.074)), with the same 0.85
    inertial rule in a linearised FRB/US, say inertial rules "may lack the flexibility required
    to respond rapidly to economic downturns". So a lower share binding under a more inertial
    rule can come with a larger output loss. Read "share binding" as how often this rule hits
    the floor, not as a measure of damage; the damage measures are the H3 gap ratios.
  - *Stored sensitivity, not like for like.* The frozen run also stores FRB/US with the
    non-inertial Taylor rule (dmptay) and VAR expectations (`sensitivity.frbus_taylor_var`:
    point inputs, equal cell weights, 108 cells, no verdict): share binding 0.22. It uses point
    inputs and equal weights, so it is not comparable with the Monte Carlo 0.27, and no
    inference is drawn from the difference. No verdict changes.
- **D2: prior art (methodological precedent and official AI-correction scenarios).** The paper
  is not the first FRB/US equity-correction exercise at the bound. Its novelty is the AI shock
  mapping (μ, w, m) and the room metric, not the scenario form. Cite, with the agree/differ
  lines:

  | Citation | Agree / differ |
  |---|---|
  | Federal Reserve Board staff, Tealbook A, "Risks & Uncertainty", "Financial Correction with Return to Effective Lower Bound [FRB/US]", 1 Jun 2018, pp. 78, 81 ([PDF](https://www.federalreserve.gov/monetarypolicy/files/FOMC20180613tealbooka20180601.pdf)). Stock prices fall "about 25 percent by the end of 2018"; the triple-B spread rises "about 200 basis points above the baseline"; added negative shocks to consumption, investment and hours; unemployment up 2¾ pp to 6½% in late 2019; the funds rate at the ELB from 2019Q2 to the end of 2020 (follow-up note, row 6.1). | The direct Fed-staff precedent. It needed sentiment shocks beyond the FRB/US equations to produce a recession and reach the bound. *Agree* if the paper's FRB/US runs reach the bound mainly through the spread and the financing weight w; *differ* if the wealth and capex impulse alone does. Footnote 3 is the D1 point. |
  | Federal Reserve Board staff, Greenbook Part 1, 10 Nov 1999 ("20 percent stock price decline") and 27 Jan 2000 ("11,000 Wilshire"), FRB/US ([Nov 1999](https://www.federalreserve.gov/monetarypolicy/files/FOMC19991116gbpt119991110.pdf); [Jan 2000](https://www.federalreserve.gov/monetarypolicy/files/FOMC20000202gbpt120000127.pdf)). Nov 1999: Wilshire −20% by end-Q1 2000; real GDP (Q4/Q4) 2.4 and 2.4 in 2000–01 against 3.5 and 3.5; unemployment 4.3 and 4.9 against 4.0 and 4.2. Jan 2000: Wilshire from "about 13,500" to 11,000; real GDP 3.6 and 2.7 against 4.1 and 3.8; unemployment 4.1 and 4.6 against 4.0 and 4.1. | A real-time FRB/US magnitude benchmark for the wealth channel per unit of equity fall (a different FRB/US vintage and wealth propensity). It says nothing about room: rates were far from the bound. |
  | Herbst, E., Konzem, S. & Scofield, C., "Alternative Scenarios at the Federal Reserve from 1968 to 2020: Data, Interpretation, and Evaluation", FEDS 2026-033, May 2026, doi [10.17016/FEDS.2026.033](https://doi.org/10.17016/FEDS.2026.033). Catalogues "1,265 Federal Reserve staff alternative scenarios", including stock-market corrections and the two items above; scenarios "excel at identifying plausible risks and directional changes but struggle … to anticipate the magnitude". | The source for the two rows above and the record that Fed staff ran this class of scenario routinely. Their evaluation supports reporting the paper's magnitudes with the stated bands. |
  | Bank of England, *Financial Stability Report*, July 2026 (7 Jul 2026), §§2.2–2.3 ([page](https://www.bankofengland.co.uk/financial-stability-report/2026/july-2026)). Staff scenario of "an AI-related equity price correction … that starts in the US": "a 45% fall in the US equity market over six quarters", corporate spreads "increasing by 350 basis points", "a persistent dollar depreciation"; "a 2.2 percentage point fall in [UK] GDP", "with equity market effects accounting for about 36% of the response and credit spreads about 50%". No policy-rate or ELB path. | The only quantified official AI-correction scenario with a channel split found. Its 45% fall is near the top of the paper's drawdown grid (20%, 40%, d<sub>2000</sub>). *Agree* if the paper's w = 1 runs and the spread carry most of the impulse; *differ* if its wealth channel dominates. Its output is UK GDP via spillovers, not US output, and it says nothing on H2. |
  | IMF, *World Economic Outlook*, October 2026, ch. 1, Box 1.2, scenario C "Market Correction" (GIMF; [doi](https://doi.org/10.5089/9798229055079.081)). "Equity prices in the United States fall by 20 percent in 2026 and 15 percent elsewhere"; US corporate risk premiums +75 bp; the AI-investment unwinding reduces "US investment by 5 percent and US GDP by 0.8 percent from this layer alone" (level deviations, 2027–31). No ELB analysis in the text read. | An official US-centred AI-bust magnitude to set beside the paper's grid: its 20% fall equals the grid's smallest drawdown. |

  Cite-only: Fed FSR Nov 2025 and May 2026 (survey statements on an AI-sentiment correction; no
  model scenario); BoE FPC Record, Sep 2026 (see D3).
- **D3: does the measured run-up span the July 2026 AI-equity fall?** The BoE FPC Record of
  30 Sep 2026 says "Equity valuations for AI companies fell sharply in July" 2026 ([page](https://www.bankofengland.co.uk/financial-policy-committee-record/2026/september-2026)).
  From the paper's own files (config/prereg.yaml `runup_ai`, `z1`; sections 2 and 15 above),
  no measured input spans July 2026:
  - *The run-up.* A<sub>AI</sub> = A(2026Q2) − A(2022Q4): net AI investment as a share of GDP,
    BEA series as published on 2026-09-30 (the 2026Q2 third estimate), data end 2026Q2. It is an
    investment run-up, not an equity valuation, so a fall in equity prices enters it only if it
    moved investment, and nothing after 2026Q2 is in it.
  - *Equity wealth.* W<sub>0</sub> = Z.1 LM153064475.Q (households and nonprofits, corporate
    equities, end of period, market value) in 2026Q2, from the Z.1 release of 2026-09-11, over
    2026Q2 GDP. It is the end-of-June 2026 level, before the July fall.
  - *The DFA shares* (gradient sensitivity only) are also 2026Q2.
  - *What is after July.* Only the starting policy rate (the target range in force on
    2026-10-25) and the simulation start, 2026Q3, the first quarter after the cut-off.

  So the drawdown grid (20%, 40%, d<sub>2000</sub>) applies to equity wealth as it stood at the
  end of June 2026. Whatever part of the July fall has persisted is not netted out of W<sub>0</sub>:
  it is in effect part of the hypothetical drawdown, not part of the measured starting point. The
  paper should say this beside the grid. The size of the July fall in US household equity
  holdings was not looked up (no data are downloaded for this note); the 2026Q3 Z.1 release
  would show it. An update under the frozen text's section 13 re-runs the frozen code with a new
  cut-off and is reported beside the frozen result.

## Import share of 60% (version 7.4, 23 December 2026)

Calculated after the results were known, from stored outputs, with no model run; no frozen number or label changes.

- **Source.** Carollo, Crane, Garcia Molina and Nichols (FEDS 2026-074, p. 6, note 14): "around 60 percent" for high-tech
  capital investment goods, about 50 percent with capitalized services, which they call nearly all domestic. They give no goods
  list, formula, data source or year. Fiori, Lipa and Nuenninghoff (FEDS Notes, 14 July 2026): about 90 percent, gross imports
  of high-tech equipment (before subtracting exports) over private fixed investment in high-tech equipment.
- **Run-up.** From `analysis/v3/bridge.yaml` and the `io` row of H1 in `analysis/findings.yaml`:
  A = 100 ((1 - mu) E + S) / Y and D = 1.06798 A_AI - 0.94787, with the 1990s side unchanged.

  | mu in 2022Q4 | mu in 2026Q2 | A_AI, pp | D, pp |
  |---|---|---|---|
  | 0.871 | 0.805 (as in the paper) | 0.44 | -0.48 |
  | 0.871 | 0.60 | 0.97 | +0.09 |
  | 0.60 | 0.60 | 0.49 | -0.43 |

  One point of mu in 2026Q2 is worth E/Y = 836.4 / 32,563 = 0.0257 pp of GDP.
- **Rate cuts.** FRB/US, draw IDs 0-49 in all 108 cells, each run under every import measure (the per-pair rows behind
  `analysis/v6/samedraw_summary.yaml`; not in the repository). For each cell and draw, the slope of the gross cut in the signed
  impulse R x A_AI between the input-output and end-use runs is extended linearly to A_AI = 0.97; a pair binds when the gross
  cut exceeds 3.75 pp. Binding goes from 28.2% to 30.5% (30.4% with the slope against trade set 1), and at w = 0 the
  largest gross cut is 2.5 pp, so none binds. The largest impulse, 1.04 pp, is about twice the largest one simulated (0.47),
  so this is an extrapolation.
