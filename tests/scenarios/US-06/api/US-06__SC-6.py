# scenario-id: US-06/SC-6
"""SC-6: PATCH /api/leave-requests/{id} updates draft request fields."""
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


def _patch(url, data):
    body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body,
                                 headers={"Content-Type": "application/json"},
                                 method="PATCH")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


# Create employee and draft leave request
_, emp = _post(f"{base_url}/api/employees",
               {"name": "SC6 LR Emp", "email": "sc6lr@x.com", "team": "Dev", "remaining_days": 20})
_, lr = _post(f"{base_url}/api/leave-requests",
              {"employee_id": emp["id"], "type": "sick",
               "start_date": "2027-04-01", "end_date": "2027-04-01", "reason": "Original reason"})

status, body = _patch(f"{base_url}/api/leave-requests/{lr['id']}",
                      {"reason": "Updated reason"})

print(json.dumps({"status": status, "body": body}))
