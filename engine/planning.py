"""Portable integrated run-and-strength plan generation.

Extracted from RunLab's plan-generator.ts and strength modules at f362db2a.
Decision time is always supplied as a local date; no wall clock is consulted.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from .race import MINIMUM_PLAN_WEEKS, RACE_DISTANCE_METERS
from .strength import DAY_ORDER, generate_strength_workout, schedule_strength_sessions


MAX_WEEKLY_KM = {"5k": 60.0, "10k": 70.0, "half": 85.0, "full": 100.0}


class PlanningError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def generate_plan(request: dict[str, Any], evaluation: dict[str, Any], goal_result: dict[str, Any]) -> dict[str, Any]:
    selected = goal_result["recommendation"]
    decision_date = date.fromisoformat(request["decision_date"])
    race_date = date.fromisoformat(selected["race_date"])
    race_type = selected["race_type"]
    profile = request["athlete"]["profile"]

    run_days = _normalize_days(profile["available_run_days"])
    if len(run_days) < 3:
        raise PlanningError("INSUFFICIENT_RUN_DAYS", "At least three available running days are required.")
    long_run_day = _normalize_day(profile["long_run_day"])
    if long_run_day not in run_days:
        raise PlanningError("INVALID_LONG_RUN_DAY", "The preferred long-run day must be one of the available running days.")
    gym_days = _normalize_days(profile["available_gym_days"])
    gym_frequency = min(max(int(profile["gym_frequency"]), 0), len(gym_days), 3)

    plan_start = _start_of_monday_week(decision_date)
    available_weeks = (race_date - plan_start).days // 7 + 1
    if available_weeks < MINIMUM_PLAN_WEEKS[race_type]:
        raise PlanningError("RACE_TOO_SOON", "The selected race does not have enough planning lead time.")
    if available_weeks > 52:
        raise PlanningError("RACE_TOO_FAR", "Race date must be within the next 52 weeks.")

    target_seconds = selected["selected_target_time_seconds"]
    race_pace_seconds = target_seconds / (RACE_DISTANCE_METERS[race_type] / 1000)
    if race_pace_seconds < 150 or race_pace_seconds > 600:
        raise PlanningError("UNREALISTIC_TARGET_PACE", "The target finish time implies an unrealistic pace.")

    initial_volume = _round_half(max(15.0, min(MAX_WEEKLY_KM[race_type] * 0.75, evaluation["average_weekly_distance_km"] * 1.05)))
    weeks: list[dict[str, Any]] = []
    previous_volume = initial_volume
    for week_number in range(1, available_weeks + 1):
        start = plan_start + timedelta(days=(week_number - 1) * 7)
        end = race_date if week_number == available_weeks else start + timedelta(days=6)
        phase = _phase_for_week(week_number, available_weeks)
        volume = _weekly_volume(initial_volume, previous_volume, week_number, available_weeks, phase, race_type)
        previous_volume = volume
        workouts = _build_week(
            week_number=week_number,
            total_weeks=available_weeks,
            start=start,
            race_date=race_date,
            race_type=race_type,
            run_days=run_days,
            long_run_day=long_run_day,
            gym_days=gym_days,
            gym_frequency=gym_frequency,
            strength_level=profile["strength_level"],
            equipment_access=profile["equipment_access"],
            volume=volume,
            phase=phase,
            race_pace_seconds=race_pace_seconds,
        )
        planned_km = sum(float(workout.get("distance_km") or 0) for workout in workouts)
        weeks.append({
            "week_number": week_number,
            "title": f"Week {week_number} - {phase.capitalize()}",
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "phase": phase,
            "focus": _phase_focus(phase),
            "load_pattern": "race" if week_number == available_weeks else "taper" if phase == "taper" else "recovery" if week_number > 1 and week_number % 4 == 0 else "progression",
            "target_volume_km": f"{planned_km:.1f}",
            "workouts": workouts,
        })

    return {
        "name": f"{selected['event_name']} - {race_type.upper()}",
        "target_time_seconds": target_seconds,
        "start_date": plan_start.isoformat(),
        "end_date": race_date.isoformat(),
        "reason_codes": ["RUNLAB_PLAN_GENERATOR", "INTEGRATED_RUN_STRENGTH_PLAN"],
        "phases": _phase_summaries(weeks),
        "weeks": weeks,
    }


def _phase_summaries(weeks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []
    for phase in ("base", "build", "peak", "taper"):
        phase_weeks = [week for week in weeks if week["phase"] == phase]
        if phase_weeks:
            summaries.append({
                "phase": phase,
                "start_week": phase_weeks[0]["week_number"],
                "end_week": phase_weeks[-1]["week_number"],
                "focus": _phase_focus(phase),
            })
    return summaries


def _build_week(**values: Any) -> list[dict[str, Any]]:
    week_number = values["week_number"]
    total_weeks = values["total_weeks"]
    start: date = values["start"]
    race_date: date = values["race_date"]
    run_days: list[str] = values["run_days"]
    long_run_day: str = values["long_run_day"]
    phase: str = values["phase"]
    race_pace: float = values["race_pace_seconds"]
    is_race_week = week_number == total_weeks
    key_day = _choose_key_day(run_days, long_run_day)
    ordered_run_days = sorted(run_days, key=DAY_ORDER.index)
    runs: list[dict[str, Any]] = []

    if is_race_week:
        race_day = DAY_ORDER[race_date.weekday()]
        shakeout_days = [day_name for day_name in ordered_run_days if day_name != race_day and _cyclic_distance(day_name, race_day) >= 2][-2:]
        for day_name in shakeout_days:
            distance = _round_half(min(6.0, values["volume"] * 0.18))
            runs.append(_run_workout(week_number, day_name, start + timedelta(days=DAY_ORDER.index(day_name)), "easy", "Easy Shakeout", distance, race_pace, False))
        race_distance = RACE_DISTANCE_METERS[values["race_type"]] / 1000
        race_workout = _run_workout(week_number, race_day, race_date, "tempo", f"{values['race_type'].upper()} Race", race_distance, race_pace, True)
        race_workout["target_pace"] = _format_pace(race_pace)
        race_workout["description"] = "Race day. Use the deterministic goal pace and adjust only for safety and conditions through engine review."
        runs.append(race_workout)
    else:
        long_share = 0.34 if phase == "base" else 0.32 if phase == "build" else 0.30
        key_share = 0.22 if phase == "base" else 0.25
        cap = 32.0 if values["race_type"] == "full" else 24.0 if values["race_type"] == "half" else 18.0
        long_distance = _round_half(min(values["volume"] * long_share, cap))
        key_distance = _round_half(values["volume"] * key_share)
        other_days = [day_name for day_name in ordered_run_days if day_name not in {long_run_day, key_day}]
        easy_distance = _round_half(max(3.0, (values["volume"] - long_distance - key_distance) / max(1, len(other_days))))
        key = _key_workout_for_phase(phase)
        runs.append(_run_workout(week_number, key_day, start + timedelta(days=DAY_ORDER.index(key_day)), key["zone"], key["title"], key_distance, race_pace, True, key.get("interval")))
        runs.append(_run_workout(week_number, long_run_day, start + timedelta(days=DAY_ORDER.index(long_run_day)), "easy", "Long Run", long_distance, race_pace, True))
        for day_name in other_days:
            recovery = _cyclic_distance(day_name, key_day) == 1
            runs.append(_run_workout(week_number, day_name, start + timedelta(days=DAY_ORDER.index(day_name)), "recovery" if recovery else "easy", "Recovery Run" if recovery else "Easy Aerobic Run", easy_distance, race_pace, False))
        _reconcile_run_volume(runs, values["volume"])

    scheduled_strength = schedule_strength_sessions(
        start.isoformat(),
        week_number,
        phase,
        values["gym_frequency"],
        values["gym_days"],
        runs,
        is_race_week,
        race_date.isoformat(),
    )
    strength = []
    for scheduled in scheduled_strength:
        detail = generate_strength_workout(
            scheduled["session"],
            phase,
            week_number,
            values["strength_level"],
            values["equipment_access"],
            scheduled["mode"],
        )
        strength.append({
            "workout_id": f"W{week_number:02d}-{scheduled['day_of_week']}-strength-{scheduled['sort_order']}",
            "scheduled_date": scheduled["scheduled_date"],
            "day_of_week": scheduled["day_of_week"],
            "type": "strength",
            "zone": None,
            "title": "Strength Activation" if detail["session"] == "activation" else "Strength Maintenance" if detail["session"] == "maintenance" else f"Runner Strength {detail['session']}",
            "distance_km": None,
            "duration_minutes": 20 if detail["session"] == "activation" else 30 if detail["session"] == "maintenance" else 40,
            "target_pace": None,
            "intensity": "Low" if detail["session"] in {"activation", "maintenance"} else "Med",
            "is_key_workout": False,
            "sort_order": scheduled["sort_order"],
            "prescription": detail,
        })
    return sorted([*runs, *strength], key=lambda workout: (DAY_ORDER.index(workout["day_of_week"]), workout["sort_order"], workout["type"]))


def _run_workout(week_number: int, day_name: str, scheduled: date, zone: str, title: str, distance_km: float, race_pace: float, key: bool, interval: dict[str, int] | None = None) -> dict[str, Any]:
    adjustment = {"recovery": 105, "easy": 75, "tempo": 20, "threshold": 8, "vo2max": -18}[zone]
    pace = max(150.0, min(720.0, race_pace + adjustment))
    prescription = _interval_prescription(interval, pace, zone) if interval else _continuous_prescription(zone, distance_km, pace)
    if interval:
        duration = (interval["warmup_seconds"] + interval["repetitions"] * (interval["work_seconds"] + interval["recovery_seconds"]) + interval["cooldown_seconds"] + 59) // 60
    else:
        duration = max(15, _js_round(distance_km * pace / 60))
    return {
        "workout_id": f"W{week_number:02d}-{day_name}-run-1",
        "scheduled_date": scheduled.isoformat(),
        "day_of_week": day_name,
        "type": "run",
        "zone": zone,
        "title": title,
        "description": _explain_run(zone),
        "distance_km": f"{distance_km:.2f}",
        "duration_minutes": duration,
        "target_pace": _format_pace(pace),
        "intensity": "High" if zone in {"vo2max", "threshold"} else "Med" if zone == "tempo" else "Low",
        "is_key_workout": key,
        "sort_order": 1,
        "prescription": prescription,
    }


def _interval_prescription(interval: dict[str, int], pace: float, zone: str) -> dict[str, Any]:
    label = "VO2 Max" if zone == "vo2max" else "Threshold"
    return {"version": 1, "steps": [
        {"id": "warmup", "kind": "warmup", "duration": {"type": "time", "seconds": interval["warmup_seconds"]}, "target": {"type": "effort", "zone": "Easy"}},
        {"id": "main", "kind": "repeat", "repetitions": interval["repetitions"], "steps": [
            {"id": "work", "kind": "work", "duration": {"type": "time", "seconds": interval["work_seconds"]}, "target": {"type": "pace", "high_seconds_per_km": _js_round(pace), "label": label}},
            {"id": "recovery", "kind": "recovery", "duration": {"type": "time", "seconds": interval["recovery_seconds"]}, "target": {"type": "effort", "zone": "Easy"}},
        ]},
        {"id": "cooldown", "kind": "cooldown", "duration": {"type": "time", "seconds": interval["cooldown_seconds"]}, "target": {"type": "effort", "zone": "Easy"}},
    ]}


def _continuous_prescription(zone: str, distance_km: float, pace: float) -> dict[str, Any]:
    label = "Tempo" if zone == "tempo" else "Recovery" if zone == "recovery" else "Easy"
    work = {"id": "main" if zone == "tempo" else "run", "kind": "steady", "duration": {"type": "distance", "meters": _js_round(distance_km * 1000)}, "target": {"type": "pace", "high_seconds_per_km": _js_round(pace), "label": label}}
    if zone != "tempo":
        return {"version": 1, "steps": [work]}
    return {"version": 1, "steps": [
        {"id": "warmup", "kind": "warmup", "duration": {"type": "time", "seconds": 600}, "target": {"type": "effort", "zone": "Easy"}},
        work,
        {"id": "cooldown", "kind": "cooldown", "duration": {"type": "time", "seconds": 600}, "target": {"type": "effort", "zone": "Easy"}},
    ]}


def _reconcile_run_volume(runs: list[dict[str, Any]], target_km: float) -> None:
    """Keep rounded prescriptions equal to RunLab's deterministic weekly target."""

    current = sum(float(workout["distance_km"]) for workout in runs)
    remaining = round(target_km - current, 2)
    candidates = [workout for workout in runs if not workout["is_key_workout"] and workout["zone"] in {"easy", "recovery"}]
    if remaining < 0:
        candidates.reverse()
    for workout in candidates:
        if abs(remaining) < 0.005:
            break
        before = float(workout["distance_km"])
        adjustment = remaining if remaining > 0 else max(remaining, 3.0 - before)
        after = round(before + adjustment, 2)
        if after < 3:
            continue
        _set_run_distance(workout, after)
        remaining = round(remaining - (after - before), 2)


