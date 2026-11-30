# Fizzonomics

**Measuring the Markets Behind the Bubbles.**

Research platform for *From Sugar to Shareholders: Commodity Price Transmission,
Asymmetric Pricing and Corporate Performance in the US Soft Drink Industry*.

Status: **Phase 2 (data pipeline and website foundation).** Phase 1 verification passed on 2026-11-30. No empirical results exist yet.

## Run the Phase 1 data audit

The audit downloads every registered dataset from its official source and writes
real observation counts, gaps, hashes and company eligibility to
`data/metadata/audit/`. It never estimates or fills data it could not get.

```bash
pip install -r requirements.txt
python -m pytest -q tests                      # offline parser tests
export FIZZ_CONTACT_EMAIL=you@example.org      # required by SEC fair-access rules
export BLS_API_KEY=...                         # optional, free: https://data.bls.gov/registrationEngine/
cd pipelines && python -m fizz.audit
```

Or run the **Phase 1 data audit** workflow from the GitHub Actions tab
(set the `FIZZ_CONTACT_EMAIL` repository variable first).

## Build the research datasets (Phase 2)

Runs offline on the files the audit downloaded:

```bash
cd pipelines
python -m fizz.build
```

Writes `data/silver/`, `data/gold/` (Parquet, plus a local DuckDB file) and
`website/public/data/` (counts and coverage for the website, no results).
The build stops if any validation check fails.

## Estimate and publish results (Phases 3 to 4)

```bash
cd pipelines
python -m fizz.estimate.run            # pre-registered tests          -> research/outputs/
python -m fizz.estimate.run_3b         # break tests, rolling windows  -> research/outputs/phase3b/
python -m fizz.estimate.run_oil_check  # oil check after the break     -> research/outputs/oil_check/
python -m fizz.estimate.run_firm       # firm layer (margins)          -> research/outputs/firm/
python -m fizz.export_site             # copies results to website/public/data/results/
```

The website reads only the JSON that `fizz.export_site` writes; it never recomputes or types in a result.

After recompiling the report, copy it to the site: `cp research/paper/main.pdf website/public/papers/Ibnat_From_Sugar_to_Shareholders_report.pdf`.

## Website

React + TypeScript + Vite in `website/`. Deployed to GitHub Pages by
`.github/workflows/deploy-site.yml` on every push to `main` that touches `website/`.

```bash
cd website
npm install
npm run dev        # local preview
```

## Layout

| Path | Contents |
|---|---|
| `data/metadata/registry.yaml` | Every dataset: identifier, units, licence, status |
| `pipelines/fizz/` | Audit (Bronze), build (Silver, Gold), validation schemas |
| `tests/` | Offline tests with small synthetic fixtures (not data) |
| `data/silver/`, `data/gold/` | Cleaned and research-ready tables; `BUILD_REPORT.md`, `data_dictionary.json` |
| `docs/analysis-plan.md` | Pre-specified analysis plan; tag `prereg-v1` before estimating |
| `docs/deviations.md` | Public log of any change to the plan |
| `website/public/brand/` | Wordmarks, mark, favicon, crimp divider, can, `tokens.css`, brand board |
| `website/public/fonts/` | Self-hosted fonts (SIL Open Font License 1.1) |
| `scripts/` | Scripts that generate the logo and brand assets |

## Data rules

- BLS data come from BLS directly, never through FRED (FRED's terms prohibit storing
  or redistributing its content).
- No Yahoo Finance data: its terms prohibit automated collection.
- Raw downloads are not committed (`data/raw/` is ignored); hashes and URLs are.

## Licences

Code: choose before the first public release (MIT suggested).
Fonts: Bricolage Grotesque, DM Sans, IBM Plex Mono, SIL OFL 1.1 (via @fontsource).
Data: see `registry.yaml` for each source's terms.
