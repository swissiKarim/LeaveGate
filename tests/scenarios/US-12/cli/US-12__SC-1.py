# scenario-id: US-12/SC-1
"""SC-1: RBAC middleware module exists in app/middleware or app/auth.

then={stdout contains "ok"} — the platform checks output["stdout"] contains "ok".
We run a python one-liner that imports from app.auth.rbac and prints "ok".
"""
import json
import subprocess
import sys

result = subprocess.run(
    [
        sys.executable, "-c",
        "from app.auth.rbac import Role, RBACMiddleware, UserSession, require_role; print('ok')",
    ],
    capture_output=True,
    text=True,
    check=False,
)

print(json.dumps({
    "exit_code": result.returncode,
    "stdout": result.stdout.strip(),
    "stderr": result.stderr.strip()[-500:] if result.stderr else "",
}))
