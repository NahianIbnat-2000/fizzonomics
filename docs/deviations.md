# Deviations from the analysis plan

Every change to `docs/analysis-plan.md` after the `prereg-v1` tag is listed here,
newest first, with the date, what changed, why, and whether any outcome data had
been seen when the change was made.

| Date | Change | Reason | Outcome data seen? |
|---|---|---|---|
| 2026-11-30 | **Missing months.** October 2025 is missing in all CPI-U and average-price series (BLS footnote: "Data unavailable due to the 2025 lapse in appropriations"). It is never filled or interpolated. Any local-projection observation whose left-hand side or regressors need 2025-10 is dropped (complete-case), and the number of dropped observations is reported for every horizon. Robustness: end the stage 2 sample in 2025-09. | Gap found by the Phase 1 audit; the plan did not say how to handle it. | Coverage counts only. No estimates run. |
| 2026-11-30 | **Preliminary values.** BLS marks the latest PPI months as preliminary (revisable for up to four months). Each estimation run records the retrieval date; the final four months of every PPI series are flagged on the website, and headline results are re-run once those months are final. | BLS footnote seen in the audit. | Coverage counts only. No estimates run. |
| 2026-11-30 | **Packaging robustness series.** Aluminium can PPI (PCU3324313324313) has a 1980-12 to 1981-05 gap and ends 2026-05; it is used from 1990-01 to its last month. Plastic bottle PPI (PCU3261603261600) has a 1987-07 to 1993-06 gap; it is used from 1993-07 only. | Gaps found by the Phase 1 audit. | Coverage counts only. No estimates run. |
