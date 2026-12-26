"""A workspace's plan, usage and limits."""
from shared.tenants.manager import QuotaExceededError, TenantManager, require_room

__all__ = ["QuotaExceededError", "TenantManager", "require_room"]
