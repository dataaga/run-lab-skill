# RunLab workflows

Load only the section matching the athlete's request. Use the tool contract in `references/tool-contract.md` for capability and error details.

## Evaluate current training

1. Identify the decision time, athlete, question, and required current facts.
2. Read current Intervals athlete, activity, wellness, zone, fitness, and calendar data needed for that question.
3. Build the evidence manifest and reject insufficient or contradictory evidence.
4. Synchronize or rebuild RunLab state through a supported typed capability.
5. Ask RunLab to evaluate current state and completed training.
6. Preserve RunLab warnings, provenance, and reason codes.
7. Perform semantic review without changing the prescription.
8. Explain observed facts, deterministic findings, uncertainty, and the next supported action separately.

If current Intervals facts are available but RunLab cannot ingest or evaluate them, report those facts as observations only. Do not turn them into a training decision.

## Evaluate a goal and generate a plan

1. Complete the current-training workflow.
2. Confirm the goal, date, priority, user constraints, availability, durable preferences, and any relevant health limitations.
3. Ask RunLab to evaluate feasibility. Preserve typed aggressive, infeasible, or insufficient-evidence outcomes.
4. If feasible and requested, ask RunLab to generate one integrated run-and-strength plan.
5. Require a plan revision, engine/policy provenance, validation status, structured workouts, and deterministic warnings.
6. Perform semantic review against current facts and explicit constraints.
7. If review raises a material concern, send only the concern and supporting facts to RunLab for validation, repair, or regeneration. Review the new revision.
8. Present the RunLab plan without substituting sessions. Explain why it fits or why generation stopped.

Never make an aggressive goal feasible by silently changing the date, target, availability, or safety constraints.

## Review completed or missed training

1. Read the relevant current Intervals activities, wellness, and calendar window.
2. Synchronize RunLab and request its completed-training review.
3. Preserve distinctions among completed, partial, missed, skipped, manually changed, and unlinked work.
4. Submit athlete feedback through the supported RunLab capability when the athlete provides it.
5. Ask RunLab for an adaptation preview bound to the active plan revision.
6. Explain the decision classification, reasons, warnings, deltas, and approval requirement.
7. Apply only an approved, applicable decision with matching plan revision and decision hash.
8. Re-read the plan and affected calendar state after application.

Do not manually reduce, move, replace, or add a workout because a session was missed.

## Resolve a semantic concern

1. State the concern as a relationship among visible facts, constraints, and deterministic output.
2. Do not propose replacement prescription details.
3. Call RunLab validation, repair, or regeneration with the concern and evidence.
4. Require a new or explicitly unchanged deterministic revision.
5. Repeat semantic review once on the returned result.
6. If the concern remains and RunLab cannot resolve it, label the result blocked or limited. Do not patch it in prose.

## Publish a plan

1. Confirm the exact validated RunLab plan revision and publication horizon.
2. Require RunLab's expected-state manifest and deterministic publication eligibility.
3. Read the current Intervals calendar across the affected horizon.
4. Classify owned events, unchanged events, manual edits, duplicates, removed mappings, and ambiguous resources.
5. Present the intended mutation set and obtain explicit approval unless the current request already approves that exact set.
6. Write only approved items through Intervals.icu MCP.
7. Read back the full affected calendar window and returned event identities.
8. Reconcile expected versus observed state item by item.
9. Report partial writes and conflicts without claiming overall success.
10. Retry only unresolved retryable items after another read, preserving stable identities.

Never claim Garmin delivery from Intervals acceptance. Never delete a manual or ambiguous event to make reconciliation pass.

## Explain an existing RunLab decision

1. Read the current decision or plan revision from RunLab.
2. Read current external facts only if the user asks whether it remains appropriate now.
3. Explain RunLab reason codes, phase, warnings, provenance, and resource deltas in plain language.
4. Distinguish the engine's decision from semantic interpretation.
5. Avoid adding workout details that are absent from the deterministic result.
