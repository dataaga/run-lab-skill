# Deterministic engine contract

The engine reads one UTF-8 JSON object and emits one canonical JSON line. It has no network, database, MCP, clock, or persistent-state dependency.

## Evaluate and plan

Use `operation: "evaluate_and_plan"` with:

```json
{
  "schema_version": 1,
  "operation": "evaluate_and_plan",
  "decision_date": "YYYY-MM-DD",
  "athlete": {
    "profile": {
      "available_run_days": ["TUE", "THU", "SAT", "SUN"],
      "long_run_day": "SUN",
      "gym_frequency": 2,
      "available_gym_days": ["MON", "WED", "FRI"],
      "strength_level": "beginner|intermediate|advanced",
      "equipment_access": ["bodyweight", "dumbbells", "barbell", "bands", "machines"]
    },
    "evidence_window": {
      "start_date": "YYYY-MM-DD",
      "end_date": "YYYY-MM-DD",
      "complete": true
    },
    "activities": [
      {"id": "stable-source-id", "date": "YYYY-MM-DD", "type": "run", "distance_km": 10, "duration_seconds": 3600, "tss": 60}
    ],
    "performance": {"date": "YYYY-MM-DD", "distance_m": 10000, "time_seconds": 3000},
    "current_metrics": {"ctl": 38, "atl": 35, "source": "supplied source label"}
  },
  "planning_request": {
    "event_options": [
      {"event_name": "Example Half", "race_date": "YYYY-MM-DD", "race_type": "5k|10k|half|full", "target_time_seconds": null}
    ]
  }
}
```

`evidence_window.complete` asserts that the supplied activity list covers the stated period, including days with no activity. Planning requires coverage of the 56 days ending on `decision_date`, at least one valid run, explicit performance evidence, profile constraints, and at least one event option. Missing evidence returns `status: "insufficient_evidence"` and no athlete evaluation or plan.

## Validate

Use `operation: "validate_plan"` with `schema_version: 1` and the unchanged `plan` object. The result contains `validation.valid`, typed issues, warnings, reason codes, and validator revision.

## Repair or regenerate

Use the complete evaluate-and-plan request with `operation: "repair_plan"`. You may include `candidate_plan` for audit context, but the engine ignores it and regenerates solely from original structured athlete evidence. A successful result has `status: "repaired"`.

## Adapt

Use the complete evaluate-and-plan request with `operation: "adapt_plan"` and:

```json
{
  "adaptation": {
    "timezone": "Area/City",
    "observation_date": "YYYY-MM-DD",
    "week_start_date": "YYYY-MM-DD",
    "week_end_date": "YYYY-MM-DD",
    "data_fresh": true,
    "feedback": {
      "pain_concern": false,
      "illness": false,
      "fatigue": "none|mild|moderate|severe",
      "key_session_difficulty": "not_applicable|easier|as_expected|harder|unable",
      "perceived_readiness": 4,
      "unavailable_dates": []
    },
    "session_outcomes": [{"workout_id": "W01-TUE-run-1", "status": "completed|missed|partial"}]
  }
}
```

The engine returns a blocked, no-op, or previewed decision. Previewed adaptations contain immutable before/after deltas, hashes, policy and reason codes, an adapted integrated plan, and deterministic validation. They require user approval before any future publication layer may apply them.

## Result ownership

Engine results include `engine_revision`, `schema_version`, `status`, evidence sufficiency where relevant, reason codes, validation, and RunLab source provenance. Consumers may explain these values but must not silently change them.
