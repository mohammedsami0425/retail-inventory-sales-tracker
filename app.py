"""Retail Sales Analytics Tracker — BI dashboard.

Run:  streamlit run app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


# ---------------------------------------------------------------- design system
NAVY = "#0B1F4A"
NAVY2 = "#14306E"
YELLOW = "#FFC400"
TEAL = "#0E9594"
SKY = "#4C8DFF"
RED = "#E4572E"
GREEN = "#1E9E6A"
INK = "#16233F"
MUTED = "#6B7A90"
GRID = "#E8EDF5"
CANVAS = "#F4F6FB"
CHANNEL_COLORS = {"Aggregator A": NAVY, "Aggregator B": TEAL,
                  "Dine-in": YELLOW, "Takeaway": SKY, "Other delivery": "#8FA6C8",
                  "Other": "#C4CEDD"}
PAYMENT_COLORS = {"Online": NAVY, "Card": TEAL, "UPI": YELLOW,
                  "Cash": SKY, "Other": "#C4CEDD"}
MONTH_LABEL = {"2026-01": "Jan", "2026-02": "Feb", "2026-03": "Mar",
               "2026-04": "Apr", "2026-05": "May", "2026-06": "Jun",
               "2026-07": "Jul", "2026-08": "Aug", "2026-09": "Sep",
               "2026-10": "Oct", "2026-11": "Nov", "2026-12": "Dec"}

st.set_page_config(page_title="Retail Sales Analytics Tracker",
                   page_icon="◈", layout="wide",
                   initial_sidebar_state="auto")

st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
<style>
  html, body, [class*="css"], .stMarkdown, p, span, div, label, input, button {
    font-family: 'Inter', -apple-system, 'Segoe UI', sans-serif !important;
  }
  .stApp { background: #F4F6FB; }
  [data-testid="stHeader"], [data-testid="stToolbar"],
  [data-testid="stDecoration"], #MainMenu, footer { display: none !important; }
  .block-container { padding: 1.1rem 2rem 2.5rem 2rem; max-width: 1580px; }
  [data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0B1F4A 0%, #10295E 100%);
    border-right: none;
  }
  [data-testid="stSidebar"] * { color: #EAF0FF !important; }
  [data-testid="stSidebar"] [data-baseweb="select"] > div,
  [data-testid="stSidebar"] [data-baseweb="tag"] {
    background: rgba(255,255,255,.10) !important;
    border-color: rgba(255,255,255,.25) !important; border-radius: 10px;
  }
  [data-testid="stSidebar"] [data-baseweb="tag"] { background: #FFC400 !important; }
  [data-testid="stSidebar"] [data-baseweb="tag"] span { color: #0B1F4A !important; font-weight: 700; }
  [data-testid="stSidebar"] .stSlider [data-baseweb="slider"] div { color: #FFC400 !important; }
  [data-testid="stSidebar"] .stMultiSelect > div > div {
    background: rgba(255,255,255,.96) !important; border-radius: 12px !important;
    border: 1px solid rgba(255,255,255,.4) !important; }
  [data-testid="stSidebar"] .stMultiSelect span { color: #fff !important; }
  [data-testid="stSidebar"] .stMultiSelect input { color: #16233F !important; }
  [data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF; border: 1px solid #E6EAF2 !important;
    border-radius: 18px !important;
    box-shadow: 0 6px 24px rgba(11,31,74,.06);
    padding: 6px 10px 2px 10px;
  }
  .hero {
    background: linear-gradient(120deg, #0B1F4A 0%, #14306E 62%, #1B4490 100%);
    border-radius: 22px; padding: 26px 32px 24px 32px; color: #fff;
    box-shadow: 0 14px 34px rgba(11,31,74,.28); margin-bottom: 18px;
    position: relative; overflow: hidden;
  }
  .hero:after { content: ""; position: absolute; right: -70px; top: -90px;
    width: 240px; height: 240px; border-radius: 50%;
    background: radial-gradient(circle, rgba(255,196,0,.20), rgba(255,196,0,0) 68%); }
  .hero .eyebrow { display: inline-block; background: #FFC400; color: #0B1F4A;
    font-size: 11px; font-weight: 800; letter-spacing: .14em;
    padding: 4px 12px; border-radius: 999px; text-transform: uppercase; }
  .hero h1 { font-size: 34px; font-weight: 900; margin: 12px 0 4px 0;
    letter-spacing: -.02em; line-height: 1.08; }
  .hero h1 .hl { color: #FFC400; }
  .hero .sub { color: #C7D5F5; font-size: 14.5px; max-width: 880px; line-height: 1.5; }
  .hero .badges { margin-top: 16px; display: flex; gap: 8px; flex-wrap: wrap; position: relative; z-index: 2; }
  .badge { border: 1px solid rgba(255,255,255,.35); color: #EAF0FF;
    font-size: 12px; font-weight: 600; padding: 5px 12px; border-radius: 999px;
    background: rgba(255,255,255,.08); }
  .badge.live { background: rgba(30,158,106,.22); border-color: rgba(30,158,106,.65); color: #B9F2D6; }
  .badge b { color: #FFC400; }
  .kpi { background: #fff; border: 1px solid #E6EAF2; border-radius: 18px;
    padding: 16px 18px 12px 18px; box-shadow: 0 6px 24px rgba(11,31,74,.06);
    height: auto; min-height: 172px; box-sizing: border-box;
    overflow: visible; overflow-wrap: break-word; word-break: normal;
    margin-bottom: 12px; }
  .kpi .label { font-size: 11px; font-weight: 800; letter-spacing: .12em;
    text-transform: uppercase; color: #6B7A90; }
  .kpi .value { font-size: 30px; font-weight: 900; color: #0B1F4A;
    letter-spacing: -.02em; margin: 4px 0 2px 0; line-height: 1.05; }
  .kpi .delta { font-size: 12px; font-weight: 700; }
  .kpi .delta.up { color: #1E9E6A; } .kpi .delta.down { color: #E4572E; }
  .kpi .delta.flat { color: #6B7A90; }
  .kpi .ctx { font-size: 11.5px; color: #6B7A90; font-weight: 500; }
  .kpi svg { display: block; margin-top: 6px; }
  .insight { background: #fff; border: 1px solid #E6EAF2; border-left: 5px solid #FFC400;
    border-radius: 16px; padding: 15px 18px; height: auto; min-height: 128px;
    box-sizing: border-box; overflow: visible;
    overflow-wrap: break-word; word-break: normal; margin-bottom: 12px;
    box-shadow: 0 6px 24px rgba(11,31,74,.05); }
  .insight-tall { min-height: 214px; }
  .insight .tag { font-size: 10.5px; font-weight: 800; letter-spacing: .13em;
    text-transform: uppercase; color: #B98A00; }
  .insight .head { font-size: 16.5px; font-weight: 800; color: #0B1F4A;
    margin: 5px 0 4px 0; line-height: 1.25; }
  .insight .proof { font-size: 12.5px; color: #52637D; line-height: 1.45; }
  .sec { display: flex; align-items: baseline; gap: 12px; margin: 26px 0 4px 0; }
  .sec h2 { font-size: 21px; font-weight: 900; color: #0B1F4A; margin: 0; letter-spacing: -.01em; }
  .sec .rule { flex: 1; height: 2px; background: linear-gradient(90deg, #FFC400, #E6EAF2); border-radius: 2px; }
  .sec-sub { color: #6B7A90; font-size: 13px; margin: 0 0 14px 0; }
  .card-title { font-size: 15px; font-weight: 800; color: #0B1F4A; margin: 8px 4px 0 4px; }
  .card-sub { font-size: 12px; color: #6B7A90; margin: 1px 4px 2px 4px; }
  table.bi { width: 100%; border-collapse: collapse; font-size: 13px; }
  table.bi th { text-align: right; font-size: 11px; letter-spacing: .08em;
    text-transform: uppercase; color: #6B7A90; font-weight: 800;
    padding: 9px 12px; border-bottom: 2px solid #0B1F4A; }
  table.bi th:first-child { text-align: left; }
  table.bi td { text-align: right; padding: 8px 12px; color: #16233F;
    border-bottom: 1px solid #EEF2F8; font-variant-numeric: tabular-nums; }
  table.bi td:first-child { text-align: left; font-weight: 700; color: #0B1F4A; }
  table.bi tr:hover td { background: #F8FAFF; }
  .pill { display: inline-block; font-size: 11px; font-weight: 800;
    padding: 2px 10px; border-radius: 999px; }
  .pill.green { background: #E2F5EC; color: #12704A; }
  .pill.red { background: #FDE9E2; color: #B23A14; }
  .pill.amber { background: #FFF3D1; color: #8A6400; }
  .pill.navy { background: #E4EBFA; color: #0B1F4A; }
  .pill.grey { background: #EEF2F8; color: #52637D; }
  .foot { color: #8494AD; font-size: 12px; text-align: center; margin-top: 34px; line-height: 1.7; }

  /* ---- mobile / small screens ---- */
  html, body { overflow-x: hidden !important; max-width: 100vw; }
  img, svg, canvas { max-width: 100%; }
  [data-testid="stPlotlyChart"], .js-plotly-plot { max-width: 100% !important; overflow: hidden; }
  @media (max-width: 820px) {
    .block-container { padding: .7rem .7rem 2rem .7rem !important; max-width: 100vw !important; }
    [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: .6rem !important;
      align-items: flex-start !important; height: auto !important; }
    [data-testid="stColumn"] { flex: 1 1 100% !important; width: 100% !important;
      min-width: 100% !important; height: auto !important; align-self: flex-start !important; }
    [data-testid="stColumn"]:has(.kpi) {
      flex: 1 1 46% !important; width: 46% !important; min-width: 46% !important; }
    [data-testid="stColumn"]:has(.insight) {
      flex: 1 1 100% !important; width: 100% !important; min-width: 100% !important; }
    [data-testid="stElementContainer"], [data-testid="stMarkdownContainer"] {
      height: auto !important; overflow: visible !important; }
    .hero { padding: 18px 16px 16px 16px; border-radius: 16px; margin-bottom: 12px; }
    .hero h1 { font-size: 23px; }
    .hero .sub { font-size: 13px; }
    .hero .badges { margin-top: 10px; gap: 6px; }
    .badge { font-size: 11px; padding: 4px 9px; }
    .kpi { height: auto !important; min-height: 0 !important; max-height: none !important;
      overflow: visible !important; margin-bottom: 10px;
      padding: 12px 12px 8px 12px; border-radius: 14px; }
    .kpi .value { font-size: 21px; overflow-wrap: break-word; }
    .kpi .label { font-size: 10px; }
    .insight, .insight-tall { height: auto !important; min-height: 0 !important;
      max-height: none !important; overflow: visible !important;
      margin-bottom: 10px; padding: 14px 15px; }
    .insight .head { font-size: 15.5px; overflow-wrap: break-word; }
    .insight .proof { font-size: 13px; line-height: 1.55; overflow-wrap: break-word; }
    .sec { margin: 18px 0 2px 0; } .sec h2 { font-size: 17px; }
    .sec-sub { font-size: 12px; }
    .card-title { font-size: 14px; }
    table.bi { display: block; overflow-x: auto; -webkit-overflow-scrolling: touch;
      white-space: nowrap; font-size: 12px; max-width: 100%; }
    table.bi th, table.bi td { padding: 7px 9px; }
    [data-testid="stSidebar"] { min-width: 240px !important; max-width: 82vw !important; }
    [data-testid="stVerticalBlockBorderWrapper"] { border-radius: 14px !important; padding: 4px 6px 0 6px; }
    .stMarkdown p { font-size: 13.5px; }
  }
  @media (max-width: 480px) {
    [data-testid="stColumn"]:has(.kpi) {
      flex: 1 1 46% !important; width: 46% !important; min-width: 46% !important; }
    [data-testid="stColumn"]:has(.insight) {
      flex: 1 1 100% !important; width: 100% !important; min-width: 100% !important; }
    .kpi .value { font-size: 19px; }
    .hero h1 { font-size: 21px; }
  }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------- formatting
def inr(v: float) -> str:
    """Indian-format money: crore / lakh / rupees."""
    if abs(v) >= 1e7:
        return f"₹{v / 1e7:.2f} Cr"
    if abs(v) >= 1e5:
        return f"₹{v / 1e5:.1f} L"
    return f"₹{v:,.0f}"


def num(v: float) -> str:
    if abs(v) >= 1e5:
        return f"{v / 1e5:.2f} L"
    return f"{v:,.0f}"


def sparkline(values, color=NAVY, w=190, h=34) -> str:
    vals = [float(v) for v in values if pd.notna(v)]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1.0
    pts = " ".join(
        f"{i * w / (len(vals) - 1):.1f},{h - 3 - (v - lo) / span * (h - 7):.1f}"
        for i, v in enumerate(vals))
    last_x, last_y = pts.split(" ")[-1].split(",")
    return (f'<svg width="100%" height="{h}" preserveAspectRatio="none" viewBox="0 0 {w} {h}">'
            f'<polyline points="{pts}" fill="none" stroke="{color}" '
            f'stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<circle cx="{last_x}" cy="{last_y}" r="3.4" fill="{YELLOW}" '
            f'stroke="{color}" stroke-width="1.6"/></svg>')


def delta_html(pct, label, invert=False, pp=False) -> str:
    if pct is None or pd.isna(pct):
        return f'<span class="delta flat">—</span> <span class="ctx">{label}</span>'
    good = pct < 0 if invert else pct > 0
    cls = "flat" if abs(pct) < 0.05 else ("up" if good else "down")
    arrow = "▲" if pct > 0 else ("▼" if pct < 0 else "■")
    unit = " pp" if pp else "%"
    return (f'<span class="delta {cls}">{arrow} {abs(pct):.1f}{unit}</span> '
            f'<span class="ctx">{label}</span>')


def kpi_card(label, value, delta, spark, color=NAVY) -> str:
    return (f'<div class="kpi"><div class="label">{label}</div>'
            f'<div class="value">{value}</div><div>{delta}</div>'
            f'{sparkline(spark, color)}</div>')


def style_fig(fig, height=340, legend=True):
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=14, b=8),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=12, color=INK),
        hoverlabel=dict(bgcolor=NAVY, font=dict(color="#fff", family="Inter")),
        legend=dict(orientation="h", y=1.14, x=0, font=dict(size=11.5))
        if legend else dict(visible=False),
        bargap=0.32, dragmode=False)
    fig.update_xaxes(showgrid=False, linecolor=GRID,
                     tickfont=dict(color=MUTED, size=11.5))
    fig.update_yaxes(gridcolor=GRID, zeroline=False,
                     tickfont=dict(color=MUTED, size=11.5))
    return fig


def card(title, sub=""):
    box = st.container(border=True)
    box.markdown(f'<div class="card-title">{title}</div>'
                 + (f'<div class="card-sub">{sub}</div>' if sub else ""),
                 unsafe_allow_html=True)
    return box


def section(title, sub):
    st.markdown(f'<div class="sec"><h2>{title}</h2><div class="rule"></div></div>'
                f'<p class="sec-sub">{sub}</p>', unsafe_allow_html=True)


# ---------------------------------------------------------------- data loading
AGG = Path(__file__).parent / "data" / "anonymised"


@st.cache_data(show_spinner=False)
def load_real():
    return {name: pd.read_csv(AGG / f"{name}.csv") for name in
            ["monthly", "outlet_monthly", "channel_monthly", "payment_monthly",
             "weekday", "hourly", "daily", "weekday_hour",
             "outlet_channel_monthly", "area_monthly",
             "area_channel_monthly", "area_weekday_monthly",
             "economics_monthly", "status_value", "cancel_reasons",
             "brand_monthly", "payment_detail_monthly",
             "order_type_monthly", "basket_bands", "discount_bands",
             "operations_monthly", "customer_summary",
             "customer_frequency", "customer_monthly", "customer_cohorts",
             "customer_segments", "customer_area", "customer_channel",
             "data_quality"]}


R = load_real()
monthly, outlet_m = R["monthly"], R["outlet_monthly"]
channel_m, payment_m = R["channel_monthly"], R["payment_monthly"]
weekday, daily, wh = R["weekday"], R["daily"], R["weekday_hour"]
oc_m = R["outlet_channel_monthly"]
area_m, area_ch_m, area_wd_m = (R["area_monthly"], R["area_channel_monthly"],
                                R["area_weekday_monthly"])
econ_m, ops_m = R["economics_monthly"], R["operations_monthly"]
cust_sum = R["customer_summary"].iloc[0]
ALL_MONTHS = monthly["month"].tolist()
ALL_OUTLETS = sorted(outlet_m["outlet"].unique())
ALL_CHANNELS = ["Aggregator A", "Aggregator B", "Dine-in", "Takeaway",
                "Other delivery", "Other"]
ALL_CHANNELS = [c for c in ALL_CHANNELS if c in set(channel_m["channel"])]


def mlabel(m):
    return f"{MONTH_LABEL.get(m, m)} {m[:4]}"


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown(
        '<div style="padding:6px 2px 2px 2px">'
        '<div style="font-size:22px;font-weight:900;letter-spacing:-.01em">'
        '◈ Retail<span style="color:#FFC400"> Command</span></div>'
        '<div style="font-size:12px;color:#9FB3DC;margin-top:2px">'
        'Sales intelligence</div></div>',
        unsafe_allow_html=True)
    st.markdown("---")
    st.markdown("**FILTERS**")
    m_from, m_to = st.select_slider(
        "Month range", options=ALL_MONTHS,
        value=(ALL_MONTHS[0], ALL_MONTHS[-1]), format_func=mlabel)
    sel_outlets = st.multiselect("Outlets", ALL_OUTLETS, default=ALL_OUTLETS)
    sel_channels = st.multiselect("Channels", ALL_CHANNELS, default=ALL_CHANNELS)
    st.markdown("---")
    st.markdown(
        '<div style="font-size:12px;color:#9FB3DC;margin-top:14px">'
        'Built by <b>Mohammed Sami</b><br>Python · pandas · Plotly · Streamlit</div>',
        unsafe_allow_html=True)

if not sel_outlets:
    sel_outlets = ALL_OUTLETS
if not sel_channels:
    sel_channels = ALL_CHANNELS
sel_months = [m for m in ALL_MONTHS if m_from <= m <= m_to]
prev_months = ALL_MONTHS[max(0, ALL_MONTHS.index(m_from) - len(sel_months)):
                         ALL_MONTHS.index(m_from)]

f_out = outlet_m[outlet_m["month"].isin(sel_months)
                 & outlet_m["outlet"].isin(sel_outlets)]
f_mon = monthly[monthly["month"].isin(sel_months)]
f_chan = channel_m[channel_m["month"].isin(sel_months)
                   & channel_m["channel"].isin(sel_channels)]
f_pay = payment_m[payment_m["month"].isin(sel_months)]
f_oc = oc_m[oc_m["month"].isin(sel_months) & oc_m["outlet"].isin(sel_outlets)
            & oc_m["channel"].isin(sel_channels)]


def period_totals(months, outlets=None):
    d = outlet_m[outlet_m["month"].isin(months)]
    if outlets:
        d = d[d["outlet"].isin(outlets)]
    rev, orders = d["revenue_inr"].sum(), d["orders"].sum()
    return rev, orders, (rev / orders if orders else 0)


def comparison():
    """(current months, comparison months, label) for KPI deltas."""
    if prev_months:
        return sel_months, prev_months, f"vs prior {len(prev_months)} mo"
    if len(sel_months) >= 2:
        half = len(sel_months) // 2
        return sel_months[half:], sel_months[:half], "H2 vs H1"
    return sel_months, [], "single month selected"


cur_m, cmp_m, cmp_label = comparison()


def pct_delta(cur, base):
    return (cur / base - 1) * 100 if base else None


# ---------------------------------------------------------------- hero
total_rev, total_orders, total_aov = period_totals(sel_months, sel_outlets)
st.markdown(f"""
<div class="hero">
  <span class="eyebrow">Sales intelligence · Jan–Jun 2026</span>
  <h1>Retail Sales<br><span class="hl">Analytics Tracker</span></h1>
  <div class="sub">Six months of trading across {len(ALL_OUTLETS)} outlets, analysed
  end-to-end — revenue quality, channel dependence, discount &amp; cancellation
  leakage, outlet concentration, demand patterns and trend forecast.</div>
  <div class="badges">
    <span class="badge live">● LIVE</span>
    <span class="badge">Period <b>{mlabel(sel_months[0])} – {mlabel(sel_months[-1])}</b></span>
    <span class="badge">Revenue <b>{inr(total_rev)}</b></span>
    <span class="badge">Orders <b>{num(total_orders)}</b></span>
    <span class="badge">Outlets <b>{len(sel_outlets)} of {len(ALL_OUTLETS)}</b></span>
  </div>