def _set_run_distance(workout: dict[str, Any], distance_km: float) -> None:
    workout["distance_km"] = f"{distance_km:.2f}"
    pace_text = workout["target_pace"].split("/", 1)[0]
    minutes, seconds = (int(value) for value in pace_text.split(":"))
    workout["duration_minutes"] = max(15, _js_round(distance_km * (minutes * 60 + seconds) / 60))
    for step in workout["prescription"]["steps"]:
        duration = step.get("duration") if isinstance(step, dict) else None
        if isinstance(duration, dict) and duration.get("type") == "distance":
            duration["meters"] = _js_round(distance_km * 1000)


def _key_workout_for_phase(phase: str) -> dict[str, Any]:
    if phase == "base":
        return {"zone": "tempo", "title": "Steady Tempo"}
    if phase == "build":
        return {"zone": "threshold", "title": "Threshold Intervals", "interval": {"repetitions": 3, "warmup_seconds": 900, "work_seconds": 600, "recovery_seconds": 180, "cooldown_seconds": 600}}
    if phase == "peak":
        return {"zone": "vo2max", "title": "VO2 Intervals", "interval": {"repetitions": 5, "warmup_seconds": 900, "work_seconds": 180, "recovery_seconds": 180, "cooldown_seconds": 600}}
    return {"zone": "tempo", "title": "Race-Pace Practice"}


