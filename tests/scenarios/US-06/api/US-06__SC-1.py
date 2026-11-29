# scenario-id: US-06/SC-1
"""SC-1: GET /api/leave-requests returns paginated list with total > 20."""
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


def _get(url):
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


# Create an employee
_, emp = _post(f"{base_url}/api/employees",
               {"name": "SC1 LR Emp", "email": "sc1lr@x.com", "team": "Dev", "remaining_days": 30})

# Create 21 leave requests (sick type, different weeks)
weeks = [
    ("2026-02-02", "2026-02-02"), ("2026-02-09", "2026-02-09"),
    ("2026-02-16", "2026-02-16"), ("2026-02-23", "2026-02-23"),
    ("2026-03-02", "2026-03-02"), ("2026-03-09", "2026-03-09"),
    ("2026-03-16", "2026-03-16"), ("2026-03-23", "2026-03-23"),
    ("2026-03-30", "2026-03-30"), ("2026-04-06", "2026-04-06"),
    ("2026-04-13", "2026-04-13"), ("2026-04-20", "2026-04-20"),
    ("2026-04-27", "2026-04-27"), ("2026-05-04", "2026-05-04"),
    ("2026-05-11", "2026-05-11"), ("2026-05-18", "2026-05-18"),
    ("2026-05-25", "2026-05-25"), ("2026-06-01", "2026-06-01"),
    ("2026-06-08", "2026-06-08"), ("2026-06-15", "2026-06-15"),
    ("2026-06-22", "2026-06-22"),
]
for s, e in weeks:
    _post(f"{base_url}/api/leave-requests",
          {"employee_id": emp["id"], "type": "sick",
           "start_date": s, "end_date": e, "reason": "SC1 test"})

status, body = _get(f"{base_url}/api/leave-requests")

print(json.dumps({"status": status, "body": body}))
