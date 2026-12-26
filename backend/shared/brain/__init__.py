"""AIROS Brain Gateway: the only path from AIROS to CENTRAL-BRAIN.

CENTRAL-BRAIN owns agent execution, model routing and retries. It has no
budgets, so AIROS limits how much work it sends. AIROS owns the business records, authorization and every decision made with a result.
Nothing in this package names a model or a provider.
"""
from shared.brain.client import BrainClient
from shared.brain.config import BrainConfig, get_brain_config
from shared.brain.errors import (
    BrainConflict,
    BrainError,
    BrainHeld,
    BrainRejected,
    BrainUnavailable,
)
from shared.brain.signatures import sign_payload, verify_signature

__all__ = [
    "BrainClient",
    "BrainConfig",
    "BrainConflict",
    "BrainError",
    "BrainHeld",
    "BrainRejected",
    "BrainUnavailable",
    "get_brain_config",
    "sign_payload",
    "verify_signature",
]
