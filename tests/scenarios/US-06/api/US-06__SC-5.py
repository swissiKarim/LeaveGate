# scenario-id: US-06/SC-5
"""SC-5: GET /api/leave-requests/{id} returns 404 for unknown id."""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8080"))


def _get(url):
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


status, body = _get(f"{base_url}/api/leave-requests/999999999")

print(json.dumps({"status": status, "body": body}))
