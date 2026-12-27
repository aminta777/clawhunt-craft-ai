"""Pattern licensing library (criterion 2).

GET  /api/v1/patterns            list (+ ?craft= / ?status= filters)
POST /api/v1/patterns            create — license_source AND usage_scope
                                 are mandatory; missing either is rejected
                                 with 400 {"code": "missing_license_fields"}
                                 naming the missing fields.
GET  /api/v1/patterns/{id}       one pattern
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..auth import require_staff
from ..database import get_db
from ..models import Pattern
from ..schemas import PatternCreate, PatternListResponse, PatternOut

router = APIRouter(prefix="/api/v1/patterns", tags=["patterns"])

REQUIRED_LICENSE_FIELDS = ("license_source", "usage_scope")


def _out(p: Pattern) -> PatternOut:
    return PatternOut(
        id=p.id, code=p.code, name=p.name, craft=p.craft,
        motif_type=p.motif_type, region=p.region,
        license_source=p.license_source, usage_scope=p.usage_scope,
        license_expiry=p.license_expiry, status=p.status,
    )


@router.get("", response_model=PatternListResponse)
def list_patterns(
    craft: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
    _staff: None = Depends(require_staff),
) -> PatternListResponse:
    q = db.query(Pattern)
    if craft:
        q = q.filter(Pattern.craft == craft)
    if status:
        q = q.filter(Pattern.status == status)
    rows = q.order_by(Pattern.code).all()
    by_craft = dict(
        db.query(Pattern.craft, func.count(Pattern.id))
        .group_by(Pattern.craft).all()
    )
    return PatternListResponse(
        patterns=[_out(p) for p in rows], total=len(rows), by_craft=by_craft)


@router.post("", response_model=PatternOut, status_code=201)
def create_pattern(
    body: PatternCreate,
    db: Session = Depends(get_db),
    _staff: None = Depends(require_staff),
) -> PatternOut:
    missing = [
        f for f in REQUIRED_LICENSE_FIELDS
        if not (getattr(body, f) or "").strip()
    ]
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"missing required license fields: {', '.join(missing)}",
        )
    existing = db.query(Pattern).count()
    code = f"PAT-{existing + 1:04d}"
    # Keep codes unique even if rows were deleted: bump past collisions.
    while db.query(Pattern).filter(Pattern.code == code).first() is not None:
        existing += 1
        code = f"PAT-{existing + 1:04d}"
    row = Pattern(
        code=code, name=body.name.strip(), craft=body.craft.strip(),
        motif_type=body.motif_type.strip(), region=body.region.strip(),
        license_source=body.license_source.strip(),
        usage_scope=body.usage_scope.strip(),
        license_expiry=(body.license_expiry or "").strip() or None,
        status=body.status or "active",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _out(row)


@router.get("/{pattern_id}", response_model=PatternOut)
def get_pattern(
    pattern_id: str,
    db: Session = Depends(get_db),
    _staff: None = Depends(require_staff),
) -> PatternOut:
    row = db.query(Pattern).filter(Pattern.id == pattern_id).first()
    if row is None:
        raise HTTPException(status_code=404, detail="pattern not found")
    return _out(row)
