# Fizzonomics Phase 1 data audit

Generated 2026-11-30T12:00:12+00:00 by `python -m fizz.audit`. Every number below was computed from files downloaded in this run; nothing is estimated.

Price series downloaded: 23 of 23.

## Price and commodity series

| id | status | n_obs | first | last | n_missing | longest_gap | units | error |
|---|---|---|---|---|---|---|---|---|
| WPU0262 | downloaded | 1210 | 1926-01 | 2026-10 | 0 | 0 |  |  |
| PCU312111312111 | downloaded | 545 | 1981-06 | 2026-10 | 0 | 0 |  |  |
| WPU02621001 | downloaded | 179 | 2011-12 | 2026-10 | 0 | 0 |  |  |
| PCU3121113121112 | downloaded | 179 | 2011-12 | 2026-10 | 0 | 0 |  |  |
| CUUR0000SEFN01 | downloaded | 585 | 1978-01 | 2026-10 | 1 | 1 |  |  |
| CUUR0000SAF114 | downloaded | 957 | 1947-01 | 2026-10 | 1 | 1 |  |  |
| CUUR0000SA0L1E | downloaded | 837 | 1957-01 | 2026-10 | 1 | 1 |  |  |
| APU0000FN1101 | downloaded | 102 | 2018-04 | 2026-10 | 1 | 1 |  |  |
| APU0000FN1102 | downloaded | 102 | 2018-04 | 2026-10 | 1 | 1 |  |  |
| PCU3324313324313 | downloaded | 600 | 1975-12 | 2026-05 | 6 | 6 |  |  |
| PCU3261603261600 | downloaded | 401 | 1987-06 | 2026-10 | 72 | 72 |  |  |
| pinksheet:sugar_us | downloaded | 802 | 1960-01 | 2026-10 | 0 | 0 | ($/kg) |  |
| pinksheet:sugar_world | downloaded | 802 | 1960-01 | 2026-10 | 0 | 0 | ($/kg) |  |
| pinksheet:aluminium | downloaded | 802 | 1960-01 | 2026-10 | 0 | 0 | ($/mt) |  |
| pinksheet:crude_oil_avg | downloaded | 802 | 1960-01 | 2026-10 | 0 | 0 | ($/bbl) |  |
| pinksheet:natural_gas_us | downloaded | 802 | 1960-01 | 2026-10 | 0 | 0 | ($/mmbtu) |  |
| pinksheet:maize | downloaded | 802 | 1960-01 | 2026-10 | 0 | 0 | ($/mt) |  |
| ers:hfcs55 [List price] | downloaded | 216 | 2000-01 | 2017-12 | 0 | 0 | U.S. cents per pound (dry weight) |  |
| ers:hfcs55 [Spot price (delivered)] | downloaded | 118 | 2017-01 | 2026-10 | 0 | 0 | U.S. cents per pound (dry weight) |  |
| ers:hfcs42 [List price] | downloaded | 216 | 2000-01 | 2017-12 | 0 | 0 | U.S. cents per pound (dry weight) |  |
| ers:hfcs42 [Spot price (delivered)] | downloaded | 394 | 1994-01 | 2026-10 | 0 | 0 | U.S. cents per pound (dry weight) |  |
| ers:corn_sweetener_ppi | downloaded | 495 | 1985-06 | 2026-09 | 1 | 1 | U.S. Producer Price Index: June 1985=100 |  |
| ers:beet_sugar_midwest | downloaded | 797 | 1960-01 | 2026-09 | 4 | 2 | U.S. cents per pound |  |


Missing months listed individually in `gaps.csv` (88 rows).

## Companies (SEC XBRL)

