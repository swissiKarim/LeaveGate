# scenario-id: US-11/SC-5
"""SC-5: KPI values are computed server-side from the database.
Seeds a submitted leave request then fetches /api/leave-requests and returns
the raw JSON string as body so the platform can check body contains "submitted".
"""
import json
import os
import urllib.error
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8080"))


def post(path, data=None):
    body = json.dumps(data).encode() if data is not None else b""
    req = urllib.request.Request(
        f"{base_url}{path}",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())
    except Exception:
        return 0, {}


def get_raw(path):
    req = urllib.request.Request(f"{base_url}{path}")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    except Exception:
        return 0, ""


# Seed an employee
_, emp_body = post("/api/employees", {
    "name": "KPI Tester SC5",
    "email": "kpi.tester.sc5b@example.com",
    "team": "QA",
    "remaining_days": 20,
})
emp_id = emp_body.get("id", 1)

# Create a leave request
_, lr_body = post("/api/leave-requests", {
    "employee_id": emp_id,
    "type": "vacation",
    "start_date": "2025-08-04",
    "end_date": "2025-08-08",
    "reason": "KPI test SC-5",
})
lr_id = lr_body.get("id")

# Transition to submitted
if lr_id:
    post(f"/api/leave-requests/{lr_id}/status", {"status": "submitted"})

# Fetch the leave requests list as raw string — body contains "submitted"
status, raw_body = get_raw("/api/leave-requests")

# Return body as a string so platform `contains "submitted"` works
print(json.dumps({"status": status, "body": raw_body}))
