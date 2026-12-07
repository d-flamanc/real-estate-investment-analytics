"""Interactive web app for the real estate investment analysis.

Run from the repository root:

    streamlit run app.py

Every ``analysis.Config`` setting, plus region/state filters, is exposed in the sidebar.
"""

from __future__ import annotations

import io
import zipfile
from dataclasses import asdict, fields

import pandas as pd
import streamlit as st

from real_estate_analytics import analysis, data

st.set_page_config(page_title="Real Estate Investment Analytics", page_icon="🏠", layout="wide")


@st.cache_resource(show_spinner="Loading Zillow data...")
def load_datasets(source: str, refresh_token: int) -> dict[str, pd.DataFrame]:
    # refresh_token changes when the user forces a download, which invalidates this cache.
    return data.load_all(source, max_cache_age_days=0 if refresh_token else 7)


@st.cache_data(show_spinner="Running analysis...")
def run_analysis(source: str, refresh_token: int, config: dict):
    return analysis.run(load_datasets(source, refresh_token), analysis.Config(**config))


@st.cache_data
def state_options(source: str, refresh_token: int) -> list[str]:
    zhvi = load_datasets(source, refresh_token)["zhvi_all_homes"]
    states = data.add_geography(zhvi[zhvi["RegionType"] != "country"])["State"].dropna()
    return sorted(states.unique())


def config_code(cfg: dict) -> str:
    defaults = analysis.Config()
    changed = {k: v for k, v in cfg.items() if v != getattr(defaults, k)}
    args = ", ".join(f"{k}={v!r}" for k, v in changed.items())
    return (f"from real_estate_analytics import analysis, data\n\n"
            f"config = analysis.Config({args})\n"
            f"result = analysis.run(data.load_all({st.session_state.source!r}), config)")


def money(value: float) -> str:
    return f"${value:,.0f}"


# ---------------------------------------------------------------- sidebar
if "refresh_token" not in st.session_state:
    st.session_state.refresh_token = 0

defaults = analysis.Config()
with st.sidebar:
    st.header("Settings")
    with st.form("settings"):
        st.subheader("Data")
        source = st.radio("Data source", ["live", "snapshot"], key="source", horizontal=True,
                          format_func={"live": "Latest Zillow data", "snapshot": "Frozen 2025 baseline"}.get)
        compare = st.checkbox("Compare with frozen 2025 baseline", value=True, disabled=source == "snapshot")

        st.subheader("Markets")
        region_choices = list(data.CENSUS_REGIONS) + list(data.CENSUS_DIVISIONS)
        regions = st.multiselect("Census regions / divisions", region_choices,
                                 help="Leave empty to consider the whole U.S.")
        states = st.multiselect("States", state_options(source, st.session_state.refresh_token),
                                help="Combined with the region filter. Leave empty for all states.")

        st.subheader("Financing")
        budget = st.number_input("Budget ($)", min_value=100_000, value=int(defaults.budget), step=500_000)
        down_payment = st.slider("Down payment (%)", 0, 100, int(defaults.down_payment * 100)) / 100
        mortgage_rate = st.number_input("Mortgage rate (%)", 0.0, 20.0, defaults.mortgage_rate * 100, 0.125) / 100
        loan_years = st.select_slider("Loan term (years)", [10, 15, 20, 25, 30], value=defaults.loan_years)

        st.subheader("Costs")
        maintenance_rate = st.number_input("One-time maintenance/tax (% of price)", 0.0, 20.0,
                                           defaults.maintenance_rate * 100, 0.1) / 100
        upgrade_cost = st.number_input("Upgrade cost per property ($)", 0, 1_000_000,
                                       int(defaults.upgrade_cost), 5_000)

        st.subheader("Analysis")
        projection_years = st.slider("Holding period / projection (years)", 1, 20, defaults.projection_years)
        top_n_markets = st.slider("Markets to shortlist", 3, 30, defaults.top_n_markets)
        n_recommendations = st.slider("Markets to recommend", 1, 10, defaults.n_recommendations)
        recent_years = st.slider("Years of heat index / days-on-market history", 1, 10, defaults.recent_years)

        st.form_submit_button("Run analysis", type="primary", width="stretch")

    if st.button("Force fresh Zillow download", width="stretch", disabled=source == "snapshot"):
        st.session_state.refresh_token += 1
        st.cache_data.clear()

config = asdict(analysis.Config(
    budget=float(budget), down_payment=down_payment, mortgage_rate=mortgage_rate, loan_years=loan_years,
    maintenance_rate=maintenance_rate, upgrade_cost=float(upgrade_cost), projection_years=projection_years,
    top_n_markets=top_n_markets, recent_years=recent_years, n_recommendations=n_recommendations,
    regions=tuple(regions), states=tuple(states)))
compare = compare and source == "live"

# ---------------------------------------------------------------- results
st.title("🏠 Real Estate Investment Analytics")
st.caption("Short-term rental market analysis built on Zillow Research data. Adjust the settings in the sidebar "
           "and click **Run analysis**.")

try:
    result = run_analysis(source, st.session_state.refresh_token, config)
    baseline = run_analysis("snapshot", 0, config) if compare else None
except ValueError as error:
    st.error(f"{error} Try widening the region/state filters or shortlisting more markets.")
    st.stop()

