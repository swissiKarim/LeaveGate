# scenario-id: US-10/SC-6
"""SC-6: API error (409) is displayed in modal."""
import json

import requests as _requests
from asb_ui import page_session, screenshot

with page_session() as (page, base_url):
    # Ensure a default employee (id=1) exists
    _requests.post(f"{base_url}/api/seed/employee", timeout=10)

    # Pre-create a submitted leave request for the same date range to trigger 409
    # First create as draft, then submit it
    create_resp = _requests.post(
        f"{base_url}/api/leave-requests",
        json={
            "employee_id": 1,
            "type": "homeoffice",
            "start_date": "2025-08-04",
            "end_date": "2025-08-08",
            "reason": "Pre-existing",
        },
        timeout=10,
    )
    if create_resp.status_code == 201:
        lr_id = create_resp.json()["id"]
        _requests.post(
            f"{base_url}/api/leave-requests/{lr_id}/status",
            json={"status": "submitted"},
            timeout=10,
        )

    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")

    # Open modal
    page.click('[data-testid="open-new-request-modal"]')
    page.wait_for_selector('[data-testid="modal-type"]', state="visible")

    # Fill in conflicting date range
    page.select_option('[data-testid="modal-type"]', "homeoffice")
    page.fill('[data-testid="modal-start-date"]', "2025-08-04")
    page.fill('[data-testid="modal-end-date"]', "2025-08-08")
    page.fill('[data-testid="modal-reason"]', "Conflict")

    # Submit
    page.click('[data-testid="modal-submit"]')

    # Wait for error box to appear
    page.wait_for_selector('[data-testid="modal-error"]', state="visible")

    visible = {
        "modal-error": page.is_visible('[data-testid="modal-error"]'),
    }

    screenshot(page, "US-10/SC-6")

    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
