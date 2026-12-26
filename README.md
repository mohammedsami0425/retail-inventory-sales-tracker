# 📦 Real-Time Retail Inventory & Sales Analytics Tracker

A working recreation — in Python, Streamlit and Excel — of the inventory &
sales tracker workflow I ran as a Founder's Office Intern at **VSK Services
Private Limited** (retail/F&B, 45+ outlets, Hyderabad): ERP data pulled into
large trackers, Excel + Power BI dashboards, trend analysis for the founders,
and a wastage-reduction programme where the **team** brought wastage down from
**17% to 12%** (≈₹1.3 lakh/month saving, team output).

> ⚠️ **All data in this repo is synthetic.** Store names, SKUs, prices,
> volumes and every figure on the dashboard are generated locally by a seeded
> simulator. No company data, ERP exports or confidential information are
> included, and the numbers here are **not** real company results. The
> synthetic wastage curve (starting ≈16–17%, improving toward ≈12%) mirrors
> the shape of the real improvement programme so the analytics can be
> demonstrated honestly.

![Dashboard — Sales](docs/screenshots/dashboard-sales.png)
![Dashboard — Wastage](docs/screenshots/dashboard-wastage.png)

## What it does

- **Synthetic data engine** — seeded simulation of 12 stores × 64 SKUs ×
  365 days: daily demand (weekday seasonality, annual wave, growth trend),
  inventory movements (opening → receipts → wastage → sales → closing),
  stockouts, spoilage by reason, and 18k+ purchase orders with supplier
  lead times. Deterministic: same seed, same dataset.
- **Analytics module** (pure, unit-tested functions):
  - ABC classification by cumulative revenue share
  - Reorder point with safety stock (`z·σ·√lead-time`, 95% service level)
  - EOQ-based suggested order quantities
  - Stockout-risk score (0–100) from days-of-cover vs lead time
  - Wastage % trend, by category and by reason
  - Sales trend + 4-week moving average, weekday seasonality
  - Store/SKU profitability, slow-mover (overstock) detection
- **Streamlit dashboard** — KPI cards, store/category/date filters, Plotly
  charts across Sales / Wastage / Inventory health / Stores & ABC tabs,
  reorder-alert and slow-mover tables.
- **Excel tracker export** — formatted workbook recreating the working
  tracker structure: KPI Dashboard, Live Inventory (conditional formatting:
  status pills, risk colour scale, low-cover highlights), Wastage,
  Reorder Alerts, ABC Classification. Freeze panes, filters, print-ready.

![Excel KPI sheet](docs/screenshots/excel-kpi-sheet.png)
![Dashboard — Inventory health](docs/screenshots/dashboard-inventory.png)
![Dashboard — Stores & ABC](docs/screenshots/dashboard-stores.png)

## Architecture

```mermaid
flowchart LR
    A[ERP / POS exports<br/>in the real workflow] -.->|replaced here by| B[Seeded synthetic<br/>data generator]
    B --> C[(pandas DataFrames<br/>sales · inventory · POs)]
    C --> D[Analytics module<br/>ABC · ROP/EOQ · risk · trends]
    D --> E[Streamlit dashboard<br/>Plotly]
    D --> F[Excel tracker export<br/>openpyxl]
    D --> G[CSV samples]
```

In the original VSK workflow the left-hand box was the company's ERP, the
trackers lived in Excel, and leadership views were built in Power BI. This
repo keeps the same analytical layer and swaps the confidential source for a
transparent simulator.

## Quick start

```bash
git clone https://github.com/mohammedsami0425/retail-inventory-sales-tracker.git
cd retail-inventory-sales-tracker
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

streamlit run app.py                 # dashboard → http://localhost:8501
PYTHONPATH=src python -m retail_tracker.cli kpis
PYTHONPATH=src python -m retail_tracker.cli generate --out data/generated
PYTHONPATH=src python -m retail_tracker.cli excel --out retail_tracker.xlsx
pytest tests/ -q                     # 13 tests
```

Options: `--seed`, `--stores`, `--days` on the CLI (e.g. `--stores 45` to
simulate the full outlet network size).

## Data model

| Table | Grain | Key fields |
|---|---|---|
| `stores` | 1 row / store | store_id, area, format, footfall_index |
| `skus` | 1 row / SKU | sku, category, perishable, shelf life, cost, price, supplier |
| `suppliers` | 1 row / supplier | lead_time_days, reliability %, payment terms |
| `daily_sales` | date × store × SKU | units_sold, revenue, COGS, gross profit, stockout_units |
| `inventory_daily` | date × store × SKU | opening, received, sold, wasted (+reason/value), closing, stockout flag |
| `purchase_orders` | 1 row / PO | order date, qty, value, expected delivery, status |

Small samples are in [`data/sample/`](data/sample/); full CSVs are generated
locally (gitignored, ~280k rows per fact table at default size).

## Headline numbers (synthetic, seed 42)

Revenue ₹106.7 Cr · gross margin 26.4% · 7.83M units sold · wastage 12.5% of
handled units overall, improving 16.0% → 11.5% across the year · stockout
rate 0.08% · 146 reorder alerts · 53 slow-mover lines. Again: **simulated**,
shown to demonstrate the analytics, not company performance.

## Repo layout

```
app.py                              Streamlit dashboard
src/retail_tracker/
  data_generator.py                 seeded synthetic simulator
  analytics.py                      ABC, ROP/EOQ, risk, trends, KPIs
  excel_export.py                   formatted Excel tracker (openpyxl)
  cli.py                            generate / excel / kpis commands
tests/test_analytics.py             13 pytest tests
data/sample/                        small CSV samples
docs/screenshots/                   dashboard + Excel screenshots
scripts/screenshot_dashboard.py     Playwright screenshot helper
```

## Roadmap

- [ ] Power BI version (`.pbix` + DAX measures) mirroring the original
      leadership dashboard — the analytics here map 1:1 to DAX measures
- [ ] Demand forecasting (Prophet / gradient boosting) per store×SKU
- [ ] Supplier scorecard: lead-time adherence vs reliability
- [ ] Alerting: daily reorder/wastage digest (email/WhatsApp) from the CLI
- [ ] Deploy dashboard to Streamlit Community Cloud

## About

Built by **Mohammed Sami** — supply-chain/operations analyst; Founder's
Office Intern at VSK Services (Aug 2025–Feb 2026), where this tracker
workflow supported inventory, forecasting, purchase orders and SOPs across a
45+ outlet network, reporting directly to the founders.
