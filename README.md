# Fizzonomics

**Measuring the Markets Behind the Bubbles.**

<!-- version:title -->
Research platform for *From Sugar to Shareholders: Commodity Price Transmission, Asymmetric Pricing and Corporate Performance in the US Soft Drink Industry* (Nahian Ibnat).

Platform release **1.3.1** (2026-12-01); research report version **1.2.1**.
<!-- /version:title -->

- Website: https://nahianibnat-2000.github.io/fizzonomics/
<!-- version:pdf -->
- Report (PDF): https://nahianibnat-2000.github.io/fizzonomics/papers/Ibnat_From_Sugar_to_Shareholders_report.pdf
<!-- /version:pdf -->
- Evidence for every claim: https://nahianibnat-2000.github.io/fizzonomics/#/evidence
- What was planned, what changed: https://nahianibnat-2000.github.io/fizzonomics/#/transparency

## Status

| Milestone | State |
|---|---|
| Source registry, data audit, analysis plan (tag `prereg-v1`, commit `3a77b82`) | Done |
| Bronze, Silver and Gold datasets | Done |
| Pre-registered price-chain tests (local projections, Romano–Wolf) | Done |
| Break tests, rolling windows, oil check | Done |
| Firm layer (gross margins, wild cluster bootstrap) | Done; panel holds surviving firms only |
| Research report (LaTeX) | Done; version in the header above |
| Post-implementation audit: covariance fix, coverage simulation, parsimonious models | Done (see `CHANGELOG.md`) |
| Evidence Explorer, Transparency page, consistency gate | Done |
| Precision, power and equivalence analysis; Uncertainty Lab | Done (post-estimation, labelled) |
| Shareholder returns | Out of scope: no licensed stock price data |
| The Price Tag (affordability), Ingredient Intelligence, corporate timeline, Fizz Journal | Planned; see `CHANGELOG.md` and the audit notes |

**What the results say, briefly.** After correcting for eight tests, none of the pre-registered price-chain links is
supported at the 5% level. Responses to rises and falls do not differ reliably. Most of the apparent oil pass-through
sits after late 2020. The nulls are mostly nulls of limited precision: after the correction for eight tests the design
detects commodity elasticities of roughly 0.2 to 0.3 or more (see `research/outputs/precision/` and the Uncertainty Lab). Gross margins do not move reliably with commodity costs. These are associations, not causal effects.
The full verdicts, with estimates and caveats, are generated from `research/claims.yaml` and the outputs.

## Repository layout

