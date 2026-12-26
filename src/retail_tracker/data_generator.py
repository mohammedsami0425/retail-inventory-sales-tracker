"""Seeded synthetic data generator.

Generates a realistic multi-store retail dataset: stores, SKUs, suppliers,
daily sales, daily inventory movements (receipts, sales, wastage, closing
stock, stockouts) and purchase orders.

Everything here is SYNTHETIC. Store names, SKUs, prices and volumes are
invented for demonstration and do not represent any real company.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

CATEGORIES = {
    # category: (perishable, shelf_life_days range, cost range INR, margin range, base demand range)
    "Fresh Produce": (True, (2, 6), (18, 90), (0.25, 0.45), (14, 42)),
    "Dairy & Eggs": (True, (4, 14), (22, 140), (0.18, 0.35), (12, 38)),
    "Bakery": (True, (2, 5), (25, 160), (0.35, 0.60), (8, 30)),
    "Ready Meals": (True, (2, 7), (60, 240), (0.30, 0.55), (6, 24)),
    "Beverages": (False, (60, 240), (20, 180), (0.25, 0.50), (10, 36)),
    "Dry Goods & Staples": (False, (120, 365), (35, 320), (0.15, 0.32), (7, 26)),
    "Frozen": (False, (45, 180), (70, 380), (0.22, 0.42), (5, 20)),
    "Snacks & Confectionery": (False, (60, 270), (10, 150), (0.30, 0.55), (12, 44)),
}

SKU_NAMES = {
    "Fresh Produce": ["Tomato 1kg", "Onion 1kg", "Banana Dozen", "Potato 1kg",
                      "Coriander Bunch", "Green Chilli 250g", "Lemon 500g", "Carrot 500g"],
    "Dairy & Eggs": ["Toned Milk 1L", "Curd Cup 400g", "Paneer 200g", "Eggs Tray 12",
                     "Butter 100g", "Cheese Slices 200g", "Buttermilk 500ml", "Ghee 500ml"],
    "Bakery": ["Whole Wheat Bread", "Milk Bun 4pc", "Croissant", "Brownie",
               "Garlic Bread Loaf", "Cake Slice", "Pav Bun 6pc", "Cookies 300g"],
    "Ready Meals": ["Veg Biryani Bowl", "Chicken Curry Meal", "Idli Sambar Pack",
                    "Masala Dosa Batter", "Pasta Alfredo", "Dal Tadka Meal",
                    "Poha Breakfast Pack", "Sandwich Combo"],
    "Beverages": ["Cold Coffee 250ml", "Orange Juice 1L", "Cola 750ml", "Mineral Water 1L",
                  "Masala Soda 300ml", "Iced Tea 500ml", "Energy Drink 250ml", "Coconut Water 500ml"],
    "Dry Goods & Staples": ["Basmati Rice 5kg", "Atta 10kg", "Toor Dal 1kg", "Sugar 1kg",
                            "Sunflower Oil 1L", "Salt 1kg", "Turmeric 200g", "Tea Powder 500g"],
    "Frozen": ["Frozen Peas 500g", "Chicken Nuggets 400g", "French Fries 1kg",
               "Ice Cream Tub 700ml", "Frozen Paratha 5pc", "Sweet Corn 500g",
               "Fish Fingers 300g", "Mixed Veg 1kg"],
    "Snacks & Confectionery": ["Potato Chips 150g", "Roasted Makhana", "Chocolate Bar 50g",
                               "Mixture Namkeen 400g", "Digestive Biscuits", "Salted Peanuts 200g",
                               "Granola Bar", "Mint Candy Jar"],
}

STORE_AREAS = ["Kondapur", "Hitech City", "Banjara Hills", "Secunderabad", "Kukatpally",
               "Dilsukhnagar", "Uppal", "Manikonda", "Begumpet", "Ameerpet",
               "Madhapur", "LB Nagar", "Tolichowki", "Gachibowli", "Malkajgiri", "Attapur"]

WASTAGE_REASONS_PERISHABLE = ["Expired / spoiled", "Damaged in handling", "Quality reject", "Temperature abuse"]
WASTAGE_REASONS_SHELF = ["Damaged packaging", "Expired / spoiled", "Shrinkage / pilferage", "Quality reject"]


@dataclass
class RetailDataset:
    stores: pd.DataFrame
    skus: pd.DataFrame
    suppliers: pd.DataFrame
    daily_sales: pd.DataFrame
    inventory_daily: pd.DataFrame
    purchase_orders: pd.DataFrame

    def as_dict(self) -> dict[str, pd.DataFrame]:
        return {
            "stores": self.stores,
            "skus": self.skus,
            "suppliers": self.suppliers,
            "daily_sales": self.daily_sales,
            "inventory_daily": self.inventory_daily,
            "purchase_orders": self.purchase_orders,
        }


def _build_stores(rng: np.random.Generator, n_stores: int) -> pd.DataFrame:
    areas = STORE_AREAS[:n_stores]
    return pd.DataFrame({
        "store_id": [f"ST{i+1:02d}" for i in range(n_stores)],
        "store_name": [f"Outlet {i+1:02d} — {a}" for i, a in enumerate(areas)],
        "area": areas,
        "city": "Hyderabad (synthetic)",
        "format": rng.choice(["Express", "Supermarket", "Convenience"], size=n_stores,
                             p=[0.4, 0.35, 0.25]),
        "size_sqft": rng.integers(1200, 6500, size=n_stores),
        "footfall_index": np.round(rng.uniform(0.65, 1.55, size=n_stores), 2),
    })


def _build_suppliers(rng: np.random.Generator, n: int = 10) -> pd.DataFrame:
    kinds = ["Fresh Farms Co", "Dairy Distributors", "Bakery Wholesale", "Beverage Depot",
             "Staples Traders", "Frozen Foods Ltd", "Snack Distributors", "Ready Meals Kitchen",
             "General FMCG Supply", "Regional Wholesale Hub"]
    return pd.DataFrame({
        "supplier_id": [f"SUP{i+1:02d}" for i in range(n)],
        "supplier_name": [f"Synthetic {k}" for k in kinds[:n]],
        "lead_time_days": rng.integers(1, 7, size=n),
        "reliability_pct": np.round(rng.uniform(88, 99.5, size=n), 1),
        "payment_terms_days": rng.choice([7, 15, 21, 30], size=n),
    })


def _build_skus(rng: np.random.Generator, suppliers: pd.DataFrame) -> pd.DataFrame:
    rows = []
    idx = 0
    for category, (perishable, shelf, cost_rng, margin_rng, demand_rng) in CATEGORIES.items():
        for name in SKU_NAMES[category]:
            idx += 1
            cost = float(np.round(rng.uniform(*cost_rng), 2))
            margin = float(rng.uniform(*margin_rng))
            price = float(np.round(cost * (1 + margin) / 1.0, 2))
            rows.append({
                "sku": f"SKU{idx:03d}",
                "sku_name": name,
                "category": category,
                "perishable": perishable,
                "shelf_life_days": int(rng.integers(shelf[0], shelf[1] + 1)),
                "unit_cost_inr": cost,
                "unit_price_inr": price,
                "supplier_id": suppliers["supplier_id"].iloc[rng.integers(0, len(suppliers))],
                "base_daily_demand": float(np.round(rng.uniform(*demand_rng), 1)),
            })
    return pd.DataFrame(rows)


def generate_dataset(seed: int = 42, n_stores: int = 12, days: int = 365,
                     end_date: str = "2026-12-26") -> RetailDataset:
    """Generate the full synthetic dataset deterministically from ``seed``.

    Simulation logic per store×SKU series:
    - demand = base × store footfall × day-of-week factor × seasonal wave
      × slow growth trend × noise (Poisson-flavoured via normal approx.)
    - opening stock, receipts arrive after supplier lead time when a PO is
      placed (reorder when cover falls below lead time + buffer)
    - wastage: perishables spoil at a rate that improves over the year
      (17% → ~12% of handled units — mirroring the improvement programme
      this tracker supported, on synthetic numbers only)
    - sales capped by available stock; shortfall = stockout units
    """
    rng = np.random.default_rng(seed)
    stores = _build_stores(rng, n_stores)
    suppliers = _build_suppliers(rng)
    skus = _build_skus(rng, suppliers)
    lead_map = dict(zip(suppliers.supplier_id, suppliers.lead_time_days))

    dates = pd.date_range(end=end_date, periods=days, freq="D")
    dow_factor = np.array([0.92, 0.90, 0.94, 0.98, 1.08, 1.28, 1.22])  # Mon..Sun
    t = np.arange(days)
    seasonal = 1 + 0.13 * np.sin(2 * np.pi * (t - 30) / 365) + 0.06 * np.sin(2 * np.pi * t / 30)
    growth = 1 + 0.0006 * t
    # wastage improvement curve: 17% at start -> 12% by end (perishable handling loss)
    waste_rate_curve = np.linspace(0.17, 0.12, days)

    sales_rows: list[tuple] = []
    inv_rows: list[tuple] = []
    po_rows: list[tuple] = []
    po_counter = 0

    for _, store in stores.iterrows():
        for _, sku in skus.iterrows():
            lead = int(lead_map[sku.supplier_id])
            base = sku.base_daily_demand * store.footfall_index
            dow = np.array([d.weekday() for d in dates])
            demand_mean = base * dow_factor[dow] * seasonal * growth
            demand = np.maximum(0, np.round(rng.normal(demand_mean, np.sqrt(demand_mean) * 1.15))).astype(int)
            # ~7% of store×SKU lines go slow late in the year (delisted /
            # demand collapse) — these become the slow-mover / overstock cases
            slow_line = rng.random() < 0.07
            slow_from = int(days * 0.85)
            if slow_line:
                demand[slow_from:] = np.maximum(
                    0, np.round(demand[slow_from:] * 0.05)).astype(int)

            reorder_point = base * (lead + 2)
            order_qty = int(max(base * (lead + 16), 10))
            stock = int(base * (lead + 6))
            arrivals: dict[int, int] = {}

            for d in range(days):
                received = arrivals.pop(d, 0)
                opening = stock
                stock += received

                # wastage on stock held, higher for perishables
                if sku.perishable:
                    wr = waste_rate_curve[d] * rng.uniform(0.5, 1.3)
                else:
                    wr = 0.012 * rng.uniform(0.3, 1.4)
                wasted = int(min(stock, round(stock * wr * 0.19)))
                stock -= wasted

                sold = int(min(stock, demand[d]))
                stockout_units = int(demand[d] - sold)
                stock -= sold
                closing = stock

                revenue = sold * sku.unit_price_inr
                cogs = sold * sku.unit_cost_inr
                sales_rows.append((dates[d], store.store_id, sku.sku, sku.category,
                                   sold, round(revenue, 2), round(cogs, 2),
                                   round(revenue - cogs, 2), stockout_units))
                reason = ""
                if wasted > 0:
                    pool = WASTAGE_REASONS_PERISHABLE if sku.perishable else WASTAGE_REASONS_SHELF
                    reason = pool[rng.integers(0, len(pool))]
                inv_rows.append((dates[d], store.store_id, sku.sku, sku.category,
                                 opening, received, sold, wasted,
                                 round(wasted * sku.unit_cost_inr, 2), reason,
                                 closing, int(stockout_units > 0)))

                # reorder decision at end of day
                in_transit = sum(arrivals.values())
                if closing + in_transit <= reorder_point and not (slow_line and d >= slow_from):
                    po_counter += 1
                    arrival_day = d + lead
                    if arrival_day < days:
                        arrivals[arrival_day] = arrivals.get(arrival_day, 0) + order_qty
                    po_rows.append((f"PO{po_counter:06d}", dates[d], store.store_id,
                                    sku.sku, sku.supplier_id, order_qty,
                                    round(order_qty * sku.unit_cost_inr, 2),
                                    dates[min(arrival_day, days - 1)],
                                    "Received" if arrival_day < days else "In transit"))

    daily_sales = pd.DataFrame(sales_rows, columns=[
        "date", "store_id", "sku", "category", "units_sold", "revenue_inr",
        "cogs_inr", "gross_profit_inr", "stockout_units"])
    inventory_daily = pd.DataFrame(inv_rows, columns=[
        "date", "store_id", "sku", "category", "opening_units", "received_units",
        "sold_units", "wasted_units", "wastage_value_inr", "wastage_reason",
        "closing_units", "stockout_flag"])
    purchase_orders = pd.DataFrame(po_rows, columns=[
        "po_id", "order_date", "store_id", "sku", "supplier_id", "order_qty",
        "po_value_inr", "expected_delivery", "status"])
    return RetailDataset(stores, skus, suppliers, daily_sales, inventory_daily, purchase_orders)


def write_dataset(ds: RetailDataset, out_dir: str | Path, sample_rows: int = 2000) -> dict[str, Path]:
    """Write full CSVs to ``out_dir`` and small samples to ``out_dir/sample``."""
    out = Path(out_dir)
    (out / "sample").mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for name, df in ds.as_dict().items():
        p = out / f"{name}.csv"
        df.to_csv(p, index=False)
        paths[name] = p
        sample = df.head(sample_rows) if len(df) > sample_rows else df
        sample.to_csv(out / "sample" / f"{name}_sample.csv", index=False)
    return paths


if __name__ == "__main__":
    dataset = generate_dataset()
    for name, frame in dataset.as_dict().items():
        print(f"{name}: {len(frame):,} rows")
