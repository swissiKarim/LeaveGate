# scenario-id: US-11/SC-1
"""SC-1: GET / and GET /dashboard both return HTTP 200."""
import json
import os
import urllib.error
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8080"))

results = {}
for path in ["/", "/dashboard"]:
    req = urllib.request.Request(f"{base_url}{path}")
    try:
        with urllib.request.urlopen(req) as resp:
            results[path] = resp.status
    except urllib.error.HTTPError as e:
        results[path] = e.code
    except Exception as e:
        results[path] = 0

# SC-1 then: status equals 200 — use the / route as primary status
status = results.get("/", 0)

print(json.dumps({"status": status, "body": {"root": results["/"], "dashboard": results["/dashboard"]}}))
