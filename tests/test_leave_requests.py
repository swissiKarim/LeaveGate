"""pytest tests covering all leave-request API endpoints (US-06, AC-1 to AC-7)."""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_employee(client, name="Test Emp", email=None, team="Dev", remaining_days=20):
    email = email or f"{name.replace(' ', '').lower()}@example.com"
    resp = client.post("/api/employees", json={
        "name": name, "email": email, "team": team, "remaining_days": remaining_days,
    })
    assert resp.status_code == 201
    return resp.json()["id"]


def _make_lr(client, employee_id, start="2025-10-06", end="2025-10-10",
             lr_type="sick", reason="Test reason"):
    resp = client.post("/api/leave-requests", json={
        "employee_id": employee_id,
        "type": lr_type,
        "start_date": start,
        "end_date": end,
        "reason": reason,
    })
    assert resp.status_code == 201
    return resp.json()


# ---------------------------------------------------------------------------
# AC-1: GET /api/leave-requests – paginated list with filters
# ---------------------------------------------------------------------------

def test_list_leave_requests_empty(client):
    resp = client.get("/api/leave-requests")
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert "total" in data
    assert isinstance(data["items"], list)


def test_list_leave_requests_returns_created(client):
    emp_id = _make_employee(client, "List Emp", "listlr@example.com")
    _make_lr(client, emp_id)
    resp = client.get("/api/leave-requests")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 1
    assert len(data["items"]) >= 1


def test_list_leave_requests_pagination_page_size(client):
    resp = client.get("/api/leave-requests?page=1")
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert len(data["items"]) <= 20


def test_list_leave_requests_filter_status(client):
    emp_id = _make_employee(client, "Filter Status Emp", "filterst@example.com")
    _make_lr(client, emp_id, start="2025-11-03", end="2025-11-07")
    resp = client.get("/api/leave-requests?status=draft")
    assert resp.status_code == 200
    data = resp.json()
    assert all(item["status"] == "draft" for item in data["items"])


def test_list_leave_requests_filter_type(client):
    emp_id = _make_employee(client, "Filter Type Emp", "filtertype@example.com")
    _make_lr(client, emp_id, start="2025-11-10", end="2025-11-14", lr_type="homeoffice")
    resp = client.get("/api/leave-requests?type=homeoffice")
    assert resp.status_code == 200
    data = resp.json()
    assert all(item["type"] == "homeoffice" for item in data["items"])


