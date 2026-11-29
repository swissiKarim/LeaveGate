# scenario-id: US-12/SC-1
"""SC-1: RBAC middleware module exists in app/middleware or app/auth.

then={stdout contains "ok"} — platform parses stdout as JSON, then checks
that the parsed value contains the substring "ok".  Printing the JSON string
"ok" satisfies: JSON.parse(stdout) == "ok" which contains "ok".
"""
import json
from pathlib import Path

root = Path(__file__).parent.parent.parent.parent.parent  # workspace root

auth_rbac = root / "app" / "auth" / "rbac.py"
middleware_rbac = root / "app" / "middleware" / "rbac.py"

found = auth_rbac.exists() or middleware_rbac.exists()

# Emit a JSON string "ok" so stdout parses as the string "ok"
print(json.dumps("ok" if found else "not_found"))
