"""Deterministic validation for integrated RunLab plans."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from .strength import DAY_ORDER


def validate_plan(plan: Any) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    if not isinstance(plan, dict):
        return _result([_issue("PLAN_REQUIRED", "plan", "Plan must be an object.")], warnings)
    weeks = plan.get("weeks")
    if not isinstance(weeks, list) or not weeks:
        return _result([_issue("PLAN_WEEKS_REQUIRED", "plan.weeks", "Plan must contain weeks.")], warnings)

    identifiers: set[str] = set()
    phases = [week.get("phase") for week in weeks if isinstance(week, dict)]
    if len(phases) >= 2 and phases[-2:] != ["taper", "taper"]:
        issues.append(_issue("TAPER_REQUIRED", "plan.weeks", "The final two weeks must be taper weeks."))

    for week_index, week in enumerate(weeks):
        path = f"plan.weeks[{week_index}]"
        if not isinstance(week, dict):
            issues.append(_issue("INVALID_WEEK", path, "Week must be an object."))
            continue
        workouts = week.get("workouts")
        if not isinstance(workouts, list) or not workouts:
            issues.append(_issue("WORKOUTS_REQUIRED", f"{path}.workouts", "Week must contain workouts."))
            continue
        runs = [workout for workout in workouts if isinstance(workout, dict) and workout.get("type") == "run"]
        strength = [workout for workout in workouts if isinstance(workout, dict) and workout.get("type") == "strength"]
        if not runs:
            issues.append(_issue("RUN_PRESCRIPTION_REQUIRED", f"{path}.workouts", "Week has no run prescription."))
        if not strength:
            warnings.append(_issue("NO_STRENGTH_SESSION", f"{path}.workouts", "Week has no strength session."))
        for workout_index, workout in enumerate(workouts):
            workout_path = f"{path}.workouts[{workout_index}]"
            if not isinstance(workout, dict):
                issues.append(_issue("INVALID_WORKOUT", workout_path, "Workout must be an object."))
                continue
            identifier = workout.get("workout_id")
            if not isinstance(identifier, str) or not identifier:
                issues.append(_issue("WORKOUT_ID_REQUIRED", f"{workout_path}.workout_id", "Workout ID is required."))
            elif identifier in identifiers:
                issues.append(_issue("DUPLICATE_WORKOUT_ID", f"{workout_path}.workout_id", "Workout ID must be unique."))
            else:
                identifiers.add(identifier)
            if not isinstance(workout.get("prescription"), dict):
                issues.append(_issue("STRUCTURED_PRESCRIPTION_REQUIRED", f"{workout_path}.prescription", "Workout prescription must be structured."))
            if workout.get("type") == "strength" and workout.get("prescription", {}).get("equipment_limited"):
                warnings.append(_issue("STRENGTH_EQUIPMENT_LIMITED", workout_path, "Heavy strength intent is equipment-limited."))

        key_dates = [date.fromisoformat(workout["scheduled_date"]) for workout in runs if workout.get("is_key_workout")]
        for workout in strength:
            strength_date = date.fromisoformat(workout["scheduled_date"])
            if strength_date + timedelta(days=1) in key_dates:
                issues.append(_issue("HEAVY_STRENGTH_BEFORE_KEY_RUN", path, "Strength is scheduled the day before a key run."))

        if week_index < len(weeks) - 1:
            quality = next((workout for workout in runs if workout.get("zone") in {"tempo", "threshold", "vo2max"}), None)
            long_run = next((workout for workout in runs if workout.get("title") == "Long Run"), None)
            if quality and long_run:
                difference = abs(DAY_ORDER.index(quality["day_of_week"]) - DAY_ORDER.index(long_run["day_of_week"]))
                if min(difference, 7 - difference) < 2:
                    issues.append(_issue("KEY_SESSION_SPACING_BREACH", path, "Quality and long runs must be separated by at least two calendar days."))

        planned_distance = sum(float(workout.get("distance_km") or 0) for workout in runs)
        try:
            declared_distance = float(week["target_volume_km"])
        except (KeyError, TypeError, ValueError):
            declared_distance = -1
        if abs(planned_distance - declared_distance) > 0.11:
            issues.append(_issue("WEEKLY_VOLUME_MISMATCH", f"{path}.target_volume_km", "Declared weekly volume does not match run prescriptions."))
        if week.get("load_pattern") == "recovery" and week_index > 0:
            try:
                previous_distance = float(weeks[week_index - 1]["target_volume_km"])
            except (KeyError, TypeError, ValueError):
                previous_distance = -1
            if previous_distance > 0 and declared_distance >= previous_distance:
                issues.append(_issue("RECOVERY_REDUCTION_REQUIRED", f"{path}.target_volume_km", "Recovery week volume must be lower than the preceding week."))

    reason_codes = ["PLAN_VALID"] if not issues else sorted({item["code"] for item in issues})
    return {
        "valid": not issues,
        "issues": issues,
        "warnings": warnings,
        "reason_codes": reason_codes,
        "validator_revision": "runlab-skill-validator-1",
    }


def _issue(code: str, path: str, message: str) -> dict[str, Any]:
    return {"code": code, "message": message, "path": path}


def _result(issues: list[dict[str, Any]], warnings: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "valid": False,
        "issues": issues,
        "warnings": warnings,
        "reason_codes": sorted({item["code"] for item in issues}),
        "validator_revision": "runlab-skill-validator-1",
    }
