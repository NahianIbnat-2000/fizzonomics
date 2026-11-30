# Fizzonomics

**Measuring the Markets Behind the Bubbles.**

Research platform for *From Sugar to Shareholders: Commodity Price Transmission,
Asymmetric Pricing and Corporate Performance in the US Soft Drink Industry*.

Status: **Phase 1 (verification) open.** No empirical results exist yet.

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

## Layout

| Path | Contents |
|---|---|
| `data/metadata/registry.yaml` | Every dataset: identifier, units, licence, status |
| `pipelines/fizz/` | Audit and ingestion code (Bronze layer) |
| `tests/` | Offline tests with small format fixtures (not data) |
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
