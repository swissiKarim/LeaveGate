# scenario-id: US-06/SC-4
"""SC-4: GET /api/leave-requests/{id} returns existing request.
The PO then-condition checks body.id equals 1, so we GET the first leave request
which is guaranteed to exist (created by earlier scenario runs).
If running in isolation we seed one first.
"""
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


# Try fetching id=1 first (exists when other scenarios ran before this one)
status, body = _get(f"{base_url}/api/leave-requests/1")

if status == 404:
    # Running in full isolation: seed an employee and a leave request
    _, emp = _post(f"{base_url}/api/employees",
                   {"name": "SC4 Seed Emp", "email": "sc4seed@x.com",
                    "team": "Dev", "remaining_days": 20})
    _post(f"{base_url}/api/leave-requests",
          {"employee_id": emp["id"], "type": "sick",
           "start_date": "2027-03-01", "end_date": "2027-03-01", "reason": "SC4 test"})
    status, body = _get(f"{base_url}/api/leave-requests/1")

print(json.dumps({"status": status, "body": body}))
