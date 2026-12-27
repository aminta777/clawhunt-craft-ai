"""Craft manufacturability rule engine (ClawHunt 1724 MVP slice).

Rules live as JSON data files under backend/rules/*.json — a non-programmer
can edit id / severity / thresholds without touching code. The engine is a
pure function: concept params in -> per-rule pass/fail + verdict out, so the
same input always yields the same conclusion (re-runnable, criterion 3).

Supported check kinds:
  le / ge          field <= / >= value
  between          min <= field <= max
  ratio_le         field <= factor * ratio_of
  ratio_ge         field >= factor * ratio_of
  remaining_ge     base - field >= value
A rule is SKIPPED (not counted) when any field it references is absent from
the concept — the response lists skipped rule ids so a thin concept is
visible instead of silently passing.
"""
from __future__ import annotations

import json
from pathlib import Path

RULES_DIR = Path(__file__).resolve().parent.parent / "rules"

# Concept fields the engine understands (numeric). Anything else in the
# input is ignored by the engine but kept in the response echo.
KNOWN_FIELDS = {
    "stone_diameter_mm", "prong_width_mm", "wall_thickness_mm",
    "min_feature_mm", "engraving_depth_mm", "line_width_mm",
    "thickness_mm", "tenon_width_mm", "tenon_thickness_mm",
    "mortise_depth_mm", "joint_gap_mm", "carving_depth_mm",
    "moisture_pct", "sandpaper_grit",
}


def _fmt(v: float | int) -> str:
    return f"{v:g}"


def load_rules() -> list[dict]:
    """Load every rule from backend/rules/*.json, sorted by id."""
    rules: list[dict] = []
    for path in sorted(RULES_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for rule in data["rules"]:
            rules.append({
                "id": rule["id"],
                "craft": data["craft"],
                "craft_name": data["craft_name"],
                "technique": rule["technique"],
                "technique_name": rule["technique_name"],
                "severity": rule["severity"],
                "name": rule["name"],
                "description": rule["description"],
                "check": rule["check"],
                "requires": rule.get("requires") or {},
                "reason": rule["reason"],
                "fix": rule["fix"],
            })
    rules.sort(key=lambda r: r["id"])
    return rules


def _check_rule(check: dict, params: dict) -> tuple[bool, bool, dict]:
    """Return (applicable, passed, detail). applicable=False when a field
    the check needs is missing from params."""
    kind = check["kind"]
    field = check["field"]
    if field not in params or params[field] is None:
        return False, False, {}
    actual = params[field]
    detail: dict = {"actual": actual}
    if kind == "le":
        return True, actual <= check["value"], {**detail, "limit": check["value"]}
    if kind == "ge":
        return True, actual >= check["value"], {**detail, "limit": check["value"]}
    if kind == "between":
        return True, check["min"] <= actual <= check["max"], {
            **detail, "min": check["min"], "max": check["max"]}
    if kind in ("ratio_le", "ratio_ge"):
        ref_field = check["ratio_of"]
        if ref_field not in params or params[ref_field] is None:
            return False, False, {}
        limit = round(check["factor"] * params[ref_field], 4)
        passed = actual <= limit if kind == "ratio_le" else actual >= limit
        return True, passed, {**detail, "ref": params[ref_field], "limit": limit}
    if kind == "remaining_ge":
        base_field = check["base"]
        if base_field not in params or params[base_field] is None:
            return False, False, {}
        remaining = round(params[base_field] - actual, 4)
        return True, remaining >= check["value"], {
            **detail, "ref": params[base_field], "actual": remaining,
            "limit": check["value"]}
    raise ValueError(f"unknown check kind: {kind}")


def _render(template: str, detail: dict) -> str:
    out = template
    for key in ("actual", "ref", "limit", "min", "max"):
        if key in detail:
            out = out.replace("{" + key + "}", _fmt(detail[key]))
    return out


def evaluate(craft: str, technique: str, params: dict) -> dict:
    """Evaluate one concept against the rules for its craft+technique.

    Verdict: manufacturable (no failures) / needs_revision (only soft
    failures) / not_manufacturable (any hard failure).
    """
    numeric = {k: v for k, v in params.items()
               if k in KNOWN_FIELDS and isinstance(v, (int, float))}
    results: list[dict] = []
    skipped: list[str] = []
    for rule in load_rules():
        if rule["craft"] != craft or rule["technique"] != technique:
            continue
        # Optional scope guard: rule applies only when every requires
        # key matches the concept (e.g. setting_style == "claw").
        requires = rule.get("requires") or {}
        if any(params.get(k) != v for k, v in requires.items()):
            continue
        applicable, passed, detail = _check_rule(rule["check"], numeric)
        if not applicable:
            skipped.append(rule["id"])
            continue
        entry = {
            "rule_id": rule["id"],
            "severity": rule["severity"],
            "name": rule["name"],
            "passed": passed,
        }
        if not passed:
            entry["reason"] = _render(rule["reason"], detail)
            entry["fix"] = rule["fix"]
        results.append(entry)
    hard_fail = any(not r["passed"] and r["severity"] == "hard" for r in results)
    soft_fail = any(not r["passed"] and r["severity"] == "soft" for r in results)
    if hard_fail:
        verdict = "not_manufacturable"
    elif soft_fail:
        verdict = "needs_revision"
    else:
        verdict = "manufacturable"
    return {
        "craft": craft,
        "technique": technique,
        "verdict": verdict,
        "verdict_label": {
            "manufacturable": "可制造",
            "needs_revision": "需修改后复核",
            "not_manufacturable": "不可制造",
        }[verdict],
        "checked": len(results),
        "failed": [r for r in results if not r["passed"]],
        "passed": [r["rule_id"] for r in results if r["passed"]],
        "skipped": skipped,
    }
