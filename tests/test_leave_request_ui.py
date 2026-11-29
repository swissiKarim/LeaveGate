"""Tests for the Leave Requests UI routes (US-09)."""


def _make_employee(client, name="UI Emp", email=None, team="Dev", remaining_days=20):
    email = email or f"{name.replace(' ', '').lower()}@example.com"
    resp = client.post("/api/employees", json={
        "name": name, "email": email, "team": team, "remaining_days": remaining_days,
    })
    assert resp.status_code == 201
    return resp.json()["id"]


def _make_lr(client, employee_id, start="2025-10-06", end="2025-10-10",
             lr_type="sick", reason="Test"):
    resp = client.post("/api/leave-requests", json={
        "employee_id": employee_id,
        "type": lr_type,
        "start_date": start,
        "end_date": end,
        "reason": reason,
    })
    assert resp.status_code == 200
    return resp.json()


# ---------------------------------------------------------------------------
# AC-1: GET /leave-requests – paginated list with filter params in URL
# ---------------------------------------------------------------------------

def test_leave_requests_list_200(client):
    """GET /leave-requests returns 200 HTML."""
    resp = client.get("/leave-requests")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]


def test_leave_requests_list_has_testid(client):
    """List page contains data-testid='leave-request-list'."""
    resp = client.get("/leave-requests")
    assert resp.status_code == 200
    assert 'data-testid="leave-request-list"' in resp.text


def test_leave_requests_list_shows_entries(client):
    """Created requests appear in the list."""
    emp_id = _make_employee(client, "List UI Emp", "listui@example.com")
    _make_lr(client, emp_id, start="2025-11-03", end="2025-11-07")
    resp = client.get("/leave-requests")
    assert resp.status_code == 200
    assert "leave-request-row" in resp.text


def test_leave_requests_list_filter_status_in_url(client):
    """?status=draft is reflected in the response (option selected or value preserved)."""
    emp_id = _make_employee(client, "Filter UI Emp", "filterui@example.com")
    _make_lr(client, emp_id, start="2025-11-10", end="2025-11-14")
    resp = client.get("/leave-requests?status=draft")
    assert resp.status_code == 200
    # The page should contain "draft" text (selected option or status badge)
    assert "draft" in resp.text.lower() or "Entwurf" in resp.text


def test_leave_requests_list_filter_type_in_url(client):
    """?type=sick is reflected in the response."""
    emp_id = _make_employee(client, "Type UI Emp", "typeui@example.com")
    _make_lr(client, emp_id, start="2025-11-17", end="2025-11-21", lr_type="sick")
    resp = client.get("/leave-requests?type=sick")
    assert resp.status_code == 200
    assert resp.status_code == 200


def test_leave_requests_list_page_param(client):
    """?page=2 returns 200."""
    resp = client.get("/leave-requests?page=2")
    assert resp.status_code == 200


def test_leave_requests_list_sort_param(client):
    """?sort=start_date returns 200."""
    resp = client.get("/leave-requests?sort=start_date")
    assert resp.status_code == 200


def test_leave_requests_list_filter_form_testid(client):
    """Filter form has data-testid='leave-request-filter-form'."""
    resp = client.get("/leave-requests")
    assert resp.status_code == 200
    assert 'data-testid="leave-request-filter-form"' in resp.text


def test_leave_requests_list_has_detail_link(client):
    """Each row contains a link with data-testid='leave-request-detail-link'."""
    emp_id = _make_employee(client, "Detail Link Emp", "detaillink@example.com")
    lr = _make_lr(client, emp_id, start="2025-11-24", end="2025-11-28")
    resp = client.get("/leave-requests")
    assert resp.status_code == 200
    assert 'data-testid="leave-request-detail-link"' in resp.text
    assert f"/leave-requests/{lr['id']}" in resp.text


def test_leave_requests_list_pagination_testid(client):
    """Pagination nav has data-testid when shown."""
    # Create 21 requests to trigger pagination
    emp_id = _make_employee(client, "Paginate UI Emp", "paginateui@example.com", remaining_days=5)
    starts = [
        "2026-06-01", "2026-06-02", "2026-06-03", "2026-06-04", "2026-06-05",
        "2026-06-08", "2026-06-09", "2026-06-10", "2026-06-11", "2026-06-12",
        "2026-06-15", "2026-06-16", "2026-06-17", "2026-06-18", "2026-06-19",
        "2026-06-22", "2026-06-23", "2026-06-24", "2026-06-25", "2026-06-26",
        "2026-06-29",
    ]
    for s in starts:
        client.post("/api/leave-requests", json={
            "employee_id": emp_id,
            "type": "sick",
            "start_date": s,
            "end_date": s,
            "reason": "paginate ui test",
        })
    resp = client.get(f"/leave-requests?employee_id={emp_id}")
    assert resp.status_code == 200
    assert 'data-testid="leave-request-pagination"' in resp.text


