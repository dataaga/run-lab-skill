"""Integrated strength generation and run-strength scheduling.

Faithful Python extraction of RunLab strength-block-v2.0 and scheduler behavior
from packages/runlab-core/src/strength at source revision f362db2a.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any


DAY_ORDER = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
STRENGTH_POLICY_VERSION = "strength-block-v2.0"
STRENGTH_CATALOG_VERSION = "runlab-strength-2026.1"

STRENGTH_POLICY = {
    1: ("adaptation", 3, "6-8", [3, 4], [6, 7], [60, 72], 3, "8-12", 2, "6 controlled contacts", 12, "simple"),
    2: ("adaptation", 3, "6-8", [3, 4], [6, 7], [60, 72], 3, "8-12", 2, "8 controlled contacts", 16, "simple"),
    3: ("strength", 3, "4-6", [1, 3], [7, 8], [72, 84], 3, "6-10", 2, "8 controlled contacts", 16, "familiar"),
    4: ("strength", 3, "4-6", [1, 3], [7, 8], [72, 84], 4, "6-10", 2, "8 controlled contacts", 16, "familiar"),
    5: ("strength", 3, "4-6", [1, 3], [7, 8], [74, 85], 4, "6-10", 2, "10 controlled contacts", 20, "familiar"),
    6: ("power", 3, "3-5, fast intent", [2, 3], [7, 8], [70, 82], 3, "5-8", 2, "8 familiar contacts", 16, "advanced"),
    7: ("power", 2, "3-5, fast intent", [2, 3], [7, 8], [70, 82], 3, "5-8", 2, "8 familiar contacts", 16, "advanced"),
    8: ("deload", 1, "6-8", [3, 4], [6, 7], [55, 70], 2, "8-10", 1, "8 simple contacts", 8, "simple"),
}
PHASE_VOLUME = {"base": 1.0, "build": 0.8, "peak": 0.5, "taper": 0.3}


def _exercise(identifier: str, name: str, movement: str, role: str, notes: str, variations: list[tuple[str, list[str], bool]]) -> dict[str, Any]:
    return {
        "exercise_id": identifier,
        "name": name,
        "movement_system": movement,
        "role": role,
        "notes": notes,
        "variations": [
            {"name": variation_name, "required_equipment": equipment, "heavy_capable": heavy}
            for variation_name, equipment, heavy in variations
        ],
    }


CATALOG = {
    "low-pogo": _exercise("low-pogo", "Low pogo progression", "elastic_reactive", "plyometric", "Use quiet, controlled contacts and stop when stiffness or landing quality deteriorates.", [("Low pogo", ["bodyweight"], False)]),
    "hop-and-stick": _exercise("hop-and-stick", "Hop-and-stick progression", "elastic_reactive", "plyometric", "Land quietly, own the position, and keep contact volume low.", [("Hop and stick", ["bodyweight"], False)]),
    "bilateral-squat": _exercise("bilateral-squat", "Bilateral squat", "knee_extension", "primary", "Use a stable depth and controlled eccentric. Finish every set without grinding.", [("Back squat", ["barbell"], True), ("Leg press", ["machines"], True), ("Goblet squat", ["dumbbells"], True), ("Tempo bodyweight squat", ["bodyweight"], False)]),
    "bulgarian-split-squat": _exercise("bulgarian-split-squat", "Bulgarian split squat", "unilateral_control", "secondary", "Start on the left and match reps on the right. Control the lowering phase.", [("Dumbbell Bulgarian split squat", ["dumbbells"], True), ("Barbell Bulgarian split squat", ["barbell"], True), ("Bodyweight Bulgarian split squat", ["bodyweight"], False)]),
    "seated-calf-raise": _exercise("seated-calf-raise", "Heavy seated bent-knee calf raise", "calf_soleus", "calf", "Keep the knee bent near 90 degrees, use full range, and pause briefly at the top.", [("Machine seated calf raise", ["machines"], True), ("Dumbbell seated calf raise", ["dumbbells"], True), ("Bodyweight seated calf raise", ["bodyweight"], False)]),
    "pallof-press": _exercise("pallof-press", "Anti-rotation trunk exercise", "trunk_control", "trunk", "Resist trunk rotation and keep breathing normally.", [("Band Pallof press", ["bands"], False), ("Cable Pallof press", ["machines"], False), ("Dead bug", ["bodyweight"], False)]),
    "bilateral-hinge": _exercise("bilateral-hinge", "Bilateral hip hinge", "hip_extension", "primary", "Brace before each repetition, hinge from the hips, and avoid grinding.", [("Trap-bar deadlift", ["barbell"], True), ("Barbell Romanian deadlift", ["barbell"], True), ("Dumbbell Romanian deadlift", ["dumbbells"], True), ("Cable pull-through", ["machines"], True), ("Bodyweight hip hinge", ["bodyweight"], False)]),
    "step-up-controlled": _exercise("step-up-controlled", "Step-up with controlled lowering", "unilateral_control", "secondary", "Start on the left, match the right, and lower under control for about three seconds.", [("Dumbbell step-up", ["dumbbells"], True), ("Cable-assisted step-up", ["machines"], True), ("Bodyweight step-up", ["bodyweight"], False)]),
    "standing-calf-raise": _exercise("standing-calf-raise", "Heavy standing straight-knee calf raise", "calf_gastrocnemius_achilles", "calf", "Keep the knee straight, use full range, and control both directions.", [("Machine standing calf raise", ["machines"], True), ("Barbell standing calf raise", ["barbell"], True), ("Dumbbell standing calf raise", ["dumbbells"], True), ("Bodyweight standing calf raise", ["bodyweight"], False)]),
    "copenhagen-or-carry": _exercise("copenhagen-or-carry", "Lateral trunk and pelvic control", "trunk_control", "trunk", "Keep the pelvis level and trunk stacked; stop before position deteriorates.", [("Suitcase carry", ["dumbbells"], False), ("Short-lever Copenhagen plank", ["bodyweight"], False)]),
}
TEMPLATES = {
    "A": ["low-pogo", "bilateral-squat", "bulgarian-split-squat", "seated-calf-raise", "pallof-press"],
    "B": ["hop-and-stick", "bilateral-hinge", "step-up-controlled", "standing-calf-raise", "copenhagen-or-carry"],
}


def strength_block_position(plan_week_number: int) -> tuple[int, int]:
    if plan_week_number < 1:
        raise ValueError("plan_week_number must be positive")
    return ((plan_week_number - 1) // 8 + 1, (plan_week_number - 1) % 8 + 1)


def generate_strength_workout(
    session: str,
    phase: str,
    plan_week_number: int,
    strength_level: str,
    equipment_access: list[str],
    mode: str = "normal",
) -> dict[str, Any]:
    block_number, block_week = strength_block_position(plan_week_number)
    policy = STRENGTH_POLICY[block_week]
    stage = "activation" if mode == "activation" else "maintenance" if mode == "maintenance" or phase == "taper" else policy[0]
    effective_session = "activation" if stage == "activation" else "maintenance" if stage == "maintenance" else session
    template_ids = list(TEMPLATES["A" if effective_session in {"activation", "maintenance"} else session])
    if effective_session == "activation":
        template_ids = ["low-pogo", "bilateral-squat", "seated-calf-raise", "pallof-press"]
    if effective_session == "maintenance":
        template_ids = [identifier for identifier in template_ids if identifier not in {"low-pogo", "hop-and-stick"}]

    equipment = {"bodyweight", *[item for item in equipment_access if item in {"dumbbells", "barbell", "bands", "machines"}]}
    exercises = [
        _prescribe_exercise(CATALOG[identifier], policy, phase, stage, strength_level, equipment, (index + 1) * 10)
        for index, identifier in enumerate(template_ids)
    ]
    equipment_limited = any(item["equipment_limited"] and item["role"] in {"primary", "calf"} for item in exercises)
    return {
        "kind": "strength",
        "version": 2,
        "session": effective_session,
        "race_phase": phase,
        "block_number": block_number,
        "block_week": block_week,
        "stage": stage,
        "policy_version": STRENGTH_POLICY_VERSION,
        "catalog_version": STRENGTH_CATALOG_VERSION,
        "warmup_minutes": 5 if stage == "activation" else 8 if stage == "maintenance" else 10,
        "cooldown_minutes": 5,
        "equipment_limited": equipment_limited,
        "exercises": exercises,
        "safety_note": "Leave the prescribed repetitions in reserve, never grind or train to failure, and omit plyometrics if pain, swelling, or landing control changes.",
    }


def schedule_strength_sessions(
    week_start_date: str,
    plan_week_number: int,
    phase: str,
    gym_frequency: int,
    gym_days: list[str],
    runs: list[dict[str, Any]],
    is_race_week: bool,
    race_date: str,
) -> list[dict[str, Any]]:
    if gym_frequency <= 0 or not gym_days:
        return []
    _, block_week = strength_block_position(plan_week_number)
    desired = ["A" if block_week % 2 == 1 else "B"] if gym_frequency == 1 else ["A", "B"]
    run_by_date = {item["scheduled_date"]: item for item in runs}
    hard_dates = [item["scheduled_date"] for item in runs if item["is_key_workout"]]
    candidates = []
    for day_name in dict.fromkeys(gym_days):
        scheduled = _date_for_day(week_start_date, day_name)
        if _add_days(scheduled, 1) in hard_dates:
            continue
        if is_race_week and _days_between(scheduled, race_date) <= 3:
            continue
        candidates.append({"day_of_week": day_name, "scheduled_date": scheduled})
    candidates.sort(key=lambda item: (-_candidate_score(item["scheduled_date"], run_by_date, hard_dates), item["scheduled_date"]))

    if is_race_week:
        chronological = sorted(candidates, key=lambda item: item["scheduled_date"])
        output = []
        if chronological and "A" in desired:
            output.append(_scheduled(chronological[0], "A", "maintenance", run_by_date))
        second = next((item for item in chronological if not output or item["scheduled_date"] != output[0]["scheduled_date"]), None)
        if second and "B" in desired:
            output.append(_scheduled(second, "B", "activation", run_by_date))
        return output

    maximum = 1 if phase == "taper" else len(desired)
    selected: list[dict[str, Any]] = []
    for session in desired[:maximum]:
        candidate = next((item for item in candidates if all(existing["scheduled_date"] != item["scheduled_date"] for existing in selected) and (session == "A" or not run_by_date.get(item["scheduled_date"], {}).get("is_key_workout"))), None)
        if candidate:
            selected.append(_scheduled(candidate, session, "maintenance" if phase == "taper" else "normal", run_by_date))
    return sorted(selected, key=lambda item: (item["scheduled_date"], item["sort_order"]))


def _prescribe_exercise(exercise: dict[str, Any], policy: tuple[Any, ...], phase: str, stage: str, level: str, equipment: set[str], priority: int) -> dict[str, Any]:
    role = exercise["role"]
    if stage == "activation":
        dose = {"sets": 1, "reps": "6 quiet contacts" if role == "plyometric" else "15-20 sec each side" if role == "trunk" else "5 controlled reps", "rpe": [3, 4] if role == "plyometric" else [3, 5], "rir": None}
    elif stage == "maintenance":
        if role == "primary":
            dose = {"sets": 2, "reps": "3-5, fast intent", "rpe": [6, 7], "rir": [3, 4], "percent_1rm": [55, 70]}
        elif role == "calf":
            dose = {"sets": 2, "reps": "6-8", "rpe": [6, 7], "rir": [3, 4]}
        else:
            dose = {"sets": 1, "reps": "20 sec each side" if role == "trunk" else "5-6 each side", "rpe": [5, 6], "rir": [3, 4]}
    else:
        primary_sets, primary_reps, rir, rpe, percent, calf_sets, calf_reps, ply_sets, ply_reps, contacts = policy[1:11]
        if role == "primary":
            dose = {"sets": primary_sets, "reps": primary_reps, "rpe": rpe, "rir": rir, "percent_1rm": percent}
        elif role == "secondary":
            reps = "5-6 each side" if stage == "power" else "6 each side" if stage == "strength" else "6-8 each side"
            dose = {"sets": min(primary_sets, 3), "reps": reps, "rpe": rpe, "rir": rir}
        elif role == "calf":
            dose = {"sets": calf_sets, "reps": calf_reps, "rpe": rpe, "rir": rir}
        elif role == "plyometric":
            dose = {"sets": ply_sets, "reps": ply_reps, "rpe": [4, 6], "rir": None, "contacts": contacts}
        else:
            dose = {"sets": 1 if stage == "deload" else 2, "reps": "20-30 sec each side", "rpe": [5, 7], "rir": None}
    sets = max(1, min(dose["sets"], 2 if phase == "peak" else 1 if phase == "taper" else dose["sets"], _js_round(dose["sets"] * PHASE_VOLUME[phase]) or 1))
    if level == "beginner" and role == "primary":
        sets = min(sets, 2)
    variation = next((item for item in exercise["variations"] if set(item["required_equipment"]).issubset(equipment)), exercise["variations"][-1])
    equipment_limited = role in {"primary", "calf"} and not variation["heavy_capable"]
    result = {
        "exercise_id": exercise["exercise_id"],
        "name": exercise["name"],
        "movement_system": exercise["movement_system"],
        "role": role,
        "chosen_variation": variation["name"],
        "required_equipment": variation["required_equipment"],
        "equipment_limited": equipment_limited,
        "sets": sets,
        "reps": dose["reps"],
        "target_rpe": dose["rpe"],
        "ordering_priority": priority,
        "notes": exercise["notes"] + (" Equipment-limited: this variation is not presented as equivalent to genuinely heavy loading." if equipment_limited else ""),
    }
    if dose.get("rir") is not None:
        result["target_rir"] = dose["rir"]
    if dose.get("percent_1rm") is not None and role == "primary" and level != "beginner":
        result["percent_1rm"] = dose["percent_1rm"]
    if role == "plyometric":
        result["plyometric"] = {"contacts": 6 if stage == "activation" else 8 if stage == "maintenance" else dose["contacts"], "complexity": "simple" if level == "beginner" else "familiar" if phase in {"peak", "taper"} else policy[11]}
    return result


def _scheduled(candidate: dict[str, Any], session: str, mode: str, run_by_date: dict[str, Any]) -> dict[str, Any]:
    return {**candidate, "session": session, "mode": mode, "sort_order": 2 if candidate["scheduled_date"] in run_by_date else 1}


def _candidate_score(value: str, run_by_date: dict[str, Any], hard_dates: list[str]) -> int:
    run = run_by_date.get(value)
    separate = 0 if run else 100
    day_after = 0 if _add_days(value, -1) in hard_dates else 20
    recovery = 7 if not hard_dates else min(abs(_days_between(value, hard)) for hard in hard_dates)
    return separate + day_after + recovery + (-50 if run and run.get("is_key_workout") else 0)


def _date_for_day(week_start: str, day_name: str) -> str:
    return _add_days(week_start, DAY_ORDER.index(day_name))


def _add_days(value: str, days: int) -> str:
    return (date.fromisoformat(value) + timedelta(days=days)).isoformat()


def _days_between(start: str, end: str) -> int:
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def _js_round(value: float) -> int:
    return int(value + 0.5)
