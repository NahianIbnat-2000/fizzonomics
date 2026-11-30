# Fizzonomics build report

Built 2026-11-30T20:01:55+00:00 by `python -m fizz.build` from files in data/raw/. No model was estimated.

## Notes

- KO revenue: 2 period end date(s) reported with more than one start date; kept the most-reported start (0 with differing values). Examples: 2010-10-01, 2011-07-01
- KO cost: 2 period end date(s) reported with more than one start date; kept the most-reported start (0 with differing values). Examples: 2010-10-01, 2011-07-01
- KO gross profit: 2 period end date(s) reported with more than one start date; kept the most-reported start (0 with differing values). Examples: 2010-10-01, 2011-07-01
- COKE revenue: 6 period end date(s) reported with more than one start date; kept the most-reported start (2 with differing values). Examples: 2011-07-03, 2014-03-30, 2014-06-29, 2017-04-02
- COKE cost: 1 period end date(s) reported with more than one start date; kept the most-reported start (0 with differing values). Examples: 2011-07-03
- COKE gross profit: 6 period end date(s) reported with more than one start date; kept the most-reported start (3 with differing values). Examples: 2011-07-03, 2014-03-30, 2014-06-29, 2017-04-02
- FIZZ revenue: 4 period end date(s) reported with more than one start date; kept the most-reported start (0 with differing values). Examples: 2016-01-30, 2016-10-29, 2017-07-29, 2023-07-29
- FIZZ cost: 2 period end date(s) reported with more than one start date; kept the most-reported start (0 with differing values). Examples: 2017-07-29, 2023-07-29
- FIZZ gross profit: 4 period end date(s) reported with more than one start date; kept the most-reported start (0 with differing values). Examples: 2016-01-30, 2016-10-29, 2017-07-29, 2023-07-29
- COCO: 4 quarter(s) ending before listing on 2021-10-21 dropped
- CCEP: annual 20-F filer, kept out of the quarterly panel


## Price chain (Gold)

- Months: 1366 (1913-01-01 to 2026-10-01)
- Stage 1 primary months with outcome change and all three primary driver changes: 393
- Stage 2 primary months with CPI and PPI changes: 583
- HFCS-55 splice ratio (mean 2017 spot/list): 0.8540917266187051
- Series expected but missing: none

## Firm panel (Gold, latest-filed vintage)

| unit_id | quarters | first | last | derived_q4 | off_calendar |
|---|---|---|---|---|---|
| CELH | 44 | 2015-09-30 | 2026-09-30 | 10 | 0 |
| COCO | 20 | 2021-12-31 | 2026-09-30 | 5 | 0 |
| COKE | 65 | 2010-07-04 | 2026-10-02 | 15 | 0 |
| FIZZ | 67 | 2010-07-31 | 2026-08-01 | 16 | 67 |
| KDP | 31 | 2018-09-30 | 2026-03-31 | 5 | 0 |
| KDP_DPS | 39 | 2009-03-31 | 2018-06-30 | 7 | 0 |
| KDP_JDE | 2 | 2026-06-30 | 2026-09-30 | 0 | 0 |
| KO | 73 | 2008-06-27 | 2026-10-02 | 17 | 0 |
| MNST | 69 | 2009-06-30 | 2026-09-30 | 16 | 0 |
| PEP | 72 | 2008-09-06 | 2026-09-05 | 17 | 19 |

## Site statistics written

```json
{
 "built_utc": "2026-11-30T20:01:55+00:00",
 "data_as_of": "2026-10-01",
 "update_note": "Updated when the pipeline is re-run; not live data.",
 "price_series": 30,
 "price_observations": 17429,
 "price_coverage": [
  "1913-01",
  "2026-10"
 ],
 "companies_in_panel": 8,
 "firm_quarters": 482,
 "countries": 1,
 "models_estimated": 55
}
```
