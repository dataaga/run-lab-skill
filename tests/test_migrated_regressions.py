from __future__ import annotations

import json
import unittest
from pathlib import Path

from engine.race import predict_time_riegel
from engine.runlab_engine import execute
from engine.strength import DAY_ORDER, generate_strength_workout, schedule_strength_sessions, strength_block_position


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "complete-evaluation-input.json"


class MigratedRunLabRegressionTest(unittest.TestCase):
    def test_riegel_prediction_changes_with_source_time(self) -> None:
        slow = predict_time_riegel(5_000, 30 * 60, 10_000)
        fast = predict_time_riegel(5_000, 20 * 60, 10_000)
        self.assertGreater(slow, fast)
        self.assertGreater(slow, 0)

    def test_eight_week_strength_block_positions_and_stages(self) -> None:
        self.assertEqual(strength_block_position(1), (1, 1))
        self.assertEqual(strength_block_position(8), (1, 8))
        self.assertEqual(strength_block_position(9), (2, 1))
        stages = [
            generate_strength_workout("A", "base", week, "advanced", ["barbell", "machines"])["stage"]
            for week in range(1, 9)
        ]
        self.assertEqual(stages, ["adaptation", "adaptation", "strength", "strength", "strength", "power", "power", "deload"])

    def test_strength_scheduler_is_deterministic_and_avoids_day_before_key_runs(self) -> None:
        runs = [
            {"day_of_week": "TUE", "scheduled_date": "2026-08-04", "is_key_workout": True},
            {"day_of_week": "THU", "scheduled_date": "2026-08-06", "is_key_workout": False},
            {"day_of_week": "SUN", "scheduled_date": "2026-08-09", "is_key_workout": True},
        ]
        args = ("2026-08-03", 3, "base", 2, DAY_ORDER, runs, False, "2026-10-04")
        first = schedule_strength_sessions(*args)
        self.assertEqual(first, schedule_strength_sessions(*args))
        key_dates = {run["scheduled_date"] for run in runs if run["is_key_workout"]}
        for session in first:
            index = DAY_ORDER.index(session["day_of_week"])
            self.assertNotIn(DAY_ORDER[(index + 1) % 7], {"TUE", "SUN"})
            self.assertNotIn(session["scheduled_date"], key_dates)

    def test_plan_has_recovery_weeks_and_never_ramps_more_than_source_bound(self) -> None:
        request = json.loads(FIXTURE.read_text(encoding="utf-8"))
        plan = execute(request)["plan"]
        volumes = [float(week["target_volume_km"]) for week in plan["weeks"]]
        self.assertTrue(any(current < volumes[index - 1] for index, current in enumerate(volumes[1:], start=1)))
        for index, current in enumerate(volumes[1:-1], start=1):
            self.assertLessEqual(current, volumes[index - 1] * 1.11 + 0.1)


if __name__ == "__main__":
    unittest.main()
