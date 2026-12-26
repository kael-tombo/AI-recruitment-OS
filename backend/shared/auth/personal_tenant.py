"""The private workspace of a person who signs up alone.

Queries are scoped by tenant, not by person. Two strangers in one tenant can
read each other's records, so a new account never joins an existing one.
"""
from __future__ import annotations

import uuid


def new_personal_tenant_id() -> str:
    return f"person_{uuid.uuid4().hex}"
