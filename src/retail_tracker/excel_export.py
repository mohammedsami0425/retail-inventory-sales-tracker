"""Formatted Excel tracker export (openpyxl).

Recreates the structure of the working Excel tracker maintained at VSK:
a KPI sheet, a live inventory sheet with conditional formatting, a wastage
sheet and a reorder-alerts sheet. Data is synthetic demo data.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from . import analytics
from .data_generator import RetailDataset

NAVY = "0F2A44"
YELLOW = "FFC400"
LIGHT = "EEF3F8"
WHITE = "FFFFFF"
RED_FILL = PatternFill("solid", fgColor="F8D7DA")
AMBER_FILL = PatternFill("solid", fgColor="FFF3CD")
GREEN_FILL = PatternFill("solid", fgColor="D4EDDA")
HEADER_FONT = Font(name="Calibri", bold=True, color=WHITE, size=11)
HEADER_FILL = PatternFill("solid", fgColor=NAVY)
TITLE_FONT = Font(name="Calibri", bold=True, color=NAVY, size=16)
SUB_FONT = Font(name="Calibri", italic=True, color="5A6B7D", size=10)
THIN = Side(style="thin", color="D0D9E4")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
INR = '#,##0'
INR2 = '#,##0.00'
PCT = '0.0"%"'


def _title_block(ws, title: str, subtitle: str, ncols: int) -> int:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    c = ws.cell(row=1, column=1, value=title)
    c.font = TITLE_FONT
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
    c2 = ws.cell(row=2, column=1, value=subtitle)
    c2.font = SUB_FONT
    ws.row_dimensions[1].height = 24
    return 4  # first data row (header)


def _write_table(ws, df: pd.DataFrame, start_row: int, formats: dict[str, str] | None = None,
                 widths: dict[str, int] | None = None) -> int:
    formats = formats or {}
    widths = widths or {}
    for j, col in enumerate(df.columns, start=1):
        cell = ws.cell(row=start_row, column=j, value=str(col).replace("_", " ").title())
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
        ws.column_dimensions[get_column_letter(j)].width = widths.get(col, 16)
    ws.row_dimensions[start_row].height = 30
    for i, (_, row) in enumerate(df.iterrows(), start=start_row + 1):
        for j, col in enumerate(df.columns, start=1):
            val = row[col]
            if isinstance(val, float) and val == float("inf"):
                val = "—"
            cell = ws.cell(row=i, column=j, value=val)
            cell.font = Font(name="Calibri", size=10)
            cell.border = BORDER
            cell.alignment = Alignment(vertical="center",
                                       horizontal="left" if isinstance(val, str) else "right")
            if col in formats and isinstance(val, (int, float)):
                cell.number_format = formats[col]
            if i % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=LIGHT)
    ws.freeze_panes = ws.cell(row=start_row + 1, column=1).coordinate
    ws.auto_filter.ref = (f"A{start_row}:{get_column_letter(len(df.columns))}"
                          f"{start_row + len(df)}")
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.left = ws.page_margins.right = 0.25
    ws.page_margins.top = ws.page_margins.bottom = 0.4
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    return start_row + len(df)


def build_workbook(ds: RetailDataset) -> Workbook:
    wb = Workbook()
    health = analytics.inventory_health(ds.inventory_daily, ds.daily_sales, ds.skus, ds.suppliers)
    alerts = analytics.reorder_alerts(health, ds.stores)
    kpis = analytics.kpi_summary(ds.daily_sales, ds.inventory_daily)
    note = "Synthetic demo data — portfolio recreation, not company data."

    # ------------------------------------------------------------- KPI sheet
    ws = wb.active
    ws.title = "KPI Dashboard"
    ws.sheet_properties.tabColor = YELLOW
    _title_block(ws, "Retail Inventory & Sales Tracker — KPI Dashboard", note, 4)
    ws.column_dimensions["A"].width = 42
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 42
    ws.column_dimensions["D"].width = 24
    cards = [
        ("Total revenue (INR)", kpis["total_revenue_inr"], INR),
        ("Gross profit (INR)", kpis["total_gross_profit_inr"], INR),
        ("Gross margin", kpis["gross_margin_pct"], PCT),
        ("Avg daily revenue (INR)", kpis["avg_daily_revenue_inr"], INR),
        ("Revenue growth, last 30d vs prev 30d", kpis["revenue_growth_last30_vs_prev30_pct"], PCT),
        ("Units sold", kpis["units_sold"], INR),
        ("Wastage (% of handled units)", kpis["wastage_pct_units"], PCT),
        ("Wastage value (INR)", kpis["wastage_value_inr"], INR),
        ("Stockout units (lost sales)", kpis["stockout_units"], INR),
        ("Stockout rate", kpis["stockout_rate_pct"], PCT),
        ("SKUs needing reorder now", int(len(alerts)), INR),
        ("Period covered (days)", kpis["period_days"], INR),
    ]
    r = 4
    for i in range(0, len(cards), 2):
        for j, (label, value, fmt) in enumerate(cards[i:i + 2]):
            col = 1 + j * 2
            lc = ws.cell(row=r, column=col, value=label)
            lc.font = Font(name="Calibri", bold=True, color=WHITE, size=10)
            lc.fill = HEADER_FILL
            lc.alignment = Alignment(vertical="center", wrap_text=True, horizontal="left", indent=1)
            vc = ws.cell(row=r, column=col + 1, value=value)
            vc.font = Font(name="Calibri", bold=True, color=NAVY, size=13)
            vc.fill = PatternFill("solid", fgColor="FFF7D6")
            vc.number_format = fmt
            vc.alignment = Alignment(horizontal="right", vertical="center")
            lc.border = vc.border = BORDER
        ws.row_dimensions[r].height = 26
        r += 1

    # store league table under the cards
    stores_tbl = analytics.store_profitability(ds.daily_sales, ds.stores, ds.inventory_daily)
    r += 1
    ws.cell(row=r, column=1, value="Store league table").font = Font(
        name="Calibri", bold=True, color=NAVY, size=13)
    _write_table(ws, stores_tbl.round(2), r + 1,
                 formats={"revenue_inr": INR, "gross_profit_inr": INR, "margin_pct": PCT,
                          "wastage_value_inr": INR, "wastage_pct_of_revenue": PCT,
                          "units_sold": INR, "stockout_units": INR, "wasted_units": INR},
                 widths={"store_name": 30, "store_id": 10, "format": 14})
    # restore KPI-card column widths (table writer overwrote A–D)
    for col, w in zip("ABCD", (42, 24, 42, 24)):
        ws.column_dimensions[col].width = w

    # ------------------------------------------------------- Inventory sheet
    ws2 = wb.create_sheet("Inventory (Live)")
    ws2.sheet_properties.tabColor = NAVY
    inv = health[["store_id", "sku", "sku_name", "category", "closing_units",
                  "avg_daily_demand", "days_of_cover", "reorder_point_units",
                  "lead_time_days", "stockout_risk_score", "stock_value_inr", "status"]].copy()
    inv["avg_daily_demand"] = inv["avg_daily_demand"].round(1)
    inv["days_of_cover"] = inv["days_of_cover"].replace(float("inf"), 999).round(1)
    inv["reorder_point_units"] = inv["reorder_point_units"].round(0)
    hdr = _title_block(ws2, "Live Inventory — closing stock, cover & risk", note, len(inv.columns))
    end = _write_table(ws2, inv, hdr,
                       formats={"closing_units": INR, "stock_value_inr": INR,
                                "stockout_risk_score": '0.0'},
                       widths={"sku_name": 26, "category": 22, "store_id": 10, "sku": 10,
                               "status": 16})
    status_col = get_column_letter(list(inv.columns).index("status") + 1)
    risk_col = get_column_letter(list(inv.columns).index("stockout_risk_score") + 1)
    cover_col = get_column_letter(list(inv.columns).index("days_of_cover") + 1)
    for text, fill in [("OUT OF STOCK", RED_FILL), ("REORDER NOW", AMBER_FILL),
                       ("OVERSTOCKED", PatternFill("solid", fgColor="D6E4F0")),
                       ("OK", GREEN_FILL)]:
        ws2.conditional_formatting.add(
            f"{status_col}{hdr + 1}:{status_col}{end}",
            FormulaRule(formula=[f'${status_col}{hdr + 1}="{text}"'], fill=fill))
    ws2.conditional_formatting.add(
        f"{risk_col}{hdr + 1}:{risk_col}{end}",
        ColorScaleRule(start_type="num", start_value=0, start_color="D4EDDA",
                       mid_type="num", mid_value=50, mid_color="FFF3CD",
                       end_type="num", end_value=100, end_color="F8D7DA"))
    ws2.conditional_formatting.add(
        f"{cover_col}{hdr + 1}:{cover_col}{end}",
        CellIsRule(operator="lessThan", formula=["3"], fill=RED_FILL))

    # --------------------------------------------------------- Wastage sheet
    ws3 = wb.create_sheet("Wastage")
    ws3.sheet_properties.tabColor = "C0392B"
    trend = analytics.wastage_trend(ds.inventory_daily, "ME")
    trend["date"] = trend["date"].dt.strftime("%Y-%m")
    hdr = _title_block(ws3, "Wastage trend by month", note, 6)
    _write_table(ws3, trend.round(2), hdr,
                 formats={"wasted_units": INR, "sold_units": INR,
                          "wastage_value_inr": INR, "wastage_pct": PCT},
                 widths={"date": 14})
    by_cat = (ds.inventory_daily.groupby("category", as_index=False)
              .agg(wasted_units=("wasted_units", "sum"), sold_units=("sold_units", "sum"),
                   wastage_value_inr=("wastage_value_inr", "sum")))
    by_cat["wastage_pct"] = by_cat["wasted_units"] / (by_cat["sold_units"] + by_cat["wasted_units"]) * 100
    by_cat = by_cat.sort_values("wastage_pct", ascending=False).round(2)
    r = hdr + len(trend) + 3
    ws3.cell(row=r, column=1, value="Wastage by category (full period)").font = Font(
        name="Calibri", bold=True, color=NAVY, size=13)
    _write_table(ws3, by_cat, r + 1,
                 formats={"wasted_units": INR, "sold_units": INR,
                          "wastage_value_inr": INR, "wastage_pct": PCT},
                 widths={"category": 26})
    reasons = (ds.inventory_daily[ds.inventory_daily["wasted_units"] > 0]
               .groupby("wastage_reason", as_index=False)
               .agg(events=("wasted_units", "size"), wasted_units=("wasted_units", "sum"),
                    wastage_value_inr=("wastage_value_inr", "sum"))
               .sort_values("wastage_value_inr", ascending=False))
    r2 = r + 1 + len(by_cat) + 3
    ws3.cell(row=r2, column=1, value="Wastage by reason").font = Font(
        name="Calibri", bold=True, color=NAVY, size=13)
    _write_table(ws3, reasons, r2 + 1,
                 formats={"events": INR, "wasted_units": INR, "wastage_value_inr": INR},
                 widths={"wastage_reason": 28})

    # --------------------------------------------------- Reorder alerts sheet
    ws4 = wb.create_sheet("Reorder Alerts")
    ws4.sheet_properties.tabColor = "E67E22"
    hdr = _title_block(ws4, "Reorder alerts — EOQ-based suggested orders", note,
                       max(len(alerts.columns), 6))
    if len(alerts):
        show = alerts.copy()
        show["avg_daily_demand"] = show["avg_daily_demand"].round(1)
        show["days_of_cover"] = show["days_of_cover"].replace(float("inf"), 999).round(1)
        show["reorder_point_units"] = show["reorder_point_units"].round(0)
        end = _write_table(ws4, show, hdr,
                           formats={"closing_units": INR, "suggested_order_qty": INR,
                                    "suggested_order_value_inr": INR,
                                    "stockout_risk_score": "0.0"},
                           widths={"store_name": 28, "sku_name": 26, "category": 22,
                                   "status": 16, "store_id": 10, "sku": 10})
        sc = get_column_letter(list(show.columns).index("status") + 1)
        ws4.conditional_formatting.add(
            f"{sc}{hdr + 1}:{sc}{end}",
            FormulaRule(formula=[f'${sc}{hdr + 1}="OUT OF STOCK"'], fill=RED_FILL))
        ws4.conditional_formatting.add(
            f"{sc}{hdr + 1}:{sc}{end}",
            FormulaRule(formula=[f'${sc}{hdr + 1}="REORDER NOW"'], fill=AMBER_FILL))
    else:
        ws4.cell(row=hdr + 1, column=1, value="No SKUs below reorder point.").font = SUB_FONT

    # ------------------------------------------------------------ ABC sheet
    ws5 = wb.create_sheet("ABC Classification")
    ws5.sheet_properties.tabColor = "27AE60"
    abc = analytics.abc_classification(ds.daily_sales, ds.skus)
    abc_show = abc[["sku", "sku_name", "category", "abc_class", "units_sold",
                    "revenue_inr", "revenue_share", "cumulative_share", "margin_pct"]].copy()
    abc_show["revenue_share"] *= 100
    abc_show["cumulative_share"] *= 100
    hdr = _title_block(ws5, "ABC classification by revenue share", note, len(abc_show.columns))
    end = _write_table(ws5, abc_show.round(2), hdr,
                       formats={"units_sold": INR, "revenue_inr": INR,
                                "revenue_share": PCT, "cumulative_share": PCT,
                                "margin_pct": PCT},
                       widths={"sku_name": 28, "category": 24, "abc_class": 12})
    ac = get_column_letter(list(abc_show.columns).index("abc_class") + 1)
    for text, fill in [("A", GREEN_FILL), ("B", AMBER_FILL), ("C", RED_FILL)]:
        ws5.conditional_formatting.add(
            f"{ac}{hdr + 1}:{ac}{end}",
            FormulaRule(formula=[f'${ac}{hdr + 1}="{text}"'], fill=fill))
    return wb


def export_excel(ds: RetailDataset, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    build_workbook(ds).save(path)
    return path