years = projection_years
roi_col = f"ROI_{years}yr (%)"
rec = result.recommendation
scope = ", ".join(list(regions) + list(states)) or "United States"

c1, c2, c3, c4 = st.columns(4)
c1.metric("Data through", f"{result.as_of:%b %Y}")
c2.metric("Market scope", scope if len(scope) < 24 else f"{len(regions) + len(states)} filters")
c3.metric("Markets analyzed", len(result.current_value))
c4.metric(f"Top pick {years}-yr ROI", f"{rec[roi_col].iloc[0]:.1f}%", help=rec["RegionName"].iloc[0])

if result.excluded:
    st.info(f"Excluded for missing rent or home value data: {', '.join(result.excluded)}")

tabs = st.tabs(["Recommendation", "Markets", "Projections", "ROI", "Baseline comparison", "Export"])

with tabs[0]:
    st.subheader(f"Top {len(rec)} markets for a {money(budget)} budget")
    for _, row in rec.iterrows():
        with st.container(border=True):
            a, b, c, d = st.columns([2, 1, 1, 1])
            a.markdown(f"### {row['Rank']}. {row['RegionName']}")
            b.metric(f"{years}-yr buy-rent-sell ROI", f"{row[roi_col]:.1f}%")
            c.metric("Homes (with down payment)", f"{row['HomesWithDownPayment']:,}")
            d.metric("Avg. days to pending", "n/a" if pd.isna(row["AvgDaysOnMarket"]) else f"{row['AvgDaysOnMarket']:.0f}")
    money_cols = {c: "${:,.0f}" for c in rec.columns if c.startswith("BuyPrice") or c == "Budget"}
    st.dataframe(rec.style.format({**money_cols, roi_col: "{:.1f}%", "RentOnlyROI (%)": "{:.1f}%",
                                   "AvgDaysOnMarket": "{:.0f}"}, na_rep="–"), hide_index=True, width="stretch")

with tabs[1]:
    left, right = st.columns(2)
    with left:
        st.subheader("Shortlisted high-value markets")
        st.bar_chart(result.shortlist.set_index("RegionName")["HomeValue"], horizontal=True)
    with right:
        st.subheader("Market heat index")
        heat = result.heat.copy()
        heat.attrs = {}  # Arrow can't serialize the Timestamp metadata
        st.dataframe(heat.style.format("{:.0f}", na_rep="–").background_gradient(cmap="RdYlGn_r", axis=None),
                     width="stretch")
        st.caption("Higher = more seller-favorable market.")

with tabs[2]:
    st.subheader("Projected single-family home values")
    st.line_chart(result.value_projections.set_index("Year"))
    st.subheader("Projected monthly rent")
    rents = result.rent_projections.set_index("RegionName").drop(columns="StateName").T
    rents.index = rents.index.str.replace("Rent_", "").astype(int)
    st.line_chart(rents)
    st.caption(f"Projections extend each market's historical compound annual growth rate. "
               f"U.S. average rent growth used as fallback: {result.us_rent_growth:.2%}.")

with tabs[3]:
    for title, table in [(f"Buy, rent, then sell after {years} years", result.sale_roi_long),
                         (f"Rent only (no sale) for {years} years", result.rental_roi_long),
                         ("Buy, rent, then sell after 1 year", result.sale_roi_1yr),
                         ("Rent only for 1 year", result.rental_roi_1yr)]:
        st.subheader(title)
        col = [c for c in table.columns if c.startswith("ROI_")][0]
        left, right = st.columns([1, 2])
        left.bar_chart(table.set_index("RegionName")[col], horizontal=True)
        right.dataframe(table, hide_index=True, width="stretch")

with tabs[4]:
    if baseline is None:
        st.info("Select the latest Zillow data and enable the baseline comparison to see year-over-year changes.")
    else:
        st.subheader(f"U.S. indicators: {baseline.as_of:%b %Y} vs. {result.as_of:%b %Y}")
        st.dataframe(analysis.compare_indicators(baseline, result).style.format("{:,.2f}"), width="stretch")
        st.subheader("Markets: baseline vs. current")
        st.dataframe(analysis.compare_markets(baseline, result), width="stretch")
        st.caption("Zillow changed its market heat index methodology, so heat index values are not directly "
                   "comparable across periods.")

with tabs[5]:
    tables = {"recommendation": rec, "shortlist": result.shortlist, "heat_index": result.heat,
              "rent_projections": result.rent_projections, "value_projections": result.value_projections,
              f"sale_roi_{years}yr": result.sale_roi_long, f"rental_roi_{years}yr": result.rental_roi_long,
              "sale_roi_1yr": result.sale_roi_1yr, "rental_roi_1yr": result.rental_roi_1yr}
    if baseline is not None:
        tables["compare_indicators"] = analysis.compare_indicators(baseline, result)
        tables["compare_markets"] = analysis.compare_markets(baseline, result)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, table in tables.items():
            archive.writestr(f"{name}.csv", table.to_csv())
    st.download_button("Download all tables (ZIP of CSVs)", buffer.getvalue(),
                       file_name=f"real_estate_analysis_{result.as_of:%Y-%m}.zip", mime="application/zip")
    st.subheader("Reproduce in Python")
    st.code(config_code(config), language="python")
    st.caption("Settings used: " + ", ".join(f"{f.name}={config[f.name]!r}" for f in fields(analysis.Config)))
