# scenario-id: US-09/SC-2
"""SC-2: Filter parameters preserved in URL after reload – GET /leave-requests?status=draft contains 'draft'."""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8080"))

# Seed: create an employee and a draft leave request so the page has content
try:
    emp_req = urllib.request.Request(
        base_url + "/api/employees",
        data=json.dumps({
            "name": "SC2 Employee",
            "email": "sc2emp@example.com",
            "team": "QA",
            "remaining_days": 20,
        }).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(emp_req) as r:
        emp_id = json.loads(r.read())["id"]
except Exception:
    emp_id = None

if emp_id:
    try:
        lr_req = urllib.request.Request(
            base_url + "/api/leave-requests",
            data=json.dumps({
                "employee_id": emp_id,
                "type": "sick",
                "start_date": "2025-10-06",
                "end_date": "2025-10-06",
                "reason": "SC2 test draft",
            }).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(lr_req)
    except Exception:  # noqa: S110
        pass

# Now GET /leave-requests?status=draft – filter param preserved, body contains "draft"
url = base_url + "/leave-requests?status=draft"
with urllib.request.urlopen(urllib.request.Request(url)) as resp:
    status = resp.status
    body = resp.read().decode("utf-8", errors="replace")

print(json.dumps({
    "status": status,
    "headers": {},
    "body": body,
}))
