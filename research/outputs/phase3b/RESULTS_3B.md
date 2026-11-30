# Phase 3b results (generated, do not edit)

Run 2026-11-30T14:15:48+00:00. Exploratory checks from analysis plan section 7 (v, vi) and the headline-CPI control.

## sup-Wald break tests, h = 12, 15% trimming

Bootstrap p-values are the basis for conclusions (see deviations); asymptotic ones are shown for comparison.

| Test | n | Restr. | sup-Wald (HC1) | 5% crit asy / boot | p asy | p boot | p boot Holm | Break date | sup-Wald (NW) | p NW boot | Fewest sign changes on one side |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1_primary:c_hfcs42 | 369 | 2 | 22.43 | 11.6 / 22.5 | 0.001 | 0.054 | 0.108 | 1999-09-01 | 21.52 | 0.058 | 8 |
| S1_primary:c_aluminium | 369 | 2 | 53.72 | 11.6 / 41.7 | 0.000 | 0.024 | 0.072 | 2006-10-01 | 21.62 | 0.052 | 66 |
| S1_primary:c_oil | 369 | 2 | 69.83 | 11.6 / 45.3 | 0.000 | 0.004 | 0.020 | 2020-10-01 | 26.95 | 0.036 | 30 |
| S1_primary:c_hfcs42+c_aluminium+c_oil | 369 | 6 | 98.66 | 20.2 / 66.5 | 0.000 | 0.010 | 0.040 | 2020-10-01 | 53.93 | 0.032 | 1 |
| S2_primary:y_ppi | 560 | 2 | 33.00 | 11.6 / 39.2 | 0.000 | 0.102 | 0.108 | 2003-02-01 | 15.29 | 0.178 | 90 |

## Rolling 15-year windows, h = 12 (descriptive)

| Spec | Driver | Windows | k | b+ min | b+ max | theta min | theta max | Last window b+ (se) | Last window theta (se) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1_primary | c_hfcs42 | 202 | 114 | -0.364 | 0.139 | -0.379 | 0.182 | -0.336 (0.146) | -0.369 (0.221) |
| S1_primary | c_aluminium | 202 | 114 | -0.169 | 0.130 | -0.229 | 0.293 | 0.065 (0.164) | 0.187 (0.265) |
| S1_primary | c_oil | 202 | 114 | -0.031 | 0.167 | -0.062 | 0.193 | 0.130 (0.096) | 0.178 (0.126) |
| S2_primary | y_ppi | 394 | 62 | -0.770 | 1.694 | -1.236 | 2.032 | -0.770 (0.394) | -1.236 (0.981) |
| S1_only_oil_extra | c_oil | 202 | 62 | 0.011 | 0.151 | 0.004 | 0.205 | 0.126 (0.078) | 0.162 (0.107) |

## Headline CPI as the inflation control, h = 12

| Spec | Driver | n | b+ (se) | b- (se) | theta (se) |
| --- | --- | --- | --- | --- | --- |
| S1_headline_cpi | c_hfcs42 | 369 | -0.038 (0.082) | 0.082 (0.092) | -0.120 (0.128) |
| S1_headline_cpi | c_aluminium | 369 | 0.082 (0.071) | -0.025 (0.073) | 0.108 (0.120) |
| S1_headline_cpi | c_oil | 369 | 0.101 (0.042) | -0.034 (0.028) | 0.135 (0.058) |
| S2_headline_cpi | y_ppi | 560 | 0.398 (0.249) | -0.331 (0.339) | 0.730 (0.476) |
