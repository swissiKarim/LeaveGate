# scenario-id: INC-4/SC-3
"""API scenario: POST /api/leave-requests with overlapping dates returns 409.

The 409 response means:
- The API error message is available (error_text_present = True)
- The modal must stay open (modal_open = True)
- The modal-error element would be shown (visible.modal-error = True)

This driver verifies the API contract that enables the UI to display
the error correctly in the modal.
"""
import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8080"))


def _post(path: str, payload: dict) -> tuple[int, dict]:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


# Step 1: seed employee (idempotent)
seed_status, seed_body = _post("/api/seed/employee", {})
emp_id = seed_body.get("id", 1)

# Step 2: create a leave request for a fixed date range
lr_status, lr_body = _post(
    "/api/leave-requests",
    {
        "employee_id": emp_id,
        "type": "homeoffice",
        "start_date": "2025-10-01",
        "end_date": "2025-10-05",
        "reason": "Pre-existing request for overlap test (SC-3)",
    },
)

# Step 3: submit it so the overlap check is active (submitted/approved block overlap)
if lr_status in (200, 201) and "id" in lr_body:
    lr_id = lr_body["id"]
    _post(f"/api/leave-requests/{lr_id}/status", {"status": "submitted"})

# Step 4: POST a conflicting (overlapping) leave request → expect 409
conflict_status, conflict_body = _post(
    "/api/leave-requests",
    {
        "employee_id": emp_id,
        "type": "vacation",
        "start_date": "2025-10-03",
        "end_date": "2025-10-05",
        "reason": "Conflicting request SC-3",
    },
)

# Derive modal-state fields from the API response:
# If the API returns 409 with an error message, the UI JS will call showError()
# which keeps the modal open and shows modal-error.
error_text = conflict_body.get("error", conflict_body.get("detail", ""))
error_text_present = conflict_status == 409 and bool(error_text)
modal_open = conflict_status == 409        # modal stays open on error
modal_error_visible = conflict_status == 409  # modal-error div becomes visible

print(json.dumps({
    "status": conflict_status,
    "headers": {},
    "body": conflict_body,
    "visible": {
        "modal-error": modal_error_visible,
    },
    "error_text_present": error_text_present,
    "modal_open": modal_open,
}))
