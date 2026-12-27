"""Contract tests for the ClawHunt 1724 MVP slice.

Pins the slice's contract:
- health + 401 on every protected endpoint without a token
- exact {"code", "message"} error shape
- pattern licensing validation (criterion 2): missing license_source /
  usage_scope rejected with the missing fields named; valid insert works
- manufacturability eval (criterion 3): POST /assess/eval returns 12/12
  matching the hand-computed expectations in the seeded cases
- API == SQL: pattern counts by craft from the API equal raw-SQL counts
- no-PII scan of every response body (no phone-like values, no real names)
- rules endpoint exposes the JSON rule files (14 rules total)
"""
from __future__ import annotations

import re

from sqlalchemy import text

from conftest import PROTECTED_ENDPOINTS

# Digit-bounded mobile-like pattern; the synthetic data must never match.
PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
# Real-name-like keys must never appear in responses.
FORBIDDEN_KEYS = ("phone", "mobile", "real_name", "id_card", "address")


def _scan_no_pii(obj) -> list[str]:
    """Recursively scan a JSON-decoded body for phone-like values and
    forbidden keys. Returns a list of violations (empty = clean)."""
    bad: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() in FORBIDDEN_KEYS:
                bad.append(f"forbidden key {k}")
            bad.extend(_scan_no_pii(v))
    elif isinstance(obj, list):
        for v in obj:
            bad.extend(_scan_no_pii(v))
    elif isinstance(obj, str):
        if PHONE_RE.search(obj):
            bad.append(f"phone-like value {obj!r}")
    return bad


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_auth_401_on_protected_endpoints(anon_client):
    for path in PROTECTED_ENDPOINTS:
        r = anon_client.get(path)
        assert r.status_code == 401, path
        assert r.json()["code"] == "unauthorized"


def test_auth_401_on_post_assess(anon_client):
    r = anon_client.post("/api/v1/assess", json={
        "craft": "jewelry", "technique": "setting", "params": {}})
    assert r.status_code == 401
    assert r.json()["code"] == "unauthorized"


def test_error_shape(client):
    r = client.get("/api/v1/patterns/does-not-exist")
    assert r.status_code == 404
    body = r.json()
    assert set(body) == {"code", "message"}
    assert body["code"] == "not_found"


def test_seed_summary(seed_summary):
    assert seed_summary["patterns"] == 24
    assert seed_summary["assess_cases"] == 12
    assert seed_summary["by_craft"] == {"jewelry": 12, "woodwork": 12}


def test_rules_list(client):
    r = client.get("/api/v1/rules")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 14
    ids = {rule["id"] for rule in body["rules"]}
    assert ids == {
        "J-SET-01", "J-SET-02", "J-SET-03", "J-CAST-01", "J-CAST-02",
        "J-ENG-01", "J-ENG-02", "W-JOIN-01", "W-JOIN-02", "W-JOIN-03",
        "W-CARVE-01", "W-CARVE-02", "W-FIN-01", "W-FIN-02",
    }
    # Filter by craft works.
    r = client.get("/api/v1/rules", params={"craft": "woodwork"})
    assert r.json()["total"] == 7
    assert all(rule["craft"] == "woodwork" for rule in r.json()["rules"])


def test_patterns_list_and_filters(client):
    r = client.get("/api/v1/patterns")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 24
    assert body["by_craft"] == {"jewelry": 12, "woodwork": 12}
    assert all(p["license_source"] and p["usage_scope"]
               for p in body["patterns"])
    r = client.get("/api/v1/patterns", params={"status": "expired"})
    assert r.json()["total"] == 2
    r = client.get("/api/v1/patterns", params={"craft": "jewelry"})
    assert r.json()["total"] == 12


def test_patterns_api_equals_sql(client, db_engine):
    """API counts by craft == raw SQL counts (same seeded DB)."""
    with db_engine.connect() as conn:
        rows = conn.execute(text(
            "SELECT craft, COUNT(*) FROM patterns GROUP BY craft"
        )).fetchall()
    sql_counts = dict(rows)
    body = client.get("/api/v1/patterns").json()
    assert body["by_craft"] == sql_counts
    with db_engine.connect() as conn:
        total = conn.execute(text("SELECT COUNT(*) FROM patterns")).scalar()
    assert body["total"] == total


