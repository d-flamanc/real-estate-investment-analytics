# Real Estate Investment Analytics: $12M Portfolio Strategy

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/d-flamanc/Real-Estate-Investment-Analytics---12M-Portfolio-Strategy-/blob/main/Real_Estate_Investment_Analytics.ipynb)
![Python](https://img.shields.io/badge/Python-3-blue)
![pandas](https://img.shields.io/badge/pandas-data%20wrangling-150458)

A data-driven investment analysis that uses Zillow housing data to recommend where an investor should deploy **$12 million** in U.S. residential real estate. The strategy is to buy, upgrade, and rent, while keeping the option to sell quickly.

> Group final project for **SEIS 631**.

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

## Key Findings

- **Prices are rising nationally.** U.S. home values trend upward over the long run while new listings trend downward, which suggests tight supply. The West shows the steepest regional increase.
- **High-value Western markets lead growth.** Among the West's highest-value (outlier) markets, Jackson, WY averaged about 72.6% positive YoY growth, followed by Colorado resort towns such as Edwards and Steamboat Springs.
- **Top 10 outlier markets by home value:** San Jose, Jackson, Breckenridge, Vineyard Haven, Key West, San Francisco, Santa Cruz, Edwards, Urban Honolulu, and Heber. San Jose and San Francisco remain strong seller's markets (heat index > 70).
- **Liquidity:** Average days on market bottomed out in 2021–2022 and climbed to 66.1 days in 2025. San Francisco and San Jose sell fastest among the top 10 markets.
- **Buy-rent-sell ROI (10-year horizon):** Key West (112.6%), Jackson (108.7%), and Heber (97.0%) lead.
- **Rent-only ROI (10-year horizon):** Only Jackson (21.2%) and Heber (0.2%) are positive, so selling is required to maximize returns.

### Recommendation

| Rank | Market |
|------|--------|
| 1 | **Jackson, WY** |
| 2 | **Heber, UT** |
| 3 | **Key West, FL** |

## Selected Visuals

| | |
|---|---|
| ![Top states by YoY growth](images/q1_top_states_yoy_growth.png) | ![U.S. home values and listings](images/q2_us_home_values_and_listings.png) |
| ![Heat index of top markets](images/q3_heat_index_top_markets.png) | ![Days on market](images/q4_days_on_market.png) |

![Projected home values](images/q5_projected_home_values.png)

## Data

All data comes from [Zillow Research](https://www.zillow.com/research/data/):

- Zillow Home Value Index (ZHVI), single-family homes
- Market Heat Index
- Median list price and new listings
- Days on market
- Zillow Observed Rent Index (ZORI)

Some datasets were enriched with city, state, U.S. Census region, and division columns. The notebook reads them directly from shared Google Drive/Sheets links, so no local data files are required.

## Tech Stack

Python · pandas · NumPy · Matplotlib · seaborn · SciPy · scikit-learn · Jupyter/Google Colab

## Running the Notebook

**Google Colab (recommended):** click the *Open in Colab* badge above and run all cells.

**Locally:**

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook Real_Estate_Investment_Analytics.ipynb
```

An internet connection is required to download the datasets.

## Assumptions & Limitations

- Price and rent projections extrapolate historical compound annual growth rates (CAGR) and do not model market cycles or interest-rate changes.
- Q5 assumes a 20% down payment and a 30-year mortgage at 6%. Q6 assumes interest-only financing at 6%, a 1.5% one-time maintenance/tax cost, and a $20,000 upgrade per property.
- Closing costs, insurance, vacancy, property management, and capital-gains taxes are not modeled.
- Markets without rental history use the U.S. average rent growth rate. Vineyard Haven, MA was excluded from the ROI analysis because it had no rental data.
- The analysis is descriptive. Statistical significance tests were not applied to the market rankings.

## Repository Structure

```
├── Real_Estate_Investment_Analytics.ipynb   # Full analysis with outputs
├── images/                                  # Key figures exported from the notebook
├── requirements.txt
└── README.md
```
