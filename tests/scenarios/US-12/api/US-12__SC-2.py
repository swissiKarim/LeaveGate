# scenario-id: US-12/SC-2
"""SC-2: Admin role has full access to all API endpoints."""
import json
import os
import urllib.error
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8080"))

ADMIN_TOKEN = "admin-placeholder-token"


def _request(method, path, data=None, token=None):
    url = f"{base_url}{path}"
    body = json.dumps(data).encode() if data is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {}


# Create an employee as admin — admin token grants full access
status, body = _request("POST", "/api/employees",
                        {"name": "SC2 Admin Test", "email": "sc2admin@test.com",
                         "team": "Admin", "remaining_days": 25},
                        token=ADMIN_TOKEN)

print(json.dumps({"status": status, "body": body}))
