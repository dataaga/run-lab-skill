from __future__ import annotations

import copy
import hashlib
import json
import unittest
from datetime import date, timedelta
from pathlib import Path

from engine.runlab_engine import execute, execute_canonical


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "complete-evaluation-input.json"
GOLDEN_DIGEST = ROOT / "tests" / "fixtures" / "complete-evaluation-output.sha256"


class EvaluationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.request = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_complete_evidence_produces_deterministic_evaluation_and_goal(self) -> None:
        outputs = {execute_canonical(copy.deepcopy(self.request)) for _ in range(20)}
        self.assertEqual(len(outputs), 1)
        result = json.loads(outputs.pop())
        self.assertEqual(result["status"], "plan_generated")
        self.assertTrue(result["evidence_sufficiency"]["sufficient"])
        self.assertEqual(result["athlete_evaluation"]["average_weekly_distance_km"], 5.5)
        self.assertEqual(result["goal_recommendation"]["recommendation"]["event_name"], "Jakarta Half")
        self.assertEqual(result["goal_recommendation"]["recommendation"]["feasibility"], "realistic")
        self.assertEqual(result["goal_recommendation"]["recommendation"]["selected_target_source"], "riegel_recommendation")
        self.assertTrue(result["plan"]["weeks"])
        self.assertEqual([phase["phase"] for phase in result["plan"]["phases"]], ["base", "build", "peak", "taper"])

    def test_complete_acceptance_fixture_matches_frozen_golden_digest(self) -> None:
        output = execute_canonical(copy.deepcopy(self.request)).encode("utf-8")
        self.assertEqual(hashlib.sha256(output).hexdigest(), GOLDEN_DIGEST.read_text(encoding="utf-8").strip())

    def test_plan_integrates_run_and_strength_without_day_before_key_interference(self) -> None:
        result = execute(self.request)
        day_order = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
        for week in result["plan"]["weeks"][:-1]:
            runs = [workout for workout in week["workouts"] if workout["type"] == "run"]
            strength = [workout for workout in week["workouts"] if workout["type"] == "strength"]
            self.assertTrue(runs)
            self.assertTrue(strength)
            key_days = [workout["day_of_week"] for workout in runs if workout["is_key_workout"]]
            for workout in strength:
                next_day = day_order[(day_order.index(workout["day_of_week"]) + 1) % 7]
                self.assertNotIn(next_day, key_days)

    def test_final_two_weeks_taper_and_strength_volume_is_reduced(self) -> None:
        result = execute(self.request)
        final_weeks = result["plan"]["weeks"][-2:]
        self.assertEqual([week["phase"] for week in final_weeks], ["taper", "taper"])
        penultimate_strength = [workout for workout in final_weeks[0]["workouts"] if workout["type"] == "strength"]
        self.assertLessEqual(len(penultimate_strength), 1)
        self.assertTrue(all(workout["prescription"]["stage"] == "maintenance" for workout in penultimate_strength))
        race_week_strength = [workout for workout in final_weeks[1]["workouts"] if workout["type"] == "strength"]
        self.assertLessEqual(len(race_week_strength), 2)
        self.assertTrue(all(workout["prescription"]["stage"] in {"maintenance", "activation"} for workout in race_week_strength))

    def test_missing_history_fails_closed_without_athlete_claim(self) -> None:
        request = copy.deepcopy(self.request)
        request["athlete"].pop("activities")
        result = execute(request)
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertNotIn("athlete_evaluation", result)
        self.assertIn("ACTIVITY_HISTORY_REQUIRED", result["evidence_sufficiency"]["reason_codes"])

    def test_faster_target_is_classified_aggressive(self) -> None:
        request = copy.deepcopy(self.request)
        request["planning_request"]["event_options"] = [{
            "event_name": "Aggressive 10K",
            "race_date": "2026-05-24",
            "race_type": "10k",
            "target_time_seconds": 2700,
        }]
        result = execute(request)
        recommendation = result["goal_recommendation"]["recommendation"]
        self.assertEqual(recommendation["recommended_target_time_seconds"], 3000)
        self.assertEqual(recommendation["feasibility"], "aggressive")

    def test_validation_detects_interference_and_repair_regenerates(self) -> None:
        generated = execute(self.request)
        candidate = copy.deepcopy(generated["plan"])
        first_week = candidate["weeks"][0]
        strength = next(workout for workout in first_week["workouts"] if workout["type"] == "strength")
        key_run = next(workout for workout in first_week["workouts"] if workout["type"] == "run" and workout["is_key_workout"])
        key_date = date.fromisoformat(key_run["scheduled_date"])
        strength["scheduled_date"] = (key_date - timedelta(days=1)).isoformat()
        strength["day_of_week"] = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"][(key_date.weekday() - 1) % 7]

        validation = execute({"schema_version": 1, "operation": "validate_plan", "plan": candidate})
        self.assertFalse(validation["validation"]["valid"])
        self.assertIn("HEAVY_STRENGTH_BEFORE_KEY_RUN", validation["validation"]["reason_codes"])

        repair_request = copy.deepcopy(self.request)
        repair_request["operation"] = "repair_plan"
        repair_request["candidate_plan"] = candidate
        repaired = execute(repair_request)
        self.assertEqual(repaired["status"], "repaired")
        self.assertTrue(repaired["validation"]["valid"])
        self.assertEqual(repaired["plan"], generated["plan"])
        self.assertTrue(repaired["repair_result"]["candidate_plan_ignored"])

    def test_missed_and_partial_session_adaptation_is_deterministic(self) -> None:
        baseline = execute(self.request)
        missed = next(workout for workout in baseline["plan"]["weeks"][0]["workouts"] if workout["type"] == "run" and workout["is_key_workout"])
        week = baseline["plan"]["weeks"][1]
        for status in ("missed", "partial"):
            request = copy.deepcopy(self.request)
            request["operation"] = "adapt_plan"
            request["adaptation"] = {
                "timezone": "Asia/Jakarta",
                "observation_date": (date.fromisoformat(week["start_date"]) - timedelta(days=1)).isoformat(),
                "week_start_date": week["start_date"],
                "week_end_date": week["end_date"],
                "data_fresh": True,
                "feedback": {
                    "pain_concern": False,
                    "illness": False,
                    "fatigue": "none",
                    "key_session_difficulty": "as_expected",
                    "perceived_readiness": 4,
                    "unavailable_dates": [],
                },
                "session_outcomes": [{"workout_id": missed["workout_id"], "status": status}],
            }
            outputs = {execute_canonical(copy.deepcopy(request)) for _ in range(10)}
            self.assertEqual(len(outputs), 1)
            result = json.loads(outputs.pop())
            self.assertEqual(result["status"], "adaptation_previewed")
            self.assertEqual(result["adaptation"]["selected_candidate"], "REDUCE_EASY_VOLUME")
            self.assertTrue(result["adaptation"]["validation"]["valid"])
            self.assertEqual(len(result["adaptation"]["deltas"]), 1)
            expected_reason = "MISSED_SESSION_REPORTED" if status == "missed" else "PARTIAL_SESSION_REPORTED"
            self.assertIn(expected_reason, result["adaptation"]["reason_codes"])

    def test_pain_blocks_adaptation_without_plan_edit(self) -> None:
        baseline = execute(self.request)
        missed = next(workout for workout in baseline["plan"]["weeks"][0]["workouts"] if workout["type"] == "run")
        week = baseline["plan"]["weeks"][1]
        request = copy.deepcopy(self.request)
        request["operation"] = "adapt_plan"
        request["adaptation"] = {
            "timezone": "Asia/Jakarta",
            "observation_date": (date.fromisoformat(week["start_date"]) - timedelta(days=1)).isoformat(),
            "week_start_date": week["start_date"],
            "week_end_date": week["end_date"],
            "data_fresh": True,
            "feedback": {"pain_concern": True, "illness": False, "fatigue": "none", "key_session_difficulty": "as_expected", "perceived_readiness": 4, "unavailable_dates": []},
            "session_outcomes": [{"workout_id": missed["workout_id"], "status": "missed"}],
        }
        result = execute(request)
        self.assertEqual(result["status"], "adaptation_blocked")
        self.assertEqual(result["adaptation"]["classification"], "RED")
        self.assertFalse(result["adaptation"]["applicable"])
        self.assertEqual(result["adaptation"]["deltas"], [])
        self.assertIn("PAIN_CONCERN", result["adaptation"]["reason_codes"])


if __name__ == "__main__":
    unittest.main()
