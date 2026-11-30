# Fizzonomics pre-specified analysis plan (prereg-v1)

Fixed on 2026-11-28, before any outcome data was downloaded or estimated.
Commit this file and tag the commit `prereg-v1` before the first estimation run.
Every later change goes into `docs/deviations.md` with its date and reason.

Paper: *From Sugar to Shareholders: Commodity Price Transmission, Asymmetric
Pricing and Corporate Performance in the US Soft Drink Industry*.

## 1. Variables

Monthly data. Outcome `y = 100 * ln(P)`, where `P` is a price index, not seasonally
adjusted (calendar-month dummies included). Commodity `k` enters as
`c_k = 100 * ln(C_k)` in nominal US dollars; monthly change `x_k,t = c_k,t - c_k,t-1`.

| Stage | Outcome (primary) | Driver | Sample (primary) |
|---|---|---|---|
| 1. Commodity -> producer price | PPI soft drinks, BLS WPU0262 | Pink Sheet sugar (US), aluminium, crude oil (average), jointly | 1990m1 to latest |
| 2. Producer -> consumer price | CPI-U carbonated drinks, CUUR0000SEFN01 (fallback CUUR0000SAF114, labelled proxy) | PPI soft drinks | first CPI month to latest |
| 1b. Commodity -> consumer price (reduced form) | as stage 2 | as stage 1 | as stage 2 |

## 2. Sign convention

`x+ = max(x, 0) >= 0`, `x- = min(x, 0) <= 0`, so `x = x+ + x-`.
A 1% rise gives `x+ = 1`; a 1% fall gives `x- = -1`.
Symmetric pass-through means `beta+ = beta-` (equal coefficients).
This convention is used everywhere, including NARDL.

## 3. Local projections (primary)

For h = 0..24:

    y_{t+h} - y_{t-1} = a_h + sum_k (b+_{k,h} x+_{k,t} + b-_{k,h} x-_{k,t})
        + sum_{l=1..L} [ r_{h,l} dy_{t-l} + sum_k (p+_{k,h,l} x+_{k,t-l} + p-_{k,h,l} x-_{k,t-l}) + d_{h,l}' dz_{t-l} ]
        + month_dummies + e_{t+h}

- Cumulative response: `b+_{k,h}` is the cumulative % change in P from t-1 to t+h
  associated with a 1% rise in commodity k at t, other regressors held fixed. It
  includes typical follow-on commodity moves; it is not a structural-shock response.
  Secondary: cost-normalised ratio `b_{k,h} / g_{k,h}`, where g is the LP response of c_k itself.
- Normalisation: per 1 log point; the website shows per 10%, stated on each chart.
- Lags: L = 12 primary; robustness L = 6, 18, and AIC-selected L for h = 0.
- Controls z (lags only): log changes of CPI-U less food and energy (CUUR0000SA0L1E)
  and manufacturing average hourly earnings (BLS CES series, to confirm).
- Standard errors: HC1 on the lag-augmented regression (Montiel Olea and
  Plagborg-Moller 2021, Econometrica 89(4)); robustness Newey-West, bandwidth h+1.
- Bands: pointwise 90% and 95%; 95% simultaneous sup-t band over h = 0..24
  (Montiel Olea and Plagborg-Moller 2019, JAE 34(1)); joint covariance from the
  stacked horizons with HAC bandwidth 25; critical value simulated from the implied
  correlation matrix.

## 4. Asymmetry

`theta_{k,h} = b+_{k,h} - b-_{k,h}`. Symmetry: theta = 0. Rockets and feathers (H3):
theta > 0 when both b are positive. Primary test two-sided at h = 12 per commodity;
supporting joint Wald test of theta_{k,h} = 0 for h = 0..12. If b- < 0, theta is not
read as rockets-and-feathers and is reported as an anomaly.

## 5. NARDL (secondary cross-check)

Partial sums `C+_{k,t} = sum x+`, `C-_{k,t} = sum x-` (same sign convention).

    dy_t = a + rho y_{t-1} + sum_k (v+_k C+_{k,t-1} + v-_k C-_{k,t-1})
           + sum_{j=1..p-1} f_j dy_{t-j} + sum_k sum_{j=0..q-1} (q+_{kj} x+_{k,t-j} + q-_{kj} x-_{k,t-j})
           + month_dummies + e_t

Long-run multipliers `L+ = -v+/rho`, `L- = -v-/rho`. Long-run symmetry `L+ = L-`;
short-run additive symmetry `sum q+ = sum q-`. p, q by AIC up to 12, then fixed.
Long-run results read only if the bounds test (Pesaran, Shin and Smith 2001, citation
to verify) rejects "no levels relationship". ADF and KPSS reported as diagnostics.

## 6. Primary hypotheses (familywise error 5%, Romano-Wolf stepdown, moving-block bootstrap, block 24, 2,000 draws; Holm shown as check)

| ID | Hypothesis | Statistic |
|---|---|---|
| P1-P3 | Sugar, aluminium, energy rises pass through to PPI | b+_{k,12}, two-sided |
| A1-A3 | Asymmetric pass-through to PPI | theta_{k,12} != 0 |
| S1 | PPI -> CPI pass-through | b+_{PPI,12} != 0 (stage 2) |
| S2 | Asymmetric PPI -> CPI pass-through | theta_{PPI,12} != 0 (stage 2) |

Everything else is exploratory, reported with unadjusted p-values and labelled so.

## 7. Robustness (pre-listed)

Sweetener: world sugar; maize; USDA corn sweetener price if found.
Packaging: PPI aluminium cans PCU3324313324313; PPI plastic bottles (to confirm).
Energy: US natural gas; EIA diesel (to confirm). Inflation control: headline CPI.
Outcomes: PCU312111312111; WPU02621001 from 2012. One commodity at a time.
Nominal vs relative: primary nominal with inflation control; alternative deflates y and
every c_k by core CPI.
Instability: (i) interaction with 2021m1-2023m12 indicator; (ii) drop 2020m3-2021m6;
(iii) end 2019m12; (iv) start 1985m1 and 2000m1; (v) sup-Wald break test on h = 12
coefficients, 15% trimming; (vi) rolling 15-year windows (descriptive).

## 8. Language rule

Results are responses to observed commodity price changes, never to exogenous or
structural shocks.

## 9. Firm layer (supplementary)

    GM_{i,q} = mu_i + tau_q + sum_k sum_{l=0..4} lambda_{k,l} (E_i * xbar_{k,q-l}) + u_{i,q}

GM = 100 * gross profit / revenue. tau_q absorbs all common movement: only relative
effects are identified. E_i are pre-sample exposure proxies (named as proxies):
business-model class; can-heavy packaging flag from 10-K text; pre-sample cost-of-sales
share. Inference: wild cluster bootstrap by firm (6-point weights), Driscoll-Kraay,
permutation of exposure labels; all reported. Leave-one-company-out and each alternative
proxy reported. KDP as three units (DPS to 2018-07; KDP to 2026-03; KDP incl. JDE Peet's
from 2026-04). KO with and without 2015-2019. PEP and KDP labelled company-wide unless
segment data are used.
