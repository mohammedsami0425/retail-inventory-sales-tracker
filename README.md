# 📦 Real-Time Retail Inventory & Sales Analytics Tracker

The inventory & sales tracker workflow I ran as a Founder's Office Intern at
**VSK Services Private Limited** (retail/F&B, Hyderabad), rebuilt in Python,
Streamlit and Excel — now running on **real sales data** as well as a
synthetic inventory demo.

> 🧾 **Real data, anonymised with the owner's permission.** The owner of a
> multi-outlet retail/F&B business authorised use of six months of
> order-summary exports (Jan–Jun 2026, 112,629 orders, 8 outlets) for this
> project, on one condition: **the business is not named**. So outlets appear
> as Outlet 01–08, channels as Aggregator A/B / Dine-in / Takeaway, and only
> monthly/outlet/channel **aggregates** are committed
> ([`data/anonymised/`](data/anonymised/)). Raw exports are gitignored and
> never committed; customer personal data in the exports is never even read
> by the loader. Inventory/wastage tabs remain a clearly labelled synthetic
> demo, because the exports contain orders, not stock movements.

## Real-data insights (Jan–Jun 2026, anonymised aggregates)

- **₹4.42 crore revenue, 108,085 successful orders**, average order value
  ≈₹409 across 8 outlets.
- **May was the peak month** (₹91.7 lakh, +26% vs April); June cooled to
  ₹83.2 lakh (−9%). February was the softest month (₹59.4 lakh).
- **Aggregators drive the business**: the two delivery aggregators together
  are ≈85–87% of revenue every month; dine-in is ≈11–14%, takeaway ≈2%.
  The aggregator split flipped mid-period (Aggregator B led in Jan, A led
  Feb–Apr, B back on top May–Jun) — worth watching for commission leverage.
- **Discounting runs 16–18% of gross** every month — the single biggest
  lever below the revenue line.
- **Cancellation rate crept up** from 2.68% (Jan) to 3.58% (Jun) as volumes
  grew — a capacity/quality watch-out at peak.
- **Outlet 01 is 38.6% of revenue** with a lower AOV (₹349 vs ₹445–476
  elsewhere), consistent with an aggregator-heavy flagship; the other seven
  outlets are a tight 5.9–10.4% band.
- **Sunday is the biggest day** (≈757 orders/day vs ≈528 on Wednesdays,
  +43%); evenings 7–11 PM are the peak window. Online payments are 86% of
  revenue, card 10.5%, cash just 1.2%.

![Dashboard — real anonymised sales data](docs/screenshots/dashboard-real-data.png)
![Dashboard — Sales (synthetic)](docs/screenshots/dashboard-sales.png)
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
- **Real-data loader + anonymiser** (`real_data.py`) — reads POS order-summary
  exports, drops every personal/identifying column unread, maps outlets and
  channels to generic labels, emits publishable aggregates + a formatted
  Excel workbook. Identifier scan fails the build if a brand name slips in.
- **Streamlit dashboard** — first tab is the real anonymised sales data;
  remaining tabs are the synthetic inventory/wastage demo (KPI cards,
  filters, Plotly charts, reorder-alert and slow-mover tables).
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
pytest tests/ -q                     # 16 tests
# Rebuild anonymised aggregates from private raw exports (gitignored):
PYTHONPATH=src python scripts/build_anonymised_aggregates.py --raw data/raw --out data/anonymised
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
  real_data.py                      real-export loader + anonymiser + aggregates
  cli.py                            generate / excel / kpis commands
tests/                              16 pytest tests (analytics + anonymisation)
data/anonymised/                    real-data aggregates (owner-permitted, anonymised)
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
