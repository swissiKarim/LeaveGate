# scenario-id: US-10/SC-4
"""SC-4: Modal closes when Escape key is pressed."""
import json

from asb_ui import page_session, screenshot

with page_session() as (page, base_url):
    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")

    # Open the modal
    page.click('[data-testid="open-new-request-modal"]')
    page.wait_for_selector('[data-testid="modal-type"]', state="visible")

    # Press Escape to close
    page.keyboard.press("Escape")
    page.wait_for_selector('[data-testid="modal-type"]', state="hidden")

    visible = {
        "modal-type": page.is_visible('[data-testid="modal-type"]'),
    }

    screenshot(page, "US-10/SC-4")

    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
