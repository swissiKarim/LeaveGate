# scenario-id: US-06/SC-10
"""SC-10: POST /api/leave-requests/{id}/status invalid transition returns 409 with message."""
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


# Create employee and draft leave request
_, emp = _post(f"{base_url}/api/employees",
               {"name": "SC10 LR Emp", "email": "sc10lr@x.com", "team": "Dev", "remaining_days": 20})
_, lr = _post(f"{base_url}/api/leave-requests",
              {"employee_id": emp["id"], "type": "sick",
               "start_date": "2027-08-02", "end_date": "2027-08-02", "reason": "SC10 test"})

# Attempt invalid transition: draft -> approved (not allowed, must go via submitted)
status, body = _post(f"{base_url}/api/leave-requests/{lr['id']}/status",
                     {"status": "approved"})

print(json.dumps({"status": status, "body": body}))
