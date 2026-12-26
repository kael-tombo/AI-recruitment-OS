"""HMAC verification for tool calls and webhooks from CENTRAL-BRAIN.

Wire format, from ``packages/client/src/index.ts`` and ``core/crypto.ts``:
HMAC-SHA256 hex over ``"{timestamp}.{raw body}"``, sent as ``x-cb-signature``
with the Unix time in seconds in ``x-cb-timestamp``.
"""
from __future__ import annotations

import hashlib
import hmac
import math
import time
from collections.abc import Mapping

SIGNATURE_HEADER = "x-cb-signature"
TIMESTAMP_HEADER = "x-cb-timestamp"
MAX_AGE_SECONDS = 300


def sign_payload(secret: str, timestamp: str | int, raw_body: bytes) -> str:
    message = f"{timestamp}.".encode() + raw_body
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def verify_signature(
    *,
    secret: str,
    raw_body: bytes,
    headers: Mapping[str, str],
    max_age_seconds: int = MAX_AGE_SECONDS,
    now: float | None = None,
) -> bool:
    """True only for an untampered, recent message. Pass the body as received."""
    if not secret:
        return False  # an empty secret would make every signature forgeable
    signature = headers.get(SIGNATURE_HEADER)
    timestamp = headers.get(TIMESTAMP_HEADER)
    if not signature or not timestamp:
        return False
    try:
        sent_at = float(timestamp)
    except ValueError:
        return False
    if not math.isfinite(sent_at):
        return False
    if abs((time.time() if now is None else now) - sent_at) > max_age_seconds:
        return False
    expected = sign_payload(secret, timestamp, raw_body)
    return hmac.compare_digest(expected.encode(), signature.encode("utf-8", "replace"))
