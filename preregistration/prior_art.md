# The paper prior art: liquidity traps, AI-bust shock size, policy room

Research note, 2026-10-25, for the paper ("Room to Cut?", [internal file]). Each reference
was checked on 2026-10-25 against a primary page (journal, NBER, Fed, Brookings, RePEc,
Crossref). Most checks used the abstract; a page or table is given where a number came from the
full text.

- [unverified]: not confirmed on a primary page.
- [secondary]: seen only in press coverage.

No macro or market data series were downloaded or analysed, because the paper's preregistration is
not written yet. Only numbers published in the papers are used. Each section ends with **What
the paper compares**: the estimate of ours to set against the literature, so the paper can say
where it agrees or differs.

## 1. Liquidity-trap and lower-bound theory

- **Krugman, P. R. (1998).** "It's Baaack: Japan's Slump and the Return of the Liquidity Trap."
  *BPEA* 29(2): 137–206.
  [RePEc](https://ideas.repec.org/a/bin/bpeajo/v29y1998i1998-2p137-206.html).
  - DOI 10.2307/2534694 [verified 2026-10-29: metadata] (OpenAlex: BPEA 1998 no. 2, first page 137).
  - Argument: when the natural real rate is negative, a credible promise of future inflation is
    the way out.
  - "4% inflation for 15 years" is in the paper: "how about 4 percent inflation for fifteen years?"
    [verified 2026-10-29: full text] (Brookings PDF of the BPEA article).
- **Eggertsson, G. B. & Woodford, M. (2003).** "The Zero Bound on Interest Rates and Optimal
  Monetary Policy." *BPEA* 34(1): 139–235.
  [RePEc](https://ideas.repec.org/a/bin/bpeajo/v34y2003i2003-1p139-235.html).
  - Asset purchases do nothing if expected policy is purely forward-looking.
  - A credible history-dependent commitment (a price-level target) greatly reduces the cost of
    the bound.
  - The results are qualitative.
- **Summers, L. H. (2014).** "U.S. Economic Prospects: Secular Stagnation, Hysteresis, and the
  Zero Lower Bound." *Business Economics* 49(2): 65–73.
  [doi:10.1057/be.2014.13](https://doi.org/10.1057/be.2014.13).
  - Qualitative: a chronically low natural rate makes the bound bind often, and fiscal policy is
    the remedy.
  - Quantified by **Eggertsson, Mehrotra & Robbins (2019)**, *AEJ: Macro* 11(1): 1–48,
    [doi:10.1257/mac.20170367](https://doi.org/10.1257/mac.20170367): the US natural rate is
    −1.5% to −2%.
- **Christiano, Eichenbaum & Rebelo (2011).** "When Is the Government Spending Multiplier Large?"
  *JPE* 119(1): 78–121. [doi:10.1086/659312](https://doi.org/10.1086/659312). Multipliers, from
  the full text:
  - simple model away from the bound: 1.05 (p. 87);
  - simple model at the bound: 3.7 (p. 93);
  - medium-scale DSGE with 12 quarters at a fixed rate: about 2.3 at the peak (p. 80).

**What the paper compares:** our implied natural-rate path against the −1.5% to −2% from
Eggertsson, Mehrotra & Robbins, and the multiplier at the bound in our NK/OccBin model against
2.3–3.7.

## 2. How often and how long the bound binds; the cut needed

- **Kiley, M. T. & Roberts, J. M. (2017).** "Monetary Policy in a Low Interest Rate World." *BPEA*
  48(1): 317–396. FEDS 2017-080:
  [doi:10.17016/FEDS.2017.080](https://doi.org/10.17016/FEDS.2017.080).
  - Rates "could hit zero as much as 40 percent of the time", about twice earlier estimates
    ([summary](https://www.brookings.edu/articles/monetary-policy-in-a-low-interest-rate-world/)).
  - Split by model and by steady-state nominal rate (FEDS 2017-080, Tables 2–3): at a 3% steady-state
    nominal rate the ELB binds 17.4% (DSGE) and 31.7% (FRB/US) of the time under the estimated rule,
    32.6% and 38.3% under a simple Taylor rule; at 5%, 3.2% and 5.1% (estimated) and 12.9% and 10.0%
    (simple). The tables vary the steady-state nominal rate, not r* as such
    [verified 2026-10-29: full text].
- **Reifschneider, D. (2016).** "Gauging the Ability of the FOMC to Respond to Future
  Recessions." FEDS 2016-068,
  [doi:10.17016/FEDS.2016.068](https://doi.org/10.17016/FEDS.2016.068). From p. 1:
  - the average cut over the past nine recessions was "about 5½ percentage points";
  - the room is about 3 points with a longer-run rate near 3%;
  - in FRB/US, QE plus forward guidance largely close the gap.
- **Bernanke, B. S. (2020).** "The New Tools of Monetary Policy." *AER* 110(4): 943–83.
  [doi:10.1257/aer.110.4.943](https://doi.org/10.1257/aer.110.4.943).
  - With a nominal neutral rate of 2–3%, QE and forward guidance add "roughly 3 percentage points
    of policy space".
- **Chung, H., Gagnon, E., Nakata, T., Paustian, M., Schlusche, B., Trevino, J., Vilán, D. &
  Zheng, W. (2019).** "Monetary Policy Options at the Effective Lower Bound." FEDS 2019-003,
  [doi:10.17016/FEDS.2019.003](https://doi.org/10.17016/FEDS.2019.003). (The brief's author list
  was wrong; this one is from the Fed page.)
  - The probability of hitting the bound within a decade is "roughly 20 to 50 percent".
  - The existing tools speed recovery modestly but barely limit the first rise in unemployment.
- **Bernanke, Kiley & Roberts (2019).** "Monetary Policy Strategies for a Low-Rate Environment."
  *AEA P&P* 109: 421–26. [doi:10.1257/pandp.20191082](https://doi.org/10.1257/pandp.20191082).
  - Lower-for-longer rules work best, even with limited credibility.
- **Wu, J. C. & Xia, F. D. (2016).** "Measuring the Macroeconomic Impact of Monetary Policy at
  the Zero Lower Bound." *JMCB* 48(2–3): 253–291.
  [doi:10.1111/jmcb.12300](https://doi.org/10.1111/jmcb.12300).
  - The shadow rate reaches about −2.8% in Oct 2014 (NBER w20117).
  - The often-quoted −3% trough is from the updated Atlanta Fed series [not verified: the Atlanta Fed
    Wu–Xia page shows only the latest value in text; the series file was not read].
- **Holston, Laubach & Williams (2017).** "Measuring the Natural Rate of Interest: International
  Trends and Determinants." *JIE* 108(S1): S59–S75.
  [doi:10.1016/j.jinteco.2017.01.004](https://doi.org/10.1016/j.jinteco.2017.01.004).
  - r* fell substantially, together, across advanced economies.
  - FRBNY Staff Report 1063 (2023): "no evidence that the era of historically low natural rates
    has ended."
  - The current published US value: [not verified: the NY Fed r* page shows it only in a chart
    image and spreadsheets, which were not read].
- Method: **Guerrieri & Iacoviello (2015).** "OccBin." *JME* 70: 22–38.
  [doi:10.1016/j.jmoneco.2014.08.005](https://doi.org/10.1016/j.jmoneco.2014.08.005).

The room H2 compares against the needed cut:

```math
\text{room} = i_{\text{now}} - i_{\text{ELB}} + \Delta_{\text{tools}}, \qquad \Delta_{\text{tools}} \approx 3\ \text{pp}
```

With i<sub>now</sub> = 4.00, conventional room is about 4 points against a historical average cut
of 5½. Counting the new tools, total room is about 7 points.

**What the paper compares:** the H2 probability, conditional on a bust, against Chung et al.'s
unconditional 20–50% per decade; the needed cut against 5½ points; H3 duration against 2009–15
and the Kiley–Roberts simulations.

## 3. Bubbles and crashes

- **Jordà, Schularick & Taylor (2015).** "Leveraged Bubbles." *JME* 76(S): S1–S20.
  [doi:10.1016/j.jmoneco.2015.08.005](https://doi.org/10.1016/j.jmoneco.2015.08.005).
  - Sample: 17 countries over 140 years. Figures from NBER WP Table 5 (journal table numbers
    [not verified: JME full text paywalled]).
  - An equity bubble with low credit growth has "virtually no effect" on the recession path.
  - With high credit, GDP per capita is about 3.6 pp lower after five years.
  - Credit-fuelled housing bubbles do more than twice the damage.
- **Mian & Sufi.**
  - Mian & Sufi (2010), *IMF Economic Review* 58(1): 74–117,
    [doi:10.1057/imfer.2010.2](https://doi.org/10.1057/imfer.2010.2).
  - Mian, Rao & Sufi (2013), "Household Balance Sheets, Consumption, and the Economic Slump," *QJE*
    128(4): 1687–1726, [doi:10.1093/qje/qjt020](https://doi.org/10.1093/qje/qjt020): the MPC out
    of housing wealth is 5–7 cents, higher where households are more levered.
- **Greenwood, Shleifer & You (2019).** "Bubbles for Fama." *JFE* 131(1): 20–43.
  [doi:10.1016/j.jfineco.2018.09.002](https://doi.org/10.1016/j.jfineco.2018.09.002). A crash is a
  40% drawdown within two years. From NBER w23191 (JFE figures
  [not verified: JFE full text paywalled]):
  - the probability of a crash is 20% after a 50% two-year industry run-up, 53% after 100%, and
    about 80% after 150%;
  - the unconditional probability is 14%;
  - run-ups do not predict low mean returns.
- **Phillips, Shi & Yu (2015).** "Testing for Multiple Bubbles." *IER* 56(4): 1043–1078.
  [doi:10.1111/iere.12132](https://doi.org/10.1111/iere.12132).
  - Introduces GSADF date-stamping; it finds the known S&P 500 episodes, 1871–2010.
- **Pástor & Veronesi (2009).** "Technological Revolutions and Stock Prices." *AER* 99(4):
  1451–1483. [doi:10.1257/aer.99.4.1451](https://doi.org/10.1257/aer.99.4.1451).
  - Rational bubble-like price paths arise as technology risk turns systematic; evidence from
    railroads and the Internet.
  - Companion paper, Pástor & Veronesi (2006), "Was There a Nasdaq Bubble in the Late 1990s?"
    *JFE* 81(1): 61–100.
- **Brunnermeier & Oehmke (2013).** "Bubbles, Financial Crises, and Systemic Risk." *Handbook of
  the Economics of Finance* Vol. 2: 1221–1288.
  [doi:10.1016/B978-0-44-459406-8.00018-4](https://doi.org/10.1016/B978-0-44-459406-8.00018-4).
  - A survey with no headline number; the volume part (2B) is [not verified: Crossref and OpenAlex
    give pages 1221–1288 and ISBN 9780444594068 but no volume or part].

**What the paper compares:** our local-projection paths after equity- versus credit-financed
busts against the JST paths (about 0 vs −3.6 pp at five years); [a comparison that belongs to another study by the
author].

## 4. Wealth effects

- **Chodorow-Reich, Nenov & Simsek (2021).** "Stock Market Wealth and the Real Economy: A Local
  Labor Market Approach." *AER* 111(5): 1613–1657.
  [doi:10.1257/aer.20200208](https://doi.org/10.1257/aer.20200208).
  - The MPC out of stock wealth is **3.2 cents per dollar per year** (the 2019 WP said 2.8).
- **Di Maggio, Kermani & Majlesi (2020).** "Stock Market Returns and Consumption." *J. Finance*
  75(6): 3175–3219. [doi:10.1111/jofi.12968](https://doi.org/10.1111/jofi.12968).
  - MPC out of unrealised gains: about 23% for the bottom half of wealth, about 3% for the top
    30%.
  - Dividends are spent much more than gains.
- **Case, Quigley & Shiller (2005).** "Comparing Wealth Effects: The Stock Market versus the
  Housing Market." *B.E. Journal of Macroeconomics (Topics)* 5(1).
  [doi:10.2202/1534-6013.1235](https://doi.org/10.2202/1534-6013.1235).
  - Stock-wealth elasticity is at most about 0.02 and often insignificant; housing is 0.05–0.17.
  - 2013 update: *Critical Finance Review* 2(1): 101–128.
- **Poterba (2000).** "Stock Market Wealth and Consumption." *JEP* 14(2): 99–118.
  [doi:10.1257/jep.14.2.99](https://doi.org/10.1257/jep.14.2.99).
  - "One to two cents" per dollar; the often-cited 3–7 cents is not his.
- **Lettau & Ludvigson (2004).** *AER* 94(1): 276–299.
  - Transitory wealth shocks barely move consumption.

The H1 wealth channel, with ΔW the fall in market value and m the MPC:

```math
\Delta C_{\text{wealth}} = m \cdot \Delta W, \qquad m \in [0.01,\ 0.05],\ \text{central } 0.032
```

**What the paper compares:** the wealth-channel loss at 3.2 cents, with 1–2 cents as the low
case. AI equity is held mainly at the top of the wealth distribution, so the Di Maggio et al.
gradient favours the low end.

## 5. The 2000–02 IT bust and earlier investment booms

- **Doms, M. (2004).** "The Boom and Bust in Information Technology Investment." *FRBSF Economic
  Review* 2004: 19–34. [PDF](https://www.frbsf.org/wp-content/uploads/er19-34bk.pdf). From the
  full text:
  - in 2001, nominal IT investment fell almost 17% and real IT investment 10.7%;
  - the fall took 0.4 pp off GDP growth, after IT added about ¾ pp a year in 1998–2000;
  - the cause was over-optimism in telecom and dot-coms.
- **Kliesen, K. L. (2003).** "The 2001 Recession: How Was It Different and What Developments May
  Have Caused It?" *FRB St. Louis Review* 85(5): 23–38.
  [Fed in Print](https://fedinprint.org/item/fedlrv/25732).
  - One of the smallest output declines on record.
  - Forecasters missed the drop in business investment.
- **Fed response.** Eleven cuts in 2001 took the target from 6.50% to 1.75%, reaching 1.00% by June
  2003, 5½ points in all
  ([Fed archive](https://www.federalreserve.gov/monetarypolicy/openmarket_archive.htm)).
- **Why the bust was mild.**
  - No verified Fed or NBER paper quantifies the role of equity financing; JST (Section 3) is
    the nearest evidence.
  - IMF chief economist Gourinchas said the AI boom "is not financed by debt"
    ([briefing, 14 Oct 2025](https://www.imf.org/en/News/Articles/2025/10/14/tr-10-14-25-press-briefing-transcript-world-economic-outlook-annual-meetings-2025)).
  - The BIS (2026) and [internal note] report growing debt and
    private-credit financing.
- **Booms historically.**
  - Odlyzko, A., "Collective Hallucinations and Inefficient Markets: The British Railway Mania of
    the 1840s," unpublished, 15 Jan 2010
    ([PDF](https://www-users.cse.umn.edu/~odlyzko/doc/hallucinations.pdf)): railway investment
    was 7.3% of GDP in 1847.
  - Couper, Hejkal & Wolman (2003), "Boom and Bust in Telecommunications," *FRB Richmond Economic
    Quarterly* 89(4): 1–24
    ([page](https://www.richmondfed.org/publications/research/economic_quarterly/2003/fall/couperhejkalwolman)):
    the 1997–2000 boom rested on forecasts that proved badly wrong.
  - Gordon and Field on railway overbuild: [not verified: no specific work is cited, so there is
    nothing to look up].

**What the paper compares:** our 2000–02 benchmark against Doms's −0.4 pp of GDP growth, a
contribution to growth rather than the roughly 1 pp level fall in the research note; railways
(7.3% of GDP) and telecom as outer references.

## 6. Current estimates of AI capex in the macroeconomy

- **Wachter & Wachter (2026).** "What Investment Data Implies about the AI Transition." NBER WP
  35290. [NBER](https://www.nber.org/papers/w35290).
  - About $413bn of 2025 capex at five firms, roughly double forecast for 2026.
  - AI infrastructure is put at 2.5% of GDP in 2026. These are worldwide totals, so the US share
    is overstated (costs_financing.md).
- **Allen, Soto & Thieu (2026).** "The AI Buildout and the Economy: Publicly Available Data to
  Assess AI's Impact." FEDS Notes, 17 Jul 2026.
  [Fed in Print](https://fedinprint.org/item/fedgfn/103558). Numbers [secondary] (Axios):
  - AI investment's contribution to growth was about 1.18 pp gross and 0.73 pp net of computer
    imports in 2026Q1;
  - it was 0.75 pp gross and 0.14 pp net in 2025Q4.
- **Rubinton & Patro (2026).** "Tracking AI's Contribution to GDP Growth." St. Louis Fed, 12 Jan
  2026. [page](https://www.stlouisfed.org/on-the-economy/2026/jan/tracking-ai-contribution-gdp-growth).
  - AI categories, data-centre structures included, added 0.97 pp to growth in 2025Q1–Q3, gross
    of imports.
  - The comparable figure for 2000 is 0.81 pp.
- **Furman, J.** (X post, Sep 2025, [secondary] via
  [Fortune](https://fortune.com/2025/10/07/data-centers-gdp-growth-zero-first-half-2025-jason-furman-harvard-economist)):
  - information-processing investment was about 92% of H1 2025 growth;
  - the figure is gross of imports, and he cautions that half might have been made up otherwise.
- **IMF WEO Oct 2025** [secondary]: AI investment rose by under 0.4% of US GDP since 2022, against
  1.2% in 1995–2000.
- **Bank of England FPC Record, Oct 2025**
  ([page](https://www.bankofengland.co.uk/financial-policy-committee-record/2025/october-2025)):
  AI-focused valuations "appear stretched"; correction risk "has increased".
- **BIS Annual Economic Report 2026** [content secondary]: the top five hyperscalers spend more
  than their free cash flow, with the gap financed by debt and private credit.
- **Krugman's 2.4–3.2% of GDP: source [not verified: no source located; bibliographic APIs do not
  index blog posts and web search was unavailable].**
  - It is not in his 6 or 11 Oct 2026 posts.
  - It matches Wachter & Wachter's worldwide 2.5% for 2026, or a figure derived from Van
    Nieuwerburgh's "over $10tn to 2032" (not checked).

**What the paper compares:** our import-netted, US-produced AI investment share against
Allen–Soto–Thieu (net/gross ≈ 0.2–0.6), the St. Louis Fed's 0.97 pp, the IMF's +0.4% of GDP and
Wachter & Wachter's 2.5%.

## 7. Fiscal policy at the bound and fiscal space

- **Ramey (2019).** "Ten Years after the Financial Crisis: What Have We Learned from the
  Renaissance in Fiscal Research?" *JEP* 33(2): 89–114.
  [doi:10.1257/jep.33.2.89](https://doi.org/10.1257/jep.33.2.89).
  - Spending multipliers are mostly 0.6–1.
  - Ramey & Zubairy (2018), *JPE* 126(2): 850–901,
    [doi:10.1086/696277](https://doi.org/10.1086/696277): at the bound the evidence is "more
    mixed", up to 1.5 in a few specifications.
- **Blanchard (2019).** "Public Debt and Low Interest Rates." *AER* 109(4): 1197–1229.
  [doi:10.1257/aer.109.4.1197](https://doi.org/10.1257/aer.109.4.1197).
  - If r < g, debt can be rolled over at little fiscal cost. With b the debt ratio and s the
    primary surplus:

```math
b_{t+1} - b_t = \frac{r - g}{1 + g}\, b_t - s_{t+1}
```

- **Term premia.**
  - Adrian, Crump & Moench (2013), *JFE* 110(1): 110–138,
    [doi:10.1016/j.jfineco.2013.04.009](https://doi.org/10.1016/j.jfineco.2013.04.009).
  - Kim & Wright (2005), FEDS 2005-33,
    [doi:10.17016/FEDS.2005.33](https://doi.org/10.17016/FEDS.2005.33).
- **Laubach (2009).** *JEEA* 7(4): 858–885,
  [doi:10.1162/JEEA.2009.7.4.858](https://doi.org/10.1162/JEEA.2009.7.4.858).
  - Long forward rates rise 3–4 bp per 1 pp of projected debt/GDP.
- **Debt crises and reserve currencies.**
  - De Grauwe (2012), *Australian Economic Review* 45(3): 255–268,
    [doi:10.1111/j.1467-8462.2012.00691.x](https://doi.org/10.1111/j.1467-8462.2012.00691.x):
    self-fulfilling crises hit countries that borrow in a currency they do not control.
  - Corsetti & Dedola (2016), "The Mystery of the Printing Press," *JEEA* 14(6): 1329–1371,
    [doi:10.1111/jeea.12184](https://doi.org/10.1111/jeea.12184): central-bank backstops rule out
    non-fundamental default only.
  - Krishnamurthy & Vissing-Jorgensen (2012), *JPE* 120(2): 233–267,
    [doi:10.1086/666526](https://doi.org/10.1086/666526): the Treasury convenience yield averaged
    73 bp, 1926–2008.
  - Jiang, Lustig, Van Nieuwerburgh & Xiaolan (2024), "The U.S. Public Debt Valuation Puzzle,"
    *Econometrica* 92(4): 1309–1347, [doi:10.3982/ECTA20497](https://doi.org/10.3982/ECTA20497).
  - Mian, Straub & Sufi (2022), "A Goldilocks Theory of Fiscal Deficits," NBER
    [w29707](https://www.nber.org/papers/w29707) (*AER* 115(12): 4253–4291, 2025, doi 10.1257/aer.20220308
    [verified 2026-10-29: metadata]).

**What the paper compares:** fiscal-offset multipliers spanning Ramey–Zubairy (≤1.5) to Christiano
et al. (2.3–3.7). H4 debt stress is a term-premium shock in basis points, set against Laubach's
3–4 bp per point of debt and the 73 bp convenience yield.

## 8. Inflation-expectations anchoring

- **University of Michigan Surveys of Consumers**, 5–10-year expected inflation
  ([sca.isr.umich.edu](https://sca.isr.umich.edu)). Table name [not verified: sca.isr.umich.edu did
  not resolve (DNS failure) on 2026-10-29].
- **Reis (2022).** "Losing the Inflation Anchor." *BPEA* Fall 2021: 307–379.
  [doi:10.1353/eca.2022.0004](https://doi.org/10.1353/eca.2022.0004).
  - Also BIS WP 1060 ([page](https://www.bis.org/publ/work1060.htm)): central banks let inflation
    rise by misreading shocks and leaning on credibility.
- **Bernanke & Blanchard (2025).** "What Caused the U.S. Pandemic-Era Inflation?" *AEJ: Macro*
  17(3): 1–35. [doi:10.1257/mac.20230195](https://doi.org/10.1257/mac.20230195).
  - Mostly price shocks; labour-market tightness had a smaller but more persistent effect.
  - "Expectations stayed anchored" is not in the abstract (the word "anchored" does not appear)
    [verified 2026-10-29: abstract]; whether the body says it was not checked.
- **Carvalho, Eusepi, Moench & Preston (2023).** "Anchored Inflation Expectations." *AEJ: Macro*
  15(1): 1–47. [doi:10.1257/mac.20200080](https://doi.org/10.1257/mac.20200080).
  - Long-run expectations follow short-run surprises when unanchored; the model dates such
    episodes.

**What the paper compares:** an H4 unanchoring scenario parameterised as in Carvalho et al.,
checked against the Bernanke–Blanchard decomposition, so "less anchored" is calibrated to an
observed episode.

## Implications for the design

1. **Net out imports in the primary H1 measure.** Net AI investment is about 0.2–0.6 of gross
   [secondary]. Gross figures (Furman, Krugman's 2.4–3.2%) are not comparable with the 2000–02
   benchmark.
2. **Make the equity-versus-debt split central.** In JST, low-credit equity busts barely move
   output, so the split is the core of H1, not a robustness check. The debt share of AI
   financing is a key input [tested elsewhere].
3. **H2 benchmarks.** Use Reifschneider's 5½-point average over nine recessions as well as 2001.
   Report room with and without Bernanke's ≈3 points from new tools.
4. **Fix the wealth MPC at preregistration.** Central value 3.2 cents, low case 1–2 cents; not
   Di Maggio et al.'s 23 cents.
5. **Choose the form of the 2000–02 benchmark.** Doms gives 0.4 pp of growth; the research note
   gives about a 1 pp fall in the level. The preregistration must name one.
