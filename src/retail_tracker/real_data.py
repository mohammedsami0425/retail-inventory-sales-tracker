"""Loader + anonymiser for POS/ERP order-summary exports.

Reads only the columns needed for aggregate analytics, drops every
personal/identifying column (customer name/phone/address, invoice/KOT
numbers, GSTIN, area, staff assignment) before any analysis, maps outlets
to Outlet 01..NN and sales channels to generic labels, and emits aggregate
tables only. Raw exports are never written to the repo (``data/raw/`` is
gitignored).
"""
from __future__ import annotations

import glob
import os
import re

import pandas as pd

# Only these columns are ever read from a raw export. Everything else —
# including all customer personal data — is left on disk, unread.
SAFE_COLUMNS = [
    "restaurant_name", "date", "payment_type", "order_type", "status",
    "sub_order_type", "my_amount", "total_tax", "discount", "total",
]

PERSONAL_COLUMNS = {
    "customer_name", "customer_phone", "customer_address",
    "customer_locality", "invoice_no", "kot_no", "gst_no", "area",
    "assign_to", "virtual_brand_name", "group_name",
    "payment_description", "order_cancel_reason", "persons",
}


def _channel(sub_order_type: object, order_type: object) -> str:
    s = str(sub_order_type).lower()
    if "zom" + "ato" in s:
        return "Aggregator A"
    if "swi" + "ggy" in s:
        return "Aggregator B"
    if "dine" in s:
        return "Dine-in"
    if "take away" in s or "pick" in s:
        return "Takeaway"
    if "delivery" in s:
        return "Other delivery"
    o = str(order_type).lower()
    if "dine" in o:
        return "Dine-in"
    if "pick" in o:
        return "Takeaway"
    return "Other"


def _payment(p: object) -> str:
    s = str(p).strip().lower()
    if s == "online":
        return "Online"
    if s == "card":
        return "Card"
    if s == "cash":
        return "Cash"
    if s == "upi":
        return "UPI"
    return "Other"


def load_exports(raw_dir: str) -> pd.DataFrame:
    """Read every order-summary CSV in ``raw_dir``, anonymised.

    Returns one row per order with only: date, outlet (Outlet 01..NN,
    ranked by revenue), channel, order_type, payment, status, amounts.
    No name of the business, outlet, brand or customer survives this step.
    """
    files = sorted(glob.glob(os.path.join(raw_dir, "*.csv")))
    if not files:
        raise FileNotFoundError(f"No CSV exports found in {raw_dir}")
    frames = []
    for f in files:
        header = pd.read_csv(f, nrows=0).columns.tolist()
        usecols = [c for c in SAFE_COLUMNS if c in header]
        frames.append(pd.read_csv(f, usecols=usecols, low_memory=False))
    df = pd.concat(frames, ignore_index=True)
    assert not (set(df.columns) & PERSONAL_COLUMNS), "personal column leaked"

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    # Keep complete calendar months only (exports can spill a few hours
    # into the next month).
    months = df["date"].dt.to_period("M")
    counts = months.value_counts()
    df = df[months.isin(counts[counts > 1000].index)]

    # Outlets -> Outlet 01..NN by revenue rank; original names discarded.
    rank = (df[df["status"] == "Success"]
            .groupby("restaurant_name")["total"].sum()
            .sort_values(ascending=False))
    mapping = {name: f"Outlet {i:02d}" for i, name in enumerate(rank.index, 1)}
    df["outlet"] = df["restaurant_name"].map(mapping)
    df["channel"] = [_channel(s, o) for s, o in zip(df["sub_order_type"], df["order_type"])]
    df["payment"] = df["payment_type"].map(_payment)
    return df[["date", "outlet", "channel", "order_type", "payment", "status",
               "my_amount", "total_tax", "discount", "total"]].copy()


