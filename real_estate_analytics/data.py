"""Load Zillow Research datasets and derive the enrichments used in the analysis.

Two data sources are supported:

* ``"live"`` downloads the latest public CSVs from Zillow Research and caches them
  in ``data/cache/``. If a download fails, the bundled snapshot is used instead.
* ``"snapshot"`` reads the copies in ``data/``, captured in March 2025 when the
  original analysis was produced.
"""

from __future__ import annotations

import time
import urllib.request
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ZILLOW_BASE_URL = "https://files.zillowstatic.com/research/public_csvs/"
ID_COLUMNS = ["RegionID", "SizeRank", "RegionName", "RegionType", "StateName"]
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "data"


@dataclass(frozen=True)
class Dataset:
    description: str
    zillow_path: str
    snapshot_file: str


DATASETS: dict[str, Dataset] = {
    "zhvi_all_homes": Dataset(
        "ZHVI, all homes (SFR + condo), mid-tier, smoothed & seasonally adjusted",
        "zhvi/Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv",
        "zhvi_all_homes.csv.gz",
    ),
    "zhvi_single_family": Dataset(
        "ZHVI, single-family homes, mid-tier, smoothed & seasonally adjusted",
        "zhvi/Metro_zhvi_uc_sfr_tier_0.33_0.67_sm_sa_month.csv",
        "zhvi_home_values.csv.gz",
    ),
    "heat_index": Dataset(
        "Market Heat Index (SFR + condo)",
        "market_temp_index/Metro_market_temp_index_uc_sfrcondo_month.csv",
        "market_heat_index.csv",
    ),
    "list_price": Dataset(
        "Median list price (SFR + condo), smoothed",
        "mlp/Metro_mlp_uc_sfrcondo_sm_month.csv",
        "median_list_price.csv",
    ),
    "new_listings": Dataset(
        "New listings (SFR + condo), smoothed",
        "new_listings/Metro_new_listings_uc_sfrcondo_sm_month.csv",
        "new_listings.csv",
    ),
    "days_on_market": Dataset(
        "Mean days to pending (SFR + condo), smoothed",
        "mean_doz_pending/Metro_mean_doz_pending_uc_sfrcondo_sm_month.csv",
        "days_on_market.csv",
    ),
    "rent": Dataset(
        "Zillow Observed Rent Index (ZORI), single-family, smoothed",
        "zori/Metro_zori_uc_sfr_sm_month.csv",
        "zori_rent_index.csv",
    ),
}

# U.S. Census Bureau regions and divisions, keyed by state postal code
CENSUS_DIVISIONS: dict[str, list[str]] = {
    "New England": ["CT", "ME", "MA", "NH", "RI", "VT"],
    "Middle Atlantic": ["NJ", "NY", "PA"],
    "East North Central": ["IL", "IN", "MI", "OH", "WI"],
    "West North Central": ["IA", "KS", "MN", "MO", "NE", "ND", "SD"],
    "South Atlantic": ["DE", "DC", "FL", "GA", "MD", "NC", "SC", "VA", "WV"],
    "East South Central": ["AL", "KY", "MS", "TN"],
    "West South Central": ["AR", "LA", "OK", "TX"],
    "Mountain": ["AZ", "CO", "ID", "MT", "NV", "NM", "UT", "WY"],
    "Pacific": ["AK", "CA", "HI", "OR", "WA"],
}
CENSUS_REGIONS: dict[str, list[str]] = {
    "Northeast": ["New England", "Middle Atlantic"],
    "Midwest": ["East North Central", "West North Central"],
    "South": ["South Atlantic", "East South Central", "West South Central"],
    "West": ["Mountain", "Pacific"],
}
STATE_TO_DIVISION = {state: division for division, states in CENSUS_DIVISIONS.items() for state in states}
DIVISION_TO_REGION = {division: region for region, divisions in CENSUS_REGIONS.items() for division in divisions}


def _download(url: str, destination: Path, timeout: int = 120) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = response.read()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(payload)


