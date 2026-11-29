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

# Try importing to confirm module is valid
import_ok = False
try:
    from app.auth.rbac import RBACMiddleware, Role, UserSession, require_role  # noqa: F401
    import_ok = True
except ImportError:
    try:
        import importlib.util
        spec = importlib.util.find_spec("app.middleware.rbac")
        import_ok = spec is not None
    except (ImportError, ValueError):
        pass

status = "ok" if found else "not_found"

print(json.dumps({
    "status": status,
    "found": found,
    "paths": details,
    "import_ok": import_ok,
}))
