# Retail Sales Analytics Tracker

A BI-grade sales analytics command centre for a multi-outlet retail/F&B
network — six months of trading (Jan–Jun 2026, 112,629 orders, 8 outlets)
analysed end-to-end: revenue quality, channel dependence, discount and
cancellation leakage, outlet concentration, demand patterns and trend
forecast.

**Live dashboard:** https://retail-inventory-sales-tracker.streamlit.app/

![Dashboard](docs/screenshots/dashboard-v2-full.png)

## Headline findings

- **₹4.42 crore revenue, 108,085 successful orders**, AOV ≈ ₹409 across
  8 outlets. Revenue grew **+27.5%** second half vs first half — volume-led
  (orders +22.4%, AOV +4.2%).
- **May was the peak month** (₹91.7 lakh, +26.2% MoM, highest AOV ₹428);
  February softest (₹59.4 lakh, −9.8% MoM).
- **Two delivery aggregators carry 85.9% of revenue** (monthly range
  84.6–87.2%); leadership flipped twice in six months. Dine-in is ~12%,
  takeaway ~2% — commission and ranking exposure is concentrated.
- **Discounts cost ₹81.8 lakh** in the period, 16.9% of gross. Monthly
  discount depth vs revenue correlation r = −0.76: deeper discounts are not
  buying proportional revenue.
- **Cancellations climbed 2.7% → 3.6%** as volumes grew. Worst channel
  "Other" at 10.9%; worst outlet 6.9% vs best 2.2%.
- **Kondapur alone is 38.6% of revenue** at AOV ₹349 vs ₹409 network — a
  volume engine, not a basket engine. The other seven outlets sit in a
  tight 5.9–10.4% band.
- **Kondapur is the hotspot: 45.3% of all orders** (48,916) at ₹349 AOV,
  and the top 5 areas hold 80.9% of demand. Jubilee Hills grew fastest
  (+55.0% Jan → Jun), Nizampet carries the richest basket (₹476 AOV), and
  Himayatnagar is the cancellation hotspot at 6.9% of placed orders.
- **46.4% of orders land 7–11 PM**; Sunday demand index 127 vs Wednesday
  88. Online payments are 86% of revenue, card 10.5%, cash 1.2%.
- **Customer identity is captured on only 1.4% of successful orders**
  (1,515 orders, 1,041 identified customers, mostly dine-in/takeaway).
  Within that sample: repeat rate 18.4%, repeat customers drive 28.4% of
  identified revenue, 81.7% order exactly once, and month-1 cohort
  retention averages ~6% — demand is re-acquired monthly, not compounded.
  73% of identified customers sit in at-risk/hibernating RFM segments.
- **Order economics:** discounts are the largest leakage; container
  charges add ~₹18.5/order, tax ~4.3% of gross, net realisation ~91.5%
  of gross. 32% of orders are under ₹200; only 1% exceed ₹1,500.
- **79% of cancellations have no recorded reason**; of the recorded
  ones, item/stock unavailability is the largest category (11.8% of all
  cancellations). Complimentary orders: 931 orders, ~₹4.0 lakh value.
- **Field coverage is a finding:** staff assignment and party size are
  never recorded (0%), customer locality ~0%, KOT coverage 99.7%,
  virtual-brand tagging 85.8%, group tagging 51%.

## Dashboard

Navy/yellow BI design system, fully filter-driven (month range, outlets,
channels — KPIs, charts and insights recompute live):

- **Hero KPI row** — revenue, orders, AOV, cancellation %, discount depth,
  outlet concentration; each with period delta and monthly sparkline.
- **Insight strip + ranked analyst insights** — observation → proof numbers
  → so-what/recommendation, all computed from the data, none hardcoded.
- **Revenue quality** — monthly revenue vs AOV combo, discount-vs-cancellation
  dual trend, daily revenue with 7-day moving average.
- **Channel & payment mix** — stacked channel revenue, cancellation/discount
  leakage by channel, payment donut.
- **Outlet performance** — revenue share bars, volume-vs-basket quadrant
  (bubble = revenue, colour = cancellation %), outlet scorecard table.
- **Customer intelligence** — identified-customer KPIs, cohort retention
  heatmap, order-frequency distribution, RFM segment scorecard,
  channel/area identity capture (small cells suppressed).
