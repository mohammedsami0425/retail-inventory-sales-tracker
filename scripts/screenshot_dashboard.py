"""Screenshot the Streamlit dashboard (requires playwright + a running app).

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

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1500, "height": 1000})
    page.goto(URL, wait_until="networkidle", timeout=120_000)
    page.wait_for_selector("text=Analytics Tracker", timeout=180_000)
    page.wait_for_timeout(8000)
    page.evaluate("""async () => { const m=document.querySelector('[data-testid="stMain"]');
      for(let y=0;y<m.scrollHeight;y+=700){m.scrollTop=y;
        await new Promise(r=>setTimeout(r,400));} m.scrollTop=0;}""")
    page.wait_for_timeout(2000)
    page.screenshot(path=str(OUT / "dashboard-top.png"))
    h = page.evaluate(
        "() => document.querySelector('[data-testid=\"stMain\"]').scrollHeight")
    page.set_viewport_size({"width": 1500, "height": min(h + 40, 14000)})
    page.wait_for_timeout(4000)
    page.screenshot(path=str(OUT / "dashboard-v2-full.png"))
    print("saved dashboard-top.png, dashboard-v2-full.png")
    browser.close()
