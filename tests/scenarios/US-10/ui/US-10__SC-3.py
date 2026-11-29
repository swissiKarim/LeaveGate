# scenario-id: US-10/SC-3
"""SC-3: Modal contains form with type, start_date, end_date, reason fields."""
import json

from asb_ui import page_session, screenshot

with page_session() as (page, base_url):
    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")

    # Click the button to open the modal
    page.click('[data-testid="open-new-request-modal"]')
    page.wait_for_selector('[data-testid="modal-type"]', state="visible")

    visible = {
        "modal-type":       page.is_visible('[data-testid="modal-type"]'),
        "modal-start-date": page.is_visible('[data-testid="modal-start-date"]'),
        "modal-end-date":   page.is_visible('[data-testid="modal-end-date"]'),
        "modal-reason":     page.is_visible('[data-testid="modal-reason"]'),
    }

    screenshot(page, "US-10/SC-3")

    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
