# Data

The notebook downloads the latest public CSVs from [Zillow Research](https://www.zillow.com/research/data/) at run time (`DATA_SOURCE = "live"`). The files in this folder are a **frozen snapshot with data through early 2025**. They serve two purposes:

- **The baseline.** The notebook's final section compares the current results against this snapshot.
- **A fallback.** If a download fails, or `DATA_SOURCE = "snapshot"` is set, the notebook uses these files. Snapshot mode exactly reproduces the original project results.

Large files are gzip-compressed, and pandas reads them directly. All files use Zillow's standard wide format, with one row per region and one column per month. City, state, and U.S. Census region/division are derived in code (`real_estate_analytics/data.py`).

| Snapshot file | Dataset | Live source (`https://files.zillowstatic.com/research/public_csvs/…`) | Used in |
|---------------|---------|-----------------------------------------------------------------------|---------|
| `zhvi_all_homes.csv.gz` | ZHVI, all homes (SFR + condo), mid-tier, smoothed & seasonally adjusted | `zhvi/Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv` | Data prep, Q1, Q3 |
| `zhvi_home_values.csv.gz` | ZHVI, single-family homes, mid-tier, smoothed & seasonally adjusted | `zhvi/Metro_zhvi_uc_sfr_tier_0.33_0.67_sm_sa_month.csv` | Q2, Q5 |
| `market_heat_index.csv` | Market Heat Index (SFR + condo) | `market_temp_index/Metro_market_temp_index_uc_sfrcondo_month.csv` | Q3 |
| `median_list_price.csv` | Median list price (SFR + condo), smoothed | `mlp/Metro_mlp_uc_sfrcondo_sm_month.csv` | Q2 |
| `new_listings.csv` | New listings (SFR + condo), smoothed | `new_listings/Metro_new_listings_uc_sfrcondo_sm_month.csv` | Q2 |
| `days_on_market.csv` | Mean days to pending (SFR + condo), smoothed | `mean_doz_pending/Metro_mean_doz_pending_uc_sfrcondo_sm_month.csv` | Q4 |
| `zori_rent_index.csv` | Zillow Observed Rent Index (ZORI), single-family, smoothed | `zori/Metro_zori_uc_sfr_sm_month.csv` | Q5, Q6 |

Live downloads are cached in `data/cache/`, which is gitignored, and refreshed after 7 days.

Data © Zillow, Inc. Used here for non-commercial, educational analysis under [Zillow's terms of use](https://www.zillow.com/research/data/).