| ticker | cik | cik_matches_expected | status | quarters_usable | quarters_direct | first_quarter_end | last_quarter_end | eligible_core_panel | revenue_tag | cost_tag | currencies | error |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| KO | 21344 | True | downloaded | 73 | 56 | 2008-06-27 | 2026-10-02 | True | Revenues+SalesRevenueGoodsNet | CostOfGoodsAndServicesSold+CostOfGoodsSold | ['USD'] |  |
| PEP | 77476 | True | downloaded | 72 | 55 | 2008-09-06 | 2026-09-05 | True | Revenues+SalesRevenueNet | CostOfGoodsAndServicesSold | ['USD'] |  |
| MNST | 865752 | True | downloaded | 69 | 64 | 2009-06-30 | 2026-09-30 | True | RevenueFromContractWithCustomerExcludingAssessedTax+SalesRevenueGoodsNet | CostOfGoodsAndServicesSold+CostOfGoodsSold | ['USD'] |  |
| KDP | 1418135 | True | downloaded | 72 | 67 | 2009-03-31 | 2026-09-30 | True | RevenueFromContractWithCustomerExcludingAssessedTax+SalesRevenueNet | CostOfGoodsAndServicesSold+CostOfGoodsSold | ['USD'] |  |
| COKE | 317540 | True | downloaded | 65 | 58 | 2010-07-04 | 2026-10-02 | True | RevenueFromContractWithCustomerExcludingAssessedTax+SalesRevenueNet | CostOfGoodsAndServicesSold+CostOfGoodsSold | ['USD'] |  |
| FIZZ | 69891 | True | downloaded | 67 | 61 | 2010-07-31 | 2026-08-01 | True | Revenues+SalesRevenueNet | CostOfRevenue+CostOfGoodsSold | ['USD'] |  |
| CELH | 1341766 | True | downloaded | 44 | 34 | 2015-09-30 | 2026-09-30 | True | Revenues+RevenueFromContractWithCustomerExcludingAssessedTax+SalesRevenueGoodsNet | CostOfRevenue+CostOfGoodsAndServicesSold+CostOfGoodsSold | ['USD'] |  |
| COCO | 1482981 | True | downloaded | 24 | 19 | 2020-09-30 | 2026-09-30 | True | Revenues+RevenueFromContractWithCustomerIncludingAssessedTax | CostOfGoodsAndServicesSold | ['USD'] |  |
| CCEP | 1650107 | True | downloaded | 2 | 2 | 2017-06-30 | 2018-06-29 | False | Revenue | CostOfSales | ['EUR'] |  |


### Tags found for firms that fail the rule (diagnostic)

| ticker | candidate_tags |
|---|---|
| CCEP | ifrs-full:CostOfInventoriesRecognisedAsExpenseDuringPeriod (15); ifrs-full:CostOfSales (63); ifrs-full:OtherCashReceiptsFromSalesOfEquityOrDebtInstrumentsOfOtherEntitiesClassifiedAsInvestingActivities (3); ifrs-full:ProceedsFromSalesOfIntangibleAssetsClassifiedAsInvestingActivities (24); ifrs-full:ProceedsFromSalesOfInterestsInAssociates (17); ifrs-full:ProceedsFromSalesOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities (59); ifrs-full:Revenue (63); ifrs-full:RevenueFromContractsWithCustomers (32); ifrs-full:RevenueFromInterest (27); ifrs-full:RevenueFromRoyalties (5); ifrs-full:ReversalOfProvisionsForCostOfRestructuring (27) |


## Files inspected (content not yet interpreted)

| id | status | rows | mentions_hfcs | columns | error |
|---|---|---|---|---|---|
| ers_sugar_corn_sweetener_prices | downloaded | 30418 | False | ['Table_number', 'Table_name', 'Commodity_desc', 'Commodity_desc2', 'Geographic_extent', 'Geographic_extent2', 'Year', 'Year_cat', 'Year_desc', 'Period', 'Period_cat', 'Period_desc', 'Attribute_desc', 'Unit', 'Value'] |  |


## Blocked datasets

| id | title | note |
|---|---|---|
| daily_equity_prices | Daily stock prices and returns | Yahoo terms prohibit automated collection without permission. FRED terms prohibit storing or redistributing. Needed for H5, Macro Lab, Bubble Index. |
