# scenario-id: US-10/SC-5
"""SC-5: Successful save shows toast and closes modal."""
import json
import urllib.request

from asb_ui import page_session, screenshot

with page_session() as (page, base_url):
    # Ensure a default employee (id=1) exists so the POST can succeed
    urllib.request.urlopen(
        urllib.request.Request(
            f"{base_url}/api/seed/employee",
            method="POST",
            headers={"Content-Type": "application/json"},
            data=b"{}",
        ),
        timeout=10,
    )

    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")

    # Open modal
    page.click('[data-testid="open-new-request-modal"]')
    page.wait_for_selector('[data-testid="modal-type"]', state="visible")

    # Fill in the form (use homeoffice to avoid vacation-quota issues)
    page.select_option('[data-testid="modal-type"]', "homeoffice")
    page.fill('[data-testid="modal-start-date"]', "2025-10-06")
    page.fill('[data-testid="modal-end-date"]', "2025-10-10")
    page.fill('[data-testid="modal-reason"]', "Holiday")

    # Submit
    page.click('[data-testid="modal-submit"]')

    # Wait for toast to appear
    page.wait_for_selector('[data-testid="toast-success"]', state="visible")

    visible = {
        "toast-success": page.is_visible('[data-testid="toast-success"]'),
    }

    screenshot(page, "US-10/SC-5")

    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
