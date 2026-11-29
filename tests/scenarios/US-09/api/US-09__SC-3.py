# scenario-id: US-09/SC-3
"""SC-3: GET /leave-requests/{id} shows detail page with all fields and status."""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8080"))

# Seed: create employee + leave request
try:
    emp_req = urllib.request.Request(
        base_url + "/api/employees",
        data=json.dumps({
            "name": "SC3 Employee",
            "email": "sc3emp@example.com",
            "team": "Engineering",
            "remaining_days": 20,
        }).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(emp_req) as r:
        emp_id = json.loads(r.read())["id"]
except Exception:
    emp_id = None

lr_id = None
if emp_id:
    try:
        lr_req = urllib.request.Request(
            base_url + "/api/leave-requests",
            data=json.dumps({
                "employee_id": emp_id,
                "type": "vacation",
                "start_date": "2025-11-03",
                "end_date": "2025-11-07",
                "reason": "SC3 annual leave",
            }).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(lr_req) as r:
            lr_id = json.loads(r.read())["id"]
    except Exception:  # noqa: S110
        pass

if lr_id is None:
    # Fall back to id=1 if seeding failed
    lr_id = 1

url = base_url + f"/leave-requests/{lr_id}"
with urllib.request.urlopen(urllib.request.Request(url)) as resp:
    status = resp.status
    body = resp.read().decode("utf-8", errors="replace")

print(json.dumps({
    "status": status,
    "headers": {},
    "body": body,
}))