def _weekly_volume(initial: float, previous: float, week: int, total: int, phase: str, race_type: str) -> float:
    if phase == "taper":
        return _round_half(max(initial * 0.55, previous * (0.65 if total - week == 0 else 0.78)))
    if week > 1 and week % 4 == 0:
        return _round_half(max(initial * 0.85, previous * 0.82))
    return _round_half(min(MAX_WEEKLY_KM[race_type], previous * (1 if week == 1 else 1.08)))


def _phase_for_week(week: int, total: int) -> str:
    if week > total - 2:
        return "taper"
    progress = week / max(1, total - 2)
    return "base" if progress <= 0.4 else "build" if progress <= 0.78 else "peak"


def _phase_focus(phase: str) -> str:
    return {"base": "Aerobic consistency", "build": "Threshold and durability", "peak": "Race-specific quality", "taper": "Freshness and race readiness"}[phase]


def _choose_key_day(days: list[str], long_day: str) -> str:
    return sorted((day_name for day_name in days if day_name != long_day), key=lambda day_name: (-_cyclic_distance(day_name, long_day), DAY_ORDER.index(day_name)))[0]


def _normalize_days(values: Any) -> list[str]:
    if not isinstance(values, list):
        return []
    output = []
    for value in values:
        day_name = _normalize_day(value)
        if day_name and day_name not in output:
            output.append(day_name)
    return output


def _normalize_day(value: Any) -> str | None:
    day_name = str(value).strip()[:3].upper()
    return day_name if day_name in DAY_ORDER else None


def _start_of_monday_week(value: date) -> date:
    return value if value.weekday() == 0 else value + timedelta(days=7 - value.weekday())


def _cyclic_distance(first: str, second: str) -> int:
    difference = abs(DAY_ORDER.index(first) - DAY_ORDER.index(second))
    return min(difference, 7 - difference)


def _round_half(value: float) -> float:
    return _js_round(value * 2) / 2


def _js_round(value: float) -> int:
    return int(value + 0.5)


def _format_pace(seconds: float) -> str:
    rounded = _js_round(seconds)
    return f"{rounded // 60}:{rounded % 60:02d}/km"


def _explain_run(zone: str) -> str:
    return {
        "vo2max": "Run controlled hard repetitions with easy recoveries; stop if form deteriorates.",
        "threshold": "Accumulate controlled work near threshold without racing the session.",
        "tempo": "Sustain a steady controlled effort with an easy warm-up and cool-down.",
        "recovery": "Keep this genuinely easy and shorten it if recovery is poor.",
        "easy": "Comfortable aerobic running; finish feeling able to continue.",
    }[zone]