def load_dataset(
    name: str,
    source: str = "live",
    data_dir: Path | str = DEFAULT_DATA_DIR,
    max_cache_age_days: float = 7,
) -> pd.DataFrame:
    """Return a Zillow dataset in its native wide format (one column per month)."""
    if source not in {"live", "snapshot"}:
        raise ValueError("source must be 'live' or 'snapshot'")
    dataset = DATASETS[name]
    data_dir = Path(data_dir)
    path = data_dir / dataset.snapshot_file

    if source == "live":
        cached = data_dir / "cache" / Path(dataset.zillow_path).name
        is_fresh = cached.exists() and (time.time() - cached.stat().st_mtime) < max_cache_age_days * 86400
        try:
            if not is_fresh:
                _download(ZILLOW_BASE_URL + dataset.zillow_path, cached)
            path = cached
        except OSError as error:
            if cached.exists():
                warnings.warn(f"Could not refresh '{name}' ({error}); using the cached copy.")
                path = cached
            else:
                warnings.warn(f"Could not download '{name}' ({error}); using the bundled snapshot.")

    return pd.read_csv(path)


def load_all(source: str = "live", data_dir: Path | str = DEFAULT_DATA_DIR, **kwargs) -> dict[str, pd.DataFrame]:
    """Load every dataset used by the analysis."""
    return {name: load_dataset(name, source, data_dir, **kwargs) for name in DATASETS}


def date_columns(df: pd.DataFrame) -> list[str]:
    """Return the monthly value columns of a wide Zillow dataset."""
    return [column for column in df.columns if column not in ID_COLUMNS]


def latest_date(df: pd.DataFrame) -> pd.Timestamp:
    return pd.to_datetime(date_columns(df)).max()


def to_long(df: pd.DataFrame, value_name: str) -> pd.DataFrame:
    """Melt a wide Zillow dataset into one row per region and month."""
    long = df.melt(id_vars=[c for c in ID_COLUMNS if c in df.columns], var_name="Date", value_name=value_name)
    long["Date"] = pd.to_datetime(long["Date"])
    long["Year"] = long["Date"].dt.year
    long["Month"] = long["Date"].dt.month
    return long.dropna(subset=[value_name]).reset_index(drop=True)


def add_geography(df: pd.DataFrame, region_name_column: str = "RegionName") -> pd.DataFrame:
    """Split ``"City, ST"`` region names and attach Census region and division."""
    out = df.copy()
    parts = out[region_name_column].str.rsplit(",", n=1, expand=True)
    out["CITY"] = parts[0].str.strip()
    out["State"] = parts[1].str.strip() if parts.shape[1] > 1 else np.nan
    out["DIVISION"] = out["State"].map(STATE_TO_DIVISION)
    out["REGION"] = out["DIVISION"].map(DIVISION_TO_REGION)
    return out


def add_value_tiers(df: pd.DataFrame, value_column: str = "HomeValue") -> pd.DataFrame:
    """Assign each observation to a pooled quartile tier (Q1-Q4) or the high-value ``Outlier`` tier.

    Outliers are values above Q3 + 1.5 * IQR of the pooled distribution. The subgroup
    index is the mean value per tier and month.
    """
    out = df.copy()
    q1, q2, q3 = out[value_column].quantile([0.25, 0.5, 0.75])
    upper_fence = q3 + 1.5 * (q3 - q1)
    out["Subgroup"] = pd.cut(
        out[value_column],
        bins=[-np.inf, q1, q2, q3, upper_fence, np.inf],
        labels=["Q1", "Q2", "Q3", "Q4", "Outlier"],
    ).astype(str)
    out["HomeValue Subgroup Index USD"] = out.groupby(["Date", "Subgroup"])[value_column].transform("mean")
    return out


def yearly_average(df: pd.DataFrame, prefix: str) -> pd.DataFrame:
    """Replace monthly columns with calendar-year averages named ``{prefix}_{year}``."""
    months = date_columns(df)
    years = pd.to_datetime(months).year
    averages = df[months].T.groupby(years).mean().T
    averages.columns = [f"{prefix}_{year}" for year in averages.columns]
    return pd.concat([df[[c for c in ID_COLUMNS if c in df.columns]], averages], axis=1)