- **Order economics & operations** — gross-to-net money stack, basket
  bands, cancellation-reason categories, virtual-brand mix, operations
  scorecard (peak load, complimentary, weekend weight) and field-coverage
  audit.
- **Area intelligence — hotspots** — orders by area ranked with share
  labels, channel mix by area, top-5 hotspot trend, area × weekday heatmap,
  area scorecard (Hotspot/Steady/Long-tail) and computed area insights.
- **Demand patterns** — weekday × hour orders heatmap, weekday demand index.
- **Trend forecast** — linear projection of revenue/orders/AOV for the next
  quarter with residual confidence band and forecast scorecard.
- **Channel scorecard** — share, share shift, AOV, leakage and momentum per
  channel; monthly scorecard with MoM pills; metric dictionary.

## Data pipeline

```
POS order-summary exports (private, gitignored)
        │  loader reads whitelisted columns only
        ▼
Anonymiser — outlets shown by area name, channels → Aggregator A/B…,
        │  brands → Brand A/B…, customer identity → salted hash (memory only)
        ▼
Aggregate tables (data/anonymised/) ──► Streamlit dashboard (Plotly)
        │                               Excel tracker export (openpyxl)
        └────────────────────────────► CLI KPIs (JSON)
```

Aggregate tables (29): monthly/outlet/channel/payment/area mixes, daily,
weekday, hourly and weekday×hour demand, order economics, status value,
cancellation reasons, virtual-brand mix, payment detail, order type,
basket and discount bands, operations coverage, customer summary /
frequency / monthly / cohorts / RFM segments / area / channel, and a
field-coverage audit. Customer analytics are aggregates over a salted
hash that never leaves the private pipeline; small customer cells
(<20) are suppressed. An identifier scan fails the build if a
brand/business identifier, phone-like number or customer hash reaches
an aggregate.

## Quick start

```bash
git clone https://github.com/mohammedsami0425/retail-inventory-sales-tracker.git
cd retail-inventory-sales-tracker
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

streamlit run app.py                              # dashboard → localhost:8501
PYTHONPATH=src python -m retail_tracker.cli kpis   # headline KPIs as JSON
PYTHONPATH=src python -m retail_tracker.cli excel --out retail_tracker.xlsx
pytest tests/ -q
```

Rebuild aggregates from raw exports (kept in gitignored `data/raw/`):

```bash
PYTHONPATH=src python -m retail_tracker.cli aggregates --raw data/raw --out data/anonymised
```

## Metric definitions

| Metric | Definition |
|---|---|
| Revenue | Successful-order total (incl. tax), ₹ |
| AOV | Revenue ÷ successful orders |
| Discount depth | Discount ₹ ÷ gross (pre-discount) ₹ |
| Cancellation rate | Cancelled ÷ (successful + cancelled) orders |
| Channel share | Channel revenue ÷ network revenue, monthly |
| Concentration | Largest outlet revenue ÷ network revenue |
| Demand index | Weekday avg orders/day ÷ weekly mean × 100 |
| Forecast | Linear trend on monthly actuals, ±1 residual σ band |
| Repeat rate | Identified customers with 2+ orders ÷ identified customers |
| Cohort retention | % of a first-order-month cohort ordering again in month +k |
| Net realisation | Net total ÷ gross, after discount/tax/charges |
| Identified share | Successful orders with a valid customer identity ÷ all successful |

## Repo layout

```
app.py                              Streamlit BI dashboard
.streamlit/config.toml              theme (navy/yellow design system)
src/retail_tracker/
  real_data.py                      export loader, anonymiser, aggregates, Excel
  cli.py                            kpis / excel / aggregates commands
data/anonymised/                    aggregate tables the dashboard runs on
docs/screenshots/                   dashboard screenshots
scripts/                            aggregate builder, screenshot helper
tests/                              anonymisation + aggregate tests
```

## Roadmap

- [ ] Power BI version (`.pbix` + DAX measures) mirroring the dashboard
- [ ] Outlet-level demand forecasting with festival/event regressors
- [ ] Weekly aggregator settlement reconciliation against aggregates
- [ ] Alerting: cancellation/discount threshold digest

## About

Built by **Mohammed Sami** — supply-chain/operations analyst. Founder's
Office Intern at VSK Services (Aug 2025–Feb 2026), where tracker workflows
supported inventory, forecasting, purchase orders and SOPs across a 45+
outlet network, reporting directly to the founders.