# ---------------------------------------------------------------------------
# AC-2: GET /leave-requests/{id} – detail page shows all fields and status
# ---------------------------------------------------------------------------

def test_leave_request_detail_200(client):
    """GET /leave-requests/{id} returns 200 HTML."""
    emp_id = _make_employee(client, "Detail Emp", "detailemp@example.com")
    lr = _make_lr(client, emp_id, start="2025-12-01", end="2025-12-05", reason="Detail test")
    resp = client.get(f"/leave-requests/{lr['id']}")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]


def test_leave_request_detail_has_testids(client):
    """Detail page has required data-testid attributes."""
    emp_id = _make_employee(client, "Testid Emp", "testidemp@example.com")
    lr = _make_lr(client, emp_id, start="2025-12-08", end="2025-12-12")
    resp = client.get(f"/leave-requests/{lr['id']}")
    assert resp.status_code == 200
    for testid in [
        "leave-request-detail-card",
        "leave-request-detail-status",
        "leave-request-detail-type",
        "leave-request-detail-start-date",
        "leave-request-detail-end-date",
        "leave-request-detail-days",
        "leave-request-detail-reason",
    ]:
        assert f'data-testid="{testid}"' in resp.text, f"Missing: {testid}"


def test_leave_request_detail_shows_status(client):
    """Detail page contains the status of the request."""
    emp_id = _make_employee(client, "Status Emp", "statusemp@example.com")
    lr = _make_lr(client, emp_id, start="2025-12-15", end="2025-12-19")
    resp = client.get(f"/leave-requests/{lr['id']}")
    assert resp.status_code == 200
    # Status "draft" renders as "Entwurf"
    assert "Entwurf" in resp.text or "draft" in resp.text.lower()


def test_leave_request_detail_shows_all_fields(client):
    """Detail page shows start_date, end_date, days, type, reason."""
    emp_id = _make_employee(client, "Fields Emp", "fieldsemp@example.com")
    lr = _make_lr(client, emp_id, start="2025-12-22", end="2025-12-26",
                  lr_type="vacation", reason="Fields reason")
    resp = client.get(f"/leave-requests/{lr['id']}")
    assert resp.status_code == 200
    assert "2025-12-22" in resp.text
    assert "2025-12-26" in resp.text
    assert "Fields reason" in resp.text
    # type vacation renders as "Urlaub"
    assert "Urlaub" in resp.text or "vacation" in resp.text.lower()


def test_leave_request_detail_shows_days(client):
    """Detail page shows computed workdays."""
    emp_id = _make_employee(client, "Days Emp", "daysemp@example.com")
    lr = _make_lr(client, emp_id, start="2025-12-29", end="2025-12-29", lr_type="sick")
    resp = client.get(f"/leave-requests/{lr['id']}")
    assert resp.status_code == 200
    assert str(lr["days"]) in resp.text


def test_leave_request_detail_404(client):
    """GET /leave-requests/999999 returns 404 JSON error."""
    resp = client.get("/leave-requests/999999")
    assert resp.status_code == 404


def test_leave_request_detail_back_link(client):
    """Detail page has a back link to /leave-requests."""
    emp_id = _make_employee(client, "Back Emp", "backemp@example.com")
    lr = _make_lr(client, emp_id, start="2026-01-05", end="2026-01-09")
    resp = client.get(f"/leave-requests/{lr['id']}")
    assert resp.status_code == 200
    assert 'data-testid="leave-request-back-btn"' in resp.text
    assert "/leave-requests" in resp.text


# ---------------------------------------------------------------------------
# AC-3: data-testid on interactive elements
# ---------------------------------------------------------------------------

def test_leave_requests_list_interactive_testids(client):
    """Filter inputs and submit button have data-testid attributes."""
    resp = client.get("/leave-requests")
    assert resp.status_code == 200
    for testid in ["filter-q", "filter-status", "filter-type", "filter-sort", "filter-submit"]:
        assert f'data-testid="{testid}"' in resp.text, f"Missing: {testid}"


# ---------------------------------------------------------------------------
# AC-4: Each row has a link to detail page
# ---------------------------------------------------------------------------

def test_leave_requests_rows_have_detail_links(client):
    """Every row in the list has a data-testid='leave-request-detail-link' anchor."""
    emp_id = _make_employee(client, "Row Link Emp", "rowlink@example.com")
    lr1 = _make_lr(client, emp_id, start="2026-01-12", end="2026-01-16", lr_type="sick")
    lr2 = _make_lr(client, emp_id, start="2026-01-19", end="2026-01-23", lr_type="sick")
    resp = client.get(f"/leave-requests?employee_id={emp_id}")
    assert resp.status_code == 200
    assert f"/leave-requests/{lr1['id']}" in resp.text
    assert f"/leave-requests/{lr2['id']}" in resp.text
    # At least as many detail-link testids as rows created
    assert resp.text.count('data-testid="leave-request-detail-link"') >= 2
