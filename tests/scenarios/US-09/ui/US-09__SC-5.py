# scenario-id: US-09/SC-5
"""SC-5: Each row in leave-requests list has a link to detail page."""
import json

from asb_ui import page_session, screenshot

with page_session() as (page, base_url):
    import urllib.request as _urllib

    # Seed: create employee + leave request via API so list is non-empty
    _base = base_url
    try:
        import json as _json
        _emp = _urllib.Request(
            _base + "/api/employees",
            data=_json.dumps({
                "name": "SC5 Employee",
                "email": "sc5emp@example.com",
                "team": "QA",
                "remaining_days": 20,
            }).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with _urllib.urlopen(_emp) as _r:
            _emp_id = _json.loads(_r.read())["id"]
        _lr = _urllib.Request(
            _base + "/api/leave-requests",
            data=_json.dumps({
                "employee_id": _emp_id,
                "type": "sick",
                "start_date": "2025-10-13",
                "end_date": "2025-10-13",
                "reason": "SC5 test",
            }).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        _urllib.urlopen(_lr)
    except Exception:  # noqa: S110
        pass

    page.goto(f"{base_url}/leave-requests")
    page.wait_for_load_state("networkidle")

    visible = {
        "leave-request-list": page.is_visible('[data-testid="leave-request-list"]'),
        "leave-request-detail-link": page.is_visible('[data-testid="leave-request-detail-link"]'),
    }

    screenshot(page, "US-09/SC-5")

    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
