# scenario-id: US-09/SC-1
"""SC-1: GET /leave-requests shows paginated list page with leave-request-list element."""
import json

from asb_ui import page_session, screenshot

with page_session() as (page, base_url):
    page.goto(f"{base_url}/leave-requests")
    page.wait_for_load_state("networkidle")

    visible = {
        "leave-request-list": page.is_visible('[data-testid="leave-request-list"]'),
    }

    screenshot(page, "US-09/SC-1")

    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
