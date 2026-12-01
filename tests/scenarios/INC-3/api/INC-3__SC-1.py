# scenario-id: INC-3/SC-1
"""SC-1: POST /api/leave-requests creates request in draft status."""
import json
import os
import urllib.error
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8080"))


def _post(url, data):
    body = json.dumps(data).encode()
    req = urllib.request.Request(
        url, data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


# Create an employee to attach the leave request to
_, emp = _post(f"{base_url}/api/employees", {
    "name": "INC3 SC1 Employee",
    "email": "inc3sc1@example.com",
    "team": "QA",
    "remaining_days": 20,
})

# POST a valid leave request (sick, Mon–Fri = 5 workdays)
http_status, body = _post(f"{base_url}/api/leave-requests", {
    "employee_id": emp["id"],
    "type": "sick",
    "start_date": "2027-03-01",
    "end_date": "2027-03-05",
    "reason": "INC-3 SC-1 regression test",
})

# Output: top-level "status" is the leave request status (what the PO then checks)
print(json.dumps({"status": body.get("status", "")}))
