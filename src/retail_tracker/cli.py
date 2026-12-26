"""Command-line entry point.

Usage:
    python -m retail_tracker.cli generate --out data/generated
    python -m retail_tracker.cli excel --out retail_tracker.xlsx
    python -m retail_tracker.cli kpis
"""
from __future__ import annotations

import argparse
import json

from . import analytics
from .data_generator import generate_dataset, write_dataset
from .excel_export import export_excel


def main() -> None:
    parser = argparse.ArgumentParser(description="Retail inventory & sales tracker (synthetic data)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--stores", type=int, default=12)
    parser.add_argument("--days", type=int, default=365)
    sub = parser.add_subparsers(dest="command", required=True)
    gen = sub.add_parser("generate", help="write synthetic CSVs")
    gen.add_argument("--out", default="data/generated")
    xl = sub.add_parser("excel", help="export formatted Excel tracker")
    xl.add_argument("--out", default="retail_tracker.xlsx")
    sub.add_parser("kpis", help="print headline KPIs as JSON")
    args = parser.parse_args()

    ds = generate_dataset(seed=args.seed, n_stores=args.stores, days=args.days)
    if args.command == "generate":
        paths = write_dataset(ds, args.out)
        for name, path in paths.items():
            print(f"{name}: {path} ({len(ds.as_dict()[name]):,} rows)")
    elif args.command == "excel":
        print(f"Excel tracker written to {export_excel(ds, args.out)}")
    elif args.command == "kpis":
        print(json.dumps(analytics.kpi_summary(ds.daily_sales, ds.inventory_daily), indent=2))


if __name__ == "__main__":
    main()
