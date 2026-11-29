# scenario-id: US-06/SC-8
"""SC-8: DELETE /api/leave-requests/{id} on submitted request returns 409."""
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


def _delete(url):
    req = urllib.request.Request(url, method="DELETE")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


# Create employee and leave request, then submit it
_, emp = _post(f"{base_url}/api/employees",
               {"name": "SC8 LR Emp", "email": "sc8lr@x.com", "team": "Dev", "remaining_days": 20})
_, lr = _post(f"{base_url}/api/leave-requests",
              {"employee_id": emp["id"], "type": "sick",
               "start_date": "2027-06-01", "end_date": "2027-06-01", "reason": "SC8 test"})
_post(f"{base_url}/api/leave-requests/{lr['id']}/status", {"status": "submitted"})

status, body = _delete(f"{base_url}/api/leave-requests/{lr['id']}")

print(json.dumps({"status": status, "body": body}))
