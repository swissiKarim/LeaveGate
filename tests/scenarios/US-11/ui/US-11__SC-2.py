# scenario-id: US-11/SC-2
"""SC-2: Dashboard shows four KPI tiles with correct data-testid attributes."""
import json

from asb_ui import page_session, screenshot

with page_session() as (page, base_url):
    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")

    visible = {
        "kpi-open-requests":     page.is_visible('[data-testid="kpi-open-requests"]'),
        "kpi-approved-month":    page.is_visible('[data-testid="kpi-approved-month"]'),
        "kpi-rejected-month":    page.is_visible('[data-testid="kpi-rejected-month"]'),
        "kpi-low-remaining-days": page.is_visible('[data-testid="kpi-low-remaining-days"]'),
    }

    screenshot(page, "US-11/SC-2")

    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
