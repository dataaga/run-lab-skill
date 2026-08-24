"""Race prediction extracted from RunLab's deterministic race predictor.

Source: dataaga/run-lab-agentasasrc
packages/runlab-core/src/race/race-predictor.ts at f362db2ac33a7434fae02f0c71d95cb53306cfe9.
"""

from __future__ import annotations

import math


RIEGEL_EXPONENT = 1.06
RACE_DISTANCE_METERS = {
    "5k": 5_000.0,
    "10k": 10_000.0,
    "half": 21_097.5,
    "full": 42_195.0,
}
MINIMUM_PLAN_WEEKS = {"5k": 6, "10k": 8, "half": 10, "full": 12}


def js_round(value: float) -> int:
    """Match JavaScript Math.round for the non-negative domain used here."""

    return math.floor(value + 0.5)


def predict_time_riegel(source_distance_m: float, source_time_seconds: int, target_distance_m: float) -> int:
    if source_distance_m <= 0 or source_time_seconds <= 0 or target_distance_m <= 0:
        return 0
    return js_round(source_time_seconds * math.pow(target_distance_m / source_distance_m, RIEGEL_EXPONENT))
