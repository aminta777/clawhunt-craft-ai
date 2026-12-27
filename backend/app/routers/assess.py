"""Manufacturability assessment assistant (criterion 3).

POST /api/v1/assess        evaluate one concept -> verdict + failing rules
GET  /api/v1/assess/cases  the 12 seeded eval cases with expected outcomes
POST /api/v1/assess/eval   run all 12 cases, return per-case match + pass rate
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import require_staff
from ..database import get_db
from ..models import AssessCase
from ..rules_engine import evaluate
from ..schemas import (
    AssessCaseListResponse,
    AssessCaseOut,
    AssessRequest,
    AssessResponse,
    EvalCaseResult,
    EvalResponse,
)

router = APIRouter(prefix="/api/v1/assess", tags=["assess"])


@router.post("", response_model=AssessResponse)
def assess(
    body: AssessRequest,
    _staff: None = Depends(require_staff),
) -> AssessResponse:
    return AssessResponse(**evaluate(body.craft, body.technique, body.params))


@router.get("/cases", response_model=AssessCaseListResponse)
def list_cases(
    db: Session = Depends(get_db),
    _staff: None = Depends(require_staff),
) -> AssessCaseListResponse:
    rows = db.query(AssessCase).order_by(AssessCase.seq).all()
    return AssessCaseListResponse(
        total=len(rows),
        cases=[
            AssessCaseOut(
                id=r.id, name=r.name, craft=r.craft, technique=r.technique,
                params=r.params, expected_verdict=r.expected_verdict,
                expected_failed_rule_ids=r.expected_failed_rule_ids,
            )
            for r in rows
        ],
    )


@router.post("/eval", response_model=EvalResponse)
def run_eval(
    db: Session = Depends(get_db),
    _staff: None = Depends(require_staff),
) -> EvalResponse:
    rows = db.query(AssessCase).order_by(AssessCase.seq).all()
    results: list[EvalCaseResult] = []
    for case in rows:
        out = evaluate(case.craft, case.technique, case.params)
        failed_ids = sorted(r["rule_id"] for r in out["failed"])
        expected_ids = sorted(case.expected_failed_rule_ids)
        match = (
            out["verdict"] == case.expected_verdict
            and failed_ids == expected_ids
        )
        results.append(EvalCaseResult(
            id=case.id, name=case.name, verdict=out["verdict"],
            expected_verdict=case.expected_verdict,
            failed_rule_ids=failed_ids,
            expected_failed_rule_ids=expected_ids, match=match,
        ))
    passed = sum(1 for r in results if r.match)
    total = len(results)
    return EvalResponse(
        total=total, passed=passed,
        pass_rate=(passed / total) if total else 0.0, results=results)
