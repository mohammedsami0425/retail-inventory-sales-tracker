"""Full-tracker checks: aggregates, calculations, privacy, mobile CSS, sections."""
import re
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
AGG = ROOT / "data" / "anonymised"
APP = (ROOT / "app.py").read_text(encoding="utf-8")

EXPECTED = [
    "monthly", "outlet_monthly", "channel_monthly", "payment_monthly",
    "weekday", "hourly", "daily", "weekday_hour", "outlet_channel_monthly",
    "area_monthly", "area_channel_monthly", "area_weekday_monthly",
    "economics_monthly", "status_value", "cancel_reasons", "brand_monthly",
    "payment_detail_monthly", "order_type_monthly", "basket_bands",
    "discount_bands", "operations_monthly", "customer_summary",
    "customer_frequency", "customer_monthly", "customer_cohorts",
    "customer_segments", "customer_area", "customer_channel", "data_quality",
]


def load(name):
    return pd.read_csv(AGG / f"{name}.csv")


# ---- every aggregate file exists, loads, non-empty, no NaN-only columns ----
@pytest.mark.parametrize("name", EXPECTED)
def test_aggregate_present_and_loads(name):
    df = load(name)
    assert len(df) > 0
    assert len(df.columns) >= 2
    assert not df.columns.duplicated().any()


@pytest.mark.parametrize("name", EXPECTED)
def test_aggregate_no_personal_columns(name):
    cols = {c.lower() for c in load(name).columns}
    banned = {"customer_name", "customer_phone", "customer_address",
              "customer_key", "phone", "email", "gst_no", "invoice_no"}
    assert not (cols & banned)


# ---- cross-table reconciliation against monthly (source of truth) ----
MONTHLY = load("monthly")
TOTAL_ORDERS = MONTHLY["orders"].sum()
TOTAL_REV = MONTHLY["revenue_inr"].sum()


@pytest.mark.parametrize("name", [
    "outlet_monthly", "channel_monthly", "payment_monthly",
    "outlet_channel_monthly", "area_monthly", "area_channel_monthly",
    "economics_monthly", "order_type_monthly", "brand_monthly",
])
def test_orders_reconcile_to_monthly(name):
    assert load(name)["orders"].sum() == pytest.approx(TOTAL_ORDERS, rel=0.001)


@pytest.mark.parametrize("name", [
    "outlet_monthly", "channel_monthly", "payment_monthly",
    "outlet_channel_monthly", "area_monthly", "area_channel_monthly",
])
def test_revenue_reconciles_to_monthly(name):
    assert load(name)["revenue_inr"].sum() == pytest.approx(TOTAL_REV, rel=0.001)


def test_monthly_six_months_jan_jun_2026():
    assert MONTHLY["month"].tolist() == [f"2026-0{i}" for i in range(1, 7)]


def test_monthly_orders_over_100k():
    assert TOTAL_ORDERS > 100_000


def test_monthly_aov_calculation():
    calc = MONTHLY["revenue_inr"] / MONTHLY["orders"]
    assert calc.tolist() == pytest.approx(
        MONTHLY["avg_order_value_inr"].tolist(), rel=0.001)


def test_monthly_discount_pct_calculation():
    calc = MONTHLY["discount_inr"] / MONTHLY["gross_inr"] * 100
    assert calc.tolist() == pytest.approx(
        MONTHLY["discount_pct_of_gross"].tolist(), abs=0.05)


def test_monthly_cancellation_rate_calculation():
    placed = MONTHLY["success_orders"] + MONTHLY["cancelled_orders"] \
        + MONTHLY["complimentary_orders"]
    calc = MONTHLY["cancelled_orders"] / placed * 100
    assert calc.tolist() == pytest.approx(
        MONTHLY["cancellation_rate_pct"].tolist(), abs=0.05)


def test_economics_net_reconciles():
    e = load("economics_monthly")
    assert e["net_inr"].sum() == pytest.approx(TOTAL_REV, rel=0.01)
    assert (e["discount_inr"] >= 0).all() and (e["gross_inr"] > 0).all()


def test_daily_covers_period():
    d = load("daily")
    assert len(d) >= 180
    assert d["orders"].sum() == pytest.approx(TOTAL_ORDERS, rel=0.01)


def test_weekday_seven_days():
    assert len(load("weekday")) == 7


def test_hourly_hours_valid():
    h = load("hourly")
    assert h["hour"].between(0, 23).all()
    assert (h["orders"] >= 0).all()


def test_weekday_hour_grid():
    wh = load("weekday_hour")
    assert wh["day"].nunique() == 7
    assert wh["hour"].between(0, 23).all()


def test_eight_outlets_eight_areas():
    assert load("outlet_monthly")["outlet"].nunique() == 8
    assert load("area_monthly")["area"].nunique() == 8


def test_area_order_share_sums_100_per_month():
    a = load("area_monthly")
    sums = a.groupby("month")["order_share_pct"].sum()
    assert sums.tolist() == pytest.approx([100] * len(sums), abs=0.5)


