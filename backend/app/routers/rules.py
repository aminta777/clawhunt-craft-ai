"""Craft rules — read-only view of the JSON rule files (criterion 3 support).

GET /api/v1/rules   list all rules (+ ?craft= / ?technique= filters)
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from ..auth import require_staff
from ..rules_engine import load_rules
from ..schemas import RuleCheckOut, RuleListResponse, RuleOut

router = APIRouter(prefix="/api/v1/rules", tags=["rules"])


@router.get("", response_model=RuleListResponse)
def list_rules(
    craft: str | None = None,
    technique: str | None = None,
    _staff: None = Depends(require_staff),
) -> RuleListResponse:
    rules = load_rules()
    if craft:
        rules = [r for r in rules if r["craft"] == craft]
    if technique:
        rules = [r for r in rules if r["technique"] == technique]
    return RuleListResponse(
        total=len(rules),
        rules=[
            RuleOut(
                id=r["id"], craft=r["craft"], craft_name=r["craft_name"],
                technique=r["technique"], technique_name=r["technique_name"],
                severity=r["severity"], name=r["name"],
                description=r["description"],
                check=RuleCheckOut(**r["check"]), fix=r["fix"],
            )
            for r in rules
        ],
    )
