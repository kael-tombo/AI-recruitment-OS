"""Default-deny authentication boundary for the whole API.

A route is private unless it is listed here. Routes used to opt in to
authentication one by one, and about 200 of them never did. This boundary makes
"forgot the dependency" fail closed. Per-route role and ownership checks still
apply; this does not replace them.

It also owns identity headers. Several services read ``X-Tenant-ID`` and
``X-User-ID`` straight from the request. Those values are replaced with the ones
in the verified token, so a caller cannot name another tenant or user.

Last, it refuses people whose account is erased or switched off, or whose workspace
is suspended, also when they signed in before. The sign-in flows stay reachable, so
they can still sign out.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Awaitable, Callable

from sqlalchemy.exc import SQLAlchemyError
from starlette.types import ASGIApp, Receive, Scope, Send

from shared.core.security import decode_token
from shared.tenants.access import why_refused

logger = logging.getLogger(__name__)

_ANY = frozenset({"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"})
_READ = frozenset({"GET", "HEAD"})
_POST = frozenset({"POST"})

# (methods, full-path pattern, why it is public). Keep this list short.
PUBLIC_ROUTES: tuple[tuple[frozenset[str], re.Pattern[str], str], ...] = (
    (_READ, re.compile(r"/"), "API landing page"),
    (_READ, re.compile(r"/health"), "liveness probe"),
    (_READ, re.compile(r"/metrics/?"), "Prometheus scrape; keep it off the public ingress"),
    (_READ, re.compile(r"/api/v1/health/(live|ready)"), "orchestrator probes"),
    (_READ, re.compile(r"/api/v1/[a-z-]+/health"), "per-service liveness, no data"),
    (_ANY, re.compile(r"/api/v1/auth/.+"), "sign-in flows; the router checks its private routes"),
    (_READ, re.compile(r"/api/v1/sso/providers(/[a-z]+/authorize)?"), "SSO start"),
    (_READ, re.compile(r"/api/v1/sso/[a-z]+/callback"), "SSO return from the provider"),
    (_POST, re.compile(r"/api/v1/sso/providers/[a-z]+/callback"), "SSO return from the provider"),
    (_READ, re.compile(r"/api/v1/billing/plans(/[\w-]+)?"), "public pricing page"),
    (_POST, re.compile(r"/api/v1/billing/webhook"), "verified by the Stripe signature"),
    (_POST, re.compile(r"/api/v1/contact"), "public contact form; rate limited, operators read it"),
    (_POST, re.compile(r"/api/v1/decision-letters/(open|answer)"), "a candidate reads a decision about them with a secret code; rate limited"),
    (_POST, re.compile(r"/api/v1/interview-transcripts/(open|answer)"), "a candidate agrees to a transcript with a secret code; rate limited"),
    (_POST, re.compile(r"/api/v1/brain/webhook"), "verified by the CENTRAL-BRAIN signature"),
)
_DOCS = re.compile(r"/(docs|redoc|openapi\.json)(/.*)?")

# These stores are process-wide and not split by tenant, or expose other users'
# mail and tokens. Only the platform operator may use them.
OPERATOR_ONLY = (
    "/api/v1/mailing/",
    "/api/v1/background-jobs",
    "/api/v1/monitoring/metrics",
    "/api/v1/health/services",
    "/api/v1/ws/broadcast",
    "/api/v1/ws/dashboard/broadcast",
    "/api/v1/ws/dashboard/send/",
    "/api/v1/ws/connections",
)

_IDENTITY_HEADERS = frozenset({b"x-tenant-id", b"x-user-id"})
# These sockets read the access token from their first message.
_SELF_AUTHENTICATED_SOCKETS = re.compile(r"/api/v1/ws/(dashboard|ws/[^/]+)")


def is_public(method: str, path: str, *, production: bool) -> bool:
    if _DOCS.fullmatch(path):
        return method in _READ and not production
    return any(method in methods and pattern.fullmatch(path) for methods, pattern, _ in PUBLIC_ROUTES)


def _access_claims(token: str | None) -> dict[str, Any] | None:
    claims = decode_token(token) if token else None
    if not claims or claims.get("type") != "access" or not claims.get("sub"):
        return None
    return claims


def _bearer(scope: Scope) -> str | None:
    for name, value in scope["headers"]:
        if name == b"authorization":
            scheme, _, token = value.decode("latin-1").partition(" ")
            return token.strip() if scheme.lower() == "bearer" else None
    return None


async def _refuse(send: Send, status: int, detail: str | dict[str, str]) -> None:
    headers = [(b"content-type", b"application/json")]
    if status == 401:
        headers.append((b"www-authenticate", b"Bearer"))
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": json.dumps({"detail": detail}).encode()})


class DefaultDenyMiddleware:
    """Pure ASGI, so it also covers mounted apps, GraphQL and unknown paths."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        production: bool = False,
        refusal: Callable[[dict[str, Any]], Awaitable[tuple[int, str | dict[str, str]] | None]] = why_refused,
    ) -> None:
        self.app = app
        self.production = production
        self.refusal = refusal

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "websocket":
            await self._websocket(scope, receive, send)
            return
        if scope["type"] != "http" or scope["method"] == "OPTIONS":
            await self.app(scope, receive, send)
            return

        path = scope["path"]
        claims = _access_claims(_bearer(scope))
        public = is_public(scope["method"], path, production=self.production)
        if claims is None and not public:
            await _refuse(send, 401, "Authentication required")
            return
        if claims is not None and not public:
            try:
                refused = await self.refusal(claims)
            except (SQLAlchemyError, OSError):
                logger.exception("Could not read the account and workspace status")
                await _refuse(send, 503, "The service is not available. Try again in a moment.")
                return
            if refused:
                await _refuse(send, *refused)
                return
        if path.startswith(OPERATOR_ONLY) and not path.endswith("/health"):
            if claims is None or claims.get("role") != "super_admin":
                await _refuse(send, 403, "Platform operator role required")
                return
        await self.app(self._with_identity(scope, claims), receive, send)

    async def _websocket(self, scope: Scope, receive: Receive, send: Send) -> None:
        if _SELF_AUTHENTICATED_SOCKETS.fullmatch(scope["path"]):
            await self.app(scope, receive, send)
            return
        claims = _access_claims(_bearer(scope))
        if claims is None or await self.refusal(claims):
            await receive()  # websocket.connect
            await send({"type": "websocket.close", "code": 1008})
            return
        await self.app(self._with_identity(scope, claims), receive, send)

    @staticmethod
    def _with_identity(scope: Scope, claims: dict[str, Any] | None) -> Scope:
        headers = [(k, v) for k, v in scope["headers"] if k not in _IDENTITY_HEADERS]
        if claims is not None:
            headers.append((b"x-user-id", str(claims["sub"]).encode()))
            if claims.get("tenant_id"):
                headers.append((b"x-tenant-id", str(claims["tenant_id"]).encode()))
        return {**scope, "headers": headers}
