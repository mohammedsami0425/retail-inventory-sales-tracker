"""Analytics for the retail inventory & sales tracker.

Pure functions over pandas DataFrames so they are unit-testable and reusable
from the Streamlit dashboard, the Excel export and notebooks alike.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

SERVICE_LEVEL_Z = {0.90: 1.282, 0.95: 1.645, 0.975: 1.960, 0.99: 2.326}


# --------------------------------------------------------------------------- #
# Classic inventory maths
# --------------------------------------------------------------------------- #
def reorder_point(avg_daily_demand: float, lead_time_days: float,
                  demand_std: float = 0.0, service_level: float = 0.95) -> float:
    """Reorder point = demand during lead time + safety stock.

    Safety stock = z × σ_demand × √lead_time.
    """
    if avg_daily_demand < 0 or lead_time_days < 0 or demand_std < 0:
        raise ValueError("inputs must be non-negative")
    z = SERVICE_LEVEL_Z.get(service_level)
    if z is None:
        raise ValueError(f"unsupported service level {service_level}; use one of {sorted(SERVICE_LEVEL_Z)}")
    return avg_daily_demand * lead_time_days + z * demand_std * math.sqrt(lead_time_days)


def eoq(annual_demand: float, order_cost_inr: float, holding_cost_per_unit_inr: float) -> float:
    """Economic order quantity = √(2DS/H)."""
    if annual_demand <= 0 or order_cost_inr <= 0 or holding_cost_per_unit_inr <= 0:
        raise ValueError("EOQ inputs must be positive")
    return math.sqrt(2 * annual_demand * order_cost_inr / holding_cost_per_unit_inr)


def days_of_cover(stock_units: float, avg_daily_demand: float) -> float:
    """How many days current stock lasts at average demand (inf if no demand)."""
    if avg_daily_demand <= 0:
        return float("inf")
    return stock_units / avg_daily_demand


# --------------------------------------------------------------------------- #
# Classification & profitability
# --------------------------------------------------------------------------- #
def abc_classification(daily_sales: pd.DataFrame, skus: pd.DataFrame,
                       a_share: float = 0.80, b_share: float = 0.95) -> pd.DataFrame:
    """ABC class by cumulative revenue share (A ≈ top 80%, B next 15%, C rest)."""
    rev = (daily_sales.groupby("sku", as_index=False)
           .agg(units_sold=("units_sold", "sum"), revenue_inr=("revenue_inr", "sum"),
                gross_profit_inr=("gross_profit_inr", "sum"))
           .sort_values("revenue_inr", ascending=False).reset_index(drop=True))
    total = rev["revenue_inr"].sum()
    rev["revenue_share"] = rev["revenue_inr"] / total if total else 0.0
    rev["cumulative_share"] = rev["revenue_share"].cumsum()
    # class by cumulative share *before* adding this SKU, so the SKU that
    # crosses the threshold still lands in the higher class
    before = rev["cumulative_share"] - rev["revenue_share"]
    rev["abc_class"] = np.select([before < a_share, before < b_share], ["A", "B"], default="C")
    rev = rev.merge(skus[["sku", "sku_name", "category"]], on="sku", how="left")
    rev["margin_pct"] = np.where(rev["revenue_inr"] > 0,
                                 rev["gross_profit_inr"] / rev["revenue_inr"] * 100, 0)
    return rev


def store_profitability(daily_sales: pd.DataFrame, stores: pd.DataFrame,
                        inventory_daily: pd.DataFrame | None = None) -> pd.DataFrame:
    """Revenue, gross profit, margin and wastage value per store."""
    agg = (daily_sales.groupby("store_id", as_index=False)
           .agg(units_sold=("units_sold", "sum"), revenue_inr=("revenue_inr", "sum"),
                gross_profit_inr=("gross_profit_inr", "sum"),
                stockout_units=("stockout_units", "sum")))
    agg["margin_pct"] = agg["gross_profit_inr"] / agg["revenue_inr"] * 100
    if inventory_daily is not None:
        waste = (inventory_daily.groupby("store_id", as_index=False)
                 .agg(wastage_value_inr=("wastage_value_inr", "sum"),
                      wasted_units=("wasted_units", "sum")))
        agg = agg.merge(waste, on="store_id", how="left")
        agg["wastage_pct_of_revenue"] = agg["wastage_value_inr"] / agg["revenue_inr"] * 100
    return agg.merge(stores[["store_id", "store_name", "format"]], on="store_id", how="left") \
              .sort_values("revenue_inr", ascending=False).reset_index(drop=True)


def sku_profitability(daily_sales: pd.DataFrame, skus: pd.DataFrame) -> pd.DataFrame:
    agg = (daily_sales.groupby("sku", as_index=False)
           .agg(units_sold=("units_sold", "sum"), revenue_inr=("revenue_inr", "sum"),
                gross_profit_inr=("gross_profit_inr", "sum")))
    agg["margin_pct"] = agg["gross_profit_inr"] / agg["revenue_inr"] * 100
    return agg.merge(skus[["sku", "sku_name", "category", "unit_cost_inr", "unit_price_inr"]],
                     on="sku", how="left").sort_values("gross_profit_inr", ascending=False) \
              .reset_index(drop=True)


# --------------------------------------------------------------------------- #
# Trends
# --------------------------------------------------------------------------- #
def sales_trend(daily_sales: pd.DataFrame, freq: str = "W") -> pd.DataFrame:
    """Revenue/units/profit resampled to daily (D), weekly (W) or monthly (ME)."""
    df = daily_sales.copy()
    df["date"] = pd.to_datetime(df["date"])
    out = (df.set_index("date").resample(freq)
           .agg(units_sold=("units_sold", "sum"), revenue_inr=("revenue_inr", "sum"),
                gross_profit_inr=("gross_profit_inr", "sum"),
                stockout_units=("stockout_units", "sum"))
           .reset_index())
    out["revenue_ma"] = out["revenue_inr"].rolling(4, min_periods=1).mean()
    return out


def wastage_trend(inventory_daily: pd.DataFrame, freq: str = "ME") -> pd.DataFrame:
    """Wastage % = wasted units / (sold + wasted) units, by period."""
    df = inventory_daily.copy()
    df["date"] = pd.to_datetime(df["date"])
    out = (df.set_index("date").resample(freq)
           .agg(wasted_units=("wasted_units", "sum"), sold_units=("sold_units", "sum"),
                wastage_value_inr=("wastage_value_inr", "sum"))
           .reset_index())
    handled = out["sold_units"] + out["wasted_units"]
    out["wastage_pct"] = np.where(handled > 0, out["wasted_units"] / handled * 100, 0)
    return out


def seasonality(daily_sales: pd.DataFrame) -> pd.DataFrame:
    """Average daily revenue by day of week (Mon=0 … Sun=6)."""
    df = daily_sales.copy()
    df["date"] = pd.to_datetime(df["date"])
    daily = df.groupby("date", as_index=False)["revenue_inr"].sum()
    daily["day_of_week"] = daily["date"].dt.weekday
    out = daily.groupby("day_of_week", as_index=False)["revenue_inr"].mean()
    out["day_name"] = pd.Categorical(
        out["day_of_week"].map(dict(enumerate(
            ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]))),
        categories=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], ordered=True)
    return out.sort_values("day_of_week").reset_index(drop=True)


# --------------------------------------------------------------------------- #
# Inventory health, stockout risk, slow movers, reorder alerts
# --------------------------------------------------------------------------- #
def latest_inventory(inventory_daily: pd.DataFrame) -> pd.DataFrame:
    """Closing stock per store×SKU on the most recent date."""
    last = inventory_daily["date"].max()
    return inventory_daily[inventory_daily["date"] == last][
        ["date", "store_id", "sku", "category", "closing_units"]].reset_index(drop=True)


def _demand_stats(daily_sales: pd.DataFrame, window_days: int = 28) -> pd.DataFrame:
    df = daily_sales.copy()
    df["date"] = pd.to_datetime(df["date"])
    cutoff = df["date"].max() - pd.Timedelta(days=window_days - 1)
    recent = df[df["date"] >= cutoff]
    return (recent.groupby(["store_id", "sku"], as_index=False)
            .agg(avg_daily_demand=("units_sold", "mean"),
                 demand_std=("units_sold", "std"))
            .fillna({"demand_std": 0.0}))


def inventory_health(inventory_daily: pd.DataFrame, daily_sales: pd.DataFrame,
                     skus: pd.DataFrame, suppliers: pd.DataFrame) -> pd.DataFrame:
    """Current stock vs demand: days of cover, reorder point, stockout risk.

    Risk score 0–100: 100 = will stock out before a replenishment could
    arrive; scaled by cover relative to lead time + safety buffer.
    """
    snap = latest_inventory(inventory_daily)
    stats = _demand_stats(daily_sales)
    lead = suppliers.set_index("supplier_id")["lead_time_days"]
    sku_info = skus.set_index("sku")
    df = snap.merge(stats, on=["store_id", "sku"], how="left").fillna(
        {"avg_daily_demand": 0.0, "demand_std": 0.0})
    df["sku_name"] = df["sku"].map(sku_info["sku_name"])
    df["unit_cost_inr"] = df["sku"].map(sku_info["unit_cost_inr"])
    df["lead_time_days"] = df["sku"].map(sku_info["supplier_id"]).map(lead)
    df["days_of_cover"] = [days_of_cover(s, d) for s, d in
                           zip(df["closing_units"], df["avg_daily_demand"])]
    df["reorder_point_units"] = [reorder_point(d, lt, sd)
                                 for d, lt, sd in zip(df["avg_daily_demand"],
                                                      df["lead_time_days"], df["demand_std"])]
    cover = df["days_of_cover"].replace(np.inf, 999)
    df["stockout_risk_score"] = np.clip(
        100 * (1 - cover / (df["lead_time_days"] + 3)), 0, 100).round(1)
    df["stock_value_inr"] = (df["closing_units"] * df["unit_cost_inr"]).round(2)
    # REORDER NOW = cover will run out before a replenishment ordered today
    # could arrive (cover <= lead time + 1 day buffer)
    df["status"] = np.select(
        [df["closing_units"] <= 0,
         df["days_of_cover"] <= df["lead_time_days"] + 1,
         df["days_of_cover"] > 30],
        ["OUT OF STOCK", "REORDER NOW", "OVERSTOCKED"], default="OK")
    return df.sort_values("stockout_risk_score", ascending=False).reset_index(drop=True)


def reorder_alerts(health: pd.DataFrame, stores: pd.DataFrame,
                   order_cost_inr: float = 350.0, holding_rate: float = 0.25) -> pd.DataFrame:
    """Rows at/below reorder point with a suggested EOQ-based order quantity."""
    alerts = health[health["status"].isin(["OUT OF STOCK", "REORDER NOW"])].copy()
    if alerts.empty:
        return alerts
    annual_demand = alerts["avg_daily_demand"] * 365
    holding = (alerts["unit_cost_inr"] * holding_rate).clip(lower=0.5)
    alerts["suggested_order_qty"] = np.ceil(
        np.sqrt(2 * annual_demand.clip(lower=1) * order_cost_inr / holding)).astype(int)
    # never suggest less than two weeks of demand for fast movers
    alerts["suggested_order_qty"] = np.maximum(
        alerts["suggested_order_qty"], np.ceil(alerts["avg_daily_demand"] * 14)).astype(int)
    alerts["suggested_order_value_inr"] = (
        alerts["suggested_order_qty"] * alerts["unit_cost_inr"]).round(2)
    alerts = alerts.merge(stores[["store_id", "store_name"]], on="store_id", how="left")
    cols = ["store_id", "store_name", "sku", "sku_name", "category", "closing_units",
            "avg_daily_demand", "days_of_cover", "lead_time_days", "reorder_point_units",
            "stockout_risk_score", "status", "suggested_order_qty", "suggested_order_value_inr"]
    return alerts[cols].sort_values("stockout_risk_score", ascending=False).reset_index(drop=True)


def slow_movers(health: pd.DataFrame, cover_threshold_days: float = 30) -> pd.DataFrame:
    """SKUs tying up cash: high days-of-cover with meaningful stock value."""
    slow = health[(health["days_of_cover"] > cover_threshold_days) &
                  (health["closing_units"] > 0)].copy()
    return slow.sort_values("stock_value_inr", ascending=False).reset_index(drop=True)


def kpi_summary(daily_sales: pd.DataFrame, inventory_daily: pd.DataFrame) -> dict:
    """Headline KPIs for the dashboard / Excel KPI sheet."""
    revenue = float(daily_sales["revenue_inr"].sum())
    profit = float(daily_sales["gross_profit_inr"].sum())
    sold = int(daily_sales["units_sold"].sum())
    wasted = int(inventory_daily["wasted_units"].sum())
    days = daily_sales["date"].nunique()
    last30 = daily_sales[pd.to_datetime(daily_sales["date"]) >
                         pd.to_datetime(daily_sales["date"]).max() - pd.Timedelta(days=30)]
    prev30 = daily_sales[(pd.to_datetime(daily_sales["date"]) <=
                          pd.to_datetime(daily_sales["date"]).max() - pd.Timedelta(days=30)) &
                         (pd.to_datetime(daily_sales["date"]) >
                          pd.to_datetime(daily_sales["date"]).max() - pd.Timedelta(days=60))]
    growth = ((last30["revenue_inr"].sum() / prev30["revenue_inr"].sum() - 1) * 100
              if len(prev30) and prev30["revenue_inr"].sum() else 0.0)
    return {
        "period_days": int(days),
        "total_revenue_inr": round(revenue, 2),
        "total_gross_profit_inr": round(profit, 2),
        "gross_margin_pct": round(profit / revenue * 100, 2) if revenue else 0.0,
        "units_sold": sold,
        "avg_daily_revenue_inr": round(revenue / days, 2) if days else 0.0,
        "revenue_growth_last30_vs_prev30_pct": round(float(growth), 2),
        "wastage_pct_units": round(wasted / (sold + wasted) * 100, 2) if sold + wasted else 0.0,
        "wastage_value_inr": round(float(inventory_daily["wastage_value_inr"].sum()), 2),
        "stockout_units": int(daily_sales["stockout_units"].sum()),
        "stockout_rate_pct": round(
            daily_sales["stockout_units"].sum() /
            max(sold + daily_sales["stockout_units"].sum(), 1) * 100, 2),
    }
