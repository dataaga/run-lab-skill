"""Dependency-free deterministic engine entrypoint.

The runtime-proof operation is intentionally small. It proves that a Skill host
can pass structured input to bundled code and receive canonical structured
output before any training-domain migration is accepted.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from .adaptation import adapt_plan
from .evaluation import assess_evidence, evaluate_athlete, recommend_goal
from .planning import PlanningError, generate_plan
from .validation import validate_plan


ENGINE_REVISION = "runlab-skill-rev1.0.0-rc1"


class EngineInputError(ValueError):
    """Raised when structured engine input is invalid or incomplete."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def canonical_json(value: Any) -> str:
    """Serialize JSON with stable ordering and no insignificant whitespace."""

    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def execute(request: Any) -> dict[str, Any]:
    """Execute a supported deterministic operation from structured input."""

    if not isinstance(request, dict):
        raise EngineInputError("INVALID_REQUEST", "The engine request must be a JSON object.")
    if request.get("schema_version") != 1:
        raise EngineInputError("UNSUPPORTED_SCHEMA_VERSION", "schema_version must equal 1.")
    operation = request.get("operation")
    if operation == "validate_plan":
        return {
            "engine_revision": ENGINE_REVISION,
            "operation": operation,
            "provenance": _provenance(),
            "schema_version": 1,
            "status": "validated",
            "validation": validate_plan(request.get("plan")),
        }
    if operation == "repair_plan":
        return _evaluate_and_plan({**request, "operation": "evaluate_and_plan"}, response_operation="repair_plan")
    if operation == "adapt_plan":
        baseline = _evaluate_and_plan({**request, "operation": "evaluate_and_plan"})
        if baseline.get("status") != "plan_generated":
            return {**baseline, "operation": "adapt_plan"}
        adaptation = adapt_plan(baseline["plan"], request.get("adaptation"))
        return {
            "adaptation": adaptation,
            "athlete_evaluation": baseline["athlete_evaluation"],
            "engine_revision": ENGINE_REVISION,
            "evidence_sufficiency": baseline["evidence_sufficiency"],
            "goal_recommendation": baseline["goal_recommendation"],
            "operation": operation,
            "provenance": _provenance(),
            "schema_version": 1,
            "status": "adaptation_blocked" if adaptation["lifecycle"] == "BLOCKED" else "adaptation_previewed" if adaptation["lifecycle"] == "PREVIEWED" else "adaptation_no_op",
        }
    if operation == "evaluate_and_plan":
        return _evaluate_and_plan(request)
    if operation != "runtime_proof":
        raise EngineInputError("UNSUPPORTED_OPERATION", "Unsupported deterministic engine operation.")

    payload = request.get("payload")
    if not isinstance(payload, dict):
        raise EngineInputError("INVALID_PAYLOAD", "payload must be a JSON object.")
    values = payload.get("values")
    if (
        not isinstance(values, list)
        or not values
        or any(isinstance(value, bool) or not isinstance(value, int) for value in values)
    ):
        raise EngineInputError("INVALID_VALUES", "payload.values must be a non-empty array of integers.")

    canonical_request = canonical_json(request)
    return {
        "engine_revision": ENGINE_REVISION,
        "operation": "runtime_proof",
        "result": {
            "count": len(values),
            "input_sha256": hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
            "ordered_values": sorted(values),
            "sum": sum(values),
        },
        "schema_version": 1,
        "status": "ok",
    }


def _evaluate_and_plan(request: dict[str, Any], response_operation: str = "evaluate_and_plan") -> dict[str, Any]:
    evidence = assess_evidence(request)
    if not evidence["sufficient"]:
        return {
            "engine_revision": ENGINE_REVISION,
            "evidence_sufficiency": evidence,
            "operation": response_operation,
            "provenance": _provenance(),
            "schema_version": 1,
            "status": "insufficient_evidence",
        }
    evaluation = evaluate_athlete(request)
    goal = recommend_goal(request)
    if goal["recommendation"] is None:
        return {
            "athlete_evaluation": evaluation,
            "engine_revision": ENGINE_REVISION,
            "evidence_sufficiency": evidence,
            "goal_recommendation": goal,
            "operation": response_operation,
            "provenance": _provenance(),
            "schema_version": 1,
            "status": "no_feasible_goal",
        }
    try:
        plan = generate_plan(request, evaluation, goal)
    except PlanningError as error:
        return {
            "athlete_evaluation": evaluation,
            "engine_revision": ENGINE_REVISION,
            "evidence_sufficiency": evidence,
            "error": {"code": error.code, "message": str(error)},
            "goal_recommendation": goal,
            "operation": response_operation,
            "provenance": _provenance(),
            "schema_version": 1,
            "status": "planning_blocked",
        }
    validation = validate_plan(plan)
    return {
        "athlete_evaluation": evaluation,
        "engine_revision": ENGINE_REVISION,
        "evidence_sufficiency": evidence,
        "goal_recommendation": goal,
        "operation": response_operation,
        "plan": plan,
        "provenance": _provenance(),
        **({"repair_result": {"action": "REGENERATED_FROM_SOURCE_INPUT", "candidate_plan_ignored": "candidate_plan" in request}} if response_operation == "repair_plan" else {}),
        "schema_version": 1,
        "status": "repaired" if response_operation == "repair_plan" and validation["valid"] else "plan_generated" if validation["valid"] else "validation_failed",
        "validation": validation,
    }


def execute_canonical(request: Any) -> str:
    """Return one canonical JSON line suitable for byte-equivalence checks."""

    return canonical_json(execute(request)) + "\n"


def _provenance() -> dict[str, Any]:
    return {
        "runlab_source_revision": "f362db2ac33a7434fae02f0c71d95cb53306cfe9",
        "source_paths": [
            "apps/api/src/services/plan.service.ts",
            "packages/runlab-core/src/planning/plan-generator.ts",
            "packages/runlab-core/src/race/race-predictor.ts",
            "packages/runlab-core/src/strength/strength-generator.ts",
            "packages/runlab-core/src/strength/strength-policy.ts",
            "packages/runlab-core/src/strength/strength-scheduler.ts",
            "packages/runlab-core/src/adaptation/engine.ts",
            "packages/runlab-core/src/adaptation/policy.ts",
        ],
    }
