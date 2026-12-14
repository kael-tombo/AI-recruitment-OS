"""Endpoints that are withheld because AIROS has no real result to return.

They used to answer with invented data: scores derived from the characters of a
candidate id, fixed "AI" analyses, random metrics. Withholding keeps the route
in the API description and answers 501, so a client can tell "not built" from
"failed". There is deliberately no setting that turns the old behaviour on.
"""
from __future__ import annotations

from typing import NoReturn

from fastapi import HTTPException

ERROR_CODE = "capability_withheld"


def withheld(capability: str, reason: str) -> NoReturn:
    raise HTTPException(
        status_code=501,
        detail={"code": ERROR_CODE, "capability": capability, "message": reason},
    )
