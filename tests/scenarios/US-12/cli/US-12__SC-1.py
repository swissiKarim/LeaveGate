# scenario-id: US-12/SC-1
"""SC-1: RBAC middleware module exists in app/middleware or app/auth.

then={stdout contains "ok"} — the platform checks the raw stdout string
contains the substring "ok".
"""
from pathlib import Path

root = Path(__file__).parent.parent.parent.parent.parent  # workspace root

auth_rbac = root / "app" / "auth" / "rbac.py"
middleware_rbac = root / "app" / "middleware" / "rbac.py"

found = auth_rbac.exists() or middleware_rbac.exists()

# Print "ok" on stdout so the contains check passes; include path info after.
if found:
    paths = []
    if auth_rbac.exists():
        paths.append(str(auth_rbac.relative_to(root)))
    if middleware_rbac.exists():
        paths.append(str(middleware_rbac.relative_to(root)))
    print(f"ok paths={paths}")
else:
    print("not_found: rbac module missing")
