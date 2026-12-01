# scenario-id: INC-4/SC-2
"""UI scenario: 409-Fehler beim Speichern eines neuen Antrags wird im Modal angezeigt.

Journey:
1. Seed an employee and pre-create a submitted leave request for 2025-06-10..2025-06-12
   so the overlap check will trigger HTTP 409 for the same dates.
2. Open the "Neuer Antrag" modal via open-new-request-modal.
3. Select type=vacation, fill start=2025-06-10, end=2025-06-12, reason=Testantrag.
4. Submit – the API returns 409, the modal must stay open and show modal-error.

then fields: visible.modal-error, error_text_present, visible.modal-submit
"""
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
    # Seed a default employee (idempotent)
    _, seed_body = _post(f"{base_url}/api/seed/employee", {})
    emp_id = seed_body.get("id", 1)

    # Pre-create a leave request covering 2025-06-10..2025-06-12 and submit it
    # so the overlap check triggers 409 when we try the same dates.
    status, body = _post(
        f"{base_url}/api/leave-requests",
        {
            "employee_id": emp_id,
            "type": "homeoffice",
            "start_date": "2025-06-10",
            "end_date": "2025-06-12",
            "reason": "Pre-existing for overlap test",
        },
    )
    if status in (200, 201) and "id" in body:
        lr_id = body["id"]
        _post(
            f"{base_url}/api/leave-requests/{lr_id}/status",
            {"status": "submitted"},
        )

    # Navigate to dashboard (preview path)
    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")

    # Interaction 1: click open-new-request-modal
    page.click('[data-testid="open-new-request-modal"]')
    page.wait_for_selector('[data-testid="modal-type"]', state="visible")

    # Interaction 2: select modal-type = vacation
    page.select_option('[data-testid="modal-type"]', "vacation")

    # Interaction 3: type modal-start-date = 2025-06-10
    page.fill('[data-testid="modal-start-date"]', "2025-06-10")

    # Interaction 4: type modal-end-date = 2025-06-12
    page.fill('[data-testid="modal-end-date"]', "2025-06-12")

    # Interaction 5: type modal-reason = Testantrag
    page.fill('[data-testid="modal-reason"]', "Testantrag")

    # Submit the form — expects 409 → modal stays open, modal-error appears
    page.click('[data-testid="modal-submit"]')

    # Wait for error element to become visible
    page.wait_for_selector('[data-testid="modal-error"]', state="visible", timeout=10000)

    modal_error_visible = page.is_visible('[data-testid="modal-error"]')
    modal_submit_visible = page.is_visible('[data-testid="modal-submit"]')

    # Gather error text from modal-error element
    error_text = ""
    try:
        error_text = page.inner_text('[data-testid="modal-error"]').strip()
    except Exception:
        pass

    error_text_present = modal_error_visible and bool(error_text)

    screenshot(page, "INC-4/SC-2")

    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": {
            "modal-error": modal_error_visible,
            "modal-submit": modal_submit_visible,
        },
        "error_text_present": error_text_present,
    }))
