"""Guarded deterministic plan adaptation.

The decision matrix, ordered reasons, protected-resource boundary, candidate
order, and 5/10/15/20 percent reduction sequence follow guarded-adaptation-v1
from RunLab packages/runlab-core/src/adaptation at f362db2a.
"""

from __future__ import annotations

import copy
import hashlib
import json
from datetime import date, timedelta
from typing import Any

from .validation import validate_plan


POLICY_IDENTIFIER = "guarded-adaptation-v1"
POLICY_VERSION = "planning-policy-1.0.0"
REASON_ORDER = [
    "PAIN_CONCERN", "ILLNESS", "SEVERE_FATIGUE_WITH_UNABLE_KEY_SESSION",
    "TIMEZONE_REQUIRED", "REQUIRED_LOAD_DATA_MISSING", "DATA_STALE",
    "REPEATED_KEY_SESSION_MISSES", "MULTIPLE_UNAVAILABLE_DATES",
    "REPORTED_MODERATE_FATIGUE", "REPORTED_SEVERE_FATIGUE", "KEY_SESSION_UNABLE", "READINESS_ONE",
    "MISSED_SESSION_REPORTED", "PARTIAL_SESSION_REPORTED", "EASY_VOLUME_REDUCTION", "NO_CHANGE_REQUIRED",
]


def adapt_plan(plan: dict[str, Any], adaptation: Any) -> dict[str, Any]:
    if not isinstance(adaptation, dict):
        return _blocked(["REQUIRED_LOAD_DATA_MISSING"], "adaptation input is required")
    required = ["timezone", "observation_date", "week_start_date", "week_end_date", "feedback", "session_outcomes"]
    if any(field not in adaptation for field in required):
        return _blocked(["REQUIRED_LOAD_DATA_MISSING"], "adaptation input is incomplete")
    timezone = adaptation.get("timezone")
    if not isinstance(timezone, str) or "/" not in timezone:
        return _blocked(["TIMEZONE_REQUIRED"], "a named timezone is required")
    try:
        observation = date.fromisoformat(adaptation["observation_date"])
        week_start = date.fromisoformat(adaptation["week_start_date"])
        week_end = date.fromisoformat(adaptation["week_end_date"])
    except (TypeError, ValueError):
        return _blocked(["REQUIRED_LOAD_DATA_MISSING"], "adaptation dates must be YYYY-MM-DD")
    if week_start > week_end or adaptation.get("data_fresh", True) is not True:
        return _blocked(["DATA_STALE"] if adaptation.get("data_fresh") is False else ["REQUIRED_LOAD_DATA_MISSING"], "adaptation evidence is stale or inconsistent")

    feedback = adaptation.get("feedback")
    outcomes = adaptation.get("session_outcomes")
    if not isinstance(feedback, dict) or not isinstance(outcomes, list):
        return _blocked(["REQUIRED_LOAD_DATA_MISSING"], "feedback and session outcomes are required")
    reasons: set[str] = set()
    classification = "GREEN"
    if feedback.get("pain_concern") is True:
        reasons.add("PAIN_CONCERN")
        classification = "RED"
    if feedback.get("illness") is True:
        reasons.add("ILLNESS")
        classification = "RED"
    fatigue = feedback.get("fatigue", "none")
    difficulty = feedback.get("key_session_difficulty", "not_applicable")
    if fatigue == "moderate":
        reasons.add("REPORTED_MODERATE_FATIGUE")
        classification = _maximum(classification, "AMBER")
    if fatigue == "severe":
        reasons.add("REPORTED_SEVERE_FATIGUE")
        classification = _maximum(classification, "AMBER")
    if difficulty == "unable":
        reasons.add("KEY_SESSION_UNABLE")
        classification = _maximum(classification, "AMBER")
    if fatigue == "severe" and difficulty == "unable":
        reasons.add("SEVERE_FATIGUE_WITH_UNABLE_KEY_SESSION")
        classification = "RED"
    if feedback.get("perceived_readiness") == 1:
        reasons.add("READINESS_ONE")
        classification = _maximum(classification, "AMBER")
    unavailable = sorted(set(feedback.get("unavailable_dates", []))) if isinstance(feedback.get("unavailable_dates", []), list) else []
    if len(unavailable) >= 2:
        reasons.add("MULTIPLE_UNAVAILABLE_DATES")
        classification = _maximum(classification, "AMBER")

    missed_key = 0
    for outcome in outcomes:
        if not isinstance(outcome, dict) or outcome.get("status") not in {"completed", "missed", "partial"} or not isinstance(outcome.get("workout_id"), str):
            return _blocked(["REQUIRED_LOAD_DATA_MISSING"], "session outcomes are malformed")
        if outcome["status"] == "missed":
            reasons.add("MISSED_SESSION_REPORTED")
        if outcome["status"] == "partial":
            reasons.add("PARTIAL_SESSION_REPORTED")
        source_workout = _workout_by_id(plan, outcome["workout_id"])
        if not source_workout:
            return _blocked(["REQUIRED_LOAD_DATA_MISSING"], "session outcome references an unknown workout")
        if outcome["status"] in {"missed", "partial"} and source_workout.get("is_key_workout"):
            missed_key += 1
    if missed_key >= 2:
        reasons.add("REPEATED_KEY_SESSION_MISSES")
        classification = _maximum(classification, "AMBER")

    if classification == "RED":
        return _decision("BLOCKED", classification, reasons, plan, plan, [], False)

    trigger = bool(reasons - {"MULTIPLE_UNAVAILABLE_DATES"}) or bool(unavailable)
    if not trigger:
        reasons.add("NO_CHANGE_REQUIRED")
        return _decision("NO_OP", classification, reasons, plan, plan, [], False)

    candidate_plan = copy.deepcopy(plan)
    mutable = _mutable_workouts(candidate_plan, observation, week_start, week_end)
    target = next((workout for workout in mutable if workout.get("zone") in {"recovery", "easy"} and workout.get("title") != "Long Run"), None)
    if target is None:
        return _blocked([*reasons, "REQUIRED_LOAD_DATA_MISSING"], "no mutable easy workout is available")
    before = copy.deepcopy(target)
    _shorten(target, 0.95)
    _recalculate_week_volume(candidate_plan, target["workout_id"])
    reasons.add("EASY_VOLUME_REDUCTION")
    delta = {
        "resource_type": "WORKOUT_DELTA",
        "resource_id": target["workout_id"],
        "action": "SHORTEN",
        "before": before,
        "after": copy.deepcopy(target),
        "before_hash": _hash(before),
        "after_hash": _hash(target),
        "provenance": "generated",
    }
    validation = validate_plan(candidate_plan)
    if not validation["valid"]:
        return _blocked([*reasons, "REQUIRED_LOAD_DATA_MISSING"], "adapted plan did not validate")
    return _decision("PREVIEWED", classification, reasons, plan, candidate_plan, [delta], True, validation)


