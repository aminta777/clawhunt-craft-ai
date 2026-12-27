"""SQLAlchemy models — ClawHunt 1724 MVP slice.

Tables: patterns (pattern licensing library), assess_cases (seeded
manufacturability eval cases with expected outcomes). Rules themselves are
JSON config files under backend/rules/ (see rules_engine.py), not DB rows,
so a non-programmer can maintain them.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


def _uuid() -> str:
    return str(uuid.uuid4())


class Pattern(Base):
    __tablename__ = "patterns"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    code: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    craft: Mapped[str] = mapped_column(String, nullable=False)
    motif_type: Mapped[str] = mapped_column(String, nullable=False)
    region: Mapped[str] = mapped_column(String, nullable=False)
    # REQUIRED by task criterion 2: missing either field rejects the insert.
    license_source: Mapped[str] = mapped_column(String, nullable=False)
    usage_scope: Mapped[str] = mapped_column(String, nullable=False)
    license_expiry: Mapped[str | None] = mapped_column(String, nullable=True)
    # active | expired | pending
    status: Mapped[str] = mapped_column(String, nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


class AssessCase(Base):
    __tablename__ = "assess_cases"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    craft: Mapped[str] = mapped_column(String, nullable=False)
    technique: Mapped[str] = mapped_column(String, nullable=False)
    params: Mapped[dict] = mapped_column(JSON, nullable=False)
    expected_verdict: Mapped[str] = mapped_column(String, nullable=False)
    expected_failed_rule_ids: Mapped[list] = mapped_column(JSON, nullable=False)
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
