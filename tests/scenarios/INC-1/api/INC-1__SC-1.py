# scenario-id: INC-1/SC-1
"""API scenario: POST /api/leave-requests succeeds with status 200.

Resolves the contradiction between the manual 404 report and the passed
POST-API scenario.  Root cause: the modal sent employee_id=1 but no
employee existed in a fresh DB → 404 "Employee not found".  Fix:
  1. POST /api/leave-requests now returns 200 (was 201).
  2. The modal JS seeds the employee via /api/seed/employee before posting.

This driver seeds the employee, then POSTs a homeoffice leave request and
reports the HTTP status so the platform can assert `status equals 200`.
"""
import json
import os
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

# Step 2: POST a homeoffice leave request (Mon–Fri week, no quota check)
lr_status, lr_body = _post(
    "/api/leave-requests",
    {
        "employee_id": seed_body.get("id", 1),
        "type": "homeoffice",
        "start_date": "2024-11-25",
        "end_date": "2024-11-29",
        "reason": "Homeoffice-Woche",
    },
)

print(json.dumps({"status": lr_status}))
