# Changelog

All notable changes. Generated from `research/versions.yaml`; versions follow [Semantic Versioning](https://semver.org/). Dates are commit dates.

## [1.2.0] - 2026-12-01: What the null results can and cannot rule out

- Precision analysis of the eight pre-registered tests from the same block bootstrap as the Romano–Wolf correction: bootstrap intervals, minimum detectable effects with and without the correction, equivalence bounds and a test of complete producer-to-shelf pass-through. Post-estimation, labelled; no test, p-value or verdict changes.
- Descriptive and simulated checks: how often each input price changes, expanding-sample precision, and a simulation of an infrequently changing price.
- Uncertainty Lab: an interactive page with a hypothetical study simulator and the study's actual precision results.
- Research classification split by part (question, model, estimation, inference) with a role for each claim. The break-test claim is relabelled exploratory.
- **Bug fix:** website links into the PDF used anchors that did not exist. Links now come from the compiled paper's labels, checked against the PDF by a test.
- Paper 1.2.0: new Section 5.2 and Table 3, Appendix C additions, power limitation rewritten with generated numbers.
- Research pages grouped under one navigation entry with section tabs.

## [1.1.1] - 2026-12-01: Windows fixes for the consistency checks

- All pipeline, paper and test scripts read and write text as UTF-8. On Windows the default encoding (cp1252) garbled non-ASCII characters such as the en dash in Romano–Wolf, so locally exported website files differed from those built on GitHub.
- The manifest ignores files that exist only on the machine that built the data (the local DuckDB file), which made the local check fail.
- No estimates, outputs or paper content changed; the paper stays at version 1.1.0.

## [1.1.0] - 2026-12-01: Post-implementation audit

- **Bug fix:** the joint (multi-horizon) covariance behind sup-t bands and joint Wald tests lacked the HC1 small-sample factor. Bands and joint tests recomputed; pre-specified pointwise results unchanged.
- Covariance audit (rank, conditioning, positive definiteness, bandwidths 13, 25 and 37) and a coverage simulation, labelled post-estimation.
- Parsimonious 1- and 3-lag specifications reported as post-estimation robustness (paper Appendix C).
- Research Evidence Explorer and Transparency page; every value read from pipeline outputs.
- Consistency tests that block deployment when results, website data, paper tables, PDF or manifest disagree; build manifest with SHA-256 hashes.
- Paper version 1.1.0 with version, data snapshot and results fingerprint on the title page.

## [1.0.0] - 2026-11-30: Research report and results website

- Research report "From Sugar to Shareholders" (LaTeX, APA 7), served from the website.
- Fizz Factory simulator (hypothetical simulation).
- Firm layer: margin regressions with wild cluster bootstrap and permutation tests.

## [0.4.0] - 2026-11-30: Results pages

- Commodity Lab and Market Terminal results pages built from exported JSON.

## [0.3.0] - 2026-11-30: Price-chain estimation

- Pre-specified local projections with Romano–Wolf correction (Phase 3).
- Break tests, rolling windows and headline CPI control (Phase 3b); oil pre-break check.

## [0.2.0] - 2026-11-30: Data build

- Bronze, Silver and Gold datasets; website skeleton and GitHub Pages deployment.

## [0.1.0] - 2026-11-30: Registry and analysis plan

- Source registry, audit tool and the pre-registered analysis plan (tag `prereg-v1`, commit 3a77b82).