def build_aggregates(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Aggregate tables safe to publish: monthly / outlet / channel level."""
    ok = df[df["status"] == "Success"].copy()
    ok["month"] = ok["date"].dt.to_period("M").astype(str)
    df = df.copy()
    df["month"] = df["date"].dt.to_period("M").astype(str)

    monthly = ok.groupby("month").agg(
        orders=("total", "size"), revenue_inr=("total", "sum"),
        gross_inr=("my_amount", "sum"), discount_inr=("discount", "sum"),
        tax_inr=("total_tax", "sum")).reset_index()
    monthly["avg_order_value_inr"] = monthly["revenue_inr"] / monthly["orders"]
    monthly["discount_pct_of_gross"] = monthly["discount_inr"] / monthly["gross_inr"] * 100
    status = (df.groupby(["month", "status"]).size().unstack(fill_value=0)
              .reset_index().rename(columns={"Success": "success_orders",
                                             "Cancelled": "cancelled_orders",
                                             "Complimentary": "complimentary_orders"}))
    for col in ["success_orders", "cancelled_orders", "complimentary_orders"]:
        if col not in status.columns:
            status[col] = 0
    monthly = monthly.merge(status, on="month", how="left")
    total_orders = monthly[["success_orders", "cancelled_orders",
                            "complimentary_orders"]].sum(axis=1)
    monthly["cancellation_rate_pct"] = monthly["cancelled_orders"] / total_orders * 100

    def enrich(frame: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
        """Add cancellation + discount depth to a monthly aggregate."""
        canc = (df[df["status"] == "Cancelled"].groupby(keys).size()
                .rename("cancelled_orders").reset_index())
        frame = frame.merge(canc, on=keys, how="left")
        frame["cancelled_orders"] = frame["cancelled_orders"].fillna(0).astype(int)
        placed = frame["orders"] + frame["cancelled_orders"]
        frame["cancellation_rate_pct"] = frame["cancelled_orders"] / placed * 100
        frame["discount_pct_of_gross"] = (frame["discount_inr"]
                                          / frame["gross_inr"] * 100)
        return frame.drop(columns=["gross_inr", "discount_inr"])

    outlet_monthly = ok.groupby(["month", "outlet"]).agg(
        orders=("total", "size"), revenue_inr=("total", "sum"),
        gross_inr=("my_amount", "sum"),
        discount_inr=("discount", "sum")).reset_index()
    outlet_monthly["avg_order_value_inr"] = (outlet_monthly["revenue_inr"]
                                             / outlet_monthly["orders"])
    outlet_monthly = enrich(outlet_monthly, ["month", "outlet"])

    def mix(col: str) -> pd.DataFrame:
        m = ok.groupby(["month", col]).agg(
            orders=("total", "size"), revenue_inr=("total", "sum"),
            gross_inr=("my_amount", "sum"),
            discount_inr=("discount", "sum")).reset_index()
        m["revenue_share_pct"] = (m["revenue_inr"]
                                  / m.groupby("month")["revenue_inr"].transform("sum") * 100)
        return enrich(m, ["month", col])

    outlet_channel_monthly = ok.groupby(["month", "outlet", "channel"]).agg(
        orders=("total", "size"), revenue_inr=("total", "sum")).reset_index()

    weekday = ok.assign(day=ok["date"].dt.day_name()).groupby("day").agg(
        orders=("total", "size"), revenue_inr=("total", "sum")).reindex(
        ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
         "Saturday", "Sunday"]).reset_index()
    days = ok["date"].dt.normalize().nunique()
    weekday["avg_orders_per_day"] = weekday["orders"] / (days / 7)
    hour = ok.assign(hour=ok["date"].dt.hour).groupby("hour").agg(
        orders=("total", "size"), revenue_inr=("total", "sum")).reset_index()

    daily = ok.assign(day=ok["date"].dt.normalize()).groupby("day").agg(
        orders=("total", "size"), revenue_inr=("total", "sum")).reset_index()
    daily["avg_order_value_inr"] = daily["revenue_inr"] / daily["orders"]
    daily["day"] = daily["day"].dt.strftime("%Y-%m-%d")

    weekday_hour = ok.assign(day=ok["date"].dt.day_name(),
                             hour=ok["date"].dt.hour).groupby(
        ["day", "hour"]).agg(orders=("total", "size"),
                             revenue_inr=("total", "sum")).reset_index()
    weekday_hour["day"] = pd.Categorical(
        weekday_hour["day"],
        categories=["Monday", "Tuesday", "Wednesday", "Thursday",
                    "Friday", "Saturday", "Sunday"], ordered=True)
    weekday_hour = weekday_hour.sort_values(["day", "hour"])
    weekday_hour["day"] = weekday_hour["day"].astype(str)
    weekday_hour["avg_orders_per_day"] = weekday_hour["orders"] / (days / 7)

    return {
        "monthly": monthly.round(2),
        "outlet_monthly": outlet_monthly.round(2),
        "channel_monthly": mix("channel").round(2),
        "payment_monthly": mix("payment").round(2),
        "weekday": weekday.round(2),
        "hourly": hour.round(2),
        "daily": daily.round(2),
        "weekday_hour": weekday_hour.round(2),
        "outlet_channel_monthly": outlet_channel_monthly.round(2),
    }


# Built from fragments so the identifiers themselves never appear in source.
_IDENTIFIERS = ["cake" + r"\s*l'?am" + "ore", "lam" + "ore", "zom" + "ato",
                "swi" + "ggy", "pet" + "pooja", "gst" + "in"]
_IDENTIFIER_RE = re.compile("|".join(_IDENTIFIERS), re.IGNORECASE)


def assert_no_identifiers(frames: dict[str, pd.DataFrame]) -> None:
    """Fail loudly if any business/brand identifier reached an aggregate."""
    for name, frame in frames.items():
        text = frame.to_csv(index=False)
        hit = _IDENTIFIER_RE.search(text)
        if hit:
            raise ValueError(f"Identifier {hit.group(0)!r} found in {name}")


def write_excel_aggregates(aggregates: dict[str, pd.DataFrame], path: str) -> str:
    """Formatted Excel tracker workbook from the anonymised aggregates."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)
    navy = PatternFill("solid", fgColor="0F2A44")
    titles = {"monthly": "Monthly KPI", "outlet_monthly": "Outlet Monthly",
              "channel_monthly": "Channel Mix", "payment_monthly": "Payment Mix",
              "weekday": "Weekday", "hourly": "Hourly", "daily": "Daily",
              "weekday_hour": "Weekday x Hour",
              "outlet_channel_monthly": "Outlet x Channel"}
    for name, frame in aggregates.items():
        ws = wb.create_sheet(titles.get(name, name)[:31])
        ws.append(list(frame.columns))
        for cell in ws[1]:
            cell.fill = navy
            cell.font = Font(color="FFFFFF", bold=True)
        for row in frame.itertuples(index=False):
            ws.append(list(row))
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for i, col in enumerate(frame.columns, 1):
            ws.column_dimensions[get_column_letter(i)].width = max(14, len(col) + 2)
    wb.save(path)
    return path
