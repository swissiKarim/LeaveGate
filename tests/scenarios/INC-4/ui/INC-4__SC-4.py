# scenario-id: INC-4/SC-4
"""UI scenario: 409-Fehler beim Speichern eines neuen Antrags wird im Modal angezeigt."""
import json
import urllib.error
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
    # Ensure a default employee exists
    _post(f"{base_url}/api/seed/employee", {})

    # Pre-create a leave request for the conflicting date range
    status, body = _post(
        f"{base_url}/api/leave-requests",
        {
            "employee_id": 1,
            "type": "vacation",
            "start_date": "2025-06-10",
            "end_date": "2025-06-12",
            "reason": "Pre-existing SC-4",
        },
    )
    if status in (200, 201) and "id" in body:
        lr_id = body["id"]
        # Transition to submitted so overlap check triggers 409
        _post(
            f"{base_url}/api/leave-requests/{lr_id}/status",
            {"status": "submitted"},
        )

    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")

    # Open modal via data-testid
    page.click('[data-testid="open-new-request-modal"]')
    page.wait_for_selector('[data-testid="modal-type"]', state="visible")

    # Fill in conflicting date range (same as the pre-existing request)
    page.select_option('[data-testid="modal-type"]', "vacation")
    page.fill('[data-testid="modal-start-date"]', "2025-06-10")
    page.fill('[data-testid="modal-end-date"]', "2025-06-12")
    page.fill('[data-testid="modal-reason"]', "Testantrag")

    # Submit
    page.click('[data-testid="modal-submit"]')

    # Wait for error box to appear — modal must stay open
    page.wait_for_selector('[data-testid="modal-error"]', state="visible", timeout=8000)

    body_text = page.inner_text("body")
    visible = {
        "modal-error": page.is_visible('[data-testid="modal-error"]'),
        "modal-submit": page.is_visible('[data-testid="modal-submit"]'),
    }
    error_text = page.inner_text('[data-testid="modal-error"]') if visible["modal-error"] else ""
    error_text_present = bool(error_text.strip())

    screenshot(page, "INC-4/SC-4")

    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": body_text,
        "visible": visible,
        "error_text_present": error_text_present,
    }))
