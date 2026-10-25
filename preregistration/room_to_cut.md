# Pre-registration: Room to Cut? An AI bust at the lower bound

> **Public copy.** The internal original has other wording in the places marked by [square brackets]: [outside input] is
> any later outside source of weights for the scenarios, [study B] is a separate study by the author, and [internal ...] stands for an internal
> file. File, module and tag names follow this repository, and this
> paper's internal number and two comparison figures from a third-party file are left out. No hypothesis, rule, threshold or date differs. `FROZEN_MAP.tsv` gives the sha256 of the original.

**Status: Draft for the author, not approved.** Open items are marked [E#] and listed in the
appendix with a proposed option and an alternative. Nothing in this document was chosen after
looking at outcomes; section 0.2 lists everything that has been seen.

Sources of design rules: [internal planning notes, econometrics rules
(ES), revisit rules (RP) and decision log]. Background: [internal note on Krugman's argument] (KN),
prior_art.md (PA), [internal note on data and tools] (DT).

## 0. Procedure, freezing and what has been seen

### 0.1 Freeze procedure

1. The author approves this document ([internal] review); every [E#] item is resolved in the text.
2. All code is written and run end to end in a **dry run** (section 11) on simulated or placeholder
   inputs only: synthetic panels for the local projections, synthetic input-output tables for the
   import step, and unit test shocks in the models. No series named in section 15 is downloaded,
   computed, printed or plotted before step 4.
3. Run time and precision (section 12) are measured in the dry run and added here.
4. Freeze: the approved document, the analysis code and `config/prereg.yaml` (scenario grid,
   series ids, HS code sets, model switches, minimum sizes) are merged to main and tagged
   `prereg-v1`. The tag, the commit and the document's sha256 are logged in [internal decision log].
   The data cut-off is the last BEA third estimate published before the tag. Only then are the
   real series downloaded.
5. A guarded runner, `roomtocut.analysis.run`, refuses to start unless the tag exists and the
   document, config and analysis code are unchanged since the tag, as for [other studies by the author]. Any
   later change is a deviation: logged in [internal decision log] with date and reason, and reported
   beside the frozen result, never instead of it. Analyses not listed here are labelled
   exploratory.

[Outside input] is not done. Section 3 fixes how its results enter later (weights only), so this paper can
freeze first. [Study B] is not done either; this paper builds its own small versions of the two model
traditions (section 5) and states that [study B] may later supersede them only through a logged
deviation.

### 0.2 Already seen (before this document)

These numbers are known to the author of the design. They cannot be un-seen, so they are listed;
no design choice below was tuned to them.

From KN (FRED, pulled 2026-10-25):
- Unemployment 10.8% (Dec 1982); real GDP +8.6% (1983Q1–1984Q1).
- Fed funds: 1999 average 4.97; peak 6.54 (Jul 2000); low 0.98 (Dec 2003). Target range upper
  limit 4.00 (25 Oct 2026); effective rate 3.75 (Sep 2026).
- Unemployment back to 5.0% in Sep 2015 and to 4.4% in Mar 2017.
- BEA IT equipment and software (A679RC1Q027SBEA) as a share of GDP: 3.24% (1995Q1), 4.46%
  (2000Q4), 3.40% (trough after 2000), 4.09% (2022Q4), 5.05% (2026Q2). Information-processing
  equipment alone 2.91% to 2.04% after 2000.
- Krugman's own figures: tech investment fell "about 1%" of GDP; the 5½-point cut; hyperscaler
  capex 2.4–3.2% of GDP.

From DT ("Values seen during the survey"):
- Cleveland Fed 10-year expected inflation "currently 2.73%" (October 2026).
- Michigan 5–10-year expectations "3.9%" (October 2025, news) and a 5-year "3.5%" (April 2026, news).
- The last Wu–Xia shadow rate before suspension, 0.21% (February 2022).

From PA: every published number quoted there, including the 5½-point average cut over nine
recessions and about 3 points of room (Reifschneider 2016); about 3 points from new tools
(Bernanke 2020); the bound binding up to 40% of the time (Kiley–Roberts 2017) and 20–50% per decade
(Chung et al. 2019); the Wu–Xia trough of about −2.8%; natural rate −1.5% to −2%
(Eggertsson–Mehrotra–Robbins 2019); multipliers 1.05, 3.7 and about 2.3 (Christiano–Eichenbaum–
Rebelo 2011), 0.6–1 and up to 1.5 (Ramey 2019; Ramey–Zubairy 2018); JST's "virtually no effect"
for low-credit equity bubbles and about −3.6 pp of GDP per capita at five years for high-credit
ones; Greenwood–Shleifer–You crash odds (14%, 20%, 53%, about 80%); MPCs out of stock wealth
(3.2 and 2.8 cents; Poterba's 1–2 cents; Di Maggio et al.'s 23% and 3%; Case–Quigley–Shiller
elasticities); Mian–Rao–Sufi's 5–7 cents for housing; Doms (2004): nominal IT investment −17%,
real −10.7%, −0.4 pp of GDP growth after +¾ pp a year; Fed target 6.50 to 1.75 in 2001 and 1.00 by
June 2003; railway investment 7.3% of GDP in 1847; Wachter–Wachter's $413bn and 2.5% of GDP;
Allen–Soto–Thieu's 1.18/0.73 pp and 0.75/0.14 pp [secondary]; the St. Louis Fed's 0.97 pp and
0.81 pp; Furman's 92% [secondary]; the IMF's +0.4% and 1.2% [secondary]; Laubach's 3–4 bp per point
of debt; the 73 bp convenience yield.

Not seen: any BEA, Census, trade, Z.1, equity, credit, JST, HLW, term-premium or expectations
series beyond the above; any FRB/US or NK model response to any shock (the FRB/US smoke test in DT
ran without a shock).

## 1. Question and estimands

**Question ([internal planning notes]).** If AI investment is a bubble and it bursts, how large is
the shock to US demand, how likely is it to push the Fed to the lower bound, for how long, and
how much of the gap can fiscal policy fill? The motivating claim (Krugman, 25 Oct 2026): the bust
would be "a much bigger shock" than the IT bust, and the Fed has "much less room to cut".

**Estimands.** All are conditional on a bust; [the probability of a bust] is not estimated
here.

| | Estimand | Unit |
|---|---|---|
| H1 | D: the fall in US-produced AI investment if the AI boom reverses in the same proportion as the 1990s IT boom did, minus the 2000–02 fall, both measured identically (section 4) | pp of GDP |
| H2 | P: the probability, over the scenario grid (section 3), that the cut needed to offset the shock exceeds the room available; G = needed cut − room, per cell | probability; pp |
| H3 | ΔQ: expected quarters at the bound, given that it binds, minus the 2009–15 episode; cumulative output and unemployment gaps relative to 2009–15 | quarters; ratio |
| H4 | The change in the cumulative output gap when (a) inflation expectations are less anchored and (b) term premia rise and fiscal space shrinks, relative to the unconstrained case | log ratio |

The fiscal question ("how much of the gap can fiscal policy fill") is answered descriptively in
section 7.3, with no verdict.

## 2. Hypotheses and decision rules

All tests are two-sided. A bust that is smaller than 2000–02, a bound that does not bind, a short
spell at the bound, and constraints that do not matter are as reportable as their opposites.

| | Null | Smallest size that matters [E5] |
|---|---|---|
| H1 shock size | D = 0 | Δ<sub>1</sub> = 0.25 pp of GDP (about a quarter of the 2000–02 fall) |
| H2 lower bound | (probability form; below) | Δ<sub>2</sub> = 0.5 pp of policy rate (two 25 bp moves) |
| H3 duration | ΔQ = 0 | Δ<sub>3</sub> = 4 quarters; for gaps, a ratio outside [0.8, 1.25] |
| H4a de-anchoring, H4b term premium and fiscal space | log ratio = 0 | Δ<sub>4</sub> = log 1.25 |

**Decision rule for H1, H3, H4a, H4b** (Holm-adjusted "p" across these four, section 10; 90%
uncertainty band from section 10):
- *Larger detected* or *smaller detected* (H4: *constraint worsens* or *eases*): adjusted p < 0.05;
  reported with its sign.
- *No difference of practical size:* the 90% band lies inside (−Δ, +Δ).
- *Inconclusive:* neither.

**Decision rule for H2 (the analogue for probabilities).** With P<sub>bind</sub> the weighted share
of (cell, draw) pairs with G > 0, and P<sub>room</sub> the weighted share with G < −Δ<sub>2</sub>
(thresholds [E5]):
- *Bound binds in most busts:* P<sub>bind</sub> ≥ 0.8.
- *Room suffices by a practical margin:* P<sub>room</sub> ≥ 0.8.
- *Inconclusive (split):* neither. P<sub>bind</sub> is always reported.

H2 is decided separately with conventional room (the primary, Krugman's claim) and with room
widened by the new tools (section 5.4).

**Models.** H2–H4 are computed in each model of section 5. The verdict is the common verdict when
all three model families agree; otherwise it is *inconclusive: the traditions disagree*, and each
model's verdict is reported (section 8).

**How the central claim can fail.** Krugman's argument needs all three links: a shock bigger than
2000–02 (H1), a cut that does not fit (H2) and a long trap (H3). If H1 is *smaller detected*, or
H2 is *room suffices* in all models with conventional room, the liquidity-trap route as stated
fails for this boom. If H2 binds only without the new tools, the claim rests on ruling those tools
out, and the paper says so.

## 3. Scenario grid (fixed now; [outside input] later supplies weights only)

[An outside input may later give weights for the scenarios.] To
freeze before it exists, this paper fixes a grid of bust scenarios now. **[Outside input]'s output is later
used only to weight these cells; it cannot add, drop or move a cell, or change any conditional
result.** Values are anchored on published numbers only (section 0.2); no new data were analysed
to set them.

| Dimension | Values [E6] | Anchor |
|---|---|---|
| Capex reversal R: share of the net AI investment run-up (section 4.1) that reverses | 0.25, 0.5, ρ<sub>2001</sub>, 1.0 | ρ<sub>2001</sub> = the share of the 1995Q1–2000Q4 run-up lost by the trough, measured identically (section 4.1). Gross BEA figures give about 0.87 (1.06/1.22, KN), seen; the net value is not yet known |
| Speed: quarters from peak to trough | 4, 8, 12 | 2001: nominal IT investment −17% within the year (Doms 2004); 8 and 12 for slower unwinds |
| Recovery | flat at the trough for 4 quarters, then linear back to the pre-bust share over 8 quarters | design choice; same in every cell |
| Equity drawdown on US household equity holdings | 20%, 40%, d<sub>2000</sub> | 40% is Greenwood–Shleifer–You's crash threshold; d<sub>2000</sub> is the published 2000–02 peak-to-trough fall of a broad US index, to be taken from a cited source before the freeze (not in the notes) [E6] |
| Financing mix w: weight on the JST high-credit path | 0, 0.5, 1 | 0 = equity-financed (JST low-credit path, "virtually no effect"); 1 = credit-financed (JST high-credit path) |
| Credit losses on AI-related debt (bonds, private credit, leases) | 0, 5%, 15% of the stock | no published loss rate in the notes; design values, sensitivity only [E6] |

That is 4 × 3 × 3 × 3 × 3 = 324 cells. The equity drawdown is applied over the same quarters as
the capex reversal.

**Weights.**
- Until [outside input] is frozen and run: **equal weights** over cells. Results under equal weights are
  labelled "conditional on the grid, not a probability".
- After [outside input]: each cell receives the [outside input]'s probability mass of the region of its outcome
  space nearest to the cell (boundaries at midpoints between adjacent grid values, on each
  dimension; outer cells take the tails). [An outside probability of a bust] multiplies P to give
  an unconditional probability, reported beside the conditional one.
- If [outside input] does not report a dimension (for example the loss rate), that dimension keeps equal
  weights.

## 4. H1: measuring the shock

### 4.1 Investment, net of imports (confirmatory)

The aggregate A<sub>t</sub> (share of GDP) is US-produced information-processing equipment plus
software:

```math
A_t = \frac{(1-\mu_t)\,E_t + S_t}{Y_t}
```

E<sub>t</sub> is information-processing equipment (BEA Y034RC), S<sub>t</sub> software (B985RC),
Y<sub>t</sub> GDP, all current dollars; μ<sub>t</sub> is the import content of equipment
investment.

**Import content μ** [E7]. Primary: BEA input-output use and import tables (summary 1997–2023,
2017 detail benchmark for computers 334111, storage, semiconductors 334413, communication
equipment), carried forward from the last table year at the last table share. Variants (the
measurement set V, used in section 10):
1. BEA input-output (primary);
2. Census HS imports (8471, 847150, 8473, 847330, 8542, 854231) relative to equipment investment,
   with the GPU code set fixed in `config/prereg.yaml` and the alternatives of DT section 3;
3. BEA end-use imports of computers, peripherals and parts (B852RC) relative to computer
   investment (B935RC); the only variant available for the 1990s at quarterly frequency.

Software is treated as domestic. The FEDS Note's net/gross ratio of about 0.2–0.6
(Allen–Soto–Thieu [secondary]) is a comparison, not an input.

**Run-ups and the benchmark.**
- 1990s run-up A<sub>90</sub> = A(2000Q4) − A(1995Q1); 2000–02 fall B = A(2000Q4) − min A over
  2001Q1–2003Q4.
- ρ<sub>2001</sub> = B / A<sub>90</sub>.
- AI run-up A<sub>AI</sub> = A(last quarter before the freeze) − A(2022Q4).

**Estimand.** If the AI boom reverses in the proportion the IT boom did:

```math
D = \rho_{2001}\,A_{AI} - B
```

D > 0 exactly when the AI run-up exceeds the 1990s run-up. This is the like-for-like form of
Krugman's claim. Note that the AI boom may still be rising at the cut-off; updates (section 13)
re-measure it.

**Benchmark form [E2].** Proposed: the investment-level fall in pp of GDP, built as above (the
gross analogue is the "about 1 pp" seen in KN). Doms's −0.4 pp of GDP growth is a growth
contribution, not a level, and is reported in the prior-art table only.

**Structures (secondary).** BEA has data centres (LA001282) only from 2020Q1, and Census data
centres only from 2014; neither exists for the 1990s. Secondary H1 measures:
- AI side plus data-centre structures (BEA LA001282 primary; Census Value Put in Place data-centre
  column, SA, as a cross-check), against the same B. This is an upper bound on D, since 1990s
  structures are not counted;
- both sides plus power and communication structures (W003RC), which include 1990s telecom
  structures but also non-IT utilities.

### 4.2 Wealth effect

```math
\Delta C^{W} = m \cdot \Delta W, \qquad \Delta W = d \cdot W_0
```

W<sub>0</sub> is US households' directly and indirectly held corporate equities (Fed Z.1; lines
fixed in the config at ingestion) in the last quarter before the freeze; d is the grid drawdown.
Foreign holders are excluded by construction.

**MPC m [E3].** Primary 3.2 cents per dollar per year (Chodorow-Reich–Nenov–Simsek 2021); low case
1.5 cents (midpoint of Poterba's 1–2 cents), with 1 and 2 cents reported. Sensitivity: the Di
Maggio–Kermani–Majlesi gradient (23% for the bottom half of wealth, 3% for the top 30%) weighted by
equity-holding shares from the Fed's Distributional Financial Accounts; this source is not yet in
DT or config/sources.yaml and would need an entry [E3]. Spending responds over four quarters,
evenly, from the quarter of the loss.

### 4.3 Credit channel (JST equity versus debt split)

The extra output loss when a bust is credit-financed is estimated, not assumed, by local
projections on JST R6 (section 9):

```math
\Delta y^{credit}_{h} = w \cdot s \cdot \bigl(\beta^{high}_h - \beta^{low}_h\bigr), \qquad h = 1,\dots,5 \text{ years}
```

β<sub>h</sub><sup>high</sup> and β<sub>h</sub><sup>low</sup> are the paths of real GDP per capita
after high- and low-credit equity bubble episodes; w is the grid's financing weight; s scales an
economy-wide JST equity bubble to this bust: s = d / d̄<sub>JST</sub>, with d̄<sub>JST</sub> the
average peak-to-trough real equity fall in the JST episodes (computed by the frozen code). The
loss-rate dimension enters only the models' corporate-spread add-factor (sensitivity; section
5.3). See section 9 for the design problem in scaling.

### 4.4 Total demand impulse (secondary)

Total = R · A<sub>AI</sub> (spread over the grid's speed) + ΔC<sup>W</sup> + credit channel,
in pp of GDP by quarter. The 2000–02 total is built the same way: B, plus m times the household
equity loss from 2000Q1 to its trough (Z.1), plus the JST credit term with w = 0 (2000–02 was
mainly equity-financed; PA section 5). Reported beside D, with no separate verdict [E4].

## 5. H2: the needed cut and the room

### 5.1 Definitions

```math
\text{room} = i_0 - i_{ELB} + \Delta_{tools}, \qquad G = C - \text{room}, \qquad C = i_0 - \min_t i^{u}_t
```

- i<sub>0</sub>: midpoint of the target range at the last FOMC meeting before the freeze; the
  upper limit as sensitivity (the plan's 4.00) [E8].
- i<sub>ELB</sub> = 0.125, the midpoint of the 2008–15 range of 0–0.25 [E8].
- i<sup>u</sup><sub>t</sub>: the policy rate path with no lower bound. C is the needed cut.
- Δ<sub>tools</sub> = 0 (primary) or 3 pp (Bernanke 2020; section 5.4).
- Second room definition, reported: neutral nominal rate r* + π* − i<sub>ELB</sub>, the rate the
  Fed returns to (Reifschneider's framing), with r* from HLW and π* = 2.
- Benchmarks: Reifschneider's average cut of 5½ pp over nine recessions, and the 2001 cycle
  (5½ pp from the 2000 peak). Krugman's "5½ points below 1999" is about 4 points from the 1999
  average (KN); the paper uses the peak-based figure.

The shock enters every model as the same quarterly demand impulse paths (section 4) for each grid
cell, so differences across models come from propagation and policy, not inputs.

### 5.2 (a) Taylor-type rules

```math
i^{rule}_t = r^* + \pi_t + 0.5\,(\pi_t - \pi^*) + \phi_y\, y_t, \qquad i_t = \lambda\, i_{t-1} + (1-\lambda)\, i^{rule}_t
```

- φ<sub>y</sub> = 0.5 (Taylor 1993) and 1.0 (balanced approach); non-inertial (λ = 0) and inertial
  (λ as in FRB/US's inertial rule, read from the model file at the dry run).
- r*: HLW (2023 model), the last vintage published before the freeze (next release 2026-11-27);
  the SEP longer-run median minus 2 as an alternative. No r* value has been seen.
- Gap and inflation paths: (i) model-free, y<sub>t</sub> = −(total impulse)<sub>t</sub> with a
  multiplier of one and inflation at target, the transparent first answer; (ii) the paths of each
  model's no-bound run (5.3, 5.4).

### 5.3 (b) FRB/US

- pyfrbus 1.1.1 with LONGBASE (2026-08-05), in its own uv project (`models/frbus/`), not the main
  venv (sympy pin; DT section 9). Pinned by sha256.
- Start: the first quarter after the cut-off; the policy rate at the start is set to i<sub>0</sub>
  with an add-factor if LONGBASE differs.
- Shocks: add-factors on business equipment and software investment (net impulse) and structures;
  on household equity wealth (drawdown); on the corporate bond spread (credit losses, sensitivity);
  the JST credit term as an investment add-factor sized so the no-bound GDP path at years 1–5
  matches Δy<sup>credit</sup> by least squares. Variable names are fixed in the config at the dry
  run.
- Policy: inertial Taylor rule (dmpintay) primary, Taylor (dmptay) secondary.
- Expectations: VAR-based (FRB/US default) primary; model-consistent as sensitivity.
- No-bound run: rffmin set to −100 (the needed cut C). Bound run: rffmin = i<sub>ELB</sub> (H3).

### 5.4 (c) Small New Keynesian model with an occasionally binding bound [E9]

- Three-equation NK (IS curve, Phillips curve, inertial Taylor rule with the bound), quarterly,
  textbook calibration (Galí 2015, chapter 3 values, written into the config before the freeze).
- The demand impulse enters the IS curve as an exogenous spending path (share of output).
- Solver: **econpizza** 0.6.10 (MIT, nonlinear perfect foresight with occasionally binding
  constraints, active). Cross-check: pydsge 0.2.6 (piecewise-linear) on the same model. Dynare 6
  OccBin via Octave only if the author approves the sudo install (about 1 GB; [internal install log]
  entry).
- A TANK variant (a hand-to-mouth share) is an extension, not part of the confirmatory set.

### 5.5 New tools and the end of Wu–Xia

The Wu–Xia shadow rate stopped updating in 2022, so it cannot measure stance in a future bust.
Proposed representation [E10]: **shadow-rate equivalence**. With tools, the policy rate in every
rule and model may fall to i<sub>ELB</sub> − 3 (rffmin = i<sub>ELB</sub> − 3 in FRB/US; the NK
bound moved likewise), which is Bernanke's "roughly 3 percentage points of policy space" applied as
if negative rates were available. Check: the published Wu–Xia trough of about −2.8% in 2014 is
consistent with this size. Wu–Xia data are not downloaded (no licence). Alternative: explicit
forward guidance (FRB/US threshold rule) plus asset purchases as a 10-year term-premium add-factor
sized from a published estimate.

## 6. H3: duration and gaps

From the bound runs of each model, in cells where the bound binds:
- Q: consecutive quarters with the policy rate at i<sub>ELB</sub> (or at i<sub>ELB</sub> − 3 with
  tools).
- Cumulative output gap: Σ<sub>t</sub> (GDP gap in % of potential) over the episode, minus the same
  sum in the no-bound run (the cost of the bound) and in total.
- Cumulative unemployment gap: Σ<sub>t</sub> (u<sub>t</sub> − u*<sub>t</sub>) in pp-quarters
  (FRB/US; Okun mapping in the NK model with the coefficient fixed in the config).

**2009–15 benchmark.** Target range at 0–0.25 from 16 Dec 2008 to 16 Dec 2015 (28 quarters, FOMC
record). Its cumulative output gap (BEA real GDP against CBO potential, GDPPOT) and unemployment
gap (UNRATE against CBO NROU) over 2009Q1–2015Q4 are computed by the frozen code after the freeze.

ΔQ = weighted mean Q over binding cells − 28. Gap ratios: AI bust over 2009–15. If no cell binds
in a model, H3 is *not applicable* for that model and stated.

## 7. H4: constraints on the response, and fiscal policy

Each constraint is applied to every cell; the estimand is the change in the cumulative output gap
against the same cell without the constraint (log ratio, weighted over cells).

### 7.1 H4a: less anchored expectations

- Long-run inflation expectations follow short-run surprises with a constant gain, as in Carvalho,
  Eusepi, Moench & Preston (2023); gain value from their paper, read before the freeze (not in the
  notes) [E11]. In FRB/US, the long-run expectations variable is made adaptive with that gain; in
  the NK model, the same learning rule replaces rational long-run expectations.
- Starting gap of long-run expectations above 2%: 0, 0.5 and 1.0 pp (design values, not from the
  seen Cleveland and Michigan figures).
- The rule responds to inflation as written, so cuts are smaller when expectations drift up
  (Krugman's stagflation route).

### 7.2 H4b: term premium and fiscal space

- 10-year term premium shock: 0, +35 bp and +73 bp, persistent over the episode. Anchors: Laubach
  (3–4 bp per point of debt/GDP; 35 bp ≈ 10 points of debt at 3.5 bp) and loss of the average
  Treasury convenience yield (73 bp, Krishnamurthy–Vissing-Jorgensen).
- Fiscal space limited: the fiscal response of 7.3 is capped at half its size, or withdrawn after
  four quarters (the post-2010 pattern), in the +73 bp case.

### 7.3 Fiscal response (descriptive, no verdict)

- Federal purchases stimulus of 1 and 2 pp of GDP for 8 quarters, starting one quarter after the
  bust.
- Multipliers at the bound, applied in the rules-based calculation: 0.8 (Ramey's 0.6–1), 1.5
  (Ramey–Zubairy upper), 2.3 (CER medium-scale) and 3.7 (CER simple model). In FRB/US and NK the
  multiplier is whatever the model gives; it is reported and compared with these.
- Reported: the share of the bound-induced output gap filled, and the stimulus needed to fill it,
  by multiplier and model.

## 8. Model disagreement as a result

Following [study B]'s two traditions: rules (transparent), FRB/US (aggregate, not micro-founded) and
the NK model (micro-founded) answer H2–H4 on the same impulses. Reported for every cell and
weighted: C, G, Q and the gaps by model; the range across models; each model's verdict; and which
input drives the difference (decomposed by swapping the gap path: rules on FRB/US paths versus
rules on NK paths). Disagreement is a finding, not noise, and never resolved by choosing a model
after the run.

## 9. Regressions: local projections on JST

**Bubble episodes.** As defined in Jordà, Schularick & Taylor (2015): real equity prices above
trend by more than one standard deviation, followed by a correction of more than 15% within three
years; high credit if private credit growth during the episode is above its mean. The definition
is checked against the paper before the freeze [unverified]; it is written into the config and
applied by code to R6 without looking at outcomes.

**Specification.** As in JST, the units are business-cycle peaks (their peak dating, R6), 18
countries, annual, 1870–2020, world-war years excluded. For each peak t in country i and
h = 1, …, 5:

```math
y_{i,t+h} - y_{i,t} = \alpha^h + \beta^{high}_h\, B^{high}_{i,t} + \beta^{low}_h\, B^{low}_{i,t} + \textstyle\sum_{\ell=1}^{p}\Gamma^h_\ell\, x_{i,t-\ell} + e_{i,t+h}
```

y is 100 × log real GDP per capita; B<sup>high</sup> and B<sup>low</sup> mark peaks preceded by a
high- or low-credit equity bubble episode (the base is a peak with no bubble); x contains lags of
GDP, credit, equity and investment growth. If JST's own specification differs (for example a
financial-recession indicator or country effects), theirs is followed, checked before the freeze.

**Inference (ES, dynamic responses).**
- Lag-augmented local projections (Montiel Olea–Plagborg-Møller 2021): p = 2 lags plus one extra
  lag of every variable in levels, so heteroskedasticity-robust SEs are valid with persistent data.
- Primary SEs: clustered by country (18 clusters), with wild cluster bootstrap p-values and
  intervals (ES: few clusters), because peaks in one country share its history. Check: clustered
  by peak year (common world cycles); Driscoll–Kraay on the full country-year panel version of the
  same projection (pyfixest `vcov="DK"`), reported beside it.
- Country effects, if JST use them, carry Nickell-type bias with few peaks per country; stated.
- The R reference (fixest) reproduces β<sub>5</sub><sup>high</sup> − β<sub>5</sub><sup>low</sup>
  (ES rule R6; tests/crosscheck).
- Secondary test, outside the H1–H4 family: β<sub>5</sub><sup>high</sup> − β<sub>5</sub><sup>low</sup>
  = 0, two-sided, compared with JST's published −3.6 pp.

**Design problem stated now.** JST bubbles are economy-wide equity booms; an AI bust is a sector
bust with an economy-wide equity component. The scale s (section 4.3) assumes the credit-financed
penalty is proportional to the equity loss. This is an assumption, reported as such; w = 0 is
always shown.

## 10. Uncertainty and multiple testing

**Uncertainty bands.** H1–H4 are mostly calculations on measured inputs and models, not tests on
sampled data. Their uncertainty comes from a fixed Monte Carlo:
- the measurement set V of section 4.1 (equal weights over the three import variants and the
  HS code alternatives);
- the JST local projection coefficients, drawn from their estimated sampling distribution
  (normal, country-clustered covariance);
- r*: the HLW vintage's published one-sided and two-sided estimates as two equally weighted cases
  where both exist;
- 200 draws per cell (section 12 checks run time).

Models are not pooled (section 8). MPC cases and room definitions are reported separately, not
mixed into bands.

The 90% band is the 5th–95th percentile of the draws (for H2–H4, also over cells with their
weights). For H1, H3 and H4, "p" is twice the smaller tail share of draws on either side of zero.

**Multiple testing [E12].** Holm over the four scalar verdicts H1, H3, H4a, H4b at family-wise
5%. These "p" values are not frequentist p-values when the band reflects measurement variants; Holm
is applied as a conservative convention. H2 has no p-value; its fixed 0.8 thresholds and the
all-models agreement rule stand in for the correction. Secondary measures (structures, total
impulse, rule variants, tools) carry no verdict.

## 11. Dry run and simulation checks (before the freeze)

All on simulated or placeholder inputs. Pass criteria are fixed now.

1. **Local projections.** Simulated JST-shaped panels (18 countries, 140 years, persistent and
   unit-root regressors, cross-country correlation 0 and 0.5, peaks and episodes at JST-like
   frequencies) with known β<sub>h</sub> paths, including a known high-minus-low difference of 0
   and of −3 pp. Pass: bias within simulation error; 90% wild-cluster-bootstrap intervals cover in
   85–95% of 500 replications at every h; size of the h = 5 difference test 3–8%.
2. **Episode coding.** On a synthetic price series with planted episodes, the code finds exactly the
   planted peaks.
3. **Import netting.** Synthetic use and import tables with known import shares: recovered
   exactly (tolerance 1e-10); the HS and end-use variants recover a known μ on synthetic trade.
4. **H1 arithmetic.** D, ρ<sub>2001</sub> and the total impulse on synthetic series with known
   answers.
5. **FRB/US.** Baseline reproduced without shocks (max deviation below 1e-6, as in the DT smoke
   test). With a unit placeholder demand shock: the policy rate never falls below rffmin; with
   rffmin = −100 the response to +shock and −shock is symmetric within 1%; the bound run differs
   from the no-bound run only when the bound binds. Responses to unit shocks are model properties,
   logged in the dry-run README as seen.
6. **NK model.** Without the bound, the econpizza solution matches the analytical linear solution
   (max error 1e-6); with the bound, econpizza and pydsge agree on the duration at the bound and
   the gap within one quarter and 5% on a textbook natural-rate shock.
7. **Rules and grid.** Rule code reproduces hand-computed paths; the weighting code returns weights
   summing to one for synthetic [outside input] output, and changing [outside input] probabilities moves no
   conditional result.
8. **Monte Carlo.** The band and "p" code recovers known quantiles of a planted distribution; Holm
   reproduces statsmodels `multipletests`.

Estimator tests go in tests/estimators; Python–R cross-checks in tests/crosscheck ([internal rules]).

## 12. Precision and run time

- The JST local projection's minimum detectable high-minus-low difference at h = 5 (80% power, 5%
  two-sided) comes from dry-run check 1 and is added here.
- H1: the width of the band reflects measurement disagreement only; the dry run cannot predict it.
  Stated in advance: if the import variants disagree by more than 2Δ<sub>1</sub>, H1 cannot reach
  "no difference of practical size".
- Run time: 324 cells × 200 draws × about 8 configurations is about 520,000 FRB/US solves, at
  0.2 s each about 29 core-hours; parallel over 16 cores, about 2 hours. If the dry run measures
  more than 4 hours, draws fall to 100 before the freeze (recorded here), never after.

## 13. Revisit plan (RP)

- **Triggers (scheduled releases only):** the BEA annual update (late September) with the
  following third estimate; the Fed Z.1 of the same quarter; Census construction annual revisions
  (July) fold into the next BEA trigger. FOMC meetings, HLW releases and Census monthly data are
  not separate triggers; the update uses the latest values at each trigger.
- **L = 3 looks [E13]:** after the 2027, 2028 and 2029 BEA annual updates (about 2027-09/10,
  2028-09/10, 2029-09/10). Each look runs at α/3 with Holm inside it; a fourth look is a logged
  deviation and exploratory.
- **What an update is.** Rule R1(a) (replication on new data alone) does not map onto level
  measurements: A<sub>AI</sub> is a run-up to date, not a sample. An update re-runs the frozen code
  with the new cut-off, starting rate and r*, labelled "update, data to <date>", beside the frozen
  result. H1's update also reports the run-up added since the last look on its own.
- **Tipping points**, stated as formulas now and given numbers in the first findings file:
  G moves one-for-one against i<sub>0</sub> (each 25 bp cut before a bust removes 25 bp of room);
  D moves by ρ<sub>2001</sub> times any change in A<sub>AI</sub>; the run-up at which D crosses
  ±Δ<sub>1</sub> is reported.
- **If a bust happens.** An observed bust (two consecutive quarterly falls in A) is a real event,
  not a result; the next scheduled look still governs. An out-of-schedule analysis is exploratory.

## 14. Prior art and comparison with our results

Citations as in PA; [secondary] and [unverified] flags carried over.

**Comparison table, pre-specified; filled after the run whatever the result.**

| Paper | Measure | Their estimate | Ours (same measure) | Agree / differ / not comparable | Why |
|---|---|---|---|---|---|
| Doms (2004) | 2001 IT investment, contribution to GDP growth | −0.4 pp | | | |
| KN (BEA, gross) | IT investment level fall after 2000 | 1.06 pp of GDP | B (net) | | |
| Allen–Soto–Thieu (2026) [secondary] | AI investment, net/gross | 0.73/1.18; 0.14/0.75 | | | |
| Rubinton–Patro (2026) | AI incl. structures, gross, growth contribution | 0.97 pp (2025Q1–Q3); 0.81 pp (2000) | | | |
| IMF WEO (2025) [secondary] | AI investment rise since 2022 | +0.4% of GDP; 1.2% in 1995–2000 | A<sub>AI</sub>, A<sub>90</sub> | | |
| Wachter–Wachter (2026) | AI infrastructure, worldwide | 2.5% of GDP (2026) | | | |
| Krugman (2026) | Hyperscaler capex | 2.4–3.2% of GDP | | | |
| Chodorow-Reich et al. (2021); Poterba (2000) | MPC out of stock wealth | 3.2; 1–2 cents | (input) | — | input, not estimate |
| JST (2015) | GDP per capita at 5 years, high vs low credit bubble | ≈0 vs −3.6 pp | β<sub>5</sub> | | |
| Reifschneider (2016) | Average recession cut | 5½ pp | C | | |
| Reifschneider (2016) | Room with longer-run rate near 3% | about 3 pp | room (neutral definition) | | |
| Bernanke (2020) | Room from new tools | about 3 pp | (input) | — | input |
| Kiley–Roberts (2017) | Share of time at the bound | up to 40% | | not comparable unless conditional | unconditional |
| Chung et al. (2019) | P(bound within a decade) | 20–50% | P (unconditional, after [outside input]) | | |
| Eggertsson–Mehrotra–Robbins (2019) | Natural rate | −1.5% to −2% | implied natural rate in NK | | |
| Christiano–Eichenbaum–Rebelo (2011) | Multiplier at the bound | 2.3–3.7 | FRB/US, NK multipliers | | |
| Ramey–Zubairy (2018) | Multiplier at the bound | up to 1.5 | | | |
| Wu–Xia (2016) | Shadow-rate trough | about −2.8% | i<sub>ELB</sub> − 3 | | |
| 2009–15 episode | Quarters at the bound | 28 | Q | | |

*Agree*: their estimate lies inside our 90% band; *differ*: outside; *not comparable*: measure,
scope or conditioning differs, with the reason.

## 15. Data and licences

All from DT; ids and versions go into `config/prereg.yaml` (the config/sources.yaml and
[internal permissions file] entries proposed in DT are added by a separate task, not here).

| Source (DT row) | Use | Licence / redistribute | Account or install |
|---|---|---|---|
| BEA NIPA via FRED and flat files (1a) | E, S, GDP, data centres LA001282, W003RC | public domain | none (FRED key held) |
| BEA input-output and import tables (1b) | μ | public domain | import matrices need the BEA API UserID or the interactive app [E14] |
| Census Value Put in Place xlsx (2) | data-centre cross-check | public domain | none |
| Census HS trade (3) | μ variant 2 | public domain | none (key held); pre-2010 via USITC needs login.gov, not needed in this design |
| BEA end-use imports B852RC (3b) | μ variant 3 | public domain | none |
| Fed Z.1 (5) | W<sub>0</sub>, 2000–02 equity loss | public domain | none |
| Policy rates, SEP, Kim–Wright, CBO potential (6) | i<sub>0</sub>, r* alternative, gaps | public domain | none |
| HLW r* (6c) | r* | NY Fed terms: attribution | none |
| ACM term premium (6d) | H4b baseline check | NY Fed terms: attribution | none |
| JST R6 (8) | local projections | CC BY-NC-SA 4.0 | none |
| pyfrbus 1.1.1 and data (9a) | FRB/US | public domain | own uv project |
| econpizza, pydsge (9b) | NK model | MIT | PyPI, uv |
| Dynare and Octave (9b) | NK cross-check, only if approved | GPL-3 | **sudo** [E9] |
| Distributional Financial Accounts | Di Maggio sensitivity | public domain (to confirm) | none; not yet in DT [E3] |
| Michigan, Cleveland Fed, SPF (6e, 6, 6f) | not used for verdicts; described only | Michigan and SPF: ask; Cleveland CC BY-SA | none |
| Wu–Xia (6b) | not downloaded; published trough only | no licence | none |
| Ken French, Shiller, CRSP (7, 7b) | not used | ask / licensed | WRDS not pursued |

## 16. Reporting

- Every estimate listed here goes to room_to_cut/analysis/findings.yaml, whatever it
  shows, with its band, the cell weights used and the model.
- Results conditional on each cell are published in full (324 rows per model), so a reader can
  apply other weights.
- A smaller shock, a bound that does not bind and a short trap get the same prominence as their
  opposites ([internal rule]).
- Exploratory analyses (for example PSY bubble dating, a HANK model, private-credit data) are
  reported in their own section.

## 17. Out of scope

[The probability of a bust]; the stagflation and debt-crisis routes as forecasts (they
enter only as H4 constraints); pandemics and AI-enabled hacking; non-US effects.

## Appendix: decisions for the author

| # | Choice | Proposed | Alternative | Rationale |
|---|---|---|---|---|
| E1 | Tier | Core, with H1 started before [outside input] | Extension until [outside input] is run | H1 needs no [outside input] and the grid makes the rest freezable now |
| E2 | 2000–02 benchmark form | Investment-level fall in pp of GDP, net of imports, built like the AI measure (D = ρ<sub>2001</sub> A<sub>AI</sub> − B) | Doms's −0.4 pp of GDP growth | Krugman's claim is about levels; Doms is a growth contribution and kept as prior art |
| E3 | Wealth MPC | 3.2 cents primary; 1.5 low (1 and 2 shown); Di Maggio gradient as sensitivity using the DFA (new source) | 2.8 cents (2019 WP); no Di Maggio sensitivity | Matches PA; AI equity is held at the top, so the gradient favours the low end |
| E4 | H1 confirmatory measure | Investment net of imports, like-for-like | Total impulse (investment + wealth + credit) | Only investment has a clean 2000–02 counterpart; total reported beside it |
| E5 | Minimum sizes and H2 thresholds | Δ<sub>1</sub> 0.25 pp of GDP; Δ<sub>2</sub> 0.5 pp; Δ<sub>3</sub> 4 quarters, gap ratio [0.8, 1.25]; Δ<sub>4</sub> log 1.25; P thresholds 0.8 | Δ<sub>1</sub> 0.5 pp; thresholds 0.9 | Each is about a quarter of its benchmark or two policy moves |
| E6 | Scenario grid values | Table in section 3 (R 0.25/0.5/ρ<sub>2001</sub>/1; 4/8/12 quarters; drawdown 20/40%/d<sub>2000</sub>; w 0/0.5/1; losses 0/5/15%) | Coarser grid (R and w only) | Anchored on 2001, Greenwood and JST; loss rates and d<sub>2000</sub> lack a source in the notes |
| E7 | Import-content method | BEA input-output primary; HS and end-use as variants | Census HS primary | Input-output covers all equipment and the 1990s summary tables; trade codes shift for GPUs |
| E8 | Starting rate and bound | Target-range midpoint at the last pre-freeze FOMC; i<sub>ELB</sub> 0.125 | Upper limit (4.00); i<sub>ELB</sub> 0 | Midpoint is where the effective rate sits; upper limit shown |
| E9 | NK implementation | econpizza, pydsge cross-check; no sudo | Dynare 6 OccBin via Octave (sudo, about 1 GB) | Pure Python, MIT, active; OccBin is the literature's tool but needs an install outside the repo |
| E10 | QE and forward guidance | Shadow-rate equivalence: bound lowered by 3 pp in the with-tools case | Explicit threshold rule plus term-premium add-factor | Uses only Bernanke's published 3 pp; Wu–Xia has stopped |
| E11 | De-anchoring gain | Carvalho et al.'s published gain, starting gaps 0/0.5/1.0 pp | Gain from the Bernanke–Blanchard episode | Published mechanism; value read from the paper before the freeze |
| E12 | Multiple testing | Holm over H1, H3, H4a, H4b on Monte Carlo tail shares; H2 by fixed thresholds | Holm only on the JST test; no correction for model-based verdicts | Conservative convention when the verdicts are not sampling tests |
| E13 | Number of looks L | 3 (BEA annual updates 2027–2029) | 2 (2027, 2028) | Covers the plan's horizon; α/3 keeps verdicts reachable |
| E14 | BEA import matrices | Register a free BEA API UserID (author) | Interactive app by hand, pinned by hash | API is scriptable and reproducible |
| E15 | JST scaling | s = drawdown / average JST episode drawdown | No scaling; w only as an on/off | Sector bust versus economy-wide bubbles; the assumption is stated either way |
