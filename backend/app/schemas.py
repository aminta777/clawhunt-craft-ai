"""Pydantic request/response models — ClawHunt 1724 MVP slice."""
from __future__ import annotations

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str


class ErrorResponse(BaseModel):
    code: str
    message: str


# ---- Pattern licensing library ----

class PatternCreate(BaseModel):
    name: str
    craft: str
    motif_type: str
    region: str
    # Both REQUIRED (criterion 2): missing either rejects the insert.
    # Deliberately NOT given defaults here — the endpoint checks presence
    # itself so the rejection lists exactly which fields are missing.
    license_source: str | None = None
    usage_scope: str | None = None
    license_expiry: str | None = None
    status: str = "active"


class PatternOut(BaseModel):
    id: str
    code: str
    name: str
    craft: str
    motif_type: str
    region: str
    license_source: str
    usage_scope: str
    license_expiry: str | None
    status: str


class PatternListResponse(BaseModel):
    patterns: list[PatternOut]
    total: int
    by_craft: dict[str, int]


# ---- Craft rules ----

class RuleCheckOut(BaseModel):
    kind: str
    field: str
    value: float | None = None
    min: float | None = None
    max: float | None = None
    ratio_of: str | None = None
    factor: float | None = None
    base: str | None = None
    unit: str | None = None


class RuleOut(BaseModel):
    id: str
    craft: str
    craft_name: str
    technique: str
    technique_name: str
    severity: str
    name: str
    description: str
    check: RuleCheckOut
    fix: str


class RuleListResponse(BaseModel):
    rules: list[RuleOut]
    total: int


# ---- Manufacturability assessment ----

class AssessRequest(BaseModel):
    craft: str
    technique: str
    params: dict = Field(default_factory=dict)


class FailedRuleOut(BaseModel):
    rule_id: str
    severity: str
    name: str
    reason: str
    fix: str


class AssessResponse(BaseModel):
    craft: str
    technique: str
    verdict: str
    verdict_label: str
    checked: int
    failed: list[FailedRuleOut]
    passed: list[str]
    skipped: list[str]


class AssessCaseOut(BaseModel):
    id: str
    name: str
    craft: str
    technique: str
    params: dict
    expected_verdict: str
    expected_failed_rule_ids: list[str]


class AssessCaseListResponse(BaseModel):
    cases: list[AssessCaseOut]
    total: int


class EvalCaseResult(BaseModel):
    id: str
    name: str
    verdict: str
    expected_verdict: str
    failed_rule_ids: list[str]
    expected_failed_rule_ids: list[str]
    match: bool


class EvalResponse(BaseModel):
    total: int
    passed: int
    pass_rate: float
    results: list[EvalCaseResult]
