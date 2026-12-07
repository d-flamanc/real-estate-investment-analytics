"""End-to-end analysis pipeline shared by the notebook and the baseline comparison.

``run`` applies the whole methodology to a set of datasets. The notebook calls it for
the current (live) data and for the frozen March 2025 snapshot, so both are analyzed
identically.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import SimpleNamespace

import pandas as pd

from . import data as zd
from . import finance


@dataclass
class Config:
    budget: float = 12_000_000
    down_payment: float = 0.20
    mortgage_rate: float = 0.06
    loan_years: int = 30
    maintenance_rate: float = 0.015
    upgrade_cost: float = 20_000
    projection_years: int = 10
    top_n_markets: int = 10
    recent_years: int = 6
    n_recommendations: int = 3
    # Optional market filters; empty means all of the U.S.
    regions: tuple[str, ...] = ()
    states: tuple[str, ...] = ()


def filter_markets(home_value_df: pd.DataFrame, regions=(), states=()) -> pd.DataFrame:
    """Keep markets in the given Census regions/divisions and states (both optional; combined with AND)."""
    out = home_value_df
    if regions:
        out = out[out["REGION"].isin(regions) | out["DIVISION"].isin(regions)]
    if states:
        out = out[out["State"].isin(states)]
    return out


def _country_row(df: pd.DataFrame) -> pd.Series:
    return df[df["RegionType"] == "country"].iloc[0]


def us_series(df: pd.DataFrame, name: str) -> pd.Series:
    """U.S. national monthly series from a wide Zillow dataset."""
    series = _country_row(df)[zd.date_columns(df)].dropna().astype(float)
    series.index = pd.to_datetime(series.index)
    return series.rename(name)


def build_home_values(datasets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Long ZHVI (all homes) table with geography and value tiers."""
    zhvi = datasets["zhvi_all_homes"]
    long = zd.to_long(zhvi[zhvi["RegionType"] != "country"], "HomeValue")
    return zd.add_value_tiers(zd.add_geography(long))


def shortlist_markets(home_value_df: pd.DataFrame, heat_index_df: pd.DataFrame, n: int) -> pd.DataFrame:
    """Top ``n`` IQR outlier markets by average home value among metros with a heat index (Q3).

    If fewer than ``n`` markets are outliers (common when filtering to a small region),
    the list is topped up with the next highest-value markets.
    """
    merged = home_value_df.merge(heat_index_df[["RegionID"]], on="RegionID", how="inner")
    q1, q3 = merged["HomeValue"].quantile([0.25, 0.75])
    iqr = q3 - q1
    outliers = merged[(merged["HomeValue"] < q1 - 1.5 * iqr) | (merged["HomeValue"] > q3 + 1.5 * iqr)]
    picks = outliers.groupby("RegionName")["HomeValue"].mean().nlargest(n)
    if len(picks) < n:
        rest = merged[~merged["RegionName"].isin(picks.index)].groupby("RegionName")["HomeValue"].mean()
        picks = pd.concat([picks, rest.nlargest(n - len(picks))])
    return picks.reset_index()


def heat_table(heat_index_df: pd.DataFrame, markets: list[str], recent_years: int) -> pd.DataFrame:
    """Heat index at the latest available month of each of the last ``recent_years`` years."""
    columns = zd.date_columns(heat_index_df)
    dates = pd.Series(pd.to_datetime(columns))[heat_index_df[columns].notna().any().values]
    year_end = dates.groupby(dates.dt.year).max().tail(recent_years)
    rename = {d.strftime("%Y-%m-%d"): str(year) for year, d in year_end.items()}
    table = (heat_index_df.set_index("RegionName").loc[lambda h: h.index.isin(markets), list(rename)]
             .rename(columns=rename).reindex(markets).astype(float))
    table.attrs["latest_date"] = year_end.iloc[-1]
    return table


