"""RBAC middleware and helpers for LeaveGate.

Roles
-----
- admin : full access to all API endpoints and UI pages
- user  : standard employee access (scope defined in later releases)

The placeholder admin login issues a static bearer token so the system can
be tested end-to-end without an external IdP.

Protected routes check the ``Authorization: Bearer <token>`` header.
Unprotected routes (health, docs, login, static assets, UI) are excluded from
the check so the app remains usable before RBAC is wired to every route.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from enum import Enum

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Placeholder token (no real IdP in release 1)
# ---------------------------------------------------------------------------

#: Static admin bearer token – replace with a real IdP in future releases.
ADMIN_TOKEN: str = "admin-placeholder-token"

#: Static user bearer token for demonstration purposes.
USER_TOKEN: str = "user-placeholder-token"


# ---------------------------------------------------------------------------
# Domain objects
# ---------------------------------------------------------------------------

class Role(str, Enum):
    """Available roles in the RBAC system."""

    admin = "admin"
    user = "user"


class UserSession:
    """Lightweight session object attached to a request.

    Attributes
    ----------
    username : str
        Display name / identifier for the authenticated principal.
    role : Role
        The role assigned to this principal.
    """

    __slots__ = ("role", "username")

    def __init__(self, username: str, role: Role) -> None:
        self.username = username
        self.role = role

    def __repr__(self) -> str:  # pragma: no cover
        return f"UserSession(username={self.username!r}, role={self.role!r})"


# Seed the in-memory token store with placeholder credentials
def _build_token_db() -> dict[str, UserSession]:
    return {
        ADMIN_TOKEN: UserSession(username="admin", role=Role.admin),
        USER_TOKEN: UserSession(username="user", role=Role.user),
    }


_TOKEN_DB: dict[str, UserSession] = _build_token_db()


# ---------------------------------------------------------------------------
# FastAPI dependency helpers
# ---------------------------------------------------------------------------

_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),  # noqa: B008
) -> UserSession | None:
    """Extract and validate the bearer token from the request.

    Returns ``None`` when no token is present (unauthenticated).
    Raises HTTP 403 for an invalid / unknown token.
    """
    if credentials is None:
        return None
    token = credentials.credentials
    session = _TOKEN_DB.get(token)
    if session is None:
        raise HTTPException(
            status_code=403,
            detail="Invalid or expired token",
        )
    return session


def _make_admin_user() -> UserSession:
    return UserSession(username="admin", role=Role.admin)


#: Convenience pre-built admin session (useful for dependency injection in tests)
admin_user: UserSession = _make_admin_user()


def require_role(*roles: Role) -> Callable:
    """Return a FastAPI dependency that enforces one of the given *roles*.

    Usage::

        @app.get("/protected")
        def protected(user: UserSession = Depends(require_role(Role.admin))):
            ...

    Raises HTTP 403 when the caller is unauthenticated or has insufficient role.
    """

    async def _check(
        user: UserSession | None = Depends(get_current_user),  # noqa: B008
    ) -> UserSession:
        if user is None:
            raise HTTPException(
                status_code=403,
                detail="Authentication required",
            )
        if user.role not in roles:
            raise HTTPException(
                status_code=403,
                detail=f"Role '{user.role}' is not authorised for this resource",
            )
        return user

    return _check


# ---------------------------------------------------------------------------
# Starlette middleware (for future route-level protection without decorators)
# ---------------------------------------------------------------------------

#: Routes that bypass the RBAC middleware completely.
_PUBLIC_PREFIXES: tuple[str, ...] = (
    "/health",
    "/docs",
    "/openapi.json",
    "/redoc",
    "/api/auth/",
    "/",          # dashboard and static root (UI open to all in release 1)
)

#: API path prefixes that require at least authentication in future releases.
#: Currently the middleware only logs access; enforcement is via route-level
#: ``require_role`` dependencies so this is extensible without breaking changes.
_PROTECTED_PREFIXES: tuple[str, ...] = (
    "/api/",
)


class RBACMiddleware:
    """ASGI middleware that records role information on every request.

    Currently operates in *audit-only* mode: it logs the principal and role
    for every request but does **not** block access.  Route-level
    ``require_role`` dependencies handle actual enforcement.  This design
    keeps the middleware extensible for stricter policies in later releases
    without touching individual route handlers.
    """

    def __init__(self, app) -> None:  # type: ignore[type-arg]
        self.app = app

    async def __call__(self, scope, receive, send) -> None:  # type: ignore[type-arg]
        if scope["type"] == "http":
            request = Request(scope, receive)
            path: str = scope.get("path", "")
            is_public = any(path == p or path.startswith(p) for p in _PUBLIC_PREFIXES)
            is_protected = any(path.startswith(p) for p in _PROTECTED_PREFIXES)

            if is_protected and not is_public:
                auth_header = request.headers.get("Authorization", "")
                token = auth_header.removeprefix("Bearer ").strip() if auth_header.startswith("Bearer ") else None
                session = _TOKEN_DB.get(token) if token else None
                role_label = session.role if session else "anonymous"
                username = session.username if session else "anonymous"
                logger.info(
                    "RBAC access: path=%s user=%s role=%s",
                    path,
                    username,
                    role_label,
                )

        await self.app(scope, receive, send)
