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
- **Outlet 01 alone is 38.6% of revenue** at AOV ₹349 vs ₹409 network — a
  volume engine, not a basket engine. The other seven outlets sit in a
  tight 5.9–10.4% band.
- **46.4% of orders land 7–11 PM**; Sunday demand index 127 vs Wednesday
  88. Online payments are 86% of revenue, card 10.5%, cash 1.2%.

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
Anonymiser — outlets → Outlet 01..08, channels → Aggregator A/B, Dine-in…
        │  personal/identifying columns never read
        ▼
Aggregate tables (data/anonymised/) ──► Streamlit dashboard (Plotly)
        │                               Excel tracker export (openpyxl)
        └────────────────────────────► CLI KPIs (JSON)
```

Aggregate tables: `monthly`, `outlet_monthly`, `channel_monthly`,
`payment_monthly`, `outlet_channel_monthly`, `daily`, `weekday`, `hourly`,
`weekday_hour` — including cancellation and discount depth by outlet and
channel. An identifier scan fails the build if a brand/business identifier
reaches an aggregate.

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
