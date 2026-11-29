# scenario-id: US-11/SC-4
"""SC-4: KPI tiles and chart have data-testid attributes."""
import json

from asb_ui import page_session, screenshot

with page_session() as (page, base_url):
    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")

    visible = {
        "kpi-open-requests":      page.is_visible('[data-testid="kpi-open-requests"]'),
        "chart-requests-by-type": page.is_visible('[data-testid="chart-requests-by-type"]'),
    }

    screenshot(page, "US-11/SC-4")

    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
