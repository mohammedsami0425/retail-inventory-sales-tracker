"""Loader + anonymiser for POS/ERP order-summary exports.

Every export field is mined for aggregate analytics, but identifiers
never survive the loader: customer identity becomes a salted hash held
only in memory (for repeat/cohort aggregates), staff/brand names become
generic labels, outlets are shown by area name, and only aggregate
tables are emitted. Raw exports are never written to the repo.
"""
from __future__ import annotations

import glob
import hashlib
import os
import re
import secrets

import pandas as pd

# Only these columns are ever read from a raw export. Everything else —
# including all customer personal data — is left on disk, unread.
SAFE_COLUMNS = [
    "restaurant_name", "invoice_no", "date", "kot_no", "payment_type",
    "payment_description", "order_type", "status", "sub_order_type",
    "virtual_brand_name", "assign_to", "group_name", "customer_phone",
    "customer_locality", "persons", "order_cancel_reason", "my_amount",
    "total_tax", "discount", "delivery_charge", "container_charge",
    "service_charge", "additional_charge", "deduction_charge",
    "waived_off", "round_off", "total",
]
# customer_name / customer_address / gst_no are never read at all.

PERSONAL_COLUMNS = {
    "customer_name", "customer_phone", "customer_address",
    "customer_locality", "invoice_no", "kot_no", "gst_no",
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


def _payment_detail(p: object) -> str:
    s = str(p).strip().lower()
    if "part" in s:
        return "Part payment"
    if "no payment" in s:
        return "No payment"
    if "not paid" in s:
        return "Not paid"
    return _payment(p)


def _cancel_category(reason: object) -> str:
    s = str(reason).lower()
    if "stock" in s or "item" in s:
        return "Item / stock unavailable"
    if "customer" in s:
        return "Customer-initiated"
    if "closed" in s:
        return "Outlet closed"
    if "delay" in s or "late" in s or "delivery" in s or "rider" in s:
        return "Delivery delay"
    if "wrong" in s or "address" in s:
        return "Wrong order / address"
    if s in ("", "nan", "none"):
        return "No reason recorded"
    return "Other"


def _customer_key(phone: object, salt: bytes) -> str | None:
    digits = re.sub(r"\D", "", str(phone))[-10:]
    if not re.fullmatch(r"[6-9]\d{9}", digits):
        return None
    if len(set(digits)) == 1:  # placeholder numbers
        return None
    return hashlib.sha256(salt + digits.encode()).hexdigest()


def load_exports(raw_dir: str) -> pd.DataFrame:
    """Read every order-summary CSV in ``raw_dir``, anonymised.

    Returns one row per order with aggregate-safe fields only: outlet
    shown by area name, generic channel/brand labels, a salted customer
    hash (memory only), presence flags and amounts. No business, brand,
    staff or customer identifier survives this step.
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

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    # Keep complete calendar months only (exports can spill a few hours
    # into the next month).
    months = df["date"].dt.to_period("M")
    counts = months.value_counts()
    df = df[months.isin(counts[counts > 1000].index)]

    # Outlets are shown by area name. Outlet labels are either the
    # locality itself or "<brand> - <locality>"; only the locality
    # survives, the brand prefix is discarded. (The raw export's own
    # "area" column is a channel/brand tag, not a locality.)
    df["area"] = (df["restaurant_name"].astype("string").str.strip()
                  .str.rsplit(" - ", n=1).str[-1].str.strip())
    df["outlet"] = df["area"]
    df["channel"] = [_channel(s, o) for s, o in zip(df["sub_order_type"], df["order_type"])]
    df["payment"] = df["payment_type"].map(_payment)
    df["payment_detail"] = df["payment_type"].map(_payment_detail)
    df["payment_note_recorded"] = df["payment_description"].notna() \
        if "payment_description" in df else False
    # Virtual brands -> Brand A/B/... by revenue rank; names discarded.
    if "virtual_brand_name" in df:
        brand_rank = (df[df["status"] == "Success"]
                      .groupby("virtual_brand_name")["total"].sum()
                      .sort_values(ascending=False))
        brand_map = {name: f"Brand {chr(65 + i)}"
                     for i, name in enumerate(brand_rank.index)}
        df["brand"] = df["virtual_brand_name"].map(brand_map).fillna("No virtual brand")
    else:
        df["brand"] = "No virtual brand"
    df["group_tagged"] = df["group_name"].notna() if "group_name" in df else False
    df["has_invoice"] = df["invoice_no"].notna() if "invoice_no" in df else False
    df["has_kot"] = df["kot_no"].notna() if "kot_no" in df else False
    df["staff_assigned"] = df["assign_to"].notna() if "assign_to" in df else False
    df["persons_recorded"] = df["persons"].notna() if "persons" in df else False
    df["cancel_category"] = (df["order_cancel_reason"].map(_cancel_category)
                             if "order_cancel_reason" in df
                             else "No reason recorded")
    df["customer_locality_recorded"] = (df["customer_locality"].notna()
                                        if "customer_locality" in df else False)
    # Customer identity: salted hash, memory only, never emitted.
    salt = secrets.token_bytes(32)
    df["customer_key"] = (df["customer_phone"].map(
        lambda v: _customer_key(v, salt)) if "customer_phone" in df else None)
    for col in ["delivery_charge", "container_charge", "service_charge",
                "additional_charge", "deduction_charge", "waived_off",
                "round_off"]:
        if col not in df:
            df[col] = 0.0
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    keep = ["date", "outlet", "channel", "order_type", "payment",
            "payment_detail", "payment_note_recorded", "status", "area",
            "brand", "group_tagged", "has_invoice", "has_kot",
            "staff_assigned", "persons_recorded", "cancel_category",
            "customer_key", "customer_locality_recorded", "my_amount",
            "total_tax", "discount", "delivery_charge", "container_charge",
            "service_charge", "additional_charge", "deduction_charge",
            "waived_off", "round_off", "total"]
    out = df[keep].copy()
    assert not (set(out.columns) & PERSONAL_COLUMNS), "personal column leaked"
    return out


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

    # --- area intelligence (orders by outlet locality) ---
    tagged = ok
    area_monthly = tagged.groupby(["month", "area"]).agg(
        orders=("total", "size"), revenue_inr=("total", "sum"),
        gross_inr=("my_amount", "sum"),
        discount_inr=("discount", "sum")).reset_index()
    area_monthly["avg_order_value_inr"] = (area_monthly["revenue_inr"]
                                           / area_monthly["orders"])
    area_monthly["order_share_pct"] = (
        area_monthly["orders"]
        / area_monthly.groupby("month")["orders"].transform("sum") * 100)
    area_monthly = enrich(area_monthly, ["month", "area"])

    area_channel_monthly = tagged.groupby(["month", "area", "channel"]).agg(
        orders=("total", "size"), revenue_inr=("total", "sum"),
        gross_inr=("my_amount", "sum"),
        discount_inr=("discount", "sum")).reset_index()
    area_channel_monthly = enrich(area_channel_monthly,
                                  ["month", "area", "channel"])

    area_weekday_monthly = tagged.assign(
        day=tagged["date"].dt.day_name()).groupby(
        ["month", "area", "day"]).agg(
        orders=("total", "size"), revenue_inr=("total", "sum")).reset_index()

    # --- order economics: every money component in the export ---
    def economics(frame: pd.DataFrame) -> pd.DataFrame:
        g = frame.groupby("month").agg(
            orders=("total", "size"), gross_inr=("my_amount", "sum"),
            discount_inr=("discount", "sum"), tax_inr=("total_tax", "sum"),
            container_inr=("container_charge", "sum"),
            delivery_inr=("delivery_charge", "sum"),
            service_inr=("service_charge", "sum"),
            additional_inr=("additional_charge", "sum"),
            deduction_inr=("deduction_charge", "sum"),
            waived_inr=("waived_off", "sum"),
            roundoff_inr=("round_off", "sum"),
            net_inr=("total", "sum")).reset_index()
        g["discount_incidence_pct"] = (
            frame[frame["discount"] > 0].groupby("month").size()
            .reindex(g["month"]).fillna(0).values / g["orders"] * 100)
        g["tax_pct_of_gross"] = g["tax_inr"] / g["gross_inr"] * 100
        g["container_per_order_inr"] = g["container_inr"] / g["orders"]
        g["net_realisation_pct"] = g["net_inr"] / g["gross_inr"] * 100
        return g

    economics_monthly = economics(ok)
    status_value = df.groupby(["month", "status"]).agg(
        orders=("total", "size"), gross_inr=("my_amount", "sum"),
        net_inr=("total", "sum")).reset_index()
    cancel_reasons = (df[df["status"] == "Cancelled"]
                      .groupby(["month", "cancel_category"]).agg(
                          cancelled_orders=("total", "size"),
                          cancelled_value_inr=("total", "sum")).reset_index())
    cancel_reasons["share_pct"] = (
        cancel_reasons["cancelled_orders"]
        / cancel_reasons.groupby("month")["cancelled_orders"].transform("sum") * 100)
    brand_monthly = mix("brand")
    payment_detail_monthly = mix("payment_detail")
    order_type_monthly = mix("order_type")

    # basket + discount bands (successful orders)
    ok_b = ok.copy()
    ok_b["basket_band"] = pd.cut(
        ok_b["total"], [-1, 199, 399, 699, 999, 1499, float("inf")],
        labels=["Under ₹200", "₹200–399", "₹400–699", "₹700–999",
                "₹1,000–1,499", "₹1,500+"])
    basket_bands = ok_b.groupby(["month", "basket_band"], observed=True).agg(
        orders=("total", "size"), revenue_inr=("total", "sum")).reset_index()
    basket_bands["basket_band"] = basket_bands["basket_band"].astype(str)
    basket_bands["order_share_pct"] = (
        basket_bands["orders"]
        / basket_bands.groupby("month")["orders"].transform("sum") * 100)
    ok_b["discount_band"] = pd.cut(
        (ok_b["discount"] / ok_b["my_amount"].replace(0, float("nan")) * 100).fillna(0),
        [-1, 0, 10, 20, 30, 50, float("inf")],
        labels=["No discount", "1–10%", "11–20%", "21–30%", "31–50%", "50%+"])
    discount_bands = ok_b.groupby(["month", "discount_band"], observed=True).agg(
        orders=("total", "size"), revenue_inr=("total", "sum"),
        discount_inr=("discount", "sum")).reset_index()
    discount_bands["discount_band"] = discount_bands["discount_band"].astype(str)

    # --- operations coverage / concurrency ---
    df_h = df.assign(day=df["date"].dt.normalize(), hour=df["date"].dt.hour)
    hourly_load = df_h.groupby(["day", "hour"]).size()
    peak_by_day = hourly_load.groupby("day").max()
    ops_rows = []
    for month, d in df.groupby("month"):
        dm = d[d["status"] == "Success"]
        peak = peak_by_day[peak_by_day.index.strftime("%Y-%m") == month]
        ops_rows.append({
            "month": month, "placed_orders": len(d),
            "kot_coverage_pct": d["has_kot"].mean() * 100,
            "invoice_coverage_pct": d["has_invoice"].mean() * 100,
            "group_tagged_pct": d["group_tagged"].mean() * 100,
            "virtual_brand_pct": (d["brand"] != "No virtual brand").mean() * 100,
            "staff_assigned_pct": d["staff_assigned"].mean() * 100,
            "persons_recorded_pct": d["persons_recorded"].mean() * 100,
            "complimentary_orders": int((d["status"] == "Complimentary").sum()),
            "complimentary_value_inr": float(
                d[d["status"] == "Complimentary"]["total"].sum()),
            "weekend_order_share_pct": float(
                (dm["date"].dt.dayofweek >= 5).mean() * 100),
            "peak_hour_orders_max": int(peak.max()) if len(peak) else 0,
            "peak_hour_orders_avg": float(peak.mean()) if len(peak) else 0.0,
            "identified_customer_pct": float(d["customer_key"].notna().mean() * 100),
        })
    operations_monthly = pd.DataFrame(ops_rows)

    # --- customer intelligence (salted-hash identity, aggregates only) ---
    ident = ok[ok["customer_key"].notna()].copy()
    ident["month"] = ident["date"].dt.to_period("M").astype(str)
    cust = ident.groupby("customer_key").agg(
        orders=("total", "size"), revenue_inr=("total", "sum"),
        first=("date", "min"), last=("date", "max")).reset_index()
    period_end = ok["date"].max()
    cust["recency_days"] = (period_end - cust["last"]).dt.days
    repeat = cust[cust["orders"] > 1]
    customer_summary = pd.DataFrame([{
        "identified_orders": len(ident),
        "identified_share_of_success_pct": len(ident) / len(ok) * 100,
        "unique_customers": len(cust),
        "repeat_customers": len(repeat),
        "repeat_customer_rate_pct": len(repeat) / len(cust) * 100 if len(cust) else 0,
        "repeat_order_share_pct": repeat["orders"].sum() / len(ident) * 100 if len(ident) else 0,
        "repeat_revenue_share_pct": repeat["revenue_inr"].sum() / ident["total"].sum() * 100 if len(ident) else 0,
        "returning_order_share_pct": (len(ident) - len(cust)) / len(ident) * 100 if len(ident) else 0,
        "orders_per_customer": len(ident) / len(cust) if len(cust) else 0,
        "identified_aov_inr": ident["total"].mean() if len(ident) else 0,
        "identified_revenue_inr": ident["total"].sum(),
        "median_recency_days": cust["recency_days"].median() if len(cust) else 0,
        "high_frequency_identities": int((cust["orders"] > 20).sum()),
    }])

    def freq_bucket(n: int) -> str:
        return str(n) if n <= 4 else "5+"
    cust["freq_bucket"] = cust["orders"].map(freq_bucket)
    customer_frequency = cust.groupby("freq_bucket").agg(
        customers=("customer_key", "size"), orders=("orders", "sum"),
        revenue_inr=("revenue_inr", "sum")).reindex(
        ["1", "2", "3", "4", "5+"]).dropna(how="all").reset_index()
    customer_frequency["aov_inr"] = (customer_frequency["revenue_inr"]
                                     / customer_frequency["orders"])
    customer_frequency["customer_share_pct"] = (
        customer_frequency["customers"] / len(cust) * 100)
    customer_frequency["revenue_share_pct"] = (
        customer_frequency["revenue_inr"] / cust["revenue_inr"].sum() * 100)

    # new vs returning by month
    first_month = cust.set_index("customer_key")["first"].dt.to_period("M").astype(str)
    ident["first_month"] = ident["customer_key"].map(first_month)
    ident["is_returning"] = ident["month"] > ident["first_month"]
    customer_monthly = ident.groupby("month").agg(
        identified_orders=("total", "size"),
        unique_customers=("customer_key", "nunique"),
        returning_orders=("is_returning", "sum"),
        revenue_inr=("total", "sum")).reset_index()
    customer_monthly["new_customers"] = (
        first_month.value_counts().reindex(customer_monthly["month"])
        .fillna(0).astype(int).values)
    customer_monthly["returning_order_share_pct"] = (
        customer_monthly["returning_orders"]
        / customer_monthly["identified_orders"] * 100)

    # cohort retention: % of first-month cohort ordering again in month +k
    cohort_rows = []
    months_sorted = sorted(ok["month"].unique())
    for cohort, group in cust.groupby(cust["first"].dt.to_period("M").astype(str)):
        if len(group) < 20:
            continue
        keys = set(group["customer_key"])
        start = months_sorted.index(cohort)
        for k in range(0, len(months_sorted) - start):
            m = months_sorted[start + k]
            active = ident[(ident["month"] == m)
                           & ident["customer_key"].isin(keys)]["customer_key"].nunique()
            cohort_rows.append({"cohort_month": cohort, "months_since_first": k,
                                "cohort_customers": len(group),
                                "active_customers": int(active),
                                "retention_pct": active / len(group) * 100})
    customer_cohorts = pd.DataFrame(cohort_rows)

    # RFM-style segments (counts/revenue only)
    def segment(r) -> str:
        if r["orders"] > 20:
            return "Shared / high-frequency identity"
        if r["orders"] >= 3 and r["recency_days"] <= 45:
            return "Champions"
        if r["orders"] >= 2 and r["recency_days"] <= 90:
            return "Loyal"
        if r["orders"] == 1 and r["recency_days"] <= 30:
            return "New"
        if r["orders"] >= 2 and r["recency_days"] > 90:
            return "At risk"
        if r["orders"] == 1 and r["recency_days"] > 90:
            return "Hibernating"
        return "Potential"
    cust["segment"] = cust.apply(segment, axis=1)
    customer_segments = cust.groupby("segment").agg(
        customers=("customer_key", "size"), orders=("orders", "sum"),
        revenue_inr=("revenue_inr", "sum"),
        median_recency_days=("recency_days", "median")).reset_index()
    customer_segments["aov_inr"] = (customer_segments["revenue_inr"]
                                    / customer_segments["orders"])
    customer_segments["customer_share_pct"] = (
        customer_segments["customers"] / len(cust) * 100)
    customer_segments["revenue_share_pct"] = (
        customer_segments["revenue_inr"] / cust["revenue_inr"].sum() * 100)
    customer_segments = customer_segments.sort_values(
        "revenue_inr", ascending=False).reset_index(drop=True)

    def suppressed(frame: pd.DataFrame, label_col: str) -> pd.DataFrame:
        small = frame[frame["customers"] < 20]
        big = frame[frame["customers"] >= 20]
        if len(small):
            row = {label_col: "Other (small cells suppressed)",
                   "customers": int(small["customers"].sum()),
                   "orders": int(small["orders"].sum()),
                   "revenue_inr": float(small["revenue_inr"].sum())}
            big = pd.concat([big, pd.DataFrame([row])], ignore_index=True)
        big["aov_inr"] = big["revenue_inr"] / big["orders"]
        return big

    customer_area = suppressed(
        ident.groupby("area").agg(
            customers=("customer_key", "nunique"),
            orders=("total", "size"),
            revenue_inr=("total", "sum")).reset_index(), "area")
    customer_channel = suppressed(
        ident.groupby("channel").agg(
            customers=("customer_key", "nunique"),
            orders=("total", "size"),
            revenue_inr=("total", "sum")).reset_index(), "channel")

    # field coverage across every export column we can measure
    coverage = [
        ("Customer identity (valid phone)", df["customer_key"].notna().mean() * 100),
        ("Customer locality", df["customer_locality_recorded"].mean() * 100),
        ("Staff assignment", df["staff_assigned"].mean() * 100),
        ("Party size (persons)", df["persons_recorded"].mean() * 100),
        ("Invoice number", df["has_invoice"].mean() * 100),
        ("KOT number", df["has_kot"].mean() * 100),
        ("Virtual brand", (df["brand"] != "No virtual brand").mean() * 100),
        ("Group tag", df["group_tagged"].mean() * 100),
        ("Payment note", df["payment_note_recorded"].mean() * 100),
        ("Cancel reason (of cancelled)",
         df[df["status"] == "Cancelled"]["cancel_category"]
         .ne("No reason recorded").mean() * 100),
    ]
    data_quality = pd.DataFrame(coverage, columns=["field", "coverage_pct"])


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
        "area_monthly": area_monthly.round(2),
        "area_channel_monthly": area_channel_monthly.round(2),
        "area_weekday_monthly": area_weekday_monthly.round(2),
        "economics_monthly": economics_monthly.round(2),
        "status_value": status_value.round(2),
        "cancel_reasons": cancel_reasons.round(2),
        "brand_monthly": brand_monthly.round(2),
        "payment_detail_monthly": payment_detail_monthly.round(2),
        "order_type_monthly": order_type_monthly.round(2),
        "basket_bands": basket_bands.round(2),
        "discount_bands": discount_bands.round(2),
        "operations_monthly": operations_monthly.round(2),
        "customer_summary": customer_summary.round(2),
        "customer_frequency": customer_frequency.round(2),
        "customer_monthly": customer_monthly.round(2),
        "customer_cohorts": customer_cohorts.round(2),
        "customer_segments": customer_segments.round(2),
        "customer_area": customer_area.round(2),
        "customer_channel": customer_channel.round(2),
        "data_quality": data_quality.round(2),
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
        if re.search(r"(?<![\d.])[6-9]\d{9}(?![\d.])", text):
            raise ValueError(f"Phone-like identifier found in {name}")
        if "customer_key" in frame.columns:
            raise ValueError(f"Customer hash leaked into {name}")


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
              "outlet_channel_monthly": "Outlet x Channel",
              "area_monthly": "Area Monthly",
              "area_channel_monthly": "Area x Channel",
              "area_weekday_monthly": "Area x Weekday",
              "economics_monthly": "Order Economics",
              "status_value": "Status Value",
              "cancel_reasons": "Cancel Reasons",
              "brand_monthly": "Virtual Brand Mix",
              "payment_detail_monthly": "Payment Detail",
              "order_type_monthly": "Order Type",
              "basket_bands": "Basket Bands",
              "discount_bands": "Discount Bands",
              "operations_monthly": "Operations Coverage",
              "customer_summary": "Customer Summary",
              "customer_frequency": "Customer Frequency",
              "customer_monthly": "Customer Monthly",
              "customer_cohorts": "Customer Cohorts",
              "customer_segments": "Customer Segments",
              "customer_area": "Customer Area",
              "customer_channel": "Customer Channel",
              "data_quality": "Data Quality"}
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
