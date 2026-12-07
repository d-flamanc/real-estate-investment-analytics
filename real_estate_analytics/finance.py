"""Growth, projection, and return-on-investment calculations."""

from __future__ import annotations

import numpy as np
import pandas as pd


def cagr_from_yearly(row: pd.Series, prefix: str) -> float:
    """Compound annual growth rate between the first and last years with data.

    ``row`` holds columns named ``{prefix}_{year}``. Returns NaN when fewer than two
    years are available.
    """
    values = {
        int(column.rsplit("_", 1)[-1]): row[column]
        for column in row.index
        if str(column).startswith(f"{prefix}_") and pd.notna(row[column])
    }
    if len(values) < 2:
        return np.nan
    start_year, end_year = min(values), max(values)
    start_value, end_value = values[start_year], values[end_year]
    if start_value <= 0 or end_value <= 0:
        return np.nan
    return (end_value / start_value) ** (1 / (end_year - start_year)) - 1


def project(start_value: float, growth_rate: float, base_year: int, years: int) -> dict[int, float]:
    """Compound ``start_value`` forward for each of the next ``years`` years."""
    return {base_year + t: start_value * (1 + growth_rate) ** t for t in range(1, years + 1)}


def monthly_payment(principal: float, rate: float = 0.06, years: int = 30) -> float:
    """Fixed-rate amortizing mortgage payment."""
    r = rate / 12
    n = years * 12
    return principal * r * (1 + r) ** n / ((1 + r) ** n - 1)


def sale_roi(
    buy_price: float,
    sell_price: float,
    rent_income: float,
    holding_years: int,
    down_payment: float = 0.20,
    rate: float = 0.06,
    loan_years: int = 30,
) -> dict[str, float]:
    """Buy with a mortgage, rent the home out, then sell it (Question 5)."""
    mortgage_paid = monthly_payment(buy_price * (1 - down_payment), rate, loan_years) * 12 * holding_years
    net_profit = sell_price + rent_income - mortgage_paid
    return {"MortgagePaid": mortgage_paid, "NetProfit": net_profit, "ROI": (net_profit - buy_price) / buy_price * 100}


def rental_roi(
    buy_price: float,
    rent_income: float,
    holding_years: int,
    rate: float = 0.06,
    maintenance_rate: float = 0.015,
    upgrade_cost: float = 20_000,
) -> dict[str, float]:
    """Upgrade and rent the home without selling it, using interest-only financing (Question 6)."""
    mortgage_paid = buy_price * rate * holding_years
    maintenance = buy_price * maintenance_rate
    net_income = rent_income - mortgage_paid - maintenance - upgrade_cost
    return {
        "Mortgage": mortgage_paid,
        "OneTimeMaint": maintenance,
        "OneTimeUpgrade": upgrade_cost,
        "NetProfit": net_income,
        "ROI": net_income / buy_price * 100,
    }
