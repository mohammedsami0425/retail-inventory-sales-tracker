"""Command-line entry point.

Usage:
    python -m retail_tracker.cli kpis
    python -m retail_tracker.cli excel --out retail_tracker.xlsx
    python -m retail_tracker.cli aggregates --raw data/raw --out data/anonymised
"""
from __future__ import annotations

import argparse
import glob
import json
import os

import pandas as pd

from .real_data import (assert_no_identifiers, build_aggregates,
                        load_exports, write_excel_aggregates)

AGG_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "anonymised")


def _load_committed() -> dict[str, pd.DataFrame]:
    return {os.path.splitext(os.path.basename(p))[0]: pd.read_csv(p)
            for p in sorted(glob.glob(os.path.join(AGG_DIR, "*.csv")))}


def main() -> None:
    parser = argparse.ArgumentParser(description="Retail Sales Analytics Tracker")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("kpis", help="print headline KPIs as JSON")
    xl = sub.add_parser("excel", help="export formatted Excel tracker")
    xl.add_argument("--out", default="retail_tracker.xlsx")
    agg = sub.add_parser("aggregates", help="rebuild aggregates from raw exports")
    agg.add_argument("--raw", default="data/raw")
    agg.add_argument("--out", default="data/anonymised")
    args = parser.parse_args()

    if args.command == "aggregates":
        df = load_exports(args.raw)
        aggregates = build_aggregates(df)
        assert_no_identifiers(aggregates)
        os.makedirs(args.out, exist_ok=True)
        for name, frame in aggregates.items():
            frame.to_csv(os.path.join(args.out, f"{name}.csv"), index=False)
            print(f"{name}: {len(frame)} rows")
        return

    aggregates = _load_committed()
    if args.command == "excel":
        print(f"Excel tracker written to {write_excel_aggregates(aggregates, args.out)}")
    elif args.command == "kpis":
        monthly = aggregates["monthly"]
        revenue = float(monthly["revenue_inr"].sum())
        orders = int(monthly["orders"].sum())
        print(json.dumps({
            "period": f"{monthly['month'].min()} to {monthly['month'].max()}",
            "revenue_inr": round(revenue, 2),
            "orders": orders,
            "avg_order_value_inr": round(revenue / orders, 2),
            "discount_pct_of_gross": round(
                float(monthly["discount_inr"].sum()
                      / monthly["gross_inr"].sum() * 100), 2),
            "cancellation_rate_pct": round(float(
                (monthly["cancellation_rate_pct"] * monthly["orders"]).sum()
                / orders), 2),
            "outlets": int(aggregates["outlet_monthly"]["outlet"].nunique()),
        }, indent=2))


if __name__ == "__main__":
    main()
