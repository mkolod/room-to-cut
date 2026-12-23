# Pre-registration: Room to Cut? An AI bust at the lower bound

> **Public copy.** The internal original has other wording in the places marked by [square brackets]: [outside input] is
> any later outside source of weights for the scenarios, [study B] is a separate study by the author, and [internal ...] stands for an internal
> file. File, module and tag names follow this repository, and this
> paper's internal number and two comparison figures from a third-party file are left out. No hypothesis, rule, threshold or date differs. `FROZEN_MAP.tsv` gives the sha256 of the original.

**Status: frozen (tag `prereg-v1`; author's go-ahead 2026-10-26).** The author decided E1–E15 on 2026-10-25 (appendix):
E12 as the alternative (no Holm on model-based verdicts), the rest as proposed. d<sub>2000</sub> was
filled from a cited source and the JST definition and specification were checked against the paper
before the freeze (sections 3 and 9; [internal decision log], "checked before freeze"). The author decided
the open implementation items on 2026-10-25 before the freeze ([internal decision log], "author decision
2026-10-25, before freeze") and eight more on 2026-10-26 ("author decision 2026-10-26, before
freeze"): among them, the spread channel is driven by the equity drawdown and the loss dimension
is dropped, so the grid has 108 cells. Nothing in this document was chosen after looking at
outcomes; section 0.2 lists everything that has been seen.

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

From reading published papers before the freeze (2026-10-25; papers only, no data): JST (2015)
Tables 5–7, year-5 equity coefficients −3.60/−1.26, −3.69/−2.37 and −1.51/−0.81 (high/low credit),
house coefficients about −7.5 to −8.5, 140 peaks in their local projections (85 after 1948), 166
recessions; Shiller (2005): the S&P 500 "fallen by half in real inflation-corrected terms" by March
2003; IMF WEO April 2003 Box 2.1: US real stock prices −30.8% 2000–02 (annual data); Federal Reserve
Monetary Policy Report July 2002: Wilshire 5000 40% below its March 2000 peak; Carvalho et al.
(2020 working-paper version): constant gain posterior mean 0.145 (mode 0.125), switching threshold
0.029.

From the author decisions of 2026-10-25 (before the freeze):
- Shiller's monthly US stock market data (ie_data.xls, pulled 2026-10-25), read to compute
  d<sub>2000</sub> (section 3): the real S&P Composite peaks in August 2000 (highest month of 2000)
  and reaches its lowest month through 2003 in February 2003, a real fall of 46.8%; for comparison,
  [two comparison figures from the same file, whose terms of use are not stated, are left out here]. No other part of the file was examined.
- Papers read for the decided parameters (papers only, no data): Di Maggio, Kermani & Majlesi
  (2020), Table III MPCs by financial-wealth group (0.233, 0.068, 0.037, 0.027, 0.028); Ball, Leigh
  & Loungani (2017), US Okun coefficients −0.41, −0.45 and −0.494; Carvalho et al. (CAMA WP
  25/2020 and CEPR DP13900 v3), Table 1 posterior means (ḡ 0.145, θ̄ 0.029, γ 0.128, Γ 0.891,
  σ<sub>ε</sub> 0.084, σ<sub>μ</sub> 0.359); the Federal Reserve Board's policy-rule page and
  Monetary Policy Reports (rule formulas only); for the pending spread mapping, Collin-Dufresne,
  Goldstein & Martin (2001) Table III (BBB S&P coefficient −0.014), Gilchrist & Zakrajšek (2012)
  (a 20 bp excess-bond-premium shock lowers GDP by about 0.5% at five quarters), Cúrdia & Woodford
  (2010) and Elton et al. (2001).
- FRB/US and NK responses on simulated inputs in the dry run (model properties, recorded in the
  dry-run README), as before.

From the author decisions of 2026-10-26 (before the freeze):
- The Distributional Financial Accounts (dfa.zip, pulled 2026-10-26): only the file names, the
  column names, the wealth-group labels (Bottom50, Next40, Next9, RemainingTop1, TopPt1), the
  definitions file and the date range (1989Q3–2026Q2). No value was read, computed or printed; the
  equity shares are computed by the frozen code after the freeze.
- Collin-Dufresne, Goldstein & Martin (2001), the JF typeset article: Table III, Panel A, the S&P
  500 coefficients by rating group (AAA −0.016, AA −0.015, A −0.014, BBB −0.014, BB −0.023, B
  −0.043).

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

**Decision rule for H1, H3, H4a, H4b** (90% uncertainty band from section 10; no multiple-testing
adjustment, because these verdicts are model calculations, not sampling tests [E12]):
- *Larger detected* or *smaller detected* (H4: *constraint worsens* or *eases*): the 90% band
  excludes zero; reported with its sign.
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
model's verdict is reported (section 8). **H4 (author decision 2026-10-26):** FRB/US carries the
H4a and H4b verdicts, with the metric unchanged (log ratio). The NK model reports H4 as differences
of cumulative losses (pp-quarters), with the share of pairs whose log ratio is undefined stated; it
carries no H4 verdict. The rules have no H4 (no feedback from rates to output).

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
| Equity drawdown on US household equity holdings | 20%, 40%, d<sub>2000</sub> = 46.8% | 40% is Greenwood–Shleifer–You's crash threshold; d<sub>2000</sub> is the 2000–02 peak-to-trough real fall of the S&P Composite, computed from Shiller's public monthly real price series (shillerdata.com, ie_data.xls, pulled 2026-10-25, sha256 98a54927…; author decision 2026-10-25): 1 − real price at the monthly trough after the 2000 peak ÷ real price at the 2000 peak, with the peak the highest month of 2000 (August 2000) and the trough the lowest month from the peak through December 2003 (February 2003). Corroborated by Shiller (2005, *Irrational Exuberance*, 2nd ed., Preface, p. xiii): "By the time the S&P 500 reached bottom in March 2003 it had fallen by half in real inflation-corrected terms" [E6] |
| Financing mix w: weight on the JST high-credit path | 0, 0.5, 1 | 0 = equity-financed (JST low-credit path, "virtually no effect"); 1 = credit-financed (JST high-credit path) |

That is 4 × 3 × 3 × 3 = **108 cells**. The credit-loss dimension (0, 5%, 15% of the stock of
AI-related debt) was dropped by author decision 2026-10-26, before the freeze, because no
published estimate maps credit losses to corporate spreads; the corporate-spread channel is now
driven by the drawdown (section 5.3). The equity drawdown is applied over the same quarters as the
capex reversal.

**Weights.**
- Until [outside input] is frozen and run: **equal weights** over cells. Results under equal weights are
  labelled "conditional on the grid, not a probability".
- After [outside input]: each cell receives the [outside input]'s probability mass of the region of its outcome
  space nearest to the cell (boundaries at midpoints between adjacent grid values, on each
  dimension; outer cells take the tails). [An outside probability of a bust] multiplies P to give
  an unconditional probability, reported beside the conditional one.
- If [outside input] does not report a dimension (for example the financing mix), that dimension keeps equal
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

**Run-ups above trend (secondary; added by the author 2026-10-25 before the freeze).** The run-ups
above assume the investment share would have stayed flat without the boom. IT spending trended up
before both booms, so part of each run-up may be normal growth. The secondary measure takes the
boom as the gap above a linear trend fitted on the years before each boom:

- T<sub>90</sub>(t): OLS line through A(t) over 1985Q1–1994Q4, extrapolated forward;
  T<sub>AI</sub>(t): OLS line through A(t) over 2012Q1–2022Q4 (2020 included, as recorded).
- A<sub>90</sub><sup>T</sup> = A(2000Q4) − T<sub>90</sub>(2000Q4);
  A<sub>AI</sub><sup>T</sup> = A(last quarter before the freeze) − T<sub>AI</sub>(same quarter).
- The fall B is unchanged, because the demand shock is the actual fall in spending.
  ρ<sub>2001</sub><sup>T</sup> = B / A<sub>90</sub><sup>T</sup>, which can exceed 1 if spending
  fell below trend.

```math
D^{T} = \rho^{T}_{2001}\,A^{T}_{AI} - B = B\left(\frac{A^{T}_{AI}}{A^{T}_{90}} - 1\right)
```

So D<sup>T</sup> > 0 exactly when the AI boom above its trend exceeds the 1990s boom above its
trend. The windows and the linear form are fixed now. The same import-netting variant is used on
both sides; if the primary BEA input-output variant does not reach back to 1985, variant 3 (end-use
imports) is used for both trends, and this is stated. Reported: D<sup>T</sup> with its band from
section 10 and both trend slopes. It carries no verdict (section 10, secondary measures) and is
shown beside the confirmatory D, with the gap between the two explained.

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
Maggio–Kermani–Majlesi gradient weighted by equity-holding shares from the Fed's Distributional
Financial Accounts (source `fed_dfa`, added 2026-10-26; public domain) [E3]: m = Σ<sub>g</sub>
share<sub>g</sub> m<sub>g</sub> over the DFA wealth groups, with share<sub>g</sub> the group's share
of household corporate equities and mutual fund shares in the last quarter before the freeze. The
gradient (Di Maggio, Kermani & Majlesi 2020, Table III, IV estimates by percentile of
financial wealth; read in NBER WP 24262, p. 33): 0.233 for the 5th–50th percentile, **0.068 for
the 50th–70th (the middle 20%)**, and 0.037, 0.027 and 0.028 for the 70th–90th, 90th–95th and
95th–100th ("about 3 cents for the top 30%"). The DFA groups are by net worth (Bottom 50%, Next
40%, Next 9%, Top 1%), DKM's by financial wealth; each DFA group takes the population-weighted mix
of the DKM groups it spans (Bottom 50%: 0.233; Next 40%: half 0.068, half 0.037; Next 9%: 5/9 at
0.027, 4/9 at 0.028; Top 1%: 0.028). The split of the Next 40% is an assumption; m with the whole
group at 0.068 and at 0.037 is reported beside it.

**Response form (author decision 2026-10-26, replacing that of 2026-10-25).** The headline follows
the source: a one-time response within the year. Di Maggio, Kermani & Majlesi (2020) estimate the
response to a year's capital gain within that year, and their footnote 21 treats a price gain as a
one-time shock. Each quarter's loss lowers spending by m times the loss in total, spread evenly
over four quarters from the quarter of the loss. Sensitivity: a lasting flow, in which each
quarter's loss lowers the annual spending rate by m times the loss, phased in over four quarters,
for as long as wealth stays lower.

### 4.3 Credit channel (JST equity versus debt split)

The extra output loss when a bust is credit-financed is estimated, not assumed, by local
projections on JST R6 (section 9):

```math
\Delta y^{credit}_{h} = w \cdot s \cdot \bigl(\beta^{high}_h - \beta^{low}_h\bigr), \qquad h = 1,\dots,5 \text{ years}
```

β<sub>h</sub><sup>high</sup> and β<sub>h</sub><sup>low</sup> are the paths of real GDP per capita
after high- and low-credit equity bubble episodes, relative to a low-credit peak with no bubble:
β<sup>high</sup> = β<sup>h</sup> + γ<sub>h</sub><sup>eq,Hi</sup> (including the credit main
effect) and β<sup>low</sup> = γ<sub>h</sub><sup>eq,Lo</sup> (section 9; author decision 2026-10-25); w is the grid's financing weight; s scales an
economy-wide JST equity bubble to this bust: s = d / d̄<sub>JST</sub>, with d̄<sub>JST</sub> the
average peak-to-trough real equity fall in the JST episodes (computed by the frozen code). See
section 9 for the design problem in scaling.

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
- i<sup>u</sup><sub>t</sub>: the policy rate path with no lower bound. C is the needed cut,
  **net of the no-shock path** (author decision 2026-10-25): C = C<sub>gross</sub> −
  C<sub>noshock</sub>, with C<sub>noshock</sub> = i<sub>0</sub> − min<sub>t</sub> of the policy rate
  without the shock, because i<sub>0</sub> is not the neutral rate. Gross C and
  C<sub>noshock</sub> are reported.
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
  (λ = 0.85, FRB/US's inertial rule, y_rffintay(3) read from model.xml at the dry run; that rule
  has φ<sub>y</sub> = 1.0).
- **Verdict rule (author decision 2026-10-25):** φ<sub>y</sub> 1.0 with λ 0.85 carries the rules
  family's verdict; the other three variants are reported. This is the "inertial rule" of the
  Federal Reserve Board's page "Policy Rules and How Policymakers Use Them" (last update
  2018-03-08): R<sub>t</sub> = 0.85 R<sub>t−1</sub> + 0.15 [r<sup>LR</sup> + π<sub>t</sub> +
  0.5(π<sub>t</sub> − π*) + (y<sub>t</sub> − y<sup>P</sup><sub>t</sub>)], the balanced-approach rule
  with smoothing. The Monetary Policy Report's balanced-approach rule has no smoothing and is
  written with the unemployment gap, 2(u<sup>LR</sup> − u) (MPR July 2026, Box 4, Table A).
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
  on household equity wealth (drawdown); on the corporate bond spread (driven by the drawdown);
  the JST credit term as an investment add-factor sized so the no-bound GDP path at years 1–5
  matches Δy<sup>credit</sup> by least squares. Variable names are fixed in the config at the dry
  run.
- **The credit impulse is sized once, here** (author decision 2026-10-25): the least-squares fit
  uses the no-bound runs with the primary rule and VAR expectations, and the identical impulse path
  enters the NK model (section 5.4) and every sensitivity run. There is no separate NK sizing.
- **Spread channel (author decision 2026-10-26).** The BBB spread (rbbbp) rises by 1.4 bp per pp
  of equity drawdown, on the cumulative drawdown path: Collin-Dufresne, Goldstein & Martin (2001),
  *Journal of Finance* 56(6), Table III, Panel A (all maturities), BBB column, p. 2188, S&P 500
  return coefficient −0.014 (t = −21.22) in monthly spread changes. Drawdowns of 20%, 40% and
  d<sub>2000</sub> give 28, 56 and 66 bp. No published estimate maps credit losses to spreads, so
  the loss dimension is dropped. Caveats: a monthly regression extrapolated to large drawdowns,
  with VIX and the option smirk held constant, on the S&P 500 rather than household holdings.
- Policy: inertial Taylor rule (dmpintay) primary, Taylor (dmptay) secondary.
- Expectations: VAR-based (FRB/US default) primary; model-consistent as sensitivity.
- No-bound run: rffmin set to −100 (the needed cut C). Bound run: rffmin = i<sub>ELB</sub> (H3).

### 5.4 (c) Small New Keynesian model with an occasionally binding bound [E9]

- Three-equation NK (IS curve, Phillips curve, inertial Taylor rule with the bound), quarterly,
  textbook calibration (Galí 2015, chapter 3 values, written into the config before the freeze:
  β 0.99, σ 1, φ 5, α 1/4, ε 9, θ 3/4, φ<sub>π</sub> 1.5, φ<sub>y</sub> 0.5/4), with
  interest-rate smoothing 0.85 (FRB/US's y_rffintay(3); author decision 2026-10-25; Galí's rule has
  none, and no smoothing is a sensitivity).
- The demand impulse enters the IS curve as an exogenous spending path (share of output): the capex
  and wealth paths plus the credit impulse sized in FRB/US (section 5.3), identical to FRB/US's.
- The corporate spread (the same drawdown-driven path as in FRB/US) enters the IS curve with
  Cúrdia & Woodford's weight π<sub>b</sub> = 0.5 (2010; NBER WP 15289, eqs. 1.15 and 1.22): the real
  rate in the IS curve is i + tp + 0.5·sp − E π′ (author decision 2026-10-26).
- Unemployment from Okun's law with coefficient −0.41 (author decision 2026-10-26): Ball, Leigh &
  Loungani (2017), US gap version, Table 1 (annual, 1948–2011). −0.5, the top of their "−0.4 or
  −0.5", is a sensitivity.
- Newton iteration limit 200 (econpizza's default is 30; author decision 2026-10-26). Runs that
  still do not converge are counted and reported.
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
- Cumulative output gap: Σ<sub>t</sub> (GDP gap in % of potential) over the episode (the spell at
  the bound, as for the 2009–15 benchmark; author decision 2026-10-25), minus the same sum in the
  no-bound run (the cost of the bound) and in total. The sums over the full horizon are reported
  beside them, with no verdict.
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

- Long-run inflation expectations follow short-run surprises with the **endogenous gain-switching
  rule** of Carvalho, Eusepi, Moench & Preston (2023, AEJ: Macroeconomics 15(1): 1–47) [E11; author
  decision 2026-10-25]. The AEJ text was not accessible; the rule and numbers are from their CAMA
  WP 25/2020 (eqs. 12, 14–16; Table 1, p. 16) and CEPR DP13900 v3 (Table 1, p. 17), which agree:
  the gain is 1/k<sub>t</sub>, with k<sub>t</sub> = k<sub>t−1</sub> + 1 (decreasing gain) while the
  belief gap is inside the threshold and k<sub>t</sub> = 1/ḡ (constant gain) when it is outside:

```math
k_t = \begin{cases} k_{t-1} + 1 & \text{if } \left|(1-\gamma)(\Gamma-1)\,\bar\pi_{t-1}\right| \le \bar\theta\,\sigma_\eta \\ 1/\bar g & \text{otherwise} \end{cases}
```

  with posterior means ḡ = 0.145, θ̄ = 0.029, γ = 0.128, Γ = 0.891 and σ<sub>η</sub> =
  (0.084² + 0.359²)<sup>½</sup>. Applied to the gap of long-run expectations from target (π̄ taken
  in their quarterly units), the threshold is 0.45 pp at an annual rate, which matches their text
  (a switch when expectations leave 2–3%). The gain before the start is ḡ. In FRB/US the long-run
  expectations variable (ptr) is made adaptive with this gain; in the NK model, the same rule
  replaces rational long-run expectations. Constant gains of 0.02 and 0.145 are sensitivities.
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

**Bubble episodes.** As defined in Jordà, Schularick & Taylor (2015), "Leveraged bubbles",
*Journal of Monetary Economics* 76(S): S1–S20 (NBER WP 21486; pages of the WP), checked against the
paper before the freeze, for equity and house prices alike (JST pp. 9–10): log real prices more
than one country-specific standard deviation above a country-specific Hodrick–Prescott trend
(λ = 100, annual); a run of such years is an episode; it is a bubble if, from some year t of the
episode, p<sub>t+3</sub> − p<sub>t</sub> < −0.15 log points. A peak carries a bubble if a bubble
episode overlaps the expansion before it (JST p. 13). High credit (δ = 1): bank loans/GDP grew
faster per year over the expansion before the peak than the country's mean over its expansions
(JST pp. 17, 21; the measure as in JST 2013). Written into the config and applied by code to R6
without looking at outcomes.

**Specification.** JST's preferred equation (5), pp. 23–24. Units: business-cycle peaks dated by
Bry–Boschan on annual real GDP per capita (JST p. 13); 18 countries (R6; JST used 17), annual,
1870–2020, with JST's windows around the world wars excluded: rows lie inside 1870–1909, 1920–1935
or 1948–2020 (JST p. 21). For each peak t in country i and h = 1, …, 5:

```math
y_{i,t+h} - y_{i,t} = \mu^h_i + \beta^h\,\delta_{i,t} + \sum_{a \in \{eq,\,hp\}}\left(\gamma^{a,Hi}_h\, d^a_{i,t}\,\delta_{i,t} + \gamma^{a,Lo}_h\, d^a_{i,t}(1-\delta_{i,t})\right) + \sum_{\ell=0}^{2}\Gamma^h_\ell\, x_{i,t-\ell} + e_{i,t+h}
```

y is 100 × log real GDP per capita; μ<sub>i</sub> country effects; d<sup>eq</sup>, d<sup>hp</sup>
equity and housing bubble dummies (the base is a peak with no bubble); x holds JST's controls:
real GDP per capita growth, real investment per capita growth, CPI inflation, short rate, long
rate and current account/GDP, at the peak and one lag (JST), plus the augmentation lag ℓ = 2.
JST's financial-recession interaction (their equation 6) is a robustness check in their paper and
is not used. β<sub>h</sub><sup>high</sup> and β<sub>h</sub><sup>low</sup> of section 4.3 are
β<sup>h</sup> + γ<sub>h</sub><sup>eq,Hi</sup> and γ<sub>h</sub><sup>eq,Lo</sup>: the high path
includes the credit main effect (author decision 2026-10-25).

**Inference (ES, dynamic responses).**
- Lag-augmented local projections (Montiel Olea–Plagborg-Møller 2021): JST's controls at the
  peak and one lag plus one extra lag of every control, so heteroskedasticity-robust SEs are valid
  with persistent data.
- Primary SEs: clustered by country (18 clusters), with wild cluster bootstrap p-values and
  intervals (ES: few clusters), because peaks in one country share its history. Check: clustered
  by peak year (common world cycles); Driscoll–Kraay on the full country-year panel version of the
  same projection (pyfixest `vcov="DK"`), reported beside it.
- Country effects (JST use them) carry Nickell-type bias with few peaks per country; stated.
- The R reference (fixest) reproduces both contrasts as linear combinations of its estimates, with
  SEs from its full clustered covariance (ES rule R6; tests/crosscheck).
- Secondary test, outside the H1–H4 family (author decision 2026-10-25): the contrast
  (β<sup>5</sup> + γ<sub>5</sub><sup>eq,Hi</sup>) − γ<sub>5</sub><sup>eq,Lo</sup> = 0, two-sided, with
  its SE from the full country-clustered covariance and a restricted wild cluster bootstrap that
  imposes the null on this linear combination. γ<sub>5</sub><sup>eq,Hi</sup> −
  γ<sub>5</sub><sup>eq,Lo</sup> is reported beside it (no test in the family). Both are compared
  with JST's published year-5 equity coefficients: −3.60 (high) and −1.26 (low) without controls
  (their Table 5, γ contrast −2.34), −3.69 and −2.37 with controls (Table 6, γ contrast −1.32). The
  −3.6 pp quoted earlier is the high-credit coefficient against no bubble, not the contrast
  (checked before the freeze).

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
weights). For H1, H3 and H4, the share of draws on each side of zero is reported as a description,
not as a p-value.

**Multiple testing [E12, decided: alternative].** H1–H4 are calculations on measured inputs and
models, not tests on sampled data, so their tail shares are not p-values and Holm does not apply to
them. Their protection against false findings is that the bands, minimum sizes Δ, the H2
thresholds (0.8) and the all-models agreement rule are fixed now and cannot change after the data
are seen. The only frequentist test in the paper is the JST local projection of section 9 (one
pre-specified contrast at 5%); any further sampling test added before the freeze joins a Holm
family with it. Secondary measures (structures, run-ups above trend, total
impulse, rule variants, tools) carry no verdict.

## 11. Dry run and simulation checks (before the freeze)

All on simulated or placeholder inputs. Pass criteria are fixed now.

1. **Local projections.** Simulated JST-shaped panels (18 countries, 140 years, persistent and
   unit-root regressors, cross-country correlation 0 and 0.5, peaks and episodes at JST-like
   frequencies) with known β<sub>h</sub> paths, including a known contrast
   (β<sup>h</sup> + γ<sub>h</sub><sup>eq,Hi</sup>) − γ<sub>h</sub><sup>eq,Lo</sup> of 0 and of −3 pp at
   h = 5. Pass: bias within simulation error; 90% wild-cluster-bootstrap intervals cover in
   85–95% of 500 replications at every h; size of the h = 5 difference test 3–8%. **Result: FAILED**
   (one coverage figure of 60 is 84.6%; section 12). The criterion and the method are kept (author
   decision 2026-10-26).
2. **Episode coding.** On a synthetic price series with planted episodes, the code finds exactly the
   planted peaks.
3. **Import netting.** Synthetic use and import tables with known import shares: recovered
   exactly (tolerance 1e-10); the HS and end-use variants recover a known μ on synthetic trade.
4. **H1 arithmetic.** D, ρ<sub>2001</sub> and the total impulse on synthetic series with known
   answers.
5. **FRB/US.** Baseline reproduced without shocks (max deviation below 1e-6, as in the DT smoke
   test). With a unit placeholder demand shock: the policy rate never falls below rffmin; with
   rffmin = −100 the response to +shock and −shock, at one tenth of the unit shock, is symmetric
   within 1% (author decision 2026-10-25; the asymmetry at the unit shock is reported as a property
   of the model, which is nonlinear in logs); the bound run differs
   from the no-bound run only when the bound binds. Responses to unit shocks are model properties,
   logged in the dry-run README as seen.
6. **NK model.** Without the bound, the econpizza solution matches the analytical linear solution
   (max error 1e-6); with the bound, econpizza and pydsge agree on the duration at the bound and
   the gap within one quarter and 5% on a textbook natural-rate shock.
7. **Rules and grid.** Rule code reproduces hand-computed paths; the weighting code returns weights
   summing to one for synthetic [outside input] output, and changing [outside input] probabilities moves no
   conditional result.
8. **Monte Carlo.** The band code recovers known quantiles of a planted distribution.

Estimator tests go in tests/estimators; Python–R cross-checks in tests/crosscheck ([internal rules]).

## 12. Precision and run time

- The JST local projection's minimum detectable contrast at h = 5 (80% power, 5%
  two-sided) comes from dry-run check 1 and is added here.
  **From the dry run (re-run 2026-10-26 after the author decisions, primary contrast
  (β<sup>5</sup> + γ<sub>5</sub><sup>eq,Hi</sup>) − γ<sub>5</sub><sup>eq,Lo</sup>):** about
  **4.4 pp** (4.3–4.6 across the four designs), which is 2.80 × the simulation SD of the estimate,
  1.5–1.6 pp. Mean clustered SE 1.4–1.5 pp; about 168 peaks at h = 5. Power against −3 pp: 45%.
  The MDE is above JST's published γ contrasts (−2.34, −1.32), so a null result is the likely
  outcome of the test and says little. Size: 4.8–5.0%. Coverage of the 90% wild-bootstrap
  intervals: 84.6–92.0%; one of the 60 figures (the contrast at h = 1, correlation 0, planted
  −3 pp) is below the 85% criterion, so **check 1 is FAILED**, as reported; the criterion and the
  method are kept (author decision 2026-10-26). A diagnostic, which changes neither the verdict nor
  the method, reran that cell with 2,000 fresh replications: coverage 89.5% (simulation SE 0.7
  points) (room_to_cut/analysis/dryrun/README.md). The first dry run's MDE for γHi −
  γLo was 5.3 pp.
