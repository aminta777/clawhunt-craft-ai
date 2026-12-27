"""Synthetic data generator for the ClawHunt 1724 MVP slice.

Generates ONLY synthetic data: pattern names are invented motif labels
("海浪纹-示例01" ...), license sources are generic placeholders
("自有版权" / "公共领域" / "授权-示例机构A" / "传统纹样-非独占"). No real
names, no real factories, no real IP, no personal information anywhere.

Usage:
    python scripts/generate_data.py [--patterns N] [--db DATABASE_URL]
                                    [--reset | --append]

- --patterns N : number of patterns to seed (default 24).
- --db URL     : SQLAlchemy database URL. Precedence: --db > DATABASE_URL
  env var > default "sqlite:///./data/app.db".
- Default behaviour is to CLEAR the patterns/assess_cases tables and then
  seed (idempotent re-runs reproduce the same dataset). Use --append to
  keep existing rows and add more on top.
- Deterministic: random.seed(42) by default, so a re-run reproduces the
  same dataset. The 12 assessment cases are FIXED (not random): they are
  the criterion-3 eval set, with expected verdicts and expected failing
  rule ids hand-computed from backend/rules/*.json.
"""
from __future__ import annotations

import argparse
import os
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
for _p in (str(_ROOT), str(_ROOT / "backend"), str(Path(__file__).resolve().parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from backend.app.models import AssessCase, Pattern  # noqa: E402

from sqlalchemy import create_engine, delete  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

DEFAULT_DB_URL = "sqlite:///./data/app.db"
DEFAULT_PATTERNS = 24
DEFAULT_SEED = 42

# --- Synthetic pattern catalogue (invented motif labels only) ---
_MOTIFS = [
    ("jewelry", "海浪纹", "海洋"), ("jewelry", "缠枝莲纹", "植物"),
    ("jewelry", "回纹", "几何"), ("jewelry", "蝙蝠纹", "动物"),
    ("jewelry", "云纹", "云纹"), ("jewelry", "鱼纹", "海洋"),
    ("woodwork", "夔龙纹", "动物"), ("woodwork", "卷草纹", "植物"),
    ("woodwork", "万字纹", "几何"), ("woodwork", "松竹梅纹", "植物"),
    ("woodwork", "山水纹", "山水"), ("woodwork", "蝙蝠纹", "动物"),
]
_LICENSES = [
    ("自有版权", "珠宝吊饰-限量500件"),
    ("公共领域", "全品类-非独占"),
    ("授权-示例机构A", "鞋服联名-限量1000件"),
    ("传统纹样-非独占", "文创礼赠-非独占"),
]
_REGIONS = ["示例产区A", "示例产区B", "示例产区C"]

# --- Criterion-3 eval set: 12 fixed concepts, hand-computed expectations.
# verdicts: 5 manufacturable, 6 not_manufacturable (counterexamples),
# 1 needs_revision (soft-only failure). Expected failing rule ids are
# derived from backend/rules/jewelry.json + woodwork.json.
ASSESS_CASES = [
    {"id": "C01", "name": "爪镶戒指-主石6mm", "craft": "jewelry",
     "technique": "setting",
     "params": {"setting_style": "claw", "stone_diameter_mm": 6.0,
                "prong_width_mm": 1.0},
     "expected_verdict": "manufacturable", "expected_failed_rule_ids": []},
    {"id": "C02", "name": "爪镶吊坠-主石10mm（反例）", "craft": "jewelry",
     "technique": "setting",
     "params": {"setting_style": "claw", "stone_diameter_mm": 10.0,
                "prong_width_mm": 1.2},
     "expected_verdict": "not_manufacturable",
     "expected_failed_rule_ids": ["J-SET-01"]},
    {"id": "C03", "name": "密镶手链-辅石1.8mm", "craft": "jewelry",
     "technique": "setting",
     "params": {"setting_style": "pave", "stone_diameter_mm": 1.8,
                "prong_width_mm": 0.9},
     "expected_verdict": "manufacturable", "expected_failed_rule_ids": []},
    {"id": "C04", "name": "铸造胸针-壁厚0.6mm（反例）", "craft": "jewelry",
     "technique": "casting",
     "params": {"wall_thickness_mm": 0.6, "min_feature_mm": 0.8},
     "expected_verdict": "not_manufacturable",
     "expected_failed_rule_ids": ["J-CAST-01"]},
    {"id": "C05", "name": "铸造摆件-最小特征0.4mm（反例）", "craft": "jewelry",
     "technique": "casting",
     "params": {"wall_thickness_mm": 1.2, "min_feature_mm": 0.4},
     "expected_verdict": "not_manufacturable",
     "expected_failed_rule_ids": ["J-CAST-02"]},
    {"id": "C06", "name": "錾刻手镯-刻深0.6mm/壁厚2.0mm", "craft": "jewelry",
     "technique": "engraving",
     "params": {"wall_thickness_mm": 2.0, "engraving_depth_mm": 0.6,
                "line_width_mm": 0.4},
     "expected_verdict": "manufacturable", "expected_failed_rule_ids": []},
    {"id": "C07", "name": "錾刻戒指-刻深0.6mm/壁厚1.0mm（反例）",
     "craft": "jewelry", "technique": "engraving",
     "params": {"wall_thickness_mm": 1.0, "engraving_depth_mm": 0.6,
                "line_width_mm": 0.4},
     "expected_verdict": "not_manufacturable",
     "expected_failed_rule_ids": ["J-ENG-01"]},
    {"id": "C08", "name": "榫卯方凳-榫头9mm/构件30mm", "craft": "woodwork",
     "technique": "joinery",
     "params": {"thickness_mm": 30.0, "tenon_width_mm": 9.0,
                "tenon_thickness_mm": 10.0, "mortise_depth_mm": 16.0,
                "joint_gap_mm": 0.1},
     "expected_verdict": "manufacturable", "expected_failed_rule_ids": []},
    {"id": "C09", "name": "榫卯椅-榫头12mm/构件24mm（反例）",
     "craft": "woodwork", "technique": "joinery",
     "params": {"thickness_mm": 24.0, "tenon_width_mm": 12.0,
                "tenon_thickness_mm": 8.0, "mortise_depth_mm": 14.0,
                "joint_gap_mm": 0.1},
     "expected_verdict": "not_manufacturable",
     "expected_failed_rule_ids": ["W-JOIN-01"]},
    {"id": "C10", "name": "浮雕屏风-雕深10mm/板厚20mm", "craft": "woodwork",
     "technique": "carving",
     "params": {"thickness_mm": 20.0, "carving_depth_mm": 10.0},
     "expected_verdict": "manufacturable", "expected_failed_rule_ids": []},
    {"id": "C11", "name": "浮雕挂件-雕深9mm/板厚12mm（反例）",
     "craft": "woodwork", "technique": "carving",
     "params": {"thickness_mm": 12.0, "carving_depth_mm": 9.0},
     "expected_verdict": "not_manufacturable",
     "expected_failed_rule_ids": ["W-CARVE-01", "W-CARVE-02"]},
    {"id": "C12", "name": "上漆木盒-含水率10%/打磨240目",
     "craft": "woodwork", "technique": "finishing",
     "params": {"moisture_pct": 10.0, "sandpaper_grit": 240},
     "expected_verdict": "needs_revision",
     "expected_failed_rule_ids": ["W-FIN-02"]},
]


def seed(session: Session, count: int = DEFAULT_PATTERNS, seed: int = DEFAULT_SEED,
         reset: bool = True) -> dict:
    rng = random.Random(seed)
    if reset:
        session.execute(delete(AssessCase))
        session.execute(delete(Pattern))
        session.flush()

    now = datetime.now(timezone.utc)
    patterns = []
    for i in range(count):
        craft, motif, motif_type = _MOTIFS[i % len(_MOTIFS)]
        lic, scope = _LICENSES[i % len(_LICENSES)]
        # 2 of 24 patterns carry an expired licence, to show status filtering.
        status = "expired" if i in (5, 17) else "active"
        expiry = "2025-06-30" if status == "expired" else "2027-12-31"
        patterns.append(Pattern(
            code=f"PAT-{i + 1:04d}",
            name=f"{motif}-示例{i + 1:02d}",
            craft=craft, motif_type=motif_type,
            region=_REGIONS[i % len(_REGIONS)],
            license_source=lic, usage_scope=scope,
            license_expiry=expiry, status=status, created_at=now,
        ))
    session.add_all(patterns)

    cases = []
    for seq, c in enumerate(ASSESS_CASES, start=1):
        cases.append(AssessCase(
            id=c["id"], name=c["name"], craft=c["craft"],
            technique=c["technique"], params=c["params"],
            expected_verdict=c["expected_verdict"],
            expected_failed_rule_ids=c["expected_failed_rule_ids"], seq=seq,
        ))
    session.add_all(cases)
    session.flush()
    return {
        "patterns": len(patterns),
        "assess_cases": len(cases),
        "by_craft": {
            "jewelry": sum(1 for p in patterns if p.craft == "jewelry"),
            "woodwork": sum(1 for p in patterns if p.craft == "woodwork"),
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Seed synthetic demo data (1724 MVP)")
    ap.add_argument("--patterns", type=int, default=DEFAULT_PATTERNS)
    ap.add_argument("--db", default=None)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--reset", action="store_true", default=True)
    ap.add_argument("--append", action="store_true")
    args = ap.parse_args()

    db_url = args.db or os.environ.get("DATABASE_URL") or DEFAULT_DB_URL
    if db_url.startswith("sqlite:"):
        path = db_url.split("sqlite:")[-1]
        if path and path != ":memory:":
            Path(path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(db_url,
                           connect_args={"check_same_thread": False}
                           if db_url.startswith("sqlite") else {})
    from backend.app.models import Base
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        summary = seed(session, count=args.patterns, seed=args.seed,
                       reset=not args.append)
        session.commit()
    print(f"seeded {summary['patterns']} patterns "
          f"(jewelry {summary['by_craft']['jewelry']}, "
          f"woodwork {summary['by_craft']['woodwork']}), "
          f"{summary['assess_cases']} assess cases -> {db_url}")


if __name__ == "__main__":
    main()
