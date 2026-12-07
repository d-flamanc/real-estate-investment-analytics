# Data

All datasets are snapshots exported from [Zillow Research](https://www.zillow.com/research/data/) (data through early 2025). Some were enriched by the project team with city, state, U.S. Census region, and division columns. Large files are gzip-compressed; pandas reads them directly with `pd.read_csv`.

| File | Description | Used in |
|------|-------------|---------|
| `home_values_by_subgroup_enriched.csv.gz` | Monthly single-family home values by region and price tier (Q1–Q4, Outlier), with U.S. and subgroup index values, enriched with city/state/region/division | Data prep, Q1, Q3 |
| `market_heat_index.csv` | Zillow Market Heat Index (seller's vs. buyer's market) by metro | Data prep, Q3 |
| `median_list_price.csv` | Median list price of for-sale listings by metro | Q2 |
| `median_list_price_enriched.csv.gz` | Median list price in long format, enriched with city/state/region/division | Q2 |
| `zhvi_home_values.csv.gz` | Zillow Home Value Index (ZHVI), single-family homes, by metro | Q2, Q5 |
| `new_listings.csv` | Count of new for-sale listings by metro | Q2 |
| `days_on_market.csv` | Days on market for listings by metro | Q4 |
| `zori_rent_index.csv` | Zillow Observed Rent Index (ZORI) by metro | Q5, Q6 |

These are fixed snapshots, so the analysis is reproducible. Newer data is available from Zillow Research, but the conclusions in the notebook reflect these snapshots.

Data © Zillow, Inc. Used here for non-commercial, educational analysis under [Zillow's terms of use](https://www.zillow.com/research/data/).