</div>""", unsafe_allow_html=True)

# ---------------------------------------------------------------- KPI row
rev_c, ord_c, aov_c = period_totals(cur_m, sel_outlets)
rev_b, ord_b, aov_b = period_totals(cmp_m, sel_outlets) if cmp_m else (0, 0, 0)
mon_c = monthly[monthly["month"].isin(cur_m)]
mon_b = monthly[monthly["month"].isin(cmp_m)] if cmp_m else mon_c.iloc[0:0]


def wavg(df, col, w="orders"):
    return float((df[col] * df[w]).sum() / df[w].sum()) if len(df) and df[w].sum() else 0.0


canc_cur = wavg(f_mon, "cancellation_rate_pct")
disc_cur = float(f_mon["discount_inr"].sum() / f_mon["gross_inr"].sum() * 100) \
    if f_mon["gross_inr"].sum() else 0
canc_delta = (wavg(mon_c, "cancellation_rate_pct")
              - wavg(mon_b, "cancellation_rate_pct")) if len(mon_b) else None
disc_delta = None
if len(mon_b) and mon_b["gross_inr"].sum():
    disc_delta = (mon_c["discount_inr"].sum() / mon_c["gross_inr"].sum() * 100
                  - mon_b["discount_inr"].sum() / mon_b["gross_inr"].sum() * 100)

m_series = (f_out.groupby("month").agg(rev=("revenue_inr", "sum"),
                                       ord=("orders", "sum"))
            .reindex(sel_months).fillna(0))
top_outlet = (f_out.groupby("outlet")["revenue_inr"].sum()
              .sort_values(ascending=False))
top_share = top_outlet.iloc[0] / top_outlet.sum() * 100 if len(top_outlet) else 0

kpis = [
    ("Revenue", inr(total_rev),
     delta_html(pct_delta(rev_c, rev_b), cmp_label), m_series["rev"], NAVY),
    ("Orders", num(total_orders),
     delta_html(pct_delta(ord_c, ord_b), cmp_label), m_series["ord"], TEAL),
    ("Avg order value", f"₹{total_aov:,.0f}",
     delta_html(pct_delta(aov_c, aov_b), cmp_label),
     m_series["rev"] / m_series["ord"].replace(0, np.nan), SKY),
    ("Cancellation rate", f"{canc_cur:.1f}%",
     delta_html(canc_delta, cmp_label, invert=True, pp=True),
     f_mon["cancellation_rate_pct"], RED),
    ("Discount depth", f"{disc_cur:.1f}%",
     delta_html(disc_delta, cmp_label, invert=True, pp=True),
     f_mon["discount_pct_of_gross"], "#B98A00"),
    ("Outlet concentration", f"{top_share:.1f}%",
     f'<span class="ctx">{top_outlet.index[0]} share of revenue</span>'
     if len(top_outlet) else "",
     (f_out[f_out["outlet"] == top_outlet.index[0]]
      .set_index("month")["revenue_inr"].reindex(sel_months).fillna(0)
      / m_series["rev"].replace(0, np.nan) * 100) if len(top_outlet) else [],
     NAVY2),
]
cols = st.columns(6)
for col, (label, value, delta, spark, color) in zip(cols, kpis):
    col.markdown(kpi_card(label, value, delta, list(spark), color),
                 unsafe_allow_html=True)

# ---------------------------------------------------------------- insight strip
net_chan = channel_m[channel_m["month"].isin(sel_months)]
agg_share = (net_chan[net_chan["channel"].str.startswith("Aggregator")]
             ["revenue_inr"].sum() / net_chan["revenue_inr"].sum() * 100)
peak = f_mon.loc[f_mon["revenue_inr"].idxmax()]
peak_mom = None
pi = ALL_MONTHS.index(peak["month"])
if pi > 0:
    peak_mom = pct_delta(peak["revenue_inr"],
                         monthly.loc[monthly["month"] == ALL_MONTHS[pi - 1],
                                     "revenue_inr"].iloc[0])
canc_first, canc_last = (f_mon["cancellation_rate_pct"].iloc[0],
                         f_mon["cancellation_rate_pct"].iloc[-1])
sun = weekday.loc[weekday["day"] == "Sunday", "avg_orders_per_day"].iloc[0]
wed = weekday.loc[weekday["day"] == "Wednesday", "avg_orders_per_day"].iloc[0]

insights = [
    ("Peak trading", f"{mlabel(peak['month'])} was the biggest month",
     f"{inr(peak['revenue_inr'])} revenue"
     + (f", {peak_mom:+.1f}% vs prior month" if peak_mom is not None else "")
     + f" · AOV ₹{peak['avg_order_value_inr']:,.0f}, the period's "
       f"{'highest' if peak['avg_order_value_inr'] == f_mon['avg_order_value_inr'].max() else 'near-highest'}."),
    ("Channel risk", f"Aggregators carry {agg_share:.1f}% of revenue",
     f"Dine-in is only "
     f"{net_chan[net_chan['channel'] == 'Dine-in']['revenue_inr'].sum() / net_chan['revenue_inr'].sum() * 100:.1f}%"
     f" — commission &amp; ranking exposure sits with two platforms."),
    ("Concentration", f"{top_outlet.index[0]} alone = {top_share:.1f}% of sales",
     f"At AOV ₹{f_out[f_out['outlet'] == top_outlet.index[0]]['revenue_inr'].sum() / f_out[f_out['outlet'] == top_outlet.index[0]]['orders'].sum():,.0f}"
     f" vs ₹{total_aov:,.0f} network — volume-led, discount-sensitive."),
    ("Leakage watch", f"Cancellations {canc_first:.1f}% → {canc_last:.1f}%",
     f"Discount depth averaged {disc_cur:.1f}% of gross. Sunday runs "
     f"{sun:,.0f} orders/day vs {wed:,.0f} on Wednesday — staff &amp; prep "
     f"should follow that curve."),
]
st.markdown('<div style="height:14px"></div>', unsafe_allow_html=True)
cols = st.columns(4)
for col, (tag, head, proof) in zip(cols, insights):
    col.markdown(f'<div class="insight"><div class="tag">{tag}</div>'
                 f'<div class="head">{head}</div>'
                 f'<div class="proof">{proof}</div></div>',
                 unsafe_allow_html=True)


# ---------------------------------------------------------------- revenue quality
section("Revenue quality",
        "Growth, basket value and the two leakages — discount depth and cancellations — tracked together.")
left, right = st.columns([3, 2])
with left:
    box = card("Monthly revenue vs average order value",
               "Bars: revenue (₹ lakh) · Line: AOV (₹) · Yellow bar = peak month")
    ms = m_series.reset_index()
    ms["aov"] = ms["rev"] / ms["ord"].replace(0, np.nan)
    ms["label"] = ms["month"].map(lambda m: MONTH_LABEL[m])
    fig = go.Figure()
    fig.add_bar(x=ms["label"], y=ms["rev"] / 1e5, name="Revenue ₹L",
                marker_color=[YELLOW if v == ms["rev"].max() else NAVY
                              for v in ms["rev"]],
                marker_line_width=0,
                text=[f"{v / 1e5:.0f}" for v in ms["rev"]],
                textposition="outside", textfont=dict(size=11, color=MUTED),
                hovertemplate="%{x}: ₹%{y:.1f} lakh<extra></extra>")
    fig.add_scatter(x=ms["label"], y=ms["aov"], name="AOV ₹", yaxis="y2",
                    mode="lines+markers", line=dict(color=TEAL, width=3),
                    marker=dict(size=7, color="#fff", line=dict(color=TEAL, width=2.4)),
                    hovertemplate="AOV ₹%{y:,.0f}<extra></extra>")
    fig.update_layout(yaxis=dict(title="₹ lakh"),
                      yaxis2=dict(title="₹ / order", overlaying="y", side="right",
                                  showgrid=False, tickfont=dict(color=TEAL)))
    box.plotly_chart(style_fig(fig, 350), width="stretch",
                     config={"displayModeBar": False})
with right:
    box = card("Discount depth vs cancellation rate",
               "Both leakages, monthly — rising together is the red flag")
    fig = go.Figure()
    fig.add_scatter(x=f_mon["month"].map(lambda m: MONTH_LABEL[m]),
                    y=f_mon["discount_pct_of_gross"], name="Discount % of gross",
                    mode="lines+markers", line=dict(color="#B98A00", width=3),
                    marker=dict(size=7, color="#fff",
                                line=dict(color="#B98A00", width=2.4)),
                    hovertemplate="Discount %{y:.1f}%<extra></extra>")
    fig.add_scatter(x=f_mon["month"].map(lambda m: MONTH_LABEL[m]),
                    y=f_mon["cancellation_rate_pct"], name="Cancellation %",
                    mode="lines+markers", yaxis="y2",
                    line=dict(color=RED, width=3),
                    marker=dict(size=7, color="#fff", line=dict(color=RED, width=2.4)),
                    hovertemplate="Cancelled %{y:.2f}%<extra></extra>")
    fig.update_layout(yaxis=dict(title="Discount %"),
                      yaxis2=dict(title="Cancellation %", overlaying="y",
                                  side="right", showgrid=False,
                                  tickfont=dict(color=RED)))
    box.plotly_chart(style_fig(fig, 350), width="stretch",
                     config={"displayModeBar": False})

# daily trend
box = card("Daily revenue — 7-day moving average",
           "Trading rhythm across the selected period · spikes = weekends &amp; holidays")
d = daily.copy()
d["day"] = pd.to_datetime(d["day"])
d = d[d["day"].dt.strftime("%Y-%m").isin(sel_months)].sort_values("day")
d["ma7"] = d["revenue_inr"].rolling(7, min_periods=1).mean()
fig = go.Figure()
fig.add_scatter(x=d["day"], y=d["revenue_inr"] / 1e5, name="Daily ₹L",
                mode="lines", line=dict(color="#C4CEDD", width=1.4),
                fill="tozeroy", fillcolor="rgba(76,141,255,.10)",
                hovertemplate="%{x|%d %b}: ₹%{y:.2f} lakh<extra></extra>")
fig.add_scatter(x=d["day"], y=d["ma7"] / 1e5, name="7-day average",
                mode="lines", line=dict(color=NAVY, width=3),
                hovertemplate="7d avg ₹%{y:.2f} lakh<extra></extra>")
box.plotly_chart(style_fig(fig, 300), width="stretch",
                 config={"displayModeBar": False})

# ---------------------------------------------------------------- channels & payments
section("Channel & payment mix",
        "Where orders come from, how the mix is shifting, and how customers pay.")
left, mid, right = st.columns([5, 3, 3])
with left:
    box = card("Channel revenue mix — stacked by month",
               "Aggregator share shift is the story to watch")
    fig = go.Figure()
    for ch in ALL_CHANNELS:
        if ch not in sel_channels:
            continue
        s = (f_chan[f_chan["channel"] == ch].set_index("month")["revenue_inr"]
             .reindex(sel_months).fillna(0))
        fig.add_scatter(x=[MONTH_LABEL[m] for m in sel_months], y=s / 1e5,
                        name=ch, mode="lines", stackgroup="one",
                        line=dict(width=0.6, color=CHANNEL_COLORS[ch]),
                        fillcolor=CHANNEL_COLORS[ch],
                        hovertemplate=ch + " ₹%{y:.1f} lakh<extra></extra>")
    fig.update_layout(yaxis=dict(title="₹ lakh"))
    box.plotly_chart(style_fig(fig, 340), width="stretch",
                     config={"displayModeBar": False})
with mid:
    box = card("Cancellation & discount by channel",
               "Leakage is not evenly spread")
    ch_agg = (channel_m[channel_m["month"].isin(sel_months)]
              .groupby("channel").apply(
                  lambda g: pd.Series({
                      "canc": (g["cancelled_orders"].sum()
                               / (g["orders"].sum() + g["cancelled_orders"].sum()) * 100),
                      "disc": wavg(g, "discount_pct_of_gross"),
                      "share": g["revenue_inr"].sum()}), include_groups=False)
              .reset_index())
    ch_agg["share"] = ch_agg["share"] / ch_agg["share"].sum() * 100
    ch_agg = ch_agg.sort_values("canc")
    fig = go.Figure()
    fig.add_bar(y=ch_agg["channel"], x=ch_agg["canc"], orientation="h",
                name="Cancellation %", marker_color=RED,
                text=[f"{v:.1f}%" for v in ch_agg["canc"]],
                textposition="outside",
                hovertemplate="%{y}: %{x:.2f}% cancelled<extra></extra>")
    fig.add_bar(y=ch_agg["channel"], x=ch_agg["disc"], orientation="h",
                name="Discount % gross", marker_color=YELLOW,
                text=[f"{v:.1f}%" for v in ch_agg["disc"]],
                textposition="outside",
                hovertemplate="%{y}: %{x:.1f}% discount<extra></extra>")
    fig.update_layout(barmode="group", xaxis=dict(title="%"))
    box.plotly_chart(style_fig(fig, 340), width="stretch",
                     config={"displayModeBar": False})
with right:
    box = card("Payment mix", "Share of revenue by tender")
    pay = (f_pay.groupby("payment", as_index=False)["revenue_inr"].sum()
           .sort_values("revenue_inr", ascending=False))
    fig = go.Figure(go.Pie(
        labels=pay["payment"], values=pay["revenue_inr"], hole=0.62,
        marker=dict(colors=[PAYMENT_COLORS.get(p, "#C4CEDD") for p in pay["payment"]],
                    line=dict(color="#fff", width=2.5)),
        textinfo="percent", textposition="inside",
        insidetextorientation="horizontal", textfont=dict(size=11.5, color="#fff"),
        hovertemplate="%{label}: %{percent:.1%} · ₹%{value:,.0f}<extra></extra>"))
    fig.add_annotation(text=f"<b>{pay['revenue_inr'].iloc[0] / pay['revenue_inr'].sum() * 100:.0f}%</b><br>"
                            f"<span style='font-size:11px;color:{MUTED}'>{pay['payment'].iloc[0]}</span>",
                       showarrow=False, font=dict(size=19, color=NAVY))
    fig.update_layout(legend=dict(orientation="h", y=-0.08, x=0.5, xanchor="center"))
    box.plotly_chart(style_fig(fig, 340), width="stretch",
                     config={"displayModeBar": False})

# ---------------------------------------------------------------- outlets
section("Outlet performance",
        "Concentration, basket quality and the volume-vs-value quadrant.")
left, right = st.columns([5, 6])
out_agg = (f_out.groupby("outlet").agg(
    revenue=("revenue_inr", "sum"), orders=("orders", "sum"),
    cancelled=("cancelled_orders", "sum")).reset_index())
out_agg["aov"] = out_agg["revenue"] / out_agg["orders"]
out_agg["share"] = out_agg["revenue"] / out_agg["revenue"].sum() * 100
out_agg["canc"] = out_agg["cancelled"] / (out_agg["orders"] + out_agg["cancelled"]) * 100
out_agg["disc"] = [wavg(f_out[f_out["outlet"] == o], "discount_pct_of_gross")
                   for o in out_agg["outlet"]]
with left:
    box = card("Revenue by outlet — share of network",
               "One outlet carries the network; the tail is thin")
    o = out_agg.sort_values("revenue")
    fig = go.Figure(go.Bar(
        y=o["outlet"], x=o["revenue"] / 1e7, orientation="h",
        marker_color=[YELLOW if v == o["revenue"].max() else NAVY
                      for v in o["revenue"]],
        text=[f"₹{r / 1e7:.2f} Cr · {s:.1f}%" for r, s in zip(o["revenue"], o["share"])],
        textposition="outside", textfont=dict(size=11.5, color=INK),
        hovertemplate="%{y}: ₹%{x:.2f} crore<extra></extra>"))
    fig.update_layout(xaxis=dict(title="₹ crore",
                                 range=[0, o["revenue"].max() / 1e7 * 1.34]))
    box.plotly_chart(style_fig(fig, 360, legend=False), width="stretch",
                     config={"displayModeBar": False})
with right:
    box = card("Volume vs basket value — outlet quadrant",
               "Bubble = revenue · dashed lines = network averages · top-right is the prize")
    fig = go.Figure(go.Scatter(
        x=out_agg["orders"] / 1000, y=out_agg["aov"], mode="markers+text",
        text=out_agg["outlet"],
        textposition=["top center", "bottom left", "top right", "bottom right",
                      "top left", "bottom center", "middle right", "middle left"][:len(out_agg)],
        textfont=dict(size=11, color=INK),
        marker=dict(size=np.sqrt(out_agg["revenue"] / 1e5) * 2.6,
                    color=out_agg["canc"], colorscale=[[0, TEAL], [0.55, YELLOW], [1, RED]],
                    showscale=True, colorbar=dict(title="Cancel %", thickness=11,
                                                  tickfont=dict(size=10.5)),
                    line=dict(color="#fff", width=1.6)),
        customdata=np.stack([out_agg["share"], out_agg["canc"], out_agg["disc"]], axis=1),
        hovertemplate=("%{text}<br>Orders %{x:.1f}k · AOV ₹%{y:,.0f}<br>"
                       "Share %{customdata[0]:.1f}% · Cancel %{customdata[1]:.1f}%"
                       " · Discount %{customdata[2]:.1f}%<extra></extra>")))
    fig.add_vline(x=out_agg["orders"].mean() / 1000, line_dash="dash",
                  line_color=MUTED, opacity=0.6)
    fig.add_hline(y=total_aov, line_dash="dash", line_color=MUTED, opacity=0.6)
    fig.update_layout(xaxis=dict(title="Orders (thousands)"),
                      yaxis=dict(title="Avg order value ₹"))
    box.plotly_chart(style_fig(fig, 360, legend=False), width="stretch",
                     config={"displayModeBar": False})

# outlet scorecard table
box = card("Outlet scorecard", "Every outlet, every leakage — ranked by revenue")
rows = ""
for _, r in out_agg.sort_values("revenue", ascending=False).iterrows():
    canc_pill = "red" if r["canc"] >= 4 else ("amber" if r["canc"] >= 2.5 else "green")
    disc_pill = "red" if r["disc"] >= 18 else ("amber" if r["disc"] >= 16 else "green")
    rows += (f"<tr><td>{r['outlet']}</td><td>{inr(r['revenue'])}</td>"
             f"<td>{r['share']:.1f}%</td><td>{num(r['orders'])}</td>"
             f"<td>₹{r['aov']:,.0f}</td>"
             f"<td><span class='pill {canc_pill}'>{r['canc']:.1f}%</span></td>"
             f"<td><span class='pill {disc_pill}'>{r['disc']:.1f}%</span></td></tr>")
box.markdown(
    "<table class='bi'><tr><th>Outlet</th><th>Revenue</th><th>Share</th>"
    "<th>Orders</th><th>AOV</th><th>Cancellation</th><th>Discount depth</th></tr>"
    + rows + "</table>", unsafe_allow_html=True)
st.markdown('<div style="height:6px"></div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- areas
section("Area intelligence — hotspots",
        "Which areas generate the orders, where demand concentrates, and "
        "where it leaks. Responds to the month and channel filters.")

f_area_ch = area_ch_m[area_ch_m["month"].isin(sel_months)
                      & area_ch_m["channel"].isin(sel_channels)]
area_agg = (f_area_ch.groupby("area").agg(
    orders=("orders", "sum"), revenue=("revenue_inr", "sum"),
    cancelled=("cancelled_orders", "sum")).reset_index())
area_agg["aov"] = area_agg["revenue"] / area_agg["orders"]
area_agg["share"] = area_agg["orders"] / area_agg["orders"].sum() * 100
area_agg["rev_share"] = area_agg["revenue"] / area_agg["revenue"].sum() * 100
area_agg["canc"] = (area_agg["cancelled"]
                    / (area_agg["orders"] + area_agg["cancelled"]) * 100)
area_agg["disc"] = [wavg(f_area_ch[f_area_ch["area"] == a],
                         "discount_pct_of_gross") for a in area_agg["area"]]
area_agg = area_agg.sort_values("orders", ascending=False).reset_index(drop=True)
top_area = area_agg.iloc[0]
top5_share = area_agg.head(5)["share"].sum()


def area_period(months):
    d = area_ch_m[area_ch_m["month"].isin(months)
                  & area_ch_m["channel"].isin(sel_channels)]
    g = d.groupby("area")["orders"].sum()
    return g, g.sum()


g_cur, tot_cur = area_period(cur_m)
g_cmp, tot_cmp = area_period(cmp_m) if cmp_m else (g_cur.iloc[0:0], 0)
share_cur = g_cur / tot_cur * 100 if tot_cur else g_cur
share_cmp = g_cmp / tot_cmp * 100 if tot_cmp else g_cmp
top_share_delta = (share_cur.get(top_area["area"], 0)
                   - share_cmp.get(top_area["area"], 0)) if tot_cmp else None
top5_delta = (share_cur.sort_values(ascending=False).head(5).sum()
              - share_cmp.sort_values(ascending=False).head(5).sum()) if tot_cmp else None
area_month_share = (area_m[area_m["month"].isin(sel_months)]
                    .groupby("month")["orders"].sum())
top_month_orders = (area_ch_m[(area_ch_m["area"] == top_area["area"])
                              & area_ch_m["channel"].isin(sel_channels)]
                    .groupby("month")["orders"].sum()
                    .reindex(sel_months).fillna(0))
top_month_share = top_month_orders / area_month_share.reindex(sel_months) * 100
top5_month_share = (area_ch_m[area_ch_m["channel"].isin(sel_channels)]
                    .groupby(["month", "area"])["orders"].sum().reset_index()
                    .sort_values("orders", ascending=False)
                    .groupby("month").head(5).groupby("month")["orders"].sum()
                    .reindex(sel_months)
                    / area_month_share.reindex(sel_months) * 100)
aov_month = (f_area_ch.groupby("month")
             .apply(lambda d: d["revenue_inr"].sum() / d["orders"].sum(),
                    include_groups=False).reindex(sel_months))

k1, k2, k3, k4 = st.columns(4)
k1.markdown(kpi_card(
    f"Hotspot · {top_area['area']}", f"{top_area['share']:.1f}% of orders",
    delta_html(top_share_delta, cmp_label, pp=True),
    top_month_share.tolist(), YELLOW), unsafe_allow_html=True)
k2.markdown(kpi_card(
    "Top-5 concentration", f"{top5_share:.1f}%",
    delta_html(top5_delta, cmp_label, pp=True),
    top5_month_share.tolist(), NAVY), unsafe_allow_html=True)
k3.markdown(kpi_card(
    "Areas served", f"{len(area_agg)}",
    f'<span class="delta flat">{num(area_agg["orders"].sum())}</span> '
    f'<span class="ctx">orders mapped</span>',
    area_month_share.reindex(sel_months).tolist(), TEAL),
    unsafe_allow_html=True)
k4.markdown(kpi_card(
    f"Hotspot basket · {top_area['area']}", f"₹{top_area['aov']:,.0f} AOV",
    delta_html(pct_delta(top_area["aov"],
                         area_agg["revenue"].sum() / area_agg["orders"].sum()),
               "vs network AOV"),
    aov_month.tolist(), SKY), unsafe_allow_html=True)
st.markdown('<div style="height:14px"></div>', unsafe_allow_html=True)

left, right = st.columns([6, 5])
with left:
    box = card("Orders by area — ranked",
               "Share of all orders in the selected period · yellow = hotspot")
    a = area_agg.sort_values("orders")
    fig = go.Figure(go.Bar(
        y=a["area"], x=a["orders"] / 1000, orientation="h",
        marker_color=[YELLOW if v == a["orders"].max() else NAVY
                      for v in a["orders"]],
        text=[f"{num(o)} · {s:.1f}%" for o, s in zip(a["orders"], a["share"])],
        textposition="outside", textfont=dict(size=11.5, color=INK),
        customdata=np.stack([a["aov"], a["canc"]], axis=1),
        hovertemplate=("%{y}: %{x:.1f}k orders<br>AOV ₹%{customdata[0]:,.0f}"
                       " · Cancel %{customdata[1]:.1f}%<extra></extra>")))
    fig.update_layout(xaxis=dict(title="Orders (thousands)",
                                 range=[0, a["orders"].max() / 1000 * 1.32]))
    box.plotly_chart(style_fig(fig, 360, legend=False), width="stretch",
                     config={"displayModeBar": False})
with right:
    box = card("Channel mix by area",
               "How each area orders — aggregator dependence varies by locality")
    mix = (f_area_ch.groupby(["area", "channel"])["orders"].sum().reset_index())
    mix["pct"] = mix["orders"] / mix.groupby("area")["orders"].transform("sum") * 100
    order = area_agg["area"].tolist()[::-1]
    fig = go.Figure()
    for ch in ALL_CHANNELS:
        d = mix[mix["channel"] == ch].set_index("area").reindex(order)
        if d["pct"].notna().sum() == 0:
            continue
        fig.add_bar(y=order, x=d["pct"].fillna(0), orientation="h", name=ch,
                    marker_color=CHANNEL_COLORS.get(ch, "#C4CEDD"),
                    hovertemplate=f"%{{y}} · {ch}: %{{x:.1f}}%<extra></extra>")
    fig.update_layout(barmode="stack",
                      xaxis=dict(title="% of area orders", range=[0, 100]))
    box.plotly_chart(style_fig(fig, 360), width="stretch",
                     config={"displayModeBar": False})

left, right = st.columns([6, 5])
with left:
    box = card("Hotspot trend — top 5 areas",
               "Monthly orders · is the hotspot still pulling away?")
    trend = (area_ch_m[area_ch_m["channel"].isin(sel_channels)]
             .groupby(["month", "area"])["orders"].sum().reset_index())
    fig = go.Figure()
    palette = [NAVY, TEAL, SKY, RED, "#8FA6C8"]
    for i, name in enumerate(area_agg.head(5)["area"]):
        d = trend[trend["area"] == name].set_index("month").reindex(ALL_MONTHS)
        fig.add_scatter(x=[mlabel(m) for m in ALL_MONTHS], y=d["orders"],
                        mode="lines+markers", name=name,
                        line=dict(color=palette[i % len(palette)], width=3),
                        marker=dict(size=7),
                        hovertemplate=f"{name} %{{x}}: %{{y:,.0f}} orders<extra></extra>")
    fig.update_layout(yaxis=dict(title="Orders / month"))
    box.plotly_chart(style_fig(fig, 330), width="stretch",
                     config={"displayModeBar": False})
with right:
    box = card("Area × weekday heatmap",
               "Average orders per day · colour capped so smaller areas stay readable")
    f_wd = area_wd_m[area_wd_m["month"].isin(sel_months)]
    days_in_period = daily[daily["day"].str[:7].isin(sel_months)].shape[0] or 1
    piv = (f_wd.groupby(["area", "day"])["orders"].sum().unstack(fill_value=0)
           .reindex(index=area_agg["area"].tolist(),
                    columns=["Monday", "Tuesday", "Wednesday", "Thursday",
                             "Friday", "Saturday", "Sunday"], fill_value=0)
           / (days_in_period / 7))
    fig = go.Figure(go.Heatmap(
        z=piv.values, x=[d[:3] for d in piv.columns], y=piv.index.tolist(),
        zmin=0, zmax=120,
        colorscale=[[0, "#EEF2F8"], [0.35, "#9DB8E8"], [0.7, NAVY2], [1, NAVY]],
        hovertemplate="%{y} %{x}: %{z:.0f} orders/day<extra></extra>",
        colorbar=dict(title="Orders/day", thickness=11,
                      tickfont=dict(size=10.5))))
    fig.update_layout(yaxis=dict(autorange="reversed"))
    box.plotly_chart(style_fig(fig, 330, legend=False), width="stretch",
                     config={"displayModeBar": False})

# area scorecard + insights
box = card("Area scorecard", "Every area, every leakage — ranked by orders")
rows = ""
for rank_i, (_, r) in enumerate(area_agg.iterrows(), 1):
    status = ("Hotspot", "amber") if rank_i <= 3 else \
        (("Steady", "navy") if rank_i <= 6 else ("Long-tail", "grey"))
    canc_pill = "red" if r["canc"] >= 5 else ("amber" if r["canc"] >= 3.5 else "green")
    disc_pill = "red" if r["disc"] >= 18 else ("amber" if r["disc"] >= 16 else "green")
    rows += (f"<tr><td>{r['area']}</td>"
             f"<td><span class='pill {status[1]}'>{status[0]}</span></td>"
             f"<td>{num(r['orders'])}</td><td>{r['share']:.1f}%</td>"
             f"<td>{inr(r['revenue'])}</td><td>{r['rev_share']:.1f}%</td>"
             f"<td>₹{r['aov']:,.0f}</td>"
             f"<td><span class='pill {canc_pill}'>{r['canc']:.1f}%</span></td>"
             f"<td><span class='pill {disc_pill}'>{r['disc']:.1f}%</span></td></tr>")
box.markdown(
    "<table class='bi'><tr><th>Area</th><th>Status</th><th>Orders</th>"
    "<th>Order share</th><th>Revenue</th><th>Rev share</th><th>AOV</th>"
    "<th>Cancellation</th><th>Discount depth</th></tr>"
    + rows + "</table>", unsafe_allow_html=True)
st.markdown('<div style="height:14px"></div>', unsafe_allow_html=True)

growth = {}
for name in area_agg["area"]:
    first = trend[(trend["area"] == name)
                  & (trend["month"] == sel_months[0])]["orders"].sum()
    last = trend[(trend["area"] == name)
                 & (trend["month"] == sel_months[-1])]["orders"].sum()
    growth[name] = pct_delta(last, first)
fastest = max(growth, key=lambda k: growth[k] if growth[k] is not None else -999)
premium = area_agg[area_agg["orders"] >= 1000].sort_values(
    "aov", ascending=False).iloc[0]
leak = area_agg[area_agg["orders"] >= 1000].sort_values(
    "canc", ascending=False).iloc[0]
network_aov = area_agg["revenue"].sum() / area_agg["orders"].sum()
area_insights = [
    ("Concentration risk",
     f"{top_area['area']} alone is {top_area['share']:.1f}% of orders",
     f"Top 5 areas hold {top5_share:.1f}% of demand. A disruption in "
     f"{top_area['area']} hits nearly half the network's order book — "
     f"capacity and staffing there are the network's single point of failure."),
    ("Fastest-growing area",
     f"{fastest} {growth[fastest]:+.1f}% {mlabel(sel_months[0])} → "
     f"{mlabel(sel_months[-1])}",
     f"Monthly orders in {fastest} grew fastest of the {len(area_agg)} areas. "
     f"Watch whether growth holds or was a one-month spike before adding capacity."),
    ("Premium basket",
     f"{premium['area']} orders at ₹{premium['aov']:,.0f} AOV",
     f"{premium['area']} carries the richest basket of any sizeable area — "
     f"₹{premium['aov'] - network_aov:,.0f} above the ₹{network_aov:,.0f} "
     f"network average on {premium['share']:.1f}% of orders. Premium range "
     f"and bundles belong here first."),
    ("Cancellation hotspot",
     f"{leak['area']} cancels {leak['canc']:.1f}% of placed orders",
     f"Highest cancellation of any sizeable area, against a network rate of "
     f"{area_agg['cancelled'].sum() / (area_agg['orders'].sum() + area_agg['cancelled'].sum()) * 100:.1f}%. "
     f"Dispatch radius, prep time or aggregator allocation in {leak['area']} "
     f"needs a look before more demand is pushed there."),
]
cols = st.columns(4)
for col, (tag, head, proof) in zip(cols, area_insights):
    col.markdown(f'<div class="insight"><div class="tag">{tag}</div>'
                 f'<div class="head">{head}</div>'
                 f'<div class="proof">{proof}</div></div>',
                 unsafe_allow_html=True)
st.markdown('<div style="height:6px"></div>', unsafe_allow_html=True)


# ---------------------------------------------------------------- customers
section("Customer intelligence",
        "Repeat behaviour, cohorts and RFM segments from identified orders. "
        f"Identity is captured on only {cust_sum['identified_share_of_success_pct']:.1f}% of "
        "successful orders (mostly dine-in/takeaway), so read this as a "
        "loyalty sample, not the whole customer base.")
c1, c2, c3, c4, c5, c6 = st.columns(6)
cust_kpis = [
    ("Identified customers", num(cust_sum["unique_customers"]),
     f'<span class="ctx">{num(cust_sum["identified_orders"])} orders · '
     f'{cust_sum["identified_share_of_success_pct"]:.1f}% of success</span>',
     R["customer_monthly"]["unique_customers"], NAVY),
    ("Repeat customer rate", f"{cust_sum['repeat_customer_rate_pct']:.1f}%",
     f'<span class="ctx">{num(cust_sum["repeat_customers"])} customers ordered 2+ times</span>',
     R["customer_monthly"]["returning_order_share_pct"], TEAL),
    ("Repeat revenue share", f"{cust_sum['repeat_revenue_share_pct']:.1f}%",
     '<span class="ctx">of identified revenue</span>',
     R["customer_monthly"]["revenue_inr"], SKY),
    ("Orders / customer", f"{cust_sum['orders_per_customer']:.2f}",
     f'<span class="ctx">returning orders {cust_sum["returning_order_share_pct"]:.1f}%</span>',
     R["customer_monthly"]["identified_orders"], NAVY2),
    ("Identified AOV", f"₹{cust_sum['identified_aov_inr']:,.0f}",
     f'<span class="ctx">vs ₹{total_aov:,.0f} network — dine-in skew</span>',
     R["customer_monthly"]["revenue_inr"] / R["customer_monthly"]["identified_orders"], "#B98A00"),
    ("Median recency", f"{cust_sum['median_recency_days']:.0f} days",
     '<span class="ctx">since last identified order</span>',
     R["customer_monthly"]["new_customers"], RED),
]
for col, (label, value, delta, spark, color) in zip(
        [c1, c2, c3, c4, c5, c6], cust_kpis):
    col.markdown(kpi_card(label, value, delta, list(spark), color),
                 unsafe_allow_html=True)
st.markdown('<div style="height:14px"></div>', unsafe_allow_html=True)

left, right = st.columns([6, 5])
with left:
    box = card("Cohort retention — % ordering again",
               "Rows = first-order month · columns = months since first order")
    coh = R["customer_cohorts"]
    piv = coh.pivot(index="cohort_month", columns="months_since_first",
                    values="retention_pct").fillna(0)
    labels = [f"{mlabel(m)} (n={int(coh[coh['cohort_month'] == m]['cohort_customers'].iloc[0])})"
              for m in piv.index]
    fig = go.Figure(go.Heatmap(
        z=piv.values, x=[f"+{int(c)} mo" for c in piv.columns], y=labels,
        zmin=0, zmax=100,
        colorscale=[[0, "#EEF2F8"], [0.25, "#9DB8E8"], [0.65, NAVY2], [1, NAVY]],
        text=[[f"{v:.0f}%" if v else "—" for v in row] for row in piv.values],
        texttemplate="%{text}", textfont=dict(size=11),
        hovertemplate="%{y} %{x}: %{z:.1f}% retained<extra></extra>",
        colorbar=dict(title="Retained %", thickness=11, tickfont=dict(size=10.5))))
    fig.update_layout(yaxis=dict(autorange="reversed"))
    box.plotly_chart(style_fig(fig, 330, legend=False), width="stretch",
                     config={"displayModeBar": False})
with right:
    box = card("Order frequency — customers vs revenue",
               "One-and-done dominates the identified base")
    freq = R["customer_frequency"]
    fig = go.Figure()
    fig.add_bar(x=freq["freq_bucket"].astype(str) + " orders",
                y=freq["customer_share_pct"], name="% customers",
                marker_color=NAVY,
                hovertemplate="%{x}: %{y:.1f}% of customers<extra></extra>")
    fig.add_bar(x=freq["freq_bucket"].astype(str) + " orders",
                y=freq["revenue_share_pct"], name="% revenue",
                marker_color=YELLOW,
                hovertemplate="%{x}: %{y:.1f}% of identified revenue<extra></extra>")
    fig.update_layout(barmode="group", yaxis=dict(title="% share"))
    box.plotly_chart(style_fig(fig, 330), width="stretch",
                     config={"displayModeBar": False})

left, right = st.columns([7, 4])
with left:
    box = card("RFM segments — where the identified base sits",
               "Recency × frequency × monetary · counts and revenue only")
    seg = R["customer_segments"]
    rows = ""
    seg_pill = {"Champions": "green", "Loyal": "green", "New": "navy",
                "Potential": "amber", "At risk": "red", "Hibernating": "grey",
                "Shared / high-frequency identity": "grey"}
    for _, r in seg.iterrows():
        rows += (f"<tr><td><span class='pill {seg_pill.get(r['segment'], 'grey')}'>"
                 f"{r['segment']}</span></td><td>{num(r['customers'])}</td>"
                 f"<td>{r['customer_share_pct']:.1f}%</td>"
                 f"<td>{num(r['orders'])}</td><td>{inr(r['revenue_inr'])}</td>"
                 f"<td>{r['revenue_share_pct']:.1f}%</td>"
                 f"<td>₹{r['aov_inr']:,.0f}</td>"
                 f"<td>{r['median_recency_days']:.0f} d</td></tr>")
    box.markdown(
        "<table class='bi'><tr><th>Segment</th><th>Customers</th><th>Cust %</th>"
        "<th>Orders</th><th>Revenue</th><th>Rev %</th><th>AOV</th>"
        "<th>Median recency</th></tr>" + rows + "</table>",
        unsafe_allow_html=True)
with right:
    box = card("Identified customers by channel & area",
               "Small cells suppressed · identity capture is channel-skewed")
    rows = ""
    for _, r in R["customer_channel"].iterrows():
        rows += (f"<tr><td>{r['channel']}</td><td>{num(r['customers'])}</td>"
                 f"<td>{num(r['orders'])}</td><td>₹{r['aov_inr']:,.0f}</td></tr>")
    for _, r in R["customer_area"].iterrows():
        rows += (f"<tr><td>{r['area']}</td><td>{num(r['customers'])}</td>"
                 f"<td>{num(r['orders'])}</td><td>₹{r['aov_inr']:,.0f}</td></tr>")
    box.markdown(
        "<table class='bi'><tr><th>Channel / area</th><th>Customers</th>"
        "<th>Orders</th><th>AOV</th></tr>" + rows + "</table>",
        unsafe_allow_html=True)

churn_share = seg[seg["segment"].isin(["At risk", "Hibernating"])]["customer_share_pct"].sum()
one_done = freq[freq["freq_bucket"].astype(str) == "1"]["customer_share_pct"].iloc[0]
coh1 = coh[coh["months_since_first"] == 1]["retention_pct"]
cust_insights = [
    ("Loyalty gap", f"{one_done:.0f}% of identified customers order once",
     f"Repeat customers are {cust_sum['repeat_customer_rate_pct']:.1f}% of the "
     f"identified base but {cust_sum['repeat_revenue_share_pct']:.1f}% of its "
     f"revenue. A second-order nudge is the cheapest growth lever in the data."),
    ("Cohort decay", f"Month-1 retention averages {coh1.mean():.1f}%",
     "Every cohort decays fast after the first order; by month +3 retention "
     "is in low single digits. The business re-acquires demand monthly "
     "instead of compounding a base."),
    ("Churn risk", f"{churn_share:.0f}% of identified customers are dormant",
     "At-risk + hibernating segments hold the majority of identified "
     "customers. Win-back offers targeted here beat blanket discounting."),
    ("Identity capture", f"Only {cust_sum['identified_share_of_success_pct']:.1f}% of orders identify the customer",
     "Aggregator orders arrive anonymised; dine-in/takeaway capture is "
     "partial and falling month on month. Fix capture at billing before "
     "scaling any loyalty programme."),
]
st.markdown('<div style="height:14px"></div>', unsafe_allow_html=True)
cols = st.columns(4)
for col, (tag, head, proof) in zip(cols, cust_insights):
    col.markdown(f'<div class="insight"><div class="tag">{tag}</div>'
                 f'<div class="head">{head}</div>'
                 f'<div class="proof">{proof}</div></div>',
                 unsafe_allow_html=True)
st.markdown('<div style="height:6px"></div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- economics
section("Order economics & operations",
        "Every money component and operational signal in the export — "
        "charges, tax, complimentary orders, cancel reasons, peak load "
        "and field coverage.")
f_econ = econ_m[econ_m["month"].isin(sel_months)]
f_ops = ops_m[ops_m["month"].isin(sel_months)]
left, right = st.columns([6, 5])
with left:
    box = card("Where the gross rupee goes",
               "Monthly gross → discount, tax, container charges → net realised")
    fig = go.Figure()
    for col_name, label, color in [
            ("discount_inr", "Discount", RED), ("tax_inr", "Tax", SKY),
            ("container_inr", "Container charges", TEAL),
            ("net_inr", "Net realised", NAVY)]:
        fig.add_bar(x=[MONTH_LABEL[m] for m in f_econ["month"]],
                    y=f_econ[col_name] / 1e5, name=label, marker_color=color,
                    hovertemplate=f"{label} %{{x}}: ₹%{{y:.1f}} lakh<extra></extra>")
    fig.update_layout(barmode="stack", yaxis=dict(title="₹ lakh"))
    box.plotly_chart(style_fig(fig, 340), width="stretch",
                     config={"displayModeBar": False})
with right:
    box = card("Basket bands — order value distribution",
               "% of successful orders per band, selected period")
    bb = (R["basket_bands"][R["basket_bands"]["month"].isin(sel_months)]
          .groupby("basket_band")[["orders", "revenue_inr"]].sum()
          .reindex(["Under ₹200", "₹200–399", "₹400–699", "₹700–999",
                    "₹1,000–1,499", "₹1,500+"]).reset_index())
    bb["share"] = bb["orders"] / bb["orders"].sum() * 100
    fig = go.Figure(go.Bar(
        x=bb["basket_band"], y=bb["share"], marker_color=NAVY,
        text=[f"{v:.1f}%" for v in bb["share"]], textposition="outside",
        customdata=bb["revenue_inr"],
        hovertemplate="%{x}: %{y:.1f}% of orders · ₹%{customdata:,.0f}<extra></extra>"))
    fig.update_layout(yaxis=dict(title="% of orders"))
    box.plotly_chart(style_fig(fig, 340, legend=False), width="stretch",
                     config={"displayModeBar": False})

left, right = st.columns([6, 5])
with left:
    box = card("Cancellation reasons — recorded vs silent",
               "Share of cancelled orders by categorised reason")
    cr = (R["cancel_reasons"][R["cancel_reasons"]["month"].isin(sel_months)]
          .groupby("cancel_category")["cancelled_orders"].sum()
          .sort_values(ascending=True).reset_index())
    cr["share"] = cr["cancelled_orders"] / cr["cancelled_orders"].sum() * 100
    fig = go.Figure(go.Bar(
        y=cr["cancel_category"], x=cr["share"], orientation="h",
        marker_color=[RED if v == cr["share"].max() else NAVY for v in cr["share"]],
        text=[f"{v:.1f}%" for v in cr["share"]], textposition="outside",
        hovertemplate="%{y}: %{x:.1f}% of cancellations<extra></extra>"))
    fig.update_layout(xaxis=dict(title="% of cancelled orders",
                                 range=[0, cr["share"].max() * 1.25]))
    box.plotly_chart(style_fig(fig, 330, legend=False), width="stretch",
                     config={"displayModeBar": False})
with right:
    box = card("Virtual brand mix",
               "Revenue share by generic brand label · dine-in has no virtual brand")
    bm = (R["brand_monthly"][R["brand_monthly"]["month"].isin(sel_months)]
          .groupby("brand")[["orders", "revenue_inr"]].sum().reset_index())
    bm["share"] = bm["revenue_inr"] / bm["revenue_inr"].sum() * 100
    bm = bm.sort_values("share", ascending=True)
    fig = go.Figure(go.Bar(
        y=bm["brand"], x=bm["share"], orientation="h", marker_color=TEAL,
        text=[f"{v:.1f}%" for v in bm["share"]], textposition="outside",
        hovertemplate="%{y}: %{x:.1f}% of revenue<extra></extra>"))
    fig.update_layout(xaxis=dict(title="% of revenue",
                                 range=[0, bm["share"].max() * 1.25]))
    box.plotly_chart(style_fig(fig, 330, legend=False), width="stretch",
                     config={"displayModeBar": False})

left, right = st.columns([7, 4])
with left:
    box = card("Operations scorecard",
               "Peak load, complimentary orders, weekend weight and capture coverage by month")
    rows = ""
    for _, r in f_ops.iterrows():
        rows += (f"<tr><td>{mlabel(r['month'])}</td>"
                 f"<td>{num(r['placed_orders'])}</td>"
                 f"<td>{r['peak_hour_orders_max']:.0f} / {r['peak_hour_orders_avg']:.0f}</td>"
                 f"<td>{r['weekend_order_share_pct']:.1f}%</td>"
                 f"<td>{num(r['complimentary_orders'])} · {inr(r['complimentary_value_inr'])}</td>"
                 f"<td>{r['kot_coverage_pct']:.1f}%</td>"
                 f"<td>{r['identified_customer_pct']:.1f}%</td></tr>")
    box.markdown(
        "<table class='bi'><tr><th>Month</th><th>Placed orders</th>"
        "<th>Peak hour max/avg</th><th>Weekend share</th>"
        "<th>Complimentary</th><th>KOT coverage</th>"
        "<th>Customer identified</th></tr>" + rows + "</table>",
        unsafe_allow_html=True)
with right:
    box = card("Field coverage — what the export actually captures",
               "Empty fields are findings too: staff and party size are never recorded")
    dq = R["data_quality"].sort_values("coverage_pct")
    fig = go.Figure(go.Bar(
        y=dq["field"], x=dq["coverage_pct"], orientation="h",
        marker_color=[RED if v < 5 else (YELLOW if v < 60 else TEAL)
                      for v in dq["coverage_pct"]],
        text=[f"{v:.1f}%" for v in dq["coverage_pct"]], textposition="outside",
        hovertemplate="%{y}: %{x:.1f}% populated<extra></extra>"))
    fig.update_layout(xaxis=dict(title="% populated", range=[0, 118]))
    box.plotly_chart(style_fig(fig, 330, legend=False), width="stretch",
                     config={"displayModeBar": False})
st.markdown('<div style="height:6px"></div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- demand patterns
section("Demand patterns",
        "When the network actually trades — roster, prep and dispatch should mirror this heat.")
left, right = st.columns([7, 4])
with left:
    box = card("Orders heatmap — weekday × hour",
               "Average orders per day · full Jan–Jun period")
    days_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
                  "Saturday", "Sunday"]
    piv = (wh.pivot_table(index="day", columns="hour",
                          values="avg_orders_per_day", aggfunc="sum")
           .reindex(days_order).fillna(0))
    hours = [h for h in piv.columns if piv[h].sum() > 1]
    piv = piv[hours]
    fig = go.Figure(go.Heatmap(
        z=piv.values, x=[f"{h:02d}:00" for h in piv.columns],
        y=[d[:3] for d in piv.index],
        zmin=0, zmax=120,
        colorscale=[[0, "#EEF2F8"], [0.35, "#9DB8E8"], [0.7, NAVY2], [1, NAVY]],
        hovertemplate="%{y} %{x}: %{z:.0f} orders/day<extra></extra>",
        colorbar=dict(title="Orders/day", thickness=11, tickfont=dict(size=10.5))))
    fig.update_layout(yaxis=dict(autorange="reversed"))
    box.plotly_chart(style_fig(fig, 340, legend=False), width="stretch",
                     config={"displayModeBar": False})
with right:
    box = card("Weekday demand index",
               "Avg orders/day vs weekly mean = 100")
    wd = weekday.copy()
    wd["index"] = wd["avg_orders_per_day"] / wd["avg_orders_per_day"].mean() * 100
    fig = go.Figure(go.Bar(
        x=[d[:3] for d in wd["day"]], y=wd["index"],
        marker_color=[YELLOW if v == wd["index"].max() else NAVY for v in wd["index"]],
        text=[f"{v:.0f}" for v in wd["index"]], textposition="outside",
        hovertemplate="%{x}: index %{y:.0f}<extra></extra>"))
    fig.add_hline(y=100, line_dash="dash", line_color=MUTED, opacity=0.7)
    fig.update_layout(yaxis=dict(title="Index"))
    box.plotly_chart(style_fig(fig, 340, legend=False), width="stretch",
                     config={"displayModeBar": False})


# ---------------------------------------------------------------- deep insights
section("Analyst insights — ranked",
        "Observation → proof → so-what. Every number below is computed live from the aggregates; change the filters and the story updates.")

net = channel_m[channel_m["month"].isin(sel_months)]
agg_m = (net[net["channel"].str.startswith("Aggregator")]
         .groupby("month")["revenue_inr"].sum()
         / net.groupby("month")["revenue_inr"].sum() * 100)
leaders = (net[net["channel"].str.startswith("Aggregator")]
           .sort_values("revenue_inr").groupby("month")["channel"].last())
flips = int((leaders != leaders.shift()).sum() - 1) if len(leaders) > 1 else 0
disc_rs = f_mon["discount_inr"].sum()
corr = (f_mon["discount_pct_of_gross"].corr(f_mon["revenue_inr"])
        if len(f_mon) > 2 else np.nan)
worst_ch = ch_agg.loc[ch_agg["canc"].idxmax()]
best_out_canc = out_agg.loc[out_agg["canc"].idxmin()]
worst_out_canc = out_agg.loc[out_agg["canc"].idxmax()]
top_first = (outlet_m[(outlet_m["month"] == sel_months[0])
                      & (outlet_m["outlet"] == top_outlet.index[0])]
             ["revenue_inr"].sum()
             / outlet_m[outlet_m["month"] == sel_months[0]]["revenue_inr"].sum() * 100)
top_last = (outlet_m[(outlet_m["month"] == sel_months[-1])
                     & (outlet_m["outlet"] == top_outlet.index[0])]
            ["revenue_inr"].sum()
            / outlet_m[outlet_m["month"] == sel_months[-1]]["revenue_inr"].sum() * 100)
mom = f_mon.set_index("month")["revenue_inr"].pct_change() * 100
best_mom_m, worst_mom_m = mom.idxmax(), mom.idxmin()
aov_first = f_mon["avg_order_value_inr"].iloc[0]
aov_last = f_mon["avg_order_value_inr"].iloc[-1]
online = (payment_m[payment_m["payment"] == "Online"]
          .set_index("month")["revenue_share_pct"].reindex(sel_months))
peak_hours = wh[wh["hour"].between(19, 23)]["orders"].sum() / wh["orders"].sum() * 100
dine = (net[net["channel"] == "Dine-in"].groupby("month")["revenue_inr"].sum()
        / net.groupby("month")["revenue_inr"].sum() * 100)
rev_growth_halves = pct_delta(rev_c, rev_b) if cmp_m else None
ord_growth_halves = pct_delta(ord_c, ord_b) if cmp_m else None
aov_growth_halves = pct_delta(aov_c, aov_b) if cmp_m else None

ranked = [
    ("1 · Channel risk",
     f"Two aggregators = {agg_share:.1f}% of revenue",
     f"Share ranged {agg_m.min():.1f}–{agg_m.max():.1f}% monthly; leadership "
     f"flipped {flips}× in {len(sel_months)} months. Dine-in only "
     f"{dine.iloc[-1]:.1f}% in {mlabel(sel_months[-1])}.",
     "So-what: commission, ranking and delisting risk is concentrated. "
     "Grow dine-in/takeaway margin pool; negotiate from volume data."),
    ("2 · Leakage",
     f"Discounts cost {inr(disc_rs)} in the period",
     f"{disc_cur:.1f}% of gross on average. Monthly discount depth vs revenue "
     f"correlation r = {corr:.2f} — "
     + ("deeper discounts are not buying proportional revenue."
        if corr < 0.3 else "discounting and revenue move together; test elasticity before cutting."),
     "So-what: cap blanket offers, shift to targeted/basket-threshold promos, "
     "measure incrementality per outlet."),
    ("3 · Leakage",
     f"Cancellations climbed {canc_first:.1f}% → {canc_last:.1f}%",
     f"Worst channel {worst_ch['channel']} at {worst_ch['canc']:.1f}%; "
     f"worst outlet {worst_out_canc['outlet']} at {worst_out_canc['canc']:.1f}% "
     f"vs best {best_out_canc['outlet']} {best_out_canc['canc']:.1f}%.",
     "So-what: audit prep-time promises &amp; stock-outs at the worst outlet "
     "first — every point recovered is pure margin."),
    ("4 · Concentration",
     f"{top_outlet.index[0]} share {top_first:.1f}% → {top_last:.1f}%",
     f"It runs AOV ₹{out_agg.loc[out_agg['outlet'] == top_outlet.index[0], 'aov'].iloc[0]:,.0f} "
     f"vs network ₹{total_aov:,.0f} — a volume engine, not a basket engine.",
     "So-what: protect its throughput (prep capacity, dispatch), but grow "
     "the tail outlets to de-risk the network."),
    ("5 · Growth quality",
     (f"Revenue {rev_growth_halves:+.1f}% ({cmp_label})"
      if rev_growth_halves is not None else "Growth decomposition"),
     (f"Orders {ord_growth_halves:+.1f}%, AOV {aov_growth_halves:+.1f}% — "
      + ("volume-led growth; basket is not compounding."
         if abs(ord_growth_halves or 0) > abs(aov_growth_halves or 0)
         else "basket-led growth; volume is the constraint.")
      if ord_growth_halves is not None else "Select 2+ months."),
     "So-what: bundle/combo architecture and minimum-basket offers attack "
     "the AOV side without more traffic cost."),
    ("6 · Momentum",
     f"Best month {mlabel(best_mom_m)} ({mom.max():+.1f}% MoM)",
     f"Worst {mlabel(worst_mom_m)} ({mom.min():+.1f}% MoM). Peak revenue "
     f"{inr(peak['revenue_inr'])} in {mlabel(peak['month'])}; AOV moved "
     f"₹{aov_first:,.0f} → ₹{aov_last:,.0f} across the period.",
     "So-what: replicate peak-month drivers (offers? weather? events?) "
     "deliberately instead of treating them as luck."),
    ("7 · Demand shape",
     f"{peak_hours:.1f}% of orders land 7–11 PM",
     f"Sunday index {wd.loc[wd['day'] == 'Sunday', 'index'].iloc[0]:.0f} vs "
     f"Wednesday {wd.loc[wd['day'] == 'Wednesday', 'index'].iloc[0]:.0f}. "
     f"Late-night (12–3 AM) still contributes "
     f"{wh[wh['hour'].between(0, 3)]['orders'].sum() / wh['orders'].sum() * 100:.1f}%.",
     "So-what: roster &amp; prep to the heatmap, not to flat shifts — "
     "weekend evenings are where service breaks first."),
    ("8 · Payments",
     f"Online = {online.iloc[-1]:.1f}% of revenue",
     f"Moved {online.iloc[0]:.1f}% → {online.iloc[-1]:.1f}% across the period; "
     f"cash is marginal. Settlement timing, not cash handling, is the "
     f"working-capital lever.",
     "So-what: reconcile aggregator settlements weekly against these "
     "aggregates; leakage hides in payout deductions."),
]
for row_start in (0, 4):
    cols = st.columns(4)
    for col, (tag, head, proof, action) in zip(cols, ranked[row_start:row_start + 4]):
        col.markdown(
            f'<div class="insight insight-tall">'
            f'<div class="tag">{tag}</div><div class="head">{head}</div>'
            f'<div class="proof">{proof}<br><b style="color:#0B1F4A">{action}</b></div></div>',
            unsafe_allow_html=True)
    st.markdown('<div style="height:12px"></div>', unsafe_allow_html=True)

# monthly scorecard + definitions
left, right = st.columns([7, 5])
with left:
    box = card("Monthly scorecard", "Network level · MoM pills · leakage columns included")
    rows = ""
    prev_rev = None
    for _, r in f_mon.iterrows():
        mom_v = pct_delta(r["revenue_inr"], prev_rev) if prev_rev else None
        prev_rev = r["revenue_inr"]
        pill = ("<span class='pill grey'>—</span>" if mom_v is None else
                f"<span class='pill {'green' if mom_v >= 0 else 'red'}'>{mom_v:+.1f}%</span>")
        rows += (f"<tr><td>{mlabel(r['month'])}</td><td>{inr(r['revenue_inr'])}</td>"
                 f"<td>{pill}</td><td>{num(r['orders'])}</td>"
                 f"<td>₹{r['avg_order_value_inr']:,.0f}</td>"
                 f"<td>{r['discount_pct_of_gross']:.1f}%</td>"
                 f"<td>{r['cancellation_rate_pct']:.2f}%</td></tr>")
    box.markdown(
        "<table class='bi'><tr><th>Month</th><th>Revenue</th><th>MoM</th>"
        "<th>Orders</th><th>AOV</th><th>Discount</th><th>Cancelled</th></tr>"
        + rows + "</table>", unsafe_allow_html=True)
with right:
    box = card("Metric dictionary", "Definitions used across this dashboard")
    defs = [
        ("Revenue", "Successful-order total (incl. tax), ₹"),
        ("AOV", "Revenue ÷ successful orders"),
        ("Discount depth", "Discount ₹ ÷ gross (pre-discount) ₹"),
        ("Cancellation rate", "Cancelled ÷ (successful + cancelled) orders"),
        ("Channel share", "Channel revenue ÷ network revenue, monthly"),
        ("Concentration", "Largest outlet revenue ÷ network revenue"),
        ("Demand index", "Weekday avg orders/day ÷ weekly mean × 100"),
        ("Delta", "Selected period vs prior equal period (or halves)"),
    ]
    rows = "".join(f"<tr><td>{k}</td><td style='text-align:left'>{v}</td></tr>"
                   for k, v in defs)
    box.markdown("<table class='bi'><tr><th style='text-align:left'>Metric</th>"
                 "<th style='text-align:left'>Definition</th></tr>" + rows + "</table>",
                 unsafe_allow_html=True)


# ---------------------------------------------------------------- forecast
section("Trend forecast — next quarter",
        "Linear trend on monthly actuals with residual-based confidence band. "
        "Six months of history: treat as directional planning, not a promise.")

def forecast(series, periods=3):
    x = np.arange(len(series), dtype=float)
    slope, intercept = np.polyfit(x, series, 1)
    fitted = intercept + slope * x
    resid_sd = float(np.std(series - fitted)) if len(series) > 2 else 0.0
    fx = np.arange(len(series), len(series) + periods, dtype=float)
    return fitted, intercept + slope * fx, resid_sd, slope


fc_months = []
y, m = int(ALL_MONTHS[-1][:4]), int(ALL_MONTHS[-1][5:7])
for _ in range(3):
    m += 1
    if m > 12:
        m, y = 1, y + 1
    fc_months.append(f"{y}-{m:02d}")

left, right = st.columns([3, 2])
with left:
    box = card("Revenue forecast — actual vs trend projection",
               "Band = ±1 residual standard deviation")
    rev_series = monthly.set_index("month")["revenue_inr"].reindex(ALL_MONTHS).values
    fitted, proj, sd, slope = forecast(rev_series)
    fig = go.Figure()
    fig.add_bar(x=[MONTH_LABEL[m] for m in ALL_MONTHS], y=rev_series / 1e5,
                name="Actual ₹L", marker_color=NAVY,
                hovertemplate="%{x}: ₹%{y:.1f} lakh<extra></extra>")
    fig.add_bar(x=[MONTH_LABEL[m] for m in fc_months], y=proj / 1e5,
                name="Forecast ₹L", marker_color=YELLOW,
                marker_pattern_shape="/",
                hovertemplate="%{x} forecast: ₹%{y:.1f} lakh<extra></extra>")
    fig.add_scatter(x=[MONTH_LABEL[m] for m in ALL_MONTHS + fc_months],
                    y=np.concatenate([fitted, proj]) / 1e5, name="Trend",
                    mode="lines", line=dict(color=TEAL, width=3, dash="dot"),
                    hovertemplate="Trend ₹%{y:.1f} lakh<extra></extra>")
    fig.add_scatter(x=[MONTH_LABEL[m] for m in fc_months],
                    y=(proj + sd) / 1e5, mode="lines", line=dict(width=0),
                    showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=[MONTH_LABEL[m] for m in fc_months],
                    y=(proj - sd) / 1e5, mode="lines", line=dict(width=0),
                    fill="tonexty", fillcolor="rgba(255,196,0,.18)",
                    name="±1σ band", hoverinfo="skip")
    fig.update_layout(yaxis=dict(title="₹ lakh"))
    box.plotly_chart(style_fig(fig, 360), width="stretch",
                     config={"displayModeBar": False})
with right:
    box = card("Forecast scorecard", "Projected month vs last actual")
    ord_series = monthly.set_index("month")["orders"].reindex(ALL_MONTHS).values
    aov_series = monthly.set_index("month")["avg_order_value_inr"].reindex(ALL_MONTHS).values
    _, proj_ord, _, slope_ord = forecast(ord_series)
    _, proj_aov, _, slope_aov = forecast(aov_series)
    rows = ""
    for i, fm in enumerate(fc_months):
        rows += (f"<tr><td>{mlabel(fm)}</td><td>{inr(proj[i])}</td>"
                 f"<td>{num(proj_ord[i])}</td><td>₹{proj_aov[i]:,.0f}</td></tr>")
    box.markdown(
        "<table class='bi'><tr><th>Month</th><th>Revenue</th><th>Orders</th>"
        "<th>AOV</th></tr>" + rows + "</table>"
        f'<div style="font-size:12.5px;color:#52637D;padding:10px 6px 8px 6px">'
        f"Trend slope: <b style='color:#0B1F4A'>{inr(slope)}/month</b> revenue, "
        f"<b style='color:#0B1F4A'>{slope_ord:+,.0f} orders/month</b>, "
        f"AOV <b style='color:#0B1F4A'>₹{slope_aov:+.0f}/month</b>. "
        f"Next-quarter revenue projection: "
        f"<b style='color:#0B1F4A'>{inr(proj.sum())}</b> "
        f"(±{inr(sd)} monthly band).</div>",
        unsafe_allow_html=True)

# ---------------------------------------------------------------- channel scorecard
section("Channel scorecard",
        "Every channel on one page — share, basket, leakage and momentum.")
box = card("Channel performance", "Ranked by revenue · momentum = second half vs first half")
half = len(ALL_MONTHS) // 2
rows = ""
chan_total = channel_m[channel_m["month"].isin(sel_months)]["revenue_inr"].sum()
for ch in ALL_CHANNELS:
    g = channel_m[(channel_m["channel"] == ch)
                  & channel_m["month"].isin(sel_months)]
    if not len(g):
        continue
    rev, orders = g["revenue_inr"].sum(), g["orders"].sum()
    share = rev / chan_total * 100
    aov = rev / orders if orders else 0
    canc = g["cancelled_orders"].sum() / (orders + g["cancelled_orders"].sum()) * 100
    disc = wavg(g, "discount_pct_of_gross")
    g1 = g[g["month"].isin(ALL_MONTHS[:half])]["revenue_inr"].sum()
    g2 = g[g["month"].isin(ALL_MONTHS[half:])]["revenue_inr"].sum()
    mom_ch = pct_delta(g2, g1)
    share_first = g[g["month"] == sel_months[0]]["revenue_share_pct"]
    share_last = g[g["month"] == sel_months[-1]]["revenue_share_pct"]
    share_delta = ((share_last.iloc[0] if len(share_last) else 0)
                   - (share_first.iloc[0] if len(share_first) else 0))
    canc_pill = "red" if canc >= 5 else ("amber" if canc >= 2.5 else "green")
    disc_pill = "red" if disc >= 18 else ("amber" if disc >= 10 else "green")
    mom_pill = ("grey" if mom_ch is None else
                "green" if mom_ch >= 0 else "red")
    rows += (f"<tr><td>{ch}</td><td>{inr(rev)}</td><td>{share:.1f}%</td>"
             f"<td>{share_delta:+.1f} pp</td><td>{num(orders)}</td>"
             f"<td>₹{aov:,.0f}</td>"
             f"<td><span class='pill {canc_pill}'>{canc:.1f}%</span></td>"
             f"<td><span class='pill {disc_pill}'>{disc:.1f}%</span></td>"
             f"<td><span class='pill {mom_pill}'>"
             f"{mom_ch:+.1f}%</span></td></tr>" if mom_ch is not None else
             f"<tr><td>{ch}</td><td>{inr(rev)}</td><td>{share:.1f}%</td>"
             f"<td>{share_delta:+.1f} pp</td><td>{num(orders)}</td>"
             f"<td>₹{aov:,.0f}</td>"
             f"<td><span class='pill {canc_pill}'>{canc:.1f}%</span></td>"
             f"<td><span class='pill {disc_pill}'>{disc:.1f}%</span></td>"
             f"<td><span class='pill grey'>new</span></td></tr>")
box.markdown(
    "<table class='bi'><tr><th>Channel</th><th>Revenue</th><th>Share</th>"
    "<th>Share Δ</th><th>Orders</th><th>AOV</th><th>Cancellation</th>"
    "<th>Discount</th><th>Momentum</th></tr>" + rows + "</table>",
    unsafe_allow_html=True)

st.markdown(
    '<div class="foot">Built by <b>Mohammed Sami</b> · Python · pandas · '
    'Plotly · Streamlit · openpyxl · Excel tracker export in repo</div>',
    unsafe_allow_html=True)
