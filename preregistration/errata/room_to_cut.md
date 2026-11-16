# Errata: The paper's preregistration (`preregistration/room_to_cut.md`)

Frozen text: tag `prereg-v1`, commit `a3a49f6`, frozen 2026-10-26, re-tagged `prereg-v2`
(commit `98d2863`, real-data loaders; the file unchanged); sha256 of the internal original at both tags
`ffd1206abd0e2f0015801c35e7e696e329df1259e37f9714249b0d6978ec588b`
([internal decision log];
[internal file]).
The frozen file is not edited, and neither are the two background notes it names as sources,
preregistration/prior_art.md (PA; "Citations as in PA", section 14) and
[internal note] (DT; "All from DT", section 15). The slips below are
corrected here and in the decision log. None of them changes the design or any result: every
number listed is quoted as prior art or as a data-source note, and no input uses it.

| # | Recorded | Where | Says | Correct | Record |
|---|---|---|---|---|---|
| E1 | 2026-10-28 | preregistration/room_to_cut.md, section 0.2 (line 77), section 4.1 (line 241) and section 14 comparison table (line 724) | "Allen–Soto–Thieu" (2026), with the numbers 1.18/0.73 pp (2026Q1) and 0.75/0.14 pp (2025Q4) marked [secondary] | The note's own citation line gives the authors as Soto, Thieu & Allen: Soto, P. E., Thieu, M. & Allen, J. S. (2026), "The AI Buildout and the Economy: Publicly Available Data to Assess AI's Impact", FEDS Notes, 17 Jul 2026, doi [10.17016/2380-7172.4119](https://doi.org/10.17016/2380-7172.4119). The numbers are right and are now verified at the primary source (accessible Figure 7 data: 2026Q1 gross 0.53 + 0.03 + 0.03 + 0.59 = 1.18 pp, net 1.18 − 0.45 = 0.73 pp; 2025Q4 gross 0.75, net 0.14), so the [secondary] flag is dropped. They are growth contributions, not level shares. | [internal decision log]; [internal prior-art audit], the paper, correction 1 and AD1 (a) |
| E2 | 2026-10-28 | preregistration/prior_art.md, section 6, line 224 (the background note named by the frozen text) | "Allen, Soto & Thieu (2026)" … "Numbers [secondary] (Axios)" | As E1: Soto, Thieu & Allen (2026), FEDS Notes, 17 Jul 2026, doi 10.17016/2380-7172.4119; numbers verified at the primary source; [secondary] dropped. | As E1 |
| E3 | 2026-10-28 | preregistration/prior_art.md, section 6, lines 244–245 (not in the frozen preregistration, which does not cite the BIS) | "BIS Annual Economic Report 2026 [content secondary]: the top five hyperscalers spend more than their free cash flow, with the gap financed by debt and private credit." | Ch. I (28 Jun 2026, https://www.bis.org/publ/arpdf/ar2026e1.htm) was read: AI capex commitments are "outpacing earnings and the free cash flow of these firms, leading some to issue debt". Private credit appears in the chapter only as a general risk-appetite point, not as this financing gap. Read: "…outpace earnings and free cash flow, leading some to issue debt (BIS AER 2026, Ch. I)"; [content secondary] dropped. | As E1; audit, the paper, correction 2 and AD1 (b) |
| E4 | 2026-10-28 | preregistration/room_to_cut.md, section 0.2 (line 76); preregistration/prior_art.md, section 6 (line 221) | Wachter–Wachter's "$413bn" of 2025 capex at five firms | Superseded: the October 2026 revision of NBER w35290 gives "$404 billion (2022 dollars) in 2025". Quoted as prior art only; no input uses it, and the 2.5% of GDP (section 14 table, line 727) is not affected by this correction. | As E1; audit, the paper, correction 5 and AD1 (c); [internal decision log], "Stale research notes fixed" |
| E5 | 2026-10-28 | [internal note], section 6 table, row "HLW r*" (line 197; the data note named by the frozen text, section 15) | 2026 release dates "Mar, Jun 1, Aug 28, **Nov 27**" | The NY Fed r\* page (https://www.newyorkfed.org/research/policy/rstar, read 2026-10-28) gives the 2026 schedule as Mar 20, May 29, Aug 27 and Nov 27 (replication code "as of August 27, 2026", as the row's code column already says). The frozen vintage is unaffected: the last release before the freeze is the Aug 27 release either way, and the frozen text's "next release 2026-11-27" (section 5.2 (a)) is right. | As E1; audit, the paper, correction 3 |

## What is not an erratum

The audit's other the paper recommendations (AD2 to AD4: the model-disagreement paragraph,
the r\* caveat on the neutral room, the wealth-MPC context) and its cite-only list are paper text,
not slips in the frozen text. They are recorded in
[room_to_cut/analysis/METHODS.md](../../room_to_cut/analysis/METHODS.md),
"Paper-text notes (author decision 2026-10-28, prior-art audit)".