def test_pattern_create_valid(client):
    r = client.post("/api/v1/patterns", json={
        "name": "测试纹样-示例", "craft": "jewelry", "motif_type": "几何",
        "region": "示例产区A", "license_source": "自有版权",
        "usage_scope": "珠宝吊饰-限量100件", "license_expiry": "2027-12-31",
    })
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["license_source"] == "自有版权"
    assert body["usage_scope"] == "珠宝吊饰-限量100件"
    assert body["code"].startswith("PAT-")
    # It is retrievable afterwards.
    r2 = client.get(f"/api/v1/patterns/{body['id']}")
    assert r2.status_code == 200
    assert r2.json()["name"] == "测试纹样-示例"


def test_pattern_create_missing_license_source(client):
    """Criterion 2 negative case: no license_source -> 400, field named."""
    r = client.post("/api/v1/patterns", json={
        "name": "无授权纹样", "craft": "jewelry", "motif_type": "几何",
        "region": "示例产区A", "usage_scope": "全品类-非独占",
    })
    assert r.status_code == 400
    assert "license_source" in r.json()["message"]


def test_pattern_create_missing_usage_scope(client):
    """Criterion 2 negative case: no usage_scope -> 400, field named."""
    r = client.post("/api/v1/patterns", json={
        "name": "无范围纹样", "craft": "woodwork", "motif_type": "植物",
        "region": "示例产区B", "license_source": "公共领域",
    })
    assert r.status_code == 400
    assert "usage_scope" in r.json()["message"]


def test_pattern_create_missing_both_license_fields(client):
    r = client.post("/api/v1/patterns", json={
        "name": "双缺纹样", "craft": "woodwork", "motif_type": "植物",
        "region": "示例产区B",
    })
    assert r.status_code == 400
    msg = r.json()["message"]
    assert "license_source" in msg and "usage_scope" in msg


def test_assess_cases_list(client):
    r = client.get("/api/v1/assess/cases")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 12
    verdicts = [c["expected_verdict"] for c in body["cases"]]
    assert verdicts.count("not_manufacturable") == 6  # >= 3 counterexamples
    assert verdicts.count("manufacturable") == 5
    assert verdicts.count("needs_revision") == 1


def test_assess_single_concept(client):
    r = client.post("/api/v1/assess", json={
        "craft": "jewelry", "technique": "casting",
        "params": {"wall_thickness_mm": 0.6, "min_feature_mm": 0.8},
    })
    assert r.status_code == 200
    body = r.json()
    assert body["verdict"] == "not_manufacturable"
    assert [f["rule_id"] for f in body["failed"]] == ["J-CAST-01"]
    assert body["failed"][0]["reason"]
    assert body["failed"][0]["fix"]


def test_assess_eval_12_of_12(client):
    """Criterion 3: all 12 seeded concepts match the hand-computed
    expectations (verdict AND failing rule ids)."""
    r = client.post("/api/v1/assess/eval")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 12
    assert body["passed"] == 12
    assert body["pass_rate"] == 1.0
    assert all(res["match"] for res in body["results"])


def test_assess_eval_matches_sql_expected(client, db_engine):
    """Eval expectations are the DB rows, not hard-coded in the endpoint:
    re-check expected verdicts against raw SQL."""
    with db_engine.connect() as conn:
        rows = conn.execute(text(
            "SELECT id, expected_verdict FROM assess_cases ORDER BY seq"
        )).fetchall()
    sql_expected = {row[0]: row[1] for row in rows}
    body = client.post("/api/v1/assess/eval").json()
    for res in body["results"]:
        assert res["expected_verdict"] == sql_expected[res["id"]]
        assert res["verdict"] == sql_expected[res["id"]]


def test_assess_skipped_rules_listed(client):
    """A concept missing a field the rule needs lists the rule as skipped
    instead of silently passing it."""
    r = client.post("/api/v1/assess", json={
        "craft": "woodwork", "technique": "carving",
        "params": {"thickness_mm": 20.0},  # no carving_depth_mm
    })
    assert r.status_code == 200
    body = r.json()
    assert "W-CARVE-01" in body["skipped"]
    assert "W-CARVE-02" in body["skipped"]
    assert body["verdict"] == "manufacturable"  # nothing checked failed
    assert body["checked"] == 0


def test_no_pii_in_responses(client):
    """No phone-like values or real-name keys anywhere in the API."""
    bodies = [
        client.get("/api/v1/patterns").json(),
        client.get("/api/v1/rules").json(),
        client.get("/api/v1/assess/cases").json(),
        client.post("/api/v1/assess/eval").json(),
    ]
    for body in bodies:
        assert _scan_no_pii(body) == [], _scan_no_pii(body)