def test_list_leave_requests_filter_employee_id(client):
    emp_id = _make_employee(client, "Filter EmpID", "filterempid@example.com")
    _make_lr(client, emp_id, start="2025-11-17", end="2025-11-21")
    resp = client.get(f"/api/leave-requests?employee_id={emp_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert all(item["employee_id"] == emp_id for item in data["items"])


def test_list_leave_requests_sort_param(client):
    resp = client.get("/api/leave-requests?sort=start_date")
    assert resp.status_code == 200


def test_list_leave_requests_page_param(client):
    resp = client.get("/api/leave-requests?page=2")
    assert resp.status_code == 200
    assert "items" in resp.json()


def test_list_total_gt_page_size(client):
    """Create 21 leave requests and verify total > 20 and page 1 has 20 items."""
    emp_id = _make_employee(client, "Paginate Emp", "paginate@example.com", remaining_days=30)
    # Use different weeks to avoid overlap; sick type skips quota
    start_dates = [
        "2026-01-05", "2026-01-12", "2026-01-19", "2026-01-26",
        "2026-02-02", "2026-02-09", "2026-02-16", "2026-02-23",
        "2026-03-02", "2026-03-09", "2026-03-16", "2026-03-23",
        "2026-03-30", "2026-04-06", "2026-04-13", "2026-04-20",
        "2026-04-27", "2026-05-04", "2026-05-11", "2026-05-18",
        "2026-05-25",
    ]
    for s in start_dates:
        # end same day (1 workday)
        client.post("/api/leave-requests", json={
            "employee_id": emp_id,
            "type": "sick",
            "start_date": s,
            "end_date": s,
            "reason": "paginate test",
        })
    resp = client.get(f"/api/leave-requests?employee_id={emp_id}")
    data = resp.json()
    assert data["total"] >= 21
    assert len(data["items"]) == 20


# ---------------------------------------------------------------------------
# AC-2: POST /api/leave-requests – create in draft, business rules enforced
# ---------------------------------------------------------------------------

def test_create_leave_request_draft_status(client):
    emp_id = _make_employee(client, "Create Emp", "createlr@example.com")
    resp = client.post("/api/leave-requests", json={
        "employee_id": emp_id,
        "type": "sick",
        "start_date": "2025-10-06",
        "end_date": "2025-10-10",
        "reason": "Flu",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "draft"
    assert data["days"] == 5


def test_create_leave_request_computes_days(client):
    emp_id = _make_employee(client, "Days Emp", "daysemp@example.com")
    resp = client.post("/api/leave-requests", json={
        "employee_id": emp_id,
        "type": "sick",
        "start_date": "2025-10-06",
        "end_date": "2025-10-08",
    })
    assert resp.status_code == 201
    assert resp.json()["days"] == 3


def test_create_leave_request_vacation_quota_exceeded(client):
    emp_id = _make_employee(client, "Quota Emp", "quota@example.com", remaining_days=2)
    resp = client.post("/api/leave-requests", json={
        "employee_id": emp_id,
        "type": "vacation",
        "start_date": "2025-10-06",
        "end_date": "2025-10-10",
    })
    assert resp.status_code == 409
    assert "error" in resp.json()


def test_create_leave_request_overlap_409(client):
    emp_id = _make_employee(client, "Overlap Emp", "overlap@example.com")
    lr = _make_lr(client, emp_id, start="2025-10-06", end="2025-10-10")
    # Submit it so it blocks overlap
    client.post(f"/api/leave-requests/{lr['id']}/status", json={"status": "submitted"})
    # Create overlapping request
    resp = client.post("/api/leave-requests", json={
        "employee_id": emp_id,
        "type": "sick",
        "start_date": "2025-10-07",
        "end_date": "2025-10-09",
    })
    assert resp.status_code == 409
    assert "error" in resp.json()


def test_create_leave_request_unknown_employee_404(client):
    resp = client.post("/api/leave-requests", json={
        "employee_id": 999999,
        "type": "sick",
        "start_date": "2025-10-06",
        "end_date": "2025-10-10",
    })
    assert resp.status_code == 404
    assert "error" in resp.json()


def test_create_leave_request_invalid_date_range(client):
    emp_id = _make_employee(client, "Date Emp", "dateemp@example.com")
    resp = client.post("/api/leave-requests", json={
        "employee_id": emp_id,
        "type": "sick",
        "start_date": "2025-10-10",
        "end_date": "2025-10-06",
    })
    assert resp.status_code == 422
    assert "error" in resp.json()


# ---------------------------------------------------------------------------
# AC-3: GET /api/leave-requests/{id} – single or 404
# ---------------------------------------------------------------------------

def test_get_leave_request_by_id(client):
    emp_id = _make_employee(client, "Get LR Emp", "getlr@example.com")
    lr = _make_lr(client, emp_id)
    resp = client.get(f"/api/leave-requests/{lr['id']}")
    assert resp.status_code == 200
    assert resp.json()["id"] == lr["id"]


def test_get_leave_request_not_found(client):
    resp = client.get("/api/leave-requests/999999")
    assert resp.status_code == 404
    assert "error" in resp.json()


# ---------------------------------------------------------------------------
# AC-4: PATCH /api/leave-requests/{id} – update draft fields
# ---------------------------------------------------------------------------

def test_patch_leave_request_reason(client):
    emp_id = _make_employee(client, "Patch LR Emp", "patchlr@example.com")
    lr = _make_lr(client, emp_id)
    resp = client.patch(f"/api/leave-requests/{lr['id']}", json={"reason": "Updated reason"})
    assert resp.status_code == 200
    assert resp.json()["reason"] == "Updated reason"


def test_patch_leave_request_type(client):
    emp_id = _make_employee(client, "Patch Type Emp", "patchtype@example.com")
    lr = _make_lr(client, emp_id)
    resp = client.patch(f"/api/leave-requests/{lr['id']}", json={"type": "homeoffice"})
    assert resp.status_code == 200
    assert resp.json()["type"] == "homeoffice"


def test_patch_leave_request_not_found(client):
    resp = client.patch("/api/leave-requests/999999", json={"reason": "x"})
    assert resp.status_code == 404
    assert "error" in resp.json()


def test_patch_leave_request_non_draft_409(client):
    emp_id = _make_employee(client, "Patch ND Emp", "patchnd@example.com")
    lr = _make_lr(client, emp_id, start="2025-12-01", end="2025-12-01")
    client.post(f"/api/leave-requests/{lr['id']}/status", json={"status": "submitted"})
    resp = client.patch(f"/api/leave-requests/{lr['id']}", json={"reason": "x"})
    assert resp.status_code == 409
    assert "error" in resp.json()


# ---------------------------------------------------------------------------
# AC-5: DELETE /api/leave-requests/{id} – only draft; 409 otherwise
# ---------------------------------------------------------------------------

def test_delete_draft_leave_request(client):
    emp_id = _make_employee(client, "Delete LR Emp", "deletelr@example.com")
    lr = _make_lr(client, emp_id, start="2025-12-08", end="2025-12-08")
    resp = client.delete(f"/api/leave-requests/{lr['id']}")
    assert resp.status_code == 200
    # Confirm it's gone
    get_resp = client.get(f"/api/leave-requests/{lr['id']}")
    assert get_resp.status_code == 404


def test_delete_submitted_request_409(client):
    emp_id = _make_employee(client, "Delete Sub Emp", "deletesub@example.com")
    lr = _make_lr(client, emp_id, start="2025-12-15", end="2025-12-15")
    client.post(f"/api/leave-requests/{lr['id']}/status", json={"status": "submitted"})
    resp = client.delete(f"/api/leave-requests/{lr['id']}")
    assert resp.status_code == 409
    assert "error" in resp.json()


def test_delete_leave_request_not_found(client):
    resp = client.delete("/api/leave-requests/999999")
    assert resp.status_code == 404
    assert "error" in resp.json()


# ---------------------------------------------------------------------------
# AC-6: POST /api/leave-requests/{id}/status – valid and invalid transitions
# ---------------------------------------------------------------------------

def test_status_transition_draft_to_submitted(client):
    emp_id = _make_employee(client, "Trans Emp", "trans@example.com")
    lr = _make_lr(client, emp_id, start="2025-12-22", end="2025-12-22")
    resp = client.post(f"/api/leave-requests/{lr['id']}/status", json={"status": "submitted"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "submitted"


def test_status_transition_submitted_to_approved(client):
    emp_id = _make_employee(client, "Trans Appr Emp", "transappr@example.com")
    lr = _make_lr(client, emp_id, start="2025-12-29", end="2025-12-29")
    client.post(f"/api/leave-requests/{lr['id']}/status", json={"status": "submitted"})
    resp = client.post(f"/api/leave-requests/{lr['id']}/status", json={"status": "approved"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"


def test_status_transition_invalid_409(client):
    emp_id = _make_employee(client, "Invalid Trans Emp", "invalidtrans@example.com")
    lr = _make_lr(client, emp_id, start="2026-01-05", end="2026-01-05")
    # draft -> approved is not allowed (must go via submitted)
    resp = client.post(f"/api/leave-requests/{lr['id']}/status", json={"status": "approved"})
    assert resp.status_code == 409
    assert "error" in resp.json()


def test_status_transition_not_found_404(client):
    resp = client.post("/api/leave-requests/999999/status", json={"status": "submitted"})
    assert resp.status_code == 404
    assert "error" in resp.json()


def test_status_transition_rejected_to_any_409(client):
    emp_id = _make_employee(client, "Reject Trans Emp", "rejecttrans@example.com")
    lr = _make_lr(client, emp_id, start="2026-01-12", end="2026-01-12")
    client.post(f"/api/leave-requests/{lr['id']}/status", json={"status": "submitted"})
    client.post(f"/api/leave-requests/{lr['id']}/status", json={"status": "rejected"})
    resp = client.post(f"/api/leave-requests/{lr['id']}/status", json={"status": "submitted"})
    assert resp.status_code == 409
    assert "error" in resp.json()


# ---------------------------------------------------------------------------
# AC-7: Error shapes – 404 and 409 always contain "error" key
# ---------------------------------------------------------------------------

def test_404_error_shape(client):
    resp = client.get("/api/leave-requests/999999")
    assert resp.status_code == 404
    assert "error" in resp.json()


def test_409_delete_error_shape(client):
    emp_id = _make_employee(client, "Shape Del Emp", "shapedel@example.com")
    lr = _make_lr(client, emp_id, start="2026-01-19", end="2026-01-19")
    client.post(f"/api/leave-requests/{lr['id']}/status", json={"status": "submitted"})
    resp = client.delete(f"/api/leave-requests/{lr['id']}")
    assert resp.status_code == 409
    assert "error" in resp.json()


def test_409_transition_error_shape(client):
    emp_id = _make_employee(client, "Shape Trans Emp", "shapetrans@example.com")
    lr = _make_lr(client, emp_id, start="2026-01-26", end="2026-01-26")
    resp = client.post(f"/api/leave-requests/{lr['id']}/status", json={"status": "approved"})
    assert resp.status_code == 409
    assert "error" in resp.json()