def days_on_market(dom_df: pd.DataFrame, recent_years: int) -> pd.DataFrame:
    """Long metro-level days-to-pending table limited to the last ``recent_years`` years."""
    long = zd.add_geography(zd.to_long(dom_df[dom_df["RegionType"] != "country"], "DaysOnMarket"))
    years = sorted(long["Year"].unique())[-recent_years:]
    return long[long["Year"].isin(years)].rename(columns={"CITY": "City"})


def rent_growth(rent_df: pd.DataFrame, markets: list[str], lookback_years: int):
    """Yearly rents and rent CAGR for ``markets`` over the lookback window.

    Markets with a single year of data use the U.S. rate; markets with no current-year
    rent are dropped. Returns ``(table, us_rate, base_year, years)``.
    """
    yearly = zd.yearly_average(rent_df, "AverageRent")
    base_year = int([c for c in yearly.columns if c.startswith("AverageRent_")][-1].split("_")[-1])
    years = [y for y in range(base_year - lookback_years, base_year + 1) if f"AverageRent_{y}" in yearly]
    us_name = _country_row(rent_df)["RegionName"]

    table = yearly[yearly["RegionName"].isin(markets) | (yearly["RegionName"] == us_name)]
    table = table[["RegionName", "StateName"] + [f"AverageRent_{y}" for y in years]].copy()
    table["AnnualRentalGrowthRate"] = table.apply(finance.cagr_from_yearly, axis=1, prefix="AverageRent")
    us_rate = table.loc[table["RegionName"] == us_name, "AnnualRentalGrowthRate"].iloc[0]
    table["AnnualRentalGrowthRate"] = table["AnnualRentalGrowthRate"].fillna(us_rate)
    table = table[(table["RegionName"] != us_name) & table[f"AverageRent_{base_year}"].notna()]
    return table, us_rate, base_year, years


def value_growth(zhvi_df: pd.DataFrame, markets: list[str]):
    """Yearly single-family home values and long-run CAGR. Returns ``(table, base_year)``."""
    table = zd.yearly_average(zhvi_df, "AverageValue")
    base_year = int([c for c in table.columns if c.startswith("AverageValue_")][-1].split("_")[-1])
    table = table[table["RegionName"].isin(markets)].copy()
    table["AnnualValueGrowthRate"] = table.apply(finance.cagr_from_yearly, axis=1, prefix="AverageValue")
    return table.dropna(subset=[f"AverageValue_{base_year}", "AnnualValueGrowthRate"]), base_year


def project_rents(table: pd.DataFrame, base_year: int, years: int) -> pd.DataFrame:
    return pd.DataFrame([
        {"RegionName": row["RegionName"], "StateName": row["StateName"],
         **{f"Rent_{y}": v for y, v in finance.project(
             row[f"AverageRent_{base_year}"], row["AnnualRentalGrowthRate"], base_year, years).items()}}
        for _, row in table.iterrows()
    ])


def project_values(table: pd.DataFrame, base_year: int, years: int) -> pd.DataFrame:
    return pd.DataFrame(
        {row["RegionName"]: finance.project(row[f"AverageValue_{base_year}"], row["AnnualValueGrowthRate"], base_year, years)
         for _, row in table.iterrows()}
    ).rename_axis("Year").reset_index()


def sale_roi_table(r: SimpleNamespace, holding_years: int, cfg: Config) -> pd.DataFrame:
    """Q5: buy with a mortgage, rent, then sell after ``holding_years``."""
    sell_year = r.value_base_year + holding_years
    rent_cols = [f"Rent_{r.rent_base_year + t}" for t in range(1, holding_years + 1)]
    values = r.value_projections.set_index("Year")
    rents = r.rent_projections.set_index("RegionName")
    rows = []
    for market, buy in r.current_value.items():
        rent_total = rents.loc[market, rent_cols].sum() * 12
        sell = values.loc[sell_year, market]
        res = finance.sale_roi(buy, sell, rent_total, holding_years, cfg.down_payment, cfg.mortgage_rate, cfg.loan_years)
        rows.append({"RegionName": market, f"BuyPrice_{r.value_base_year}": buy, f"SellPrice_{sell_year}": sell,
                     f"TotalRent_{holding_years}yr": rent_total, f"MortgagePaid_{holding_years}yr": res["MortgagePaid"],
                     "NetProfit": res["NetProfit"], f"ROI_{holding_years}yr (%)": res["ROI"]})
    return pd.DataFrame(rows).sort_values(f"ROI_{holding_years}yr (%)", ascending=False).round(2).reset_index(drop=True)