- H1: the width of the band reflects measurement disagreement only; the dry run cannot predict it.
  Stated in advance: if the import variants disagree by more than 2Δ<sub>1</sub>, H1 cannot reach
  "no difference of practical size".
- Run time. The plan's estimate was 324 cells (108 since 2026-10-26) × 200 draws × about 8
  configurations, about 520,000
  FRB/US solves, at 0.2 s each about 29 core-hours; the plan assumed 16 cores, and [the internal rule]
  allows at most 12 (corrected; author decision 2026-10-25). If the
  dry run measures more than 4 hours, draws fall to 100 before the freeze (recorded here), never
  after.
  **From the dry run (re-run 2026-10-26 after the author decisions), 108 cells, on 12 cores ([the
  internal] limit), pinned:** the runner and the dry run pin themselves to the measured core set
  (the ten fast cores of the build machine plus two slow ones; config `mc.cpu_set`) with one thread
  per worker (author decision 2026-10-26).
  - FRB/US: 11 runs per (cell, draw), 2.1 core-seconds per (cell, draw), 12.7 core-hours at 200
    draws;
  - NK: 1.5 core-seconds per (cell, draw) with the iteration limit at 200, 9.1 core-hours;
  - rules: under a minute;
  - sensitivity runs on point inputs: 0.4 core-hours.

  Projected total: about **1.9 hours** of wall time on 12 cores, under 4 hours, so the draws stay
  at **200** (author decision 2026-10-26). The earlier projections (3.1 hours in the first dry run,
  3.9 hours on 2026-10-25) were for 324 cells.

