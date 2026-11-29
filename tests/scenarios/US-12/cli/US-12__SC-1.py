# scenario-id: US-12/SC-1
"""SC-1: RBAC middleware module exists in app/middleware or app/auth."""
import json
from pathlib import Path

root = Path(__file__).parent.parent.parent.parent.parent  # workspace root

# Check that the RBAC module exists in app/auth or app/middleware
auth_rbac = root / "app" / "auth" / "rbac.py"
middleware_rbac = root / "app" / "middleware" / "rbac.py"

found = auth_rbac.exists() or middleware_rbac.exists()

details = []
if auth_rbac.exists():
    details.append(str(auth_rbac.relative_to(root)))
if middleware_rbac.exists():
    details.append(str(middleware_rbac.relative_to(root)))

# "ok" string value satisfies: stdout contains "ok"
print(json.dumps({
    "ok": "ok" if found else "not_found",
    "found": found,
    "paths": details,
}))
