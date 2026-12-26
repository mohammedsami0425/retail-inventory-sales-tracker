"""Screenshot the Streamlit dashboard tabs (requires playwright + a running app).

Usage:
    streamlit run app.py --server.port 8791 &
    python scripts/screenshot_dashboard.py http://localhost:8791
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8791"
OUT = Path(__file__).parents[1] / "docs" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)
TABS = [("Sales", "dashboard-sales.png"), ("Wastage", "dashboard-wastage.png"),
        ("Inventory health", "dashboard-inventory.png"),
        ("Stores & ABC", "dashboard-stores.png")]

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1600, "height": 1100})
    page.goto(URL, wait_until="networkidle", timeout=120_000)
    page.wait_for_selector("text=Real-Time Retail Inventory", timeout=180_000)
    page.wait_for_timeout(6000)  # let Plotly charts render
    for label, fname in TABS:
        page.get_by_role("tab", name=label).click()
        page.wait_for_timeout(3500)
        page.screenshot(path=str(OUT / fname), full_page=True)
        print("saved", fname)
    browser.close()