## 13. Revisit plan (RP)

- **Triggers (scheduled releases only):** the BEA annual update (late September) with the
  following third estimate; the Fed Z.1 of the same quarter; Census construction annual revisions
  (July) fold into the next BEA trigger. FOMC meetings, HLW releases and Census monthly data are
  not separate triggers; the update uses the latest values at each trigger.
- **L = 3 looks [E13]:** after the 2027, 2028 and 2029 BEA annual updates (about 2027-09/10,
  2028-09/10, 2029-09/10). The JST test at each look runs at α/3, and the
  model-based verdicts are recomputed with the frozen bands and thresholds; a fourth look is a logged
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
| JST (2015) | GDP per capita at 5 years, equity bubble vs none, high / low credit | −3.60 / −1.26 pp (Table 5); −3.69 / −2.37 pp (Table 6, controls) | γ<sub>5</sub><sup>eq,Hi</sup>, γ<sub>5</sub><sup>eq,Lo</sup> | | |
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
| Distributional Financial Accounts (`fed_dfa`) | Di Maggio sensitivity; layout read 2026-10-26, values after the freeze | public domain (Board website terms, checked 2026-10-26) | none |
| Michigan, Cleveland Fed, SPF (6e, 6, 6f) | not used for verdicts; described only | Michigan and SPF: ask; Cleveland CC BY-SA | none |
| Wu–Xia (6b) | not downloaded; published trough only | no licence | none |
| Shiller, US stock market data (ie_data.xls) | d<sub>2000</sub> only (section 3; author decision 2026-10-25), pulled 2026-10-25 by `roomtocut.ingest.room_to_cut` | none stated: ask ([internal permissions file]) | none |
| Ken French, CRSP (7, 7b) | not used | ask / licensed | WRDS not pursued |

## 16. Reporting

- Every estimate listed here goes to room_to_cut/analysis/findings.yaml, whatever it
  shows, with its band, the cell weights used and the model.
- Results conditional on each cell are published in full (108 rows per model), so a reader can
  apply other weights.
- A smaller shock, a bound that does not bind and a short trap get the same prominence as their
  opposites ([internal rule]).
- Exploratory analyses (for example PSY bubble dating, a HANK model, private-credit data) are
  reported in their own section.

## 17. Out of scope

[The probability of a bust]; the stagflation and debt-crisis routes as forecasts (they
enter only as H4 constraints); pandemics and AI-enabled hacking; non-US effects.

## Appendix: decisions by the author (2026-10-25)

All as proposed except E12, decided as the alternative.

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
