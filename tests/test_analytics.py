import math
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from retail_tracker import analytics
from retail_tracker.data_generator import generate_dataset


@pytest.fixture(scope="module")
def ds():
    return generate_dataset(seed=7, n_stores=4, days=120)


# ---------------------------------------------------------------- maths
def test_reorder_point_no_variability():
    assert analytics.reorder_point(10, 5) == 50


def test_reorder_point_safety_stock():
    # z(95%)=1.645, sigma=4, lead=4 -> 40 + 1.645*4*2
    assert analytics.reorder_point(10, 4, demand_std=4) == pytest.approx(40 + 1.645 * 4 * 2)


def test_reorder_point_rejects_bad_inputs():
    with pytest.raises(ValueError):
        analytics.reorder_point(-1, 5)
    with pytest.raises(ValueError):
        analytics.reorder_point(10, 5, service_level=0.5)


def test_eoq_known_value():
    # sqrt(2*10000*500/25) = sqrt(400000)
    assert analytics.eoq(10_000, 500, 25) == pytest.approx(math.sqrt(400_000))
    with pytest.raises(ValueError):
        analytics.eoq(0, 500, 25)


def test_days_of_cover():
    assert analytics.days_of_cover(100, 10) == 10
    assert analytics.days_of_cover(100, 0) == float("inf")


# ---------------------------------------------------------------- generator
def test_generator_is_deterministic():
    a = generate_dataset(seed=3, n_stores=2, days=30)
    b = generate_dataset(seed=3, n_stores=2, days=30)
    pd.testing.assert_frame_equal(a.daily_sales, b.daily_sales)
    c = generate_dataset(seed=4, n_stores=2, days=30)
    assert not a.daily_sales.equals(c.daily_sales)


def test_generator_shapes_and_integrity(ds):
    assert len(ds.stores) == 4
    assert len(ds.skus) == 64
    assert ds.daily_sales["date"].nunique() == 120
    assert (ds.inventory_daily["closing_units"] >= 0).all()
    assert (ds.daily_sales["revenue_inr"] >= 0).all()
    # revenue = units * price, profit = revenue - cogs
    merged = ds.daily_sales.merge(ds.skus[["sku", "unit_price_inr"]], on="sku")
    assert (abs(merged["revenue_inr"] - merged["units_sold"] * merged["unit_price_inr"]) < 0.01).all()


def test_wastage_improves_over_time():
    ds = generate_dataset(seed=42, n_stores=6, days=365)
    wt = analytics.wastage_trend(ds.inventory_daily, "ME")
    assert wt["wastage_pct"].iloc[-3:].mean() < wt["wastage_pct"].iloc[:3].mean()


# ---------------------------------------------------------------- analytics
def test_abc_classes_cover_all_skus(ds):
    abc = analytics.abc_classification(ds.daily_sales, ds.skus)
    assert len(abc) == len(ds.skus)
    assert set(abc["abc_class"]) <= {"A", "B", "C"}
    assert abc["cumulative_share"].iloc[-1] == pytest.approx(1.0)
    a_rev = abc.loc[abc["abc_class"] == "A", "revenue_share"].sum()
    assert a_rev >= 0.75  # A class holds roughly the top 80% of revenue


def test_inventory_health_statuses(ds):
    health = analytics.inventory_health(ds.inventory_daily, ds.daily_sales,
                                        ds.skus, ds.suppliers)
    assert len(health) == len(ds.stores) * len(ds.skus)
    assert health["stockout_risk_score"].between(0, 100).all()
    out = health[health["closing_units"] <= 0]
    assert (out["status"] == "OUT OF STOCK").all()


def test_reorder_alerts_have_positive_orders(ds):
    health = analytics.inventory_health(ds.inventory_daily, ds.daily_sales,
                                        ds.skus, ds.suppliers)
    alerts = analytics.reorder_alerts(health, ds.stores)
    if len(alerts):
        assert (alerts["suggested_order_qty"] > 0).all()
        assert (alerts["suggested_order_value_inr"] > 0).all()
        assert set(alerts["status"]) <= {"OUT OF STOCK", "REORDER NOW"}


def test_sales_trend_and_seasonality(ds):
    trend = analytics.sales_trend(ds.daily_sales, "W")
    assert trend["revenue_inr"].sum() == pytest.approx(ds.daily_sales["revenue_inr"].sum())
    seas = analytics.seasonality(ds.daily_sales)
    assert len(seas) == 7
    # weekend demand is modelled higher than Monday
    assert seas.loc[seas["day_of_week"] == 5, "revenue_inr"].iloc[0] > \
        seas.loc[seas["day_of_week"] == 0, "revenue_inr"].iloc[0]


def test_kpi_summary_consistency(ds):
    kpis = analytics.kpi_summary(ds.daily_sales, ds.inventory_daily)
    assert kpis["total_revenue_inr"] == pytest.approx(ds.daily_sales["revenue_inr"].sum(), abs=0.1)
    assert 0 < kpis["gross_margin_pct"] < 100
    assert 0 <= kpis["wastage_pct_units"] < 30