def rental_roi_table(r: SimpleNamespace, holding_years: int, cfg: Config) -> pd.DataFrame:
    """Q6: upgrade and rent without selling, interest-only financing."""
    rent_cols = [f"Rent_{r.rent_base_year + t}" for t in range(1, holding_years + 1)]
    rents = r.rent_projections.set_index("RegionName")
    rows = []
    for market, buy in r.current_value.items():
        rent_total = rents.loc[market, rent_cols].sum() * 12
        res = finance.rental_roi(buy, rent_total, holding_years, cfg.mortgage_rate, cfg.maintenance_rate, cfg.upgrade_cost)
        rows.append({"RegionName": market, f"TotalRent_{holding_years}yr": rent_total,
                     f"Mortgage_{holding_years}yr": res["Mortgage"], "OneTimeMaint": res["OneTimeMaint"],
                     "OneTimeUpgrade": res["OneTimeUpgrade"], "NetProfit": res["NetProfit"],
                     f"ROI_{holding_years}yr (%)": res["ROI"]})
    return pd.DataFrame(rows).sort_values(f"ROI_{holding_years}yr (%)", ascending=False).round(2).reset_index(drop=True)


def recommend(r: SimpleNamespace, cfg: Config) -> pd.DataFrame:
    """Top markets by full-horizon buy-rent-sell ROI, with an even split of the budget."""
    roi_col = f"ROI_{cfg.projection_years}yr (%)"
    price_col = f"BuyPrice_{r.value_base_year}"
    picks = r.sale_roi_long[["RegionName", price_col, roi_col]].head(cfg.n_recommendations).copy()
    picks.insert(0, "Rank", range(1, len(picks) + 1))
    allocation = cfg.budget / len(picks)
    picks["Budget"] = allocation
    picks["HomesWithDownPayment"] = (allocation // (picks[price_col] * cfg.down_payment)).astype(int)
    picks["HomesAllCash"] = (allocation // picks[price_col]).astype(int)
    picks["RentOnlyROI (%)"] = picks["RegionName"].map(r.rental_roi_long.set_index("RegionName")[roi_col])
    speed = r.dom_recent[r.dom_recent["RegionName"].isin(r.top_markets)].groupby("RegionName")["DaysOnMarket"].mean()
    picks["AvgDaysOnMarket"] = picks["RegionName"].map(speed.round(1))
    return picks.reset_index(drop=True)


def market_indicators(datasets: dict[str, pd.DataFrame]) -> pd.Series:
    """Headline U.S. indicators as of the latest month in each dataset."""
    def latest(name, label):
        s = us_series(datasets[name], label)
        prior = s[s.index <= s.index[-1] - pd.DateOffset(years=1)]
        return s.iloc[-1], (s.iloc[-1] / prior.iloc[-1] - 1) * 100 if len(prior) else float("nan"), s.index[-1]

    rows = {}
    for name, label in [("zhvi_single_family", "U.S. home value (ZHVI, single-family)"),
                        ("list_price", "U.S. median list price"),
                        ("new_listings", "U.S. new listings (monthly)"),
                        ("rent", "U.S. rent (ZORI, single-family)"),
                        ("days_on_market", "U.S. mean days to pending")]:
        value, yoy, date = latest(name, label)
        rows[(label, "Value")] = value
        rows[(label, "YoY change (%)")] = yoy
    heat = datasets["heat_index"]
    rows[("U.S. market heat index", "Value")] = us_series(heat, "heat").iloc[-1]
    return pd.Series(rows)


def run(datasets: dict[str, pd.DataFrame], cfg: Config | None = None) -> SimpleNamespace:
    """Apply the full methodology (Q3 shortlist through the final recommendation) to ``datasets``."""
    cfg = cfg or Config()
    r = SimpleNamespace(config=cfg, as_of=zd.latest_date(datasets["zhvi_single_family"]))
    r.home_values = build_home_values(datasets)
    r.market_pool = filter_markets(r.home_values, cfg.regions, cfg.states)
    if r.market_pool.empty:
        raise ValueError("No markets match the selected regions/states.")
    r.shortlist = shortlist_markets(r.market_pool, datasets["heat_index"], cfg.top_n_markets)
    r.top_markets = r.shortlist["RegionName"].tolist()
    if not r.top_markets:
        raise ValueError("None of the selected markets has Zillow market heat index data.")
    r.heat = heat_table(datasets["heat_index"], r.top_markets, cfg.recent_years)
    r.dom_recent = days_on_market(datasets["days_on_market"], cfg.recent_years)

    r.rent_growth, r.us_rent_growth, r.rent_base_year, r.rent_lookback = rent_growth(
        datasets["rent"], r.top_markets, cfg.projection_years)
    r.rent_projections = project_rents(r.rent_growth, r.rent_base_year, cfg.projection_years)

    r.value_growth, r.value_base_year = value_growth(datasets["zhvi_single_family"], r.rent_projections["RegionName"].tolist())
    r.value_projections = project_values(r.value_growth, r.value_base_year, cfg.projection_years)
    r.current_value = r.value_growth.set_index("RegionName")[f"AverageValue_{r.value_base_year}"]
    r.excluded = sorted(set(r.top_markets) - set(r.current_value.index))
    if r.current_value.empty:
        raise ValueError("None of the shortlisted markets has enough rent and home value history to analyze.")

    r.sale_roi_1yr = sale_roi_table(r, 1, cfg)
    r.sale_roi_long = sale_roi_table(r, cfg.projection_years, cfg)
    r.rental_roi_1yr = rental_roi_table(r, 1, cfg)
    r.rental_roi_long = rental_roi_table(r, cfg.projection_years, cfg)
    r.recommendation = recommend(r, cfg)
    r.indicators = market_indicators(datasets)
    return r


def compare_indicators(baseline: SimpleNamespace, current: SimpleNamespace) -> pd.DataFrame:
    """Side-by-side U.S. indicators: frozen baseline vs. current."""
    out = pd.DataFrame({f"Baseline ({baseline.as_of:%b %Y})": baseline.indicators,
                        f"Current ({current.as_of:%b %Y})": current.indicators})
    out["Change"] = out.iloc[:, 1] - out.iloc[:, 0]
    return out


def compare_markets(baseline: SimpleNamespace, current: SimpleNamespace) -> pd.DataFrame:
    """Per-market comparison across the union of both shortlists."""
    roi_col = f"ROI_{current.config.projection_years}yr (%)"

    def frame(r, label):
        roi = r.sale_roi_long.set_index("RegionName")
        return pd.DataFrame({
            f"Shortlisted {label}": pd.Series(True, index=r.top_markets),
            f"Home value {label}": r.current_value,
            f"Rent growth {label}": r.rent_growth.set_index("RegionName")["AnnualRentalGrowthRate"],
            f"Heat index {label}": r.heat.iloc[:, -1],
            f"ROI rank {label}": pd.Series(range(1, len(roi) + 1), index=roi.index),
            f"{roi_col} {label}": roi[roi_col],
        })

    out = frame(baseline, "baseline").join(frame(current, "current"), how="outer")
    for col in [c for c in out.columns if c.startswith("Shortlisted")]:
        out[col] = out[col].fillna(False).astype(bool)
    out["Status"] = out.apply(lambda row: "kept" if row["Shortlisted baseline"] and row["Shortlisted current"]
                              else ("new" if row["Shortlisted current"] else "dropped"), axis=1)
    out["Home value change (%)"] = (out["Home value current"] / out["Home value baseline"] - 1) * 100
    out["ROI change (pts)"] = out[f"{roi_col} current"] - out[f"{roi_col} baseline"]
    return out.sort_values(["ROI rank current", "ROI rank baseline"], na_position="last")
