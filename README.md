# Room to Cut? An AI Investment Bust at the Lower Bound

Data, code and paper sources for Marek Kolodziej, *Room to Cut? An AI Investment Bust at the Lower Bound* (2026, version 7.4).

**Summary.** An AI investment bust could leave the Federal Reserve short of room to cut rates. From 2022Q4 to 2026Q2, spending on information-processing equipment (net of estimated final-equipment imports) plus software rose by 0.44 percentage points of GDP, against 0.89 points over the full 1995–2000 boom. On the main import estimate, a reversal on the scale of 2000–02 would take about 0.47 points of GDP out of investment, compared with 0.95 then; a lower import share could close that gap. In the Federal Reserve Board's FRB/US model the policy rate reaches its floor in none of 7,200 scenarios unless the model also imposes some of the extra output loss historically associated with equity busts after credit booms; at half and full weight, 1,720 and 4,070 scenarios reach the floor (71 and 545 without the 1928–30 peaks). These counts describe a stress test.

- Working-paper PDF: [`working-paper/room_to_cut.pdf`](working-paper/room_to_cut.pdf) (version 7.4, 23 December 2026; the supplement follows the paper in the same file).
- Archive: each GitHub release is archived on Zenodo.

## How to cite

```bibtex
@unpublished{kolodziej2026roomtocut,
  author = {Kolodziej, Marek},
  title  = {Room to Cut? An AI Investment Bust at the Lower Bound},
  year   = {2026},
  note   = {Working paper. Code and data: https://github.com/mkolod/room-to-cut}
}
```

`CITATION.cff` has the same information for GitHub's "Cite this repository" button.

## Repository map

| Folder | Contents |
|--|--|
| `room_to_cut/paper/` | the paper (`paper.tex`), supplement, tables |
| `room_to_cut/popsci/` | plain-language version |
| `room_to_cut/analysis/` | stored outputs by version, audit, descriptive and exploratory results |
| `room_to_cut/figures/` | figure inputs and figures |
| `src/roomtocut/` | loaders, FRB/US worker, NK model, policy rules, run scripts (Python package) |
| `preregistration/` | the preregistration, its errata and its prior-art note |
| `setup/frbus.sh` | installs FRB/US in its own environment |
| `config/` | data sources with URLs and terms, preregistered settings |
| `tests/` | unit, estimator and cross-check tests |
| `R/, renv/` | figure style and the pinned R environment |
| `WITHHELD.json`, `COMMIT_MAP.tsv`, `FROZEN_MAP.tsv`, `MANIFEST.sha256` | record of files left out; internal commit to commit here; sha256 of the frozen files, original and here; checksums of the tip |

The history here is short on purpose. It holds the draft plan, the frozen plan, settings and code (tags `prereg-v1` and `prereg-v2`), the
frozen run's outputs, every commit the paper or its supplement cites, and version 7.4. Each commit is a copy of the author's internal
commit of the same date, so it can also contain files added between two commits shown here. Earlier drafts, their figures and tables, working notes and
the steps in between are left out, and references to other work are removed; the internal original is kept. `COMMIT_MAP.tsv` maps the internal
commits to those here. In the frozen plan almost every replaced wording is in [square brackets], and so is the note on two
comparison figures left out because their source states no terms of use; no hypothesis, rule, setting, threshold, date or
stored result differs, and `FROZEN_MAP.tsv` gives the sha256 of each frozen file's original and of the copy here. To see the frozen code,
check out `prereg-v2`. The real-data runner also compares the plan with the author's internal decision log, which isn't in this repository,
so it refuses to start.

## Requirements and setup

