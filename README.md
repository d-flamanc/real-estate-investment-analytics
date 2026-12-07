# Real Estate Investment Analytics: $12M Portfolio Strategy

![Python](https://img.shields.io/badge/Python-3-blue)
![pandas](https://img.shields.io/badge/pandas-data%20wrangling-150458)

A data-driven investment analysis that uses Zillow housing data to recommend where an investor should deploy **$12 million** in U.S. residential real estate. The strategy is to buy, upgrade, and rent, while keeping the option to sell quickly.

The notebook pulls **the latest data directly from Zillow Research** every time it runs, and compares the results with a **frozen March 2025 baseline** (the original project snapshot). Anyone can rerun it at any time to see how this year's market compares with the original analysis.

An **interactive web app** (`streamlit run app.py`) lets you change the budget, financing, costs, holding period, and target **regions or states**, then explore the results and download them. No code required.

> Built as an end-to-end analytics pipeline: live data ingestion, a reusable Python package, a command-line tool, and an interactive web app.

## Business Problem

An investor wants to buy single-family homes or rental apartments, upgrade them, and rent them out. They also want "blooming" markets where properties can be sold quickly if needed. **Which part of the country offers the greatest potential gains?**

The analysis answers six questions:

| # | Question | Techniques |
|---|----------|------------|
| 1 | Which U.S. market is performing best overall? | Data cleaning, distribution/outlier analysis, YoY growth, linear regression trend tests, Pareto chart |
| 2 | Are sale prices and inventory going up or down? | Reshaping (melt), regional aggregation, linear trendlines (scikit-learn) |
| 3 | Buy now or wait, and where? | IQR outlier detection, Zillow Market Heat Index heatmap |
| 4 | How long do properties stay on the market? | Time-series aggregation, frequency analysis of top markets |
| 5 | Expected profit from a sale after the mortgage (ROI)? | CAGR-based price and rent projections, amortized mortgage model |
| 6 | Expected rental income after upgrades, mortgage, and taxes (ROI)? | Cash-flow model with upgrade and maintenance costs |

A final section, **Current Data vs. Frozen 2025 Baseline**, reruns the same pipeline on both datasets and compares U.S. indicators, the market shortlist, and the final recommendation.

## Key Findings (Zillow data through October 2026)

The saved notebook outputs reflect Zillow data through **October 2026**. Rerunning the notebook updates every number below.

- **Growth has cooled.** U.S. single-family home values are still trending up (about +$8,300 per year) but grew just 1.2% YoY, down from 3.0% in the baseline. New listings are now flat YoY and list prices fell 1.6% YoY.
- **Fastest-growing high-value metro:** Steamboat Springs, CO (average YoY growth of 10.3% over 2016–2025). In the baseline, it was Jackson, WY (11.0% over 2015–2024).
- **Shortlist:** 8 of the 10 baseline markets are still shortlisted. Hailey, ID and Steamboat Springs, CO joined, and Urban Honolulu, HI and Breckenridge, CO dropped out. Most shortlisted markets' home values are 2–7% lower than in the baseline.
- **Buy-rent-sell ROI (10-year horizon):** Key West (94.7%), Hailey (82.3%), and Heber (81.3%) lead. Returns are 15–18 points lower than the baseline.
- **Rent-only ROI (10-year horizon):** Only Key West (1.8%) is positive, so a sale is still required to maximize returns.

### Recommendation: current vs. 2025 baseline

Each pick gets one-third of the budget ($4M). Picks are ranked by 10-year buy-rent-sell ROI.

| Rank | Current (Oct 2026 data) | 10-yr ROI | Baseline (Feb 2025 data) | 10-yr ROI |
|------|-------------------------|-----------|--------------------------|-----------|
| 1 | **Key West, FL** | 94.7% | Key West, FL | 112.6% |
| 2 | **Hailey, ID** | 82.3% | Jackson, WY | 108.7% |
| 3 | **Heber, UT** | 81.3% | Heber, UT | 97.0% |

Key West and Heber remain picks. Jackson, WY falls to 7th because its prices dipped and Zillow currently publishes only 2026 single-family rent data for it, so the model falls back to the U.S. rent growth rate.

## Selected Visuals

| | |
|---|---|
| ![Top states by YoY growth](images/q1_top_states_yoy_growth.png) | ![U.S. home values and listings](images/q2_us_home_values_and_listings.png) |
| ![Heat index of top markets](images/q3_heat_index_top_markets.png) | ![Days on market](images/q4_days_on_market.png) |

![Projected home values](images/q5_projected_home_values.png)

![Baseline vs. current U.S. trends](images/baseline_vs_current_us_trends.png)

## Data

All data comes from the public CSVs published by [Zillow Research](https://www.zillow.com/research/data/):

- Zillow Home Value Index (ZHVI), all homes and single-family
- Market Heat Index
- Median list price and new listings
- Mean days to pending
- Zillow Observed Rent Index (ZORI), single-family

The `DATA_SOURCE` setting in the notebook's setup cell controls where the data comes from:

| `DATA_SOURCE` | Behavior |
|---------------|----------|
| `"live"` (default) | Downloads the latest CSVs from Zillow and caches them in `data/cache/` for 7 days. If a download fails, it falls back to the snapshot. |
| `"snapshot"` | Uses the frozen March 2025 files in [`data/`](data/README.md). This exactly reproduces the original project results. |

Set `COMPARE_TO_BASELINE = False` to skip the comparison section.

City, state, U.S. Census region, and division columns are derived in code from Zillow's region names. Nothing in the analysis is hard-coded to a specific year, market, or data vintage. Analysis windows, shortlisted markets, projections, and recommendations are all derived from the data that is loaded.

## Tech Stack

Python · pandas · NumPy · Matplotlib · seaborn · SciPy · scikit-learn · Jupyter · Streamlit

## Running the Notebook

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook Real_Estate_Investment_Analytics.ipynb
```

Run the notebook from the repository root so it can find the `data/` folder and the `real_estate_analytics` package.

## Interactive Web App

```bash
streamlit run app.py
```

This opens a browser app at `http://localhost:8501`. From the sidebar you can:

- Choose **latest Zillow data** or the **frozen 2025 baseline**, and optionally compare the two.
- Restrict the analysis to **Census regions/divisions** (e.g., *West*, *South Atlantic*) and/or **states**.
- Set the budget, down payment, mortgage rate and term, maintenance and upgrade costs, holding period, and the number of markets to shortlist and recommend.

Results appear in tabs: recommendation, market shortlist and heat index, price/rent projections, ROI tables, and baseline comparison. An **Export** tab downloads every table as a ZIP of CSVs and shows the equivalent Python code for the current settings.

When a region is too small to produce enough statistical outliers, the shortlist is filled with that region's next highest-value markets.

## Refreshing the Analysis from the Command Line

`scripts/refresh_analysis.py` downloads the latest Zillow Research CSVs, runs the same pipeline as the notebook, and compares the results with the frozen 2025 baseline. No notebook is needed:

```bash
python scripts/refresh_analysis.py                    # latest data vs. frozen baseline
python scripts/refresh_analysis.py --force-download   # ignore the 7-day download cache
python scripts/refresh_analysis.py --source snapshot --no-compare   # reproduce the original results
python scripts/refresh_analysis.py --budget 5000000 --mortgage-rate 0.065 --projection-years 5
python scripts/refresh_analysis.py --regions West --states CA   # only California metros
```

It prints the recommendation and U.S. indicator comparison, and writes every result table as CSV plus a `summary.md` report to `outputs/` (change with `--output-dir`). Run `python scripts/refresh_analysis.py --help` for all options.

The pipeline can also be used from Python:

```python
from real_estate_analytics import analysis, data

config = analysis.Config(budget=12_000_000, down_payment=0.20, mortgage_rate=0.06, loan_years=30,
                         maintenance_rate=0.015, upgrade_cost=20_000, projection_years=10,
                         top_n_markets=10, recent_years=3,
                         regions=("South Atlantic",), states=())   # optional market filters
current = analysis.run(data.load_all("live"), config)
baseline = analysis.run(data.load_all("snapshot"), config)
print(analysis.compare_markets(baseline, current))
```

## Assumptions & Limitations

- Price and rent projections extrapolate historical compound annual growth rates (CAGR) and do not model market cycles or interest-rate changes.
- Q5 assumes a 20% down payment and a 30-year mortgage at 6%. Q6 assumes interest-only financing at 6%, a 1.5% one-time maintenance/tax cost, and a $20,000 upgrade per property. These are set in the notebook's setup cell.
- Closing costs, insurance, vacancy, property management, and capital-gains taxes are not modeled.
- Markets with less than two years of rent history use the U.S. average rent growth rate. Markets without any rent data, such as Vineyard Haven, MA, are excluded from the ROI analysis.
- Zillow has revised its Market Heat Index methodology since the baseline. Heat index values are not directly comparable across the two periods. For example, the U.S. value is 54 in the baseline and 17 now.
- Zillow revises historical data over time, so live values for past months may differ slightly from the snapshot.
- The analysis is descriptive. Statistical significance tests were not applied to the market rankings.
- **Methodology fix:** The original Q1 computed YoY growth with `pct_change` across interleaved rows from different metros, which inflated the growth figures (for example, Jackson's reported "72.6%"). Q1 now computes YoY growth per metro from annual averages over a common window. Jackson, WY still ranks first in the baseline, at 11.0%.

## Repository Structure

```
├── Real_Estate_Investment_Analytics.ipynb   # Full analysis with outputs (live data + baseline comparison)
├── app.py                                   # Streamlit web app: configurable settings and region filters
├── real_estate_analytics/                   # Reusable package
│   ├── data.py                              # Zillow download, caching, snapshot fallback, reshaping, geography
│   ├── finance.py                           # CAGR, projections, mortgage, and ROI calculations
│   └── analysis.py                          # End-to-end pipeline (Q3–Q6) and baseline comparison
├── scripts/
│   └── refresh_analysis.py                  # CLI: download latest data, rerun analysis, compare with baseline
├── data/                                    # Frozen March 2025 baseline snapshot (see data/README.md)
├── images/                                  # Key figures exported by the notebook
├── requirements.txt
└── README.md
```
