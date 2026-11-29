# scenario-id: US-12/SC-2
"""SC-2: Admin role has full access to all API endpoints."""
import json
import os
import urllib.error
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8080"))

ADMIN_TOKEN = "admin-placeholder-token"


def _get(url, token=None):
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {}


# Hit the admin-only endpoint with a valid admin token → expect 200
status, body = _get(f"{base_url}/api/admin/ping", token=ADMIN_TOKEN)

print(json.dumps({"status": status, "body": body}))
