import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from retail_tracker.real_data import (PERSONAL_COLUMNS, assert_no_identifiers,
                                      build_aggregates, load_exports)

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")


def _fake_export(tmp_path):
    rows = []
    for i in range(1200):
        rows.append({
            "restaurant_name": "Secret Brand - Testville", "invoice_no": i,
            "gst_no": "00XXXXX0000X1Z5", "date": "2026-01-15 20:00:00",
            "kot_no": i, "payment_type": "Online", "payment_description": "",
            "order_type": "Delivery(Parcel)", "status": "Success",
            "sub_order_type": "Secret Brand - AggregatorX", "area": "Somewhere",
            "virtual_brand_name": "Secret Brand", "assign_to": "Staff",
            "group_name": "", "customer_phone": f"98765{i % 50:05d}",
            "customer_name": "A Customer", "customer_address": "1 Street",
            "customer_locality": "Locality", "persons": 2,
            "order_cancel_reason": "", "my_amount": 500, "total_tax": 25,
            "discount": 50, "delivery_charge": 0, "container_charge": 0,
            "service_charge": 0, "additional_charge": 0, "waived_off": 0,
            "round_off": 0, "total": 475,
        })
    pd.DataFrame(rows).to_csv(tmp_path / "export.csv", index=False)
    return str(tmp_path)


def test_loader_drops_personal_and_identifying_columns(tmp_path):
    df = load_exports(_fake_export(tmp_path))
    assert not (set(df.columns) & PERSONAL_COLUMNS)
    assert df["outlet"].unique().tolist() == ["Testville"]
    text = df.to_csv(index=False)
    for secret in ["Secret", "98765", "A Customer", "GST", "Somewhere"]:
        assert secret not in text
    # Locality survives for area analytics; brand prefix does not.
    assert df["area"].unique().tolist() == ["Testville"]


def test_aggregates_are_aggregate_only(tmp_path):
    df = load_exports(_fake_export(tmp_path))
    aggs = build_aggregates(df)
    assert_no_identifiers(aggs)
    assert aggs["monthly"].iloc[0]["orders"] == 1200
    assert aggs["monthly"].iloc[0]["revenue_inr"] == 1200 * 475
    assert aggs["area_monthly"].iloc[0]["area"] == "Testville"
    assert aggs["area_monthly"].iloc[0]["orders"] == 1200
    assert aggs["area_channel_monthly"]["orders"].sum() == 1200
    assert aggs["area_weekday_monthly"]["orders"].sum() == 1200
    assert aggs["customer_summary"].iloc[0]["unique_customers"] == 50
    assert aggs["customer_frequency"]["customers"].sum() == 50
    for frame in aggs.values():
        assert "customer_key" not in frame.columns


@pytest.mark.skipif(not os.path.isdir(RAW), reason="raw exports are private")
def test_real_aggregates_present():
    base = os.path.join(os.path.dirname(__file__), "..", "data", "anonymised")
    monthly = pd.read_csv(os.path.join(base, "monthly.csv"))
    assert len(monthly) >= 6 and monthly["orders"].sum() > 100_000
