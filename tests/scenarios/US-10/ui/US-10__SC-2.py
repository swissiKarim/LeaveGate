# scenario-id: US-10/SC-2
"""SC-2: Leave-requests list has button to open new request modal."""
import json

from asb_ui import page_session, screenshot

with page_session() as (page, base_url):
    page.goto(base_url + "/leave-requests")
    page.wait_for_load_state("networkidle")

    visible = {
        "open-new-request-modal": page.is_visible('[data-testid="open-new-request-modal"]'),
    }

    screenshot(page, "US-10/SC-2")

    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
