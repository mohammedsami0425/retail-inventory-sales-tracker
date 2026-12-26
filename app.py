"""Streamlit dashboard — Real-Time Retail Inventory & Sales Analytics Tracker.

Run:  streamlit run app.py
All data shown is SYNTHETIC demo data generated in-memory (seeded).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from retail_tracker import analytics
from retail_tracker.data_generator import generate_dataset

NAVY = "#0F2A44"
YELLOW = "#FFC400"
TEAL = "#1B9AAA"
RED = "#D64545"
GREEN = "#2E933C"
PALETTE = [NAVY, TEAL, YELLOW, "#EF476F", "#6C5CE7", "#00B894", "#E17055", "#0984E3"]

st.set_page_config(page_title="Retail Inventory & Sales Tracker",
                   page_icon="📦", layout="wide")


@st.cache_data(show_spinner="Generating synthetic retail dataset…")
def load():
    return generate_dataset(seed=42, n_stores=12, days=365)


ds = load()
sales = ds.daily_sales.copy()
sales["date"] = pd.to_datetime(sales["date"])
inv = ds.inventory_daily.copy()
inv["date"] = pd.to_datetime(inv["date"])

# ------------------------------------------------------------------ sidebar
st.sidebar.title("📦 Retail Tracker")
st.sidebar.caption("Real anonymised sales aggregates + synthetic inventory demo.")
store_options = ["All stores"] + ds.stores["store_name"].tolist()
sel_store = st.sidebar.selectbox("Store", store_options)
sel_cats = st.sidebar.multiselect("Categories", sorted(ds.skus["category"].unique()),
                                  default=sorted(ds.skus["category"].unique()))
date_min, date_max = sales["date"].min().date(), sales["date"].max().date()
sel_dates = st.sidebar.date_input("Date range", (date_min, date_max),
                                  min_value=date_min, max_value=date_max)

store_ids = ds.stores["store_id"].tolist()
if sel_store != "All stores":
    store_ids = ds.stores.loc[ds.stores["store_name"] == sel_store, "store_id"].tolist()
start, end = (pd.Timestamp(sel_dates[0]), pd.Timestamp(sel_dates[1])) \
    if len(sel_dates) == 2 else (pd.Timestamp(date_min), pd.Timestamp(date_max))

f_sales = sales[sales["store_id"].isin(store_ids) & sales["category"].isin(sel_cats)
                & sales["date"].between(start, end)]
f_inv = inv[inv["store_id"].isin(store_ids) & inv["category"].isin(sel_cats)
            & inv["date"].between(start, end)]
f_skus = ds.skus[ds.skus["category"].isin(sel_cats)]

# ------------------------------------------------------------------- header
st.title("Real-Time Retail Inventory & Sales Analytics Tracker")
st.info("**First tab: real sales data, anonymised with the owner's permission** "
        "(business unnamed per owner's condition, aggregates only). "
        "Remaining tabs: synthetic inventory/wastage demo recreating the tracker workflow.")

kpis = analytics.kpi_summary(f_sales, f_inv) if len(f_sales) else {}
health = analytics.inventory_health(f_inv, f_sales, f_skus, ds.suppliers) if len(f_inv) else pd.DataFrame()
alerts = analytics.reorder_alerts(health, ds.stores) if len(health) else pd.DataFrame()

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Revenue", f"₹{kpis.get('total_revenue_inr', 0)/1e7:.2f} Cr",
          f"{kpis.get('revenue_growth_last30_vs_prev30_pct', 0):+.1f}% (30d)")
c2.metric("Gross margin", f"{kpis.get('gross_margin_pct', 0):.1f}%")
c3.metric("Units sold", f"{kpis.get('units_sold', 0):,}")
c4.metric("Wastage", f"{kpis.get('wastage_pct_units', 0):.1f}%",
          f"₹{kpis.get('wastage_value_inr', 0)/1e5:.1f} L lost", delta_color="inverse")
c5.metric("Stockout rate", f"{kpis.get('stockout_rate_pct', 0):.2f}%",
          f"{kpis.get('stockout_units', 0):,} units", delta_color="inverse")
c6.metric("Reorder alerts", f"{len(alerts):,}")

tab_real, tab_sales, tab_waste, tab_inv, tab_stores = st.tabs(
    ["🧾 Real sales data (anonymised)", "📈 Sales (synthetic)",
     "🗑️ Wastage (synthetic)", "📦 Inventory health (synthetic)",
     "🏪 Stores & ABC (synthetic)"])

with tab_real:
    agg_dir = Path(__file__).parent / "data" / "anonymised"
    monthly = pd.read_csv(agg_dir / "monthly.csv")
    outlet_m = pd.read_csv(agg_dir / "outlet_monthly.csv")
    channel_m = pd.read_csv(agg_dir / "channel_monthly.csv")
    weekday = pd.read_csv(agg_dir / "weekday.csv")
    st.success("**Real data, anonymised with the owner's permission.** Six months of "
               "order-summary exports from a multi-outlet retail/F&B business, "
               "aggregated to monthly/outlet/channel level. The business and its "
               "outlets are not named (owner's condition); no customer data is included.")
    r1, r2, r3, r4 = st.columns(4)
    r1.metric("Revenue (6 months)", f"₹{monthly['revenue_inr'].sum()/1e7:.2f} Cr")
    r2.metric("Successful orders", f"{monthly['orders'].sum():,}")
    r3.metric("Avg order value",
              f"₹{monthly['revenue_inr'].sum()/monthly['orders'].sum():,.0f}")
    r4.metric("Outlets", f"{outlet_m['outlet'].nunique()}")
    fig = go.Figure()
    fig.add_bar(x=monthly["month"], y=monthly["revenue_inr"] / 1e5,
                name="Revenue (₹ lakh)", marker_color=NAVY)
    fig.add_scatter(x=monthly["month"], y=monthly["avg_order_value_inr"],
                    name="Avg order value (₹)", yaxis="y2",
                    line=dict(color=YELLOW, width=3), mode="lines+markers")
    fig.update_layout(title="Monthly revenue and average order value",
                      yaxis=dict(title="₹ lakh"),
                      yaxis2=dict(title="₹ / order", overlaying="y", side="right"),
                      height=420, legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, use_container_width=True)
    left, right = st.columns(2)
    ch = channel_m.groupby("channel", as_index=False)["revenue_inr"].sum()
    fig2 = px.pie(ch, names="channel", values="revenue_inr", hole=0.45,
                  title="Revenue share by channel (6 months)",
                  color_discrete_sequence=PALETTE)
    left.plotly_chart(fig2, use_container_width=True)
    out = outlet_m.groupby("outlet", as_index=False)["revenue_inr"].sum() \
        .sort_values("revenue_inr")
    fig3 = px.bar(out, x=out["revenue_inr"] / 1e7, y="outlet", orientation="h",
                  title="Revenue by outlet, anonymised (₹ crore)",
                  color_discrete_sequence=[TEAL])
    fig3.update_layout(xaxis_title="₹ crore", yaxis_title="")
    right.plotly_chart(fig3, use_container_width=True)
    fig4 = px.bar(weekday, x="day", y="avg_orders_per_day",
                  title="Average orders per day by weekday",
                  color_discrete_sequence=[NAVY])
    st.plotly_chart(fig4, use_container_width=True)
    st.dataframe(monthly, use_container_width=True, hide_index=True)

with tab_sales:
    trend = analytics.sales_trend(f_sales, "W").iloc[1:-1]  # drop partial first/last weeks
    fig = go.Figure()
    fig.add_bar(x=trend["date"], y=trend["revenue_inr"] / 1e5, name="Weekly revenue",
                marker_color=NAVY, opacity=0.85)
    fig.add_scatter(x=trend["date"], y=trend["revenue_ma"] / 1e5, name="4-week moving avg",
                    line=dict(color=YELLOW, width=3))
    fig.update_layout(title="Weekly revenue (₹ lakh) with 4-week moving average",
                      xaxis_title="Week", yaxis_title="₹ lakh", height=420,
                      legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)
    seas = analytics.seasonality(f_sales)
    fig2 = px.bar(seas, x="day_name", y=seas["revenue_inr"] / 1e5,
                  title="Seasonality — avg daily revenue by weekday (₹ lakh)",
                  color_discrete_sequence=[TEAL])
    fig2.update_layout(height=360, xaxis_title="", yaxis_title="₹ lakh")
    left.plotly_chart(fig2, use_container_width=True)

    cat = (f_sales.groupby("category", as_index=False)["revenue_inr"].sum()
           .sort_values("revenue_inr"))
    fig3 = px.bar(cat, x=cat["revenue_inr"] / 1e7, y="category", orientation="h",
                  title="Revenue by category (₹ crore)", color_discrete_sequence=[NAVY])
    fig3.update_layout(height=360, xaxis_title="₹ crore", yaxis_title="")
    right.plotly_chart(fig3, use_container_width=True)

with tab_waste:
    wt = analytics.wastage_trend(f_inv, "ME").iloc[1:]  # drop partial first month
    fig = go.Figure()
    fig.add_scatter(x=wt["date"], y=wt["wastage_pct"], name="Wastage % of handled units",
                    line=dict(color=RED, width=3), mode="lines+markers")
    fig.add_hline(y=12, line_dash="dash", line_color=GREEN,
                  annotation_text="12% improvement target")
    fig.update_layout(title="Monthly wastage % — improvement programme trend",
                      xaxis_title="Month", yaxis_title="Wastage %", height=420)
    st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)
    by_cat = (f_inv.groupby("category", as_index=False)
              .agg(wasted=("wasted_units", "sum"), sold=("sold_units", "sum"),
                   value=("wastage_value_inr", "sum")))
    by_cat["wastage_pct"] = by_cat["wasted"] / (by_cat["sold"] + by_cat["wasted"]) * 100
    by_cat = by_cat.sort_values("wastage_pct")
    fig2 = px.bar(by_cat, x="wastage_pct", y="category", orientation="h",
                  title="Wastage % by category", color_discrete_sequence=[RED])
    fig2.update_layout(height=380, xaxis_title="Wastage %", yaxis_title="")
    left.plotly_chart(fig2, use_container_width=True)

    reasons = (f_inv[f_inv["wasted_units"] > 0].groupby("wastage_reason", as_index=False)
               ["wastage_value_inr"].sum().sort_values("wastage_value_inr", ascending=False))
    fig3 = px.pie(reasons, names="wastage_reason", values="wastage_value_inr", hole=0.45,
                  title="Wastage value by reason", color_discrete_sequence=PALETTE)
    fig3.update_layout(height=380)
    right.plotly_chart(fig3, use_container_width=True)

with tab_inv:
    if len(health):
        counts = health["status"].value_counts().reindex(
            ["OK", "REORDER NOW", "OUT OF STOCK", "OVERSTOCKED"]).fillna(0)
        fig = px.bar(x=counts.index, y=counts.values,
                     title="Inventory health — store×SKU lines by status",
                     color=counts.index,
                     color_discrete_map={"OK": GREEN, "REORDER NOW": "#E67E22",
                                         "OUT OF STOCK": RED, "OVERSTOCKED": "#6C5CE7"})
        fig.update_layout(height=360, xaxis_title="", yaxis_title="Store×SKU lines",
                          showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        st.subheader(f"🚨 Reorder alerts ({len(alerts)}) — EOQ-based suggested orders")
        st.dataframe(alerts.head(25).round(2), use_container_width=True, hide_index=True)

        slow = analytics.slow_movers(health)
        st.subheader(f"🐢 Slow movers ({len(slow)}) — cash locked in overstock")
        st.dataframe(slow[["store_id", "sku", "sku_name", "category", "closing_units",
                           "avg_daily_demand", "days_of_cover", "stock_value_inr"]].head(15).round(2),
                     use_container_width=True, hide_index=True)
    else:
        st.warning("No inventory data for the selected filters.")

with tab_stores:
    left, right = st.columns(2)
    abc = analytics.abc_classification(f_sales, f_skus)
    abc_counts = abc.groupby("abc_class", as_index=False).agg(
        skus=("sku", "count"), revenue=("revenue_inr", "sum"))
    fig = px.pie(abc_counts, names="abc_class", values="revenue", hole=0.5,
                 title="ABC classification — revenue share by class",
                 color="abc_class",
                 color_discrete_map={"A": NAVY, "B": TEAL, "C": YELLOW})
    fig.update_layout(height=380)
    left.plotly_chart(fig, use_container_width=True)
    abc_counts["revenue_cr"] = (abc_counts["revenue"] / 1e7).round(2)
    left.dataframe(abc_counts[["abc_class", "skus", "revenue_cr"]], use_container_width=True, hide_index=True)

    stores_tbl = analytics.store_profitability(f_sales, ds.stores, f_inv)
    fig2 = px.bar(stores_tbl, x="store_name", y=stores_tbl["revenue_inr"] / 1e7,
                  color=stores_tbl["margin_pct"], color_continuous_scale="Viridis",
                  title="Store revenue (₹ crore), coloured by gross margin %")
    fig2.update_layout(height=380, xaxis_title="", yaxis_title="₹ crore",
                       xaxis_tickangle=-35)
    right.plotly_chart(fig2, use_container_width=True)
    st.dataframe(stores_tbl.round(2), use_container_width=True, hide_index=True)

st.caption("Built by Mohammed Sami · Python · pandas · Plotly · Streamlit · openpyxl · "
           "Real sales aggregates anonymised with owner permission; inventory tabs synthetic — see README.")