- Python ≥ 3.11 (the paper's runs used 3.12, which `.python-version` selects) and [uv](https://docs.astral.sh/uv/). `uv sync --locked --extra dev` installs the exact versions in `uv.lock`; add `--extra nk` for the New Keynesian solver.
- R 4.6 with `renv` (`Rscript -e 'renv::restore()'`), only to redraw the figures; the committed figures are used otherwise.
- [Tectonic](https://tectonic-typesetting.github.io/) to build the PDFs.
- The plain-language version and the figures use the font Source Sans 3 (SIL Open Font License 1.1; Google Fonts
  or github.com/adobe-fonts/source-sans), installed as a user font.

## Reproduce

**Quick check (no raw data needed):** run the tests and build the PDFs from the committed sources and outputs. The paper
and the supplement refer to each other, so each is compiled twice.

```bash
uv sync --locked --extra dev
.venv/bin/python -m pytest tests -q        # tests that need raw data or optional solvers skip with a reason
mkdir -p build
(cd room_to_cut/paper && for f in supplement paper supplement paper; do
  tectonic -X compile -k -Z search-path=../../build --outdir ../../build $f.tex; done)
(cd room_to_cut/popsci && tectonic -X compile --outdir ../../build popsci.tex)
pdfunite build/paper.pdf build/supplement.pdf build/room_to_cut.pdf    # pdfunite is part of poppler-utils
```

**Full run from raw data.** Download the public sources listed in `config/sources.yaml` into
`data/raw/<source>/<date>/` (the expected paths are at the top of each loader) and install FRB/US with `bash setup/frbus.sh`, then
run the version scripts in `room_to_cut/analysis/` and `src/roomtocut/analysis/` as each one's header states.
`src/roomtocut/ingest/` holds the download scripts for the sources that have a stable address.

## Data

Raw data are not redistributed; derived estimates are in `room_to_cut/analysis/`.

| Source | Used for | Terms |
|--|--|--|
| FRB/US model and LONGBASE data package (Federal Reserve Board) | rule-based policy simulations | downloaded by `setup/frbus.sh` from federalreserve.gov, checked against pinned sha256; not redistributed; public domain (Board disclaimer), cite the Board |
| BEA NIPA, fixed assets and input-output tables; Census HS trade | investment shock, import shares | US government work, public domain; cite BEA and the Census Bureau |
| FRED/ALFRED (St. Louis Fed): CPI-U, OECD share prices, policy-rate and macro series | deflator, robustness, financial block | underlying series' terms (BLS, Fed: public domain; OECD: attribution); cite the source |
| Economic Report of the President, Table B-95 (CEA via GovInfo, crediting S&P) | the 2000–02 equity drawdown (d2000), 46.7841%, as the paper documents it; the stored runs use 46.822% (last row) | US government publication; cite CEA and S&P |
| Federal Reserve Financial Accounts (Z.1) and Distributional Financial Accounts | equity holdings and shares | public domain; cite the Board |
| Jordà–Schularick–Taylor Macrohistory Database | historical local projections | CC BY-NC-SA 4.0 (non-commercial); cite Jordà, Schularick and Taylor (2017), "Macrofinancial History and the New Business Cycle Facts", [doi 10.1086/690241](https://doi.org/10.1086/690241); not redistributed; the estimates made from it here (`jst*`, `loo_est`) carry the same license |
| NY Fed Holston–Laubach–Williams estimates | neutral-rate inputs | NY Fed terms; cite the source |
| S&P 500 month-end closes in an SEC filing (UBS AG 424(b)(2), 2004) | robustness value 48.7% | public SEC filing; one derived percentage and the two closes behind it (1,517.68 and 815.28) |
| Shiller monthly stock market data (`ie_data.xls`) | the d2000 value in every stored run: 0.468216 (`config/prereg.yaml`), computed before the frozen run. Table B-95 replaced it as the documented source on 2026-11-23; the runs were not repeated | no terms of use stated; the file is not redistributed |

**Files left out.** One data-source survey note, earlier drafts and working notes (`WITHHELD.json`). No result, input or code of this version is withheld.

## License

One `LICENSE` file: MIT for the code; CC BY 4.0 for the paper text, figures, tables, derived estimates and
documentation. Estimates made from the Jordà–Schularick–Taylor database are under CC BY-NC-SA 4.0, as that database
requires. Third-party data keep their own terms (table above).

## AI assistance

As the paper states, the author used an AI assistant (Claude, Anthropic) for coding and drafting and reviewed all
content; commits written with it carry a `Co-Authored-By: Claude` line.
