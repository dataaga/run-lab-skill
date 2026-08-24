---
name: run-lab
description: Evaluate supplied athlete evidence, recommend a realistic race goal, generate an integrated running-and-strength block, validate it, and adapt or repair it through RunLab's bundled deterministic engine. Use for current training review, next-block planning, goal feasibility, missed or partial session adaptation, and plan explanation when athlete data is supplied explicitly; never invent missing current data or a replacement workout.
---

# RunLab

Use the bundled deterministic engine for every calculation and training decision. The model collects input, executes the engine, reviews meaning, and explains the unchanged result.

## Preserve deterministic ownership

- Never calculate athlete metrics, goal feasibility, phase, progression, recovery, running work, strength work, scheduling, taper, or adaptation yourself.
- Never add, remove, reorder, or edit a workout returned by the engine.
- Treat running and strength as one integrated plan.
- Do not use conversation memory as current athlete evidence.
- Do not call Intervals.icu, MCP, HTTP, SQL, a RunLab server, or another training engine in this revision.

## Collect structured evidence

Read [references/engine-contract.md](references/engine-contract.md) for the exact input when evaluating, planning, validating, repairing, or adapting.

Apply this invariant literally:

> NO CURRENT DATA = NO CLAIM ABOUT CURRENT ATHLETE STATE

Convert only facts the user supplied into the input contract. Preserve dates, units, availability, source metrics, performance evidence, preferences, completed or missed sessions, and wellness exactly. If a required value is absent, leave it absent and let the engine return typed insufficiency; do not fill gaps with assumptions.

Pass `decision_date` explicitly. Never let wall-clock time choose the plan.

## Execute the bundled engine

1. Write the structured request to a temporary JSON file outside the skill directory.
2. From any working directory, run:

   `python <skill-directory>/scripts/run_engine.py --input <request.json>`

3. Parse the single JSON line on stdout. Exit code `0` means the engine returned a structured result; exit code `2` means malformed input or an unsupported operation.
4. If Python 3 or bundled-script execution is unavailable, stop and report the runtime limitation. Do not substitute model arithmetic or prose.

Use these operations:

- `evaluate_and_plan` for athlete evaluation, deterministic goal recommendation, integrated plan generation, and validation.
- `validate_plan` to check an unchanged candidate plan.
- `repair_plan` to regenerate from the original structured athlete request. Candidate edits are never trusted as source input.
- `adapt_plan` for supplied completed, missed, or partial sessions and wellness evidence.
- `runtime_proof` only for release/runtime verification.

## Review without editing

Perform semantic review only after a successful engine result. Check whether warnings, constraints, evidence scope, and stated user intent are coherently represented. Keep semantic concerns separate from deterministic validation issues.

If a concern could affect training, call `validate_plan`. If validation fails or the concern remains, call `repair_plan` or `adapt_plan` with the original structured evidence. Review the new engine result. Never patch the plan in prose.

## Explain the result

Distinguish:

- supplied athlete facts;
- deterministic evaluation and goal logic;
- deterministic prescriptions and validation;
- warnings, insufficiency, or semantic concerns;
- plain-language explanation.

Preserve reason codes, provenance, engine revision, validation outcome, and every workout materially unchanged. For pain, illness, medical red flags, or unsafe symptoms, preserve the engine's blocked result and recommend appropriate professional care without diagnosing.

## Final integrity check

Before answering, confirm that no athlete metric, goal decision, workout, schedule change, or repair originated in model reasoning; no current-data claim exceeds supplied evidence; and no network or publication action occurred.
