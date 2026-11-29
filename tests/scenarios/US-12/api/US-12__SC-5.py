# scenario-id: US-12/SC-5
"""SC-5: Audit log hooks are triggered on write operations.

The scenario creates an employee via POST /api/employees (a write operation
that calls audit_log internally) and verifies the response is HTTP 201 with
the correct name.  The platform checks: status==201 and body.name=="AuditTest".
"""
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
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {}


# POST a new employee – audit_log("create", "employee", ...) is called inside
status, body = _post(f"{base_url}/api/employees", {
    "name": "AuditTest",
    "email": "audittest@example.com",
    "team": "Audit",
    "remaining_days": 20,
})

print(json.dumps({"status": status, "body": body}))
