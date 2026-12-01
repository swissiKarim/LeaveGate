# scenario-id: US-10/SC-6
"""SC-6: API error (409) is displayed in modal."""
import json
import urllib.request

from asb_ui import page_session, screenshot


def _post(url, data):
    body = json.dumps(data).encode()
    req = urllib.request.Request(
        url,
        method="POST",
        headers={"Content-Type": "application/json"},
        data=body,
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


with page_session() as (page, base_url):
    # Ensure a default employee (id=1) exists
    _post(f"{base_url}/api/seed/employee", {})

    # Pre-create a leave request for the conflicting date range
    status, body = _post(
        f"{base_url}/api/leave-requests",
        {
            "employee_id": 1,
            "type": "homeoffice",
            "start_date": "2025-08-04",
            "end_date": "2025-08-08",
            "reason": "Pre-existing",
        },
    )
    if status in (200, 201):
        lr_id = body["id"]
        # Transition to submitted so overlap check triggers 409
        _post(
            f"{base_url}/api/leave-requests/{lr_id}/status",
            {"status": "submitted"},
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
