"""Brain settings, read from the application settings and validated once."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from shared.brain.errors import BrainUnavailable


@dataclass(frozen=True)
class BrainConfig:
    enabled: bool
    base_url: str
    api_key: str
    signing_secret: str
    timeout_seconds: float
    is_production: bool
    personal_data_approved: bool

    def __repr__(self) -> str:
        # Dataclass reprs reach logs and tracebacks. Never include the secrets.
        return f"BrainConfig(enabled={self.enabled}, base_url={self.base_url!r}, production={self.is_production})"

    @classmethod
    def from_settings(cls, settings: Any) -> BrainConfig:
        return cls(
            enabled=settings.CB_ENABLED,
            base_url=settings.CB_PLATFORM_URL.rstrip("/"),
            api_key=settings.CB_PROJECT_API_KEY,
            signing_secret=settings.CB_TOOL_SIGNING_SECRET,
            timeout_seconds=settings.CB_REQUEST_TIMEOUT_SECONDS,
            is_production=settings.is_production,
            personal_data_approved=settings.CB_PERSONAL_DATA_APPROVED,
        )

    def unavailable_reason(self) -> str | None:
        """Why AI work cannot be submitted now, or None. Never mentions a secret."""
        if not self.enabled:
            return "AI execution is turned off (CB_ENABLED=false)."
        if not self.base_url or not self.api_key:
            return "CENTRAL-BRAIN is not configured."
        if urlsplit(self.base_url).scheme not in {"http", "https"}:
            return "CB_PLATFORM_URL is not an http(s) URL."
        if self.is_production and not self.personal_data_approved:
            # ADR 0013: the platform keeps run inputs and outputs and offers no
            # deletion endpoint, so a candidate's erasure could not be honoured.
            return "AI processing of personal data is not approved in production: cross-system deletion is not available yet."
        return None

    def require_available(self) -> None:
        reason = self.unavailable_reason()
        if reason:
            raise BrainUnavailable(reason)


def get_brain_config() -> BrainConfig:
    from shared.core.config import get_settings

    return BrainConfig.from_settings(get_settings())
