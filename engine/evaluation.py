"""Fail-closed athlete evaluation and goal feasibility."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from .race import MINIMUM_PLAN_WEEKS, RACE_DISTANCE_METERS, predict_time_riegel


HISTORY_DAYS = 56


def parse_local_date(value: Any) -> date | None:
    if not isinstance(value, str) or len(value) != 10:
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.isoformat() == value else None


def assess_evidence(request: dict[str, Any]) -> dict[str, Any]:
    missing: list[dict[str, str]] = []
    decision_date = parse_local_date(request.get("decision_date"))
    if decision_date is None:
        missing.append({"code": "DECISION_DATE_REQUIRED", "path": "decision_date"})

    athlete = request.get("athlete")
    if not isinstance(athlete, dict):
        missing.append({"code": "ATHLETE_REQUIRED", "path": "athlete"})
        athlete = {}
    profile = athlete.get("profile")
    if not isinstance(profile, dict):
        missing.append({"code": "PROFILE_REQUIRED", "path": "athlete.profile"})
        profile = {}

    required_profile_fields = (
        "available_run_days",
        "long_run_day",
        "gym_frequency",
        "available_gym_days",
        "strength_level",
        "equipment_access",
    )
    for field in required_profile_fields:
        if field not in profile:
            missing.append({"code": "PROFILE_FIELD_REQUIRED", "path": f"athlete.profile.{field}"})
    if "available_run_days" in profile and not isinstance(profile["available_run_days"], list):
        missing.append({"code": "INVALID_PROFILE_FIELD", "path": "athlete.profile.available_run_days"})
    if "available_gym_days" in profile and not isinstance(profile["available_gym_days"], list):
        missing.append({"code": "INVALID_PROFILE_FIELD", "path": "athlete.profile.available_gym_days"})
    if "equipment_access" in profile and not isinstance(profile["equipment_access"], list):
        missing.append({"code": "INVALID_PROFILE_FIELD", "path": "athlete.profile.equipment_access"})
    if "gym_frequency" in profile and (isinstance(profile["gym_frequency"], bool) or not isinstance(profile["gym_frequency"], int)):
        missing.append({"code": "INVALID_PROFILE_FIELD", "path": "athlete.profile.gym_frequency"})
    if "long_run_day" in profile and not isinstance(profile["long_run_day"], str):
        missing.append({"code": "INVALID_PROFILE_FIELD", "path": "athlete.profile.long_run_day"})
    if "strength_level" in profile and profile["strength_level"] not in {"beginner", "intermediate", "advanced"}:
        missing.append({"code": "INVALID_PROFILE_FIELD", "path": "athlete.profile.strength_level"})

    evidence_window = athlete.get("evidence_window")
    if not isinstance(evidence_window, dict):
        missing.append({"code": "EVIDENCE_WINDOW_REQUIRED", "path": "athlete.evidence_window"})
    elif decision_date is not None:
        start = parse_local_date(evidence_window.get("start_date"))
        end = parse_local_date(evidence_window.get("end_date"))
        expected_start = decision_date - timedelta(days=HISTORY_DAYS - 1)
        if evidence_window.get("complete") is not True:
            missing.append({"code": "EVIDENCE_WINDOW_NOT_COMPLETE", "path": "athlete.evidence_window.complete"})
        if start is None or start > expected_start:
            missing.append({"code": "EIGHT_WEEK_HISTORY_NOT_COVERED", "path": "athlete.evidence_window.start_date"})
        if end is None or end < decision_date:
            missing.append({"code": "CURRENT_EVIDENCE_NOT_COVERED", "path": "athlete.evidence_window.end_date"})

    activities = athlete.get("activities")
    if not isinstance(activities, list):
        missing.append({"code": "ACTIVITY_HISTORY_REQUIRED", "path": "athlete.activities"})
        activities = []
    valid_runs = _valid_runs(activities, decision_date)
    if not valid_runs:
        missing.append({"code": "RUN_HISTORY_REQUIRED", "path": "athlete.activities"})

    performance = athlete.get("performance")
    if not _valid_performance(performance, decision_date):
        missing.append({"code": "PERFORMANCE_EVIDENCE_REQUIRED", "path": "athlete.performance"})

    planning_request = request.get("planning_request")
    if not isinstance(planning_request, dict):
        missing.append({"code": "PLANNING_REQUEST_REQUIRED", "path": "planning_request"})
        planning_request = {}
    event_options = planning_request.get("event_options")
    if not isinstance(event_options, list) or not event_options:
        missing.append({"code": "EVENT_OPTIONS_REQUIRED", "path": "planning_request.event_options"})

    return {
        "sufficient": not missing,
        "history_days_required": HISTORY_DAYS,
        "missing": missing,
        "reason_codes": [item["code"] for item in missing] if missing else ["EVIDENCE_SUFFICIENT"],
    }


def evaluate_athlete(request: dict[str, Any]) -> dict[str, Any]:
    decision_date = date.fromisoformat(request["decision_date"])
    activities = request["athlete"]["activities"]
    runs = _valid_runs(activities, decision_date)
    recent_start = decision_date - timedelta(days=HISTORY_DAYS - 1)
    recent_runs = [run for run in runs if date.fromisoformat(run["date"]) >= recent_start]
    total_distance = sum(float(run["distance_km"]) for run in recent_runs)
    current_metrics = request["athlete"].get("current_metrics")
    supplied_metrics = current_metrics if isinstance(current_metrics, dict) else {}
    return {
        "as_of_date": decision_date.isoformat(),
        "history_start_date": recent_start.isoformat(),
        "history_end_date": decision_date.isoformat(),
        "run_count": len(recent_runs),
        "total_running_distance_km": _round_half_away(total_distance, 2),
        "average_weekly_distance_km": _round_half_away(total_distance / 8, 2),
        "current_metrics": {key: supplied_metrics[key] for key in sorted(supplied_metrics)},
        "reason_codes": ["EIGHT_WEEK_RUNNING_HISTORY_EVALUATED"],
    }


def recommend_goal(request: dict[str, Any]) -> dict[str, Any]:
    decision_date = date.fromisoformat(request["decision_date"])
    performance = request["athlete"]["performance"]
    options = request["planning_request"]["event_options"]
    evaluated: list[dict[str, Any]] = []

    for index, option in enumerate(options):
        race_type = option.get("race_type") if isinstance(option, dict) else None
        race_date = parse_local_date(option.get("race_date")) if isinstance(option, dict) else None
        if race_type not in RACE_DISTANCE_METERS or race_date is None:
            evaluated.append({
                "input_index": index,
                "feasibility": "infeasible",
                "reason_codes": ["INVALID_EVENT_OPTION"],
            })
            continue
        plan_start = decision_date if decision_date.weekday() == 0 else decision_date + timedelta(days=7 - decision_date.weekday())
        days_until_race = (race_date - decision_date).days
        available_weeks = (race_date - plan_start).days // 7 + 1
        predicted = predict_time_riegel(
            float(performance["distance_m"]),
            int(performance["time_seconds"]),
            RACE_DISTANCE_METERS[race_type],
        )
        target = option.get("target_time_seconds")
        target = int(target) if isinstance(target, int) and not isinstance(target, bool) and target > 0 else None
        predicted_pace = predicted / (RACE_DISTANCE_METERS[race_type] / 1000)
        if days_until_race <= 0:
            feasibility = "infeasible"
            reasons = ["PAST_RACE_DATE"]
        elif available_weeks < MINIMUM_PLAN_WEEKS[race_type]:
            feasibility = "infeasible"
            reasons = ["RACE_TOO_SOON"]
        elif available_weeks > 52:
            feasibility = "infeasible"
            reasons = ["RACE_TOO_FAR"]
        elif predicted_pace < 150 or predicted_pace > 600:
            feasibility = "infeasible"
            reasons = ["UNREALISTIC_PREDICTED_PACE"]
        elif target is not None and target < predicted:
            feasibility = "aggressive"
            reasons = ["TARGET_FASTER_THAN_RIEGEL_PREDICTION"]
        else:
            feasibility = "realistic"
            reasons = ["TARGET_AT_OR_SLOWER_THAN_RIEGEL_PREDICTION"] if target is not None else ["RIEGEL_TARGET_RECOMMENDED"]
        evaluated.append({
            "available_weeks": available_weeks,
            "event_name": option.get("event_name", f"{race_type.upper()} event"),
            "feasibility": feasibility,
            "input_index": index,
            "race_date": race_date.isoformat(),
            "race_type": race_type,
            "reason_codes": reasons,
            "recommended_target_time_seconds": predicted,
            "requested_target_time_seconds": target,
            "selected_target_time_seconds": target if feasibility == "realistic" and target is not None else predicted,
            "selected_target_source": "requested_realistic_target" if feasibility == "realistic" and target is not None else "riegel_recommendation",
        })

    feasible = [item for item in evaluated if item["feasibility"] != "infeasible"]
    selected = min(feasible, key=lambda item: (item["race_date"], item["input_index"])) if feasible else None
    return {
        "candidates": evaluated,
        "recommendation": selected,
        "reason_codes": ["EARLIEST_FEASIBLE_EVENT_SELECTED"] if selected else ["NO_FEASIBLE_EVENT_OPTION"],
    }


def _valid_runs(activities: list[Any], decision_date: date | None) -> list[dict[str, Any]]:
    valid: list[dict[str, Any]] = []
    for item in activities:
        if not isinstance(item, dict) or item.get("type") != "run":
            continue
        activity_date = parse_local_date(item.get("date"))
        distance = item.get("distance_km")
        duration = item.get("duration_seconds")
        if (
            activity_date is None
            or (decision_date is not None and activity_date > decision_date)
            or isinstance(distance, bool)
            or not isinstance(distance, (int, float))
            or distance <= 0
            or isinstance(duration, bool)
            or not isinstance(duration, int)
            or duration <= 0
        ):
            continue
        valid.append(item)
    return sorted(valid, key=lambda item: (item["date"], str(item.get("id", ""))))


def _valid_performance(value: Any, decision_date: date | None) -> bool:
    if not isinstance(value, dict):
        return False
    observed_date = parse_local_date(value.get("date"))
    distance = value.get("distance_m")
    duration = value.get("time_seconds")
    return (
        observed_date is not None
        and (decision_date is None or observed_date <= decision_date)
        and isinstance(distance, (int, float))
        and not isinstance(distance, bool)
        and distance > 0
        and isinstance(duration, int)
        and not isinstance(duration, bool)
        and duration > 0
    )


def _round_half_away(value: float, digits: int) -> float:
    factor = 10**digits
    return int(value * factor + 0.5) / factor
