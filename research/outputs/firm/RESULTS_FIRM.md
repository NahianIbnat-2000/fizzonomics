# Firm layer results (generated, do not edit)

Run 2026-11-30T19:33:30+00:00. Units: CELH, COCO, COKE, FIZZ, KDP, KDP_DPS, KO, MNST, PEP.

Lambda: extra change in gross margin (percentage points) per 1% rise in the commodity's quarterly price, summed over
quarters 0 to 4, for a unit whose pre-sample cost share is 10 points higher. Relative effect only.

## Primary (cost-share exposure)

| Commodity | Lambda | SE (CR1) | SE (Driscoll-Kraay) | p wild cluster bootstrap | p Holm | p permutation | n | units |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Corn syrup | 0.013 | 0.113 | 0.052 | 0.901 | 1.000 | 0.998 | 444 | 9 |
| Aluminium | 0.015 | 0.095 | 0.043 | 0.843 | 1.000 | 0.995 | 444 | 9 |
| Crude oil | -0.014 | 0.041 | 0.026 | 0.765 | 1.000 | 0.994 | 444 | 9 |

## Exposure (pre-sample cost share, %)

| Unit | Cost share |
| --- | --- |
| KO | 35.6 |
| KDP_DPS | 40.4 |
| KDP | 45.4 |
| PEP | 46.3 |
| MNST | 46.8 |
| CELH | 56.8 |
| COKE | 58.8 |
| FIZZ | 63.5 |
| COCO | 75.9 |

## Robustness (exploratory)

| Spec | Commodity | Lambda | SE (CR1) | p wild bootstrap | n |
| --- | --- | --- | --- | --- | --- |
| F_drop_CELH | Corn syrup | 0.070 | 0.104 | 0.516 | 404 |
| F_drop_CELH | Aluminium | 0.037 | 0.100 | 0.675 | 404 |
| F_drop_CELH | Crude oil | -0.005 | 0.036 | 0.887 | 404 |
| F_drop_COCO | Corn syrup | 0.014 | 0.122 | 0.891 | 428 |
| F_drop_COCO | Aluminium | 0.005 | 0.106 | 0.955 | 428 |
| F_drop_COCO | Crude oil | -0.011 | 0.044 | 0.841 | 428 |
| F_drop_COKE | Corn syrup | 0.074 | 0.111 | 0.473 | 383 |
| F_drop_COKE | Aluminium | 0.089 | 0.057 | 0.148 | 383 |
| F_drop_COKE | Crude oil | -0.036 | 0.052 | 0.577 | 383 |
| F_drop_FIZZ | Corn syrup | -0.063 | 0.155 | 0.649 | 381 |
| F_drop_FIZZ | Aluminium | -0.047 | 0.123 | 0.861 | 381 |
| F_drop_FIZZ | Crude oil | -0.054 | 0.080 | 0.561 | 381 |
| F_drop_KDP | Corn syrup | 0.024 | 0.111 | 0.802 | 417 |
| F_drop_KDP | Aluminium | 0.016 | 0.097 | 0.848 | 417 |
| F_drop_KDP | Crude oil | -0.011 | 0.044 | 0.829 | 417 |
| F_drop_KDP_DPS | Corn syrup | -0.034 | 0.136 | 0.779 | 409 |
| F_drop_KDP_DPS | Aluminium | -0.019 | 0.101 | 0.834 | 409 |
| F_drop_KDP_DPS | Crude oil | -0.010 | 0.051 | 0.862 | 409 |
| F_drop_KO | Corn syrup | -0.037 | 0.201 | 0.845 | 375 |
| F_drop_KO | Aluminium | -0.001 | 0.167 | 0.993 | 375 |
| F_drop_KO | Crude oil | 0.032 | 0.051 | 0.465 | 375 |
| F_drop_MNST | Corn syrup | 0.021 | 0.113 | 0.875 | 379 |
| F_drop_MNST | Aluminium | 0.032 | 0.100 | 0.776 | 379 |
| F_drop_MNST | Crude oil | -0.022 | 0.023 | 0.471 | 379 |
| F_drop_PEP | Corn syrup | 0.016 | 0.116 | 0.866 | 376 |
| F_drop_PEP | Aluminium | 0.003 | 0.101 | 0.966 | 376 |
| F_drop_PEP | Crude oil | -0.006 | 0.045 | 0.902 | 376 |
| F_KO_without_2015_19 | Corn syrup | -0.011 | 0.146 | 0.939 | 424 |
| F_KO_without_2015_19 | Aluminium | 0.008 | 0.127 | 0.940 | 424 |
| F_KO_without_2015_19 | Crude oil | 0.004 | 0.046 | 0.927 | 424 |
| F_first_filed | Corn syrup | 0.008 | 0.113 | 0.924 | 444 |
| F_first_filed | Aluminium | 0.016 | 0.093 | 0.830 | 444 |
| F_first_filed | Crude oil | -0.017 | 0.045 | 0.760 | 444 |

## Business-model class proxy (descriptive; brand owner = reference; CR1 with very few units per class)

| Class | Units | Commodity | Lambda (pp per 1%) | SE (CR1) |
| --- | --- | --- | --- | --- |
| Bottler | 1 | Corn syrup | -0.041 | 0.048 |
| Bottler | 1 | Aluminium | -0.273 | 0.010 |
| Bottler | 1 | Crude oil | -0.022 | 0.007 |
| Diversified | 3 | Corn syrup | 0.073 | 0.176 |
| Diversified | 3 | Aluminium | -0.074 | 0.112 |
| Diversified | 3 | Crude oil | -0.062 | 0.017 |
| Energy drinks | 2 | Corn syrup | 0.407 | 0.520 |
| Energy drinks | 2 | Aluminium | 0.325 | 0.192 |
| Energy drinks | 2 | Crude oil | -0.381 | 0.021 |
| Other non-alcoholic | 2 | Corn syrup | 0.390 | 0.058 |
| Other non-alcoholic | 2 | Aluminium | 0.254 | 0.023 |
| Other non-alcoholic | 2 | Crude oil | -0.078 | 0.012 |

## Exploratory: gross margin, 2019 vs 2022-2025 (not pre-registered)

| Unit | Class | 2019 mean (%) | 2022-25 mean (%) | Change (pp) | Quarters |
| --- | --- | --- | --- | --- | --- |
| CELH | Energy drinks | 41.5 | 47.4 | 5.8 | 4 / 16 |
| COKE | Bottler | 34.6 | 38.9 | 4.2 | 4 / 16 |
| FIZZ | Other non-alcoholic | 36.4 | 36.0 | -0.4 | 4 / 16 |
| KDP | Diversified | 57.0 | 54.1 | -2.9 | 4 / 16 |
| KO | Brand owner | 60.8 | 60.1 | -0.7 | 4 / 16 |
| MNST | Energy drinks | 60.0 | 53.4 | -6.6 | 4 / 16 |
| PEP | Diversified | 55.2 | 54.1 | -1.1 | 4 / 16 |