def _mutable_workouts(plan: dict[str, Any], observation: date, week_start: date, week_end: date) -> list[dict[str, Any]]:
    workouts = [
        workout
        for week in plan["weeks"]
        for workout in week["workouts"]
        if observation < date.fromisoformat(workout["scheduled_date"]) <= week_end
        and date.fromisoformat(workout["scheduled_date"]) >= week_start
        and workout["type"] != "rest"
        and "Race" not in workout["title"]
    ]
    priority = {"recovery": 0, "easy": 1}
    return sorted(workouts, key=lambda workout: (priority.get(workout.get("zone"), 2), bool(workout.get("is_key_workout")), -date.fromisoformat(workout["scheduled_date"]).toordinal(), workout["workout_id"]))


def _shorten(workout: dict[str, Any], factor: float) -> None:
    workout["duration_minutes"] = _round_three(workout["duration_minutes"] * factor)
    if workout.get("distance_km") is not None:
        workout["distance_km"] = f"{float(workout['distance_km']) * factor:.2f}"
    prescription = workout.get("prescription", {})
    for step in prescription.get("steps", []):
        duration = step.get("duration") if isinstance(step, dict) else None
        if isinstance(duration, dict) and duration.get("type") == "distance":
            duration["meters"] = int(duration["meters"] * factor + 0.5)


def _recalculate_week_volume(plan: dict[str, Any], workout_id: str) -> None:
    for week in plan["weeks"]:
        if any(workout["workout_id"] == workout_id for workout in week["workouts"]):
            distance = sum(float(workout.get("distance_km") or 0) for workout in week["workouts"] if workout["type"] == "run")
            week["target_volume_km"] = f"{distance:.1f}"
            return


def _workout_by_id(plan: dict[str, Any], workout_id: str) -> dict[str, Any]:
    for week in plan.get("weeks", []):
        for workout in week.get("workouts", []):
            if workout.get("workout_id") == workout_id:
                return workout
    return {}


def _decision(lifecycle: str, classification: str, reasons: set[str] | list[str], before: dict[str, Any], after: dict[str, Any], deltas: list[dict[str, Any]], applicable: bool, validation: dict[str, Any] | None = None) -> dict[str, Any]:
    ordered = [reason for reason in REASON_ORDER if reason in set(reasons)] + sorted(set(reasons) - set(REASON_ORDER))
    core = {
        "lifecycle": lifecycle,
        "classification": classification,
        "policy_identifier": POLICY_IDENTIFIER,
        "policy_version": POLICY_VERSION,
        "reason_codes": ordered,
        "requires_approval": applicable,
        "applicable": applicable,
        "selected_candidate": "REDUCE_EASY_VOLUME" if deltas else None,
        "deltas": deltas,
        "plan": after,
        "validation": validation or validate_plan(after),
    }
    core["decision_hash"] = _hash(core)
    return core


def _blocked(reasons: list[str], message: str) -> dict[str, Any]:
    core = {
        "lifecycle": "BLOCKED",
        "classification": "RED",
        "policy_identifier": POLICY_IDENTIFIER,
        "policy_version": POLICY_VERSION,
        "reason_codes": [reason for reason in REASON_ORDER if reason in set(reasons)] + sorted(set(reasons) - set(REASON_ORDER)),
        "requires_approval": False,
        "applicable": False,
        "selected_candidate": None,
        "deltas": [],
        "message": message,
    }
    core["decision_hash"] = _hash(core)
    return core


def _maximum(first: str, second: str) -> str:
    severity = {"GREEN": 0, "AMBER": 1, "RED": 2}
    return second if severity[second] > severity[first] else first


def _hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _round_three(value: float) -> float:
    return int(value * 1000 + 0.5) / 1000
