# scenario-id: US-06/SC-3
"""SC-3: POST /api/leave-requests creates request in draft status with correct days."""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8080"))


def _post(url, data):
    body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body,
                                 headers={"Content-Type": "application/json"},
                                 method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


# Create employee
_, emp = _post(f"{base_url}/api/employees",
               {"name": "SC3 LR Emp", "email": "sc3lr@x.com", "team": "Dev", "remaining_days": 20})

# Create leave request Mon–Fri = 5 workdays
status, body = _post(f"{base_url}/api/leave-requests",
                     {"employee_id": emp["id"], "type": "sick",
                      "start_date": "2027-02-01", "end_date": "2027-02-05",
                      "reason": "SC3 test"})

print(json.dumps({"status": status, "body": body}))
