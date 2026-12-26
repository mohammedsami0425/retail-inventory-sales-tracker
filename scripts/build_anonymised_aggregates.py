"""Build publishable anonymised aggregates from private raw exports.

Usage:
    PYTHONPATH=src python scripts/build_anonymised_aggregates.py \
        --raw data/raw --out data/anonymised

Raw exports stay in the gitignored raw directory; only the aggregate
CSVs written here are committed.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from retail_tracker.real_data import (assert_no_identifiers,
                                      build_aggregates, load_exports)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--out", default="data/anonymised")
    args = ap.parse_args()

    df = load_exports(args.raw)
    aggregates = build_aggregates(df)
    assert_no_identifiers(aggregates)
    os.makedirs(args.out, exist_ok=True)
    for name, frame in aggregates.items():
        path = os.path.join(args.out, f"{name}.csv")
        frame.to_csv(path, index=False)
        print(f"{path}: {len(frame)} rows")
    print(f"Orders analysed: {len(df):,} "
          f"({df['date'].min():%Y-%m-%d} to {df['date'].max():%Y-%m-%d}), "
          f"outlets: {df['outlet'].nunique()}")


if __name__ == "__main__":
    main()