def test_channel_revenue_share_sums_100_per_month():
    c = load("channel_monthly")
    sums = c.groupby("month")["revenue_share_pct"].sum()
    assert sums.tolist() == pytest.approx([100] * len(sums), abs=0.5)


def test_payment_revenue_share_sums_100_per_month():
    p = load("payment_monthly")
    sums = p.groupby("month")["revenue_share_pct"].sum()
    assert sums.tolist() == pytest.approx([100] * len(sums), abs=0.5)


def test_basket_band_share_sums_100_per_month():
    b = load("basket_bands")
    sums = b.groupby("month")["order_share_pct"].sum()
    assert sums.tolist() == pytest.approx([100] * len(sums), abs=0.5)


def test_cancel_reasons_share_sums_100_per_month():
    c = load("cancel_reasons")
    sums = c.groupby("month")["share_pct"].sum()
    assert sums.tolist() == pytest.approx([100] * len(sums), abs=1.0)


def test_customer_summary_consistency():
    s = load("customer_summary").iloc[0]
    assert s["repeat_customers"] <= s["unique_customers"]
    assert s["orders_per_customer"] == pytest.approx(
        s["identified_orders"] / s["unique_customers"], abs=0.01)
    assert s["identified_aov_inr"] == pytest.approx(
        s["identified_revenue_inr"] / s["identified_orders"], abs=1)


def test_customer_frequency_sums():
    f = load("customer_frequency")
    s = load("customer_summary").iloc[0]
    assert f["customers"].sum() == s["unique_customers"]
    assert f["customer_share_pct"].sum() == pytest.approx(100, abs=0.5)


def test_customer_segments_share_sums():
    seg = load("customer_segments")
    assert seg["customer_share_pct"].sum() == pytest.approx(100, abs=0.5)
    assert seg["revenue_share_pct"].sum() == pytest.approx(100, abs=0.5)


def test_customer_cohorts_retention_valid():
    c = load("customer_cohorts")
    assert c["retention_pct"].between(0, 100).all()
    assert (c["active_customers"] <= c["cohort_customers"]).all()


def test_data_quality_coverage_valid():
    q = load("data_quality")
    assert q["coverage_pct"].between(0, 100).all()


def test_no_negative_orders_or_revenue():
    for name in EXPECTED:
        df = load(name)
        for col in ("orders", "revenue_inr"):
            if col in df.columns:
                assert (df[col] >= 0).all(), f"{name}.{col} negative"


def test_percent_columns_within_0_100():
    for name in EXPECTED:
        df = load(name)
        for col in df.columns:
            if col.endswith("_pct"):
                assert df[col].between(-0.01, 100.01).all(), f"{name}.{col}"


# ---- privacy: no business name / identifiers in public artifacts ----
@pytest.mark.parametrize("needle", ["Cake Lamore", "cake lamore", "Petpooja",
                                    "customer_phone", "customer_address"])
def test_no_banned_strings_in_app(needle):
    assert needle not in APP


def test_no_phone_like_numbers_in_aggregates():
    for name in EXPECTED:
        text = (AGG / f"{name}.csv").read_text(encoding="utf-8")
        assert not re.search(r"\b[6-9]\d{9}\b", text), name


# ---- mobile CSS: no fixed-height card overlap (Sam screenshot bug) ----
def test_no_inline_fixed_height_on_insight_cards():
    assert 'class="insight" style="height:' not in APP
    assert "height:214px" not in APP


def test_cards_auto_height_overflow_visible():
    assert ".insight, .insight-tall { height: auto !important" in APP
    assert "min-height: 0 !important" in APP
    assert "overflow: visible !important" in APP
    assert "margin-bottom: 10px" in APP


def test_insight_one_per_row_on_phone():
    assert '[data-testid="stColumn"]:has(.insight)' in APP
    assert "flex: 1 1 100% !important" in APP


def test_mobile_media_queries_present():
    assert "@media (max-width: 820px)" in APP
    assert "@media (max-width: 480px)" in APP
    assert 'initial_sidebar_state="auto"' in APP


def test_word_wrap_on_cards():
    assert "overflow-wrap: break-word" in APP


# ---- all dashboard sections render (present in app source) ----
@pytest.mark.parametrize("title", [
    "Revenue quality", "Channel & payment mix", "Outlet performance",
    "Area intelligence — hotspots", "Customer intelligence",
    "Order economics & operations", "Demand patterns",
    "Analyst insights — ranked", "Trend forecast — next quarter",
    "Channel scorecard",
])
def test_section_present(title):
    assert f'section("{title}"' in APP


def test_hero_and_kpi_and_insight_strip_present():
    assert "Retail Sales" in APP and "Analytics Tracker" in APP
    assert "kpi_card" in APP and 'class="insight"' in APP


def test_app_compiles():
    compile(APP, "app.py", "exec")