| Path | Contents |
|---|---|
| `data/metadata/registry.yaml` | Every dataset: identifier, units, licence, status |
| `data/silver/`, `data/gold/` | Cleaned and research-ready tables; `BUILD_REPORT.md`, `data_dictionary.json` |
| `docs/analysis-plan.md` | Pre-specified analysis plan (original preserved at tag `prereg-v1`) |
| `docs/preregistration.yaml` | Tag, commit and date of the pre-registration |
| `docs/deviations.md` | Every change to the plan, with the reason and what results had been seen |
| `pipelines/fizz/` | Audit, build, validation, estimation (`estimate/`), website export, evidence, manifest |
| `research/claims.yaml` | Each public claim: hypothesis, wording, label, paper references, code, caveats |
| `research/outputs/` | Estimation outputs (CSV and JSON); `audit/` holds the December 2026 audit checks |
| `research/paper/` | Report source (`main.tex`), generated tables and figures, `VERSION`, `BUILD.json` |
| `research/manifest.json` | SHA-256 hashes linking data, plan, outputs, website data and paper |
| `research/versions.yaml` | Release history (source of `CHANGELOG.md` and the website's version list) |
| `website/` | React, TypeScript and Vite site; reads only exported JSON |
| `tests/` | Estimator tests on synthetic data, pipeline tests, cross-platform consistency tests |
| `scripts/` | Logo and brand asset generators |

## Replication

Commands are for Git Bash on Windows; they also work in any Unix shell. Python 3.13 and Node 20.
`requirements-lock.txt` pins the exact versions used to verify the current release (the deploy workflow uses it);
`requirements.txt` gives the looser ranges.

```bash
pip install -r requirements-lock.txt
python -m pytest -q tests                        # all tests, about one minute

# 1. Data (needs internet). SEC asks for a contact e-mail.
export FIZZ_CONTACT_EMAIL=you@example.org
export BLS_API_KEY=...                           # optional, free
cd pipelines
python -m fizz.audit                             # Bronze: downloads, hashes, counts
python -m fizz.build                             # Silver and Gold; stops if validation fails

# 2. Estimation (offline)
python -m fizz.estimate.run                      # pre-registered tests     -> research/outputs/
python -m fizz.estimate.run_3b                   # breaks, rolling windows  -> research/outputs/phase3b/
python -m fizz.estimate.run_oil_check            # oil check                -> research/outputs/oil_check/
python -m fizz.estimate.run_firm                 # firm layer               -> research/outputs/firm/
python -m fizz.estimate.rerun_joint              # joint bands and tests with the corrected covariance
python -m fizz.estimate.run_audit                # coverage simulation, parsimonious models -> research/outputs/audit/
python -m fizz.estimate.run_precision            # power, MDE, equivalence bounds          -> research/outputs/precision/

# 3. Publish: website JSON, paper tables and figures, manifest, then consistency checks
python -m fizz.publish
```

If `fizz.publish` reports that paper tables changed, recompile the report and stamp it:

```bash
cd ../research/paper
latexmk -xelatex main.tex                        # or compile on Overleaf and copy main.pdf back
python stamp.py                                  # records sources hash and LaTeX labels, copies the PDF to the website
latexmk -c                                       # clean auxiliary files after stamping
cd ../../pipelines && python -m fizz.publish
```

Bootstrap and simulation steps use fixed seeds (20261130 in the estimators, 20261201 in the audit), so reruns reproduce the outputs on the same data and library versions.

## The consistency gate

`tests/test_consistency.py` fails when any of these disagree:

- the website JSON and what `fizz.export_site` would produce from `research/outputs/`;
- the paper's generated tables and numbers and what `make_assets.py` would produce;
- the paper sources and the stamped PDF, and the stamped PDF and the PDF the website serves;
- every paper reference on the website and a real anchor in the served PDF;
- the committed `research/manifest.json` and a fresh one;
- each claim's wording (`expect` in `claims.yaml`) and the verdict computed from outputs;
- sample sizes across output files.

The deploy workflow runs all tests first and builds the site only if they pass.

## Website and deployment

```bash
cd website
npm install
npm run dev                                      # local preview
```

`.github/workflows/deploy-site.yml` runs on every push to `master` or `main`: tests, then build, then GitHub Pages.
The site is served from the `master` branch. One-time setting: *Settings > Pages > Source: GitHub Actions*.

## Releases

<!-- version:release -->
```bash
git tag -a v1.3.1 -m "Fizzonomics 1.3.1"
git push origin v1.3.1
```
<!-- /version:release -->

Then on GitHub: *Releases > Draft a new release*, choose the tag, paste the section from `CHANGELOG.md` and attach the PDF.
For a new release: add an entry at the top of `research/versions.yaml` (with the report version it ships), change
`research/paper/VERSION` only if the report changed, then run `python -m fizz.versions sync`. `CHANGELOG.md`, `CITATION.cff`,
the version lines in this README and `website/package.json` are generated; `tests/test_versions.py` fails if any copy disagrees.

## Data availability

| Source | Used for | Terms |
|---|---|---|
| BLS (PPI, CPI, average prices) | Price chain | Public domain (US government work) |
| USDA ERS sugar and sweetener tables | Corn syrup prices | Public domain |
| World Bank Pink Sheet | Aluminium, oil | CC BY 4.0 |
| SEC EDGAR XBRL | Company accounts | Public; fair-access rules |

- BLS data come from BLS directly, not through FRED (FRED's terms restrict storing and redistributing its content).
- No Yahoo Finance data: its terms prohibit automated collection.
- Raw downloads are not committed (`data/raw/` is ignored); their URLs and hashes are.

## Licences

- Code: MIT (`LICENSE`).
- Fonts: Bricolage Grotesque, DM Sans, IBM Plex Mono, SIL Open Font License 1.1.
- Data: each source's own terms, listed in `data/metadata/registry.yaml`.

## Citation

<!-- version:citation -->
See `CITATION.cff`, or cite: Ibnat, N. (2026). *From Sugar to Shareholders: Commodity price transmission, asymmetric pricing and corporate performance in the US soft drink industry* (Version 1.2.1) [Research report]. Fizzonomics. https://nahianibnat-2000.github.io/fizzonomics/
<!-- /version:citation -->
