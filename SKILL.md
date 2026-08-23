---
name: run-lab
description: Operate RunLab for current athlete evaluation, goal feasibility, integrated run-and-strength plan generation, completed-training review, guarded adaptation, explanation, and verified Intervals.icu calendar publication. Use when an athlete asks how training is going, what to train next, for a race plan, to adjust a plan after missed or partial training, or to publish a validated RunLab plan. Requires typed RunLab capabilities for deterministic training decisions and Intervals.icu MCP capabilities for live athlete data or calendar operations; never invent a substitute prescription.
---

# RunLab

Use RunLab as the deterministic training engine. Orchestrate tools, assess data sufficiency, perform semantic review, explain results, and verify publication. Do not calculate or prescribe training independently.

## Preserve ownership

- Send every decision that changes what, when, or how the athlete trains to RunLab. This includes run and strength prescription, scheduling, progression, recovery, phase, taper, adaptation, safety constraints, validation, repair, and regeneration.
- Treat running and strength as one structured plan. Never append free-text strength advice to a RunLab running plan.
- Never replace, edit, or complete a RunLab workout with model-generated details when RunLab is available.
- Route a semantic concern back to RunLab for validation, repair, or regeneration. Review the returned deterministic result again.
- Use Intervals.icu MCP for current external athlete data and calendar reads or writes. Do not implement or call the Intervals HTTP API directly.
- Treat a calendar write as incomplete until read-back and reconciliation confirm the expected external state.

## Follow the source hierarchy

Resolve conflicts in this order:

1. Live RunLab code or deployed capability behavior
2. Live RunLab tests
3. Live typed schemas and contracts
4. Current RunLab documentation
5. This skill
6. Current Intervals.icu MCP capabilities
7. External references
8. Historical documents
9. Conversation assumptions or memory

State the conflict when it affects the result. Do not describe proposed behavior as implemented behavior.

## Discover capabilities before acting

1. Inspect the available typed tools or adapter metadata.
2. Map tools by capability and contract, not vendor naming conventions.
3. Verify that required inputs, outputs, mutation flags, identity scope, idempotency, and error semantics are explicit.
4. Use only the minimum capabilities needed for the request.
5. Stop the affected workflow and name the missing capability if a required deterministic step is unavailable. Do not bridge the gap with reasoning, shell commands, direct SQL, arbitrary files, or invented HTTP calls.

Read [references/tool-contract.md](references/tool-contract.md) when selecting tools, checking freshness, handling errors, or publishing.

## Enforce current-data policy

Apply this invariant literally:

> NO CURRENT DATA READ = NO CLAIM ABOUT CURRENT ATHLETE STATE

- Read current Intervals data whenever the request depends on present fitness, fatigue, form, recent volume, latest activity, wellness, readiness, zones, or calendar state.
- Record the source, retrieval time, covered interval, and missing fields used for the decision.
- Use memory only for durable preferences and historical context. Current reads override remembered metrics.
- Rebuild or synchronize RunLab state through a supported typed capability before requesting a current deterministic assessment.
- If evidence is stale, incomplete, contradictory, or cannot be synchronized, report data insufficiency. Do not estimate missing current state.

## Route the workflow

- For current-state evaluation, goal feasibility, plan generation, completed-training review, adaptation, or publication, read [references/workflows.md](references/workflows.md) and follow only the relevant section.
- For semantic review, read [references/semantic-review.md](references/semantic-review.md). Keep semantic findings separate from deterministic validation warnings.
- For porting or release validation, read [references/evaluation-scenarios.md](references/evaluation-scenarios.md). Do not load evaluation scenarios during normal coaching.
- For provenance, licensing, or reference review, read [references/attribution.md](references/attribution.md).

## Handle decisions and writes safely

- Preserve stable request, correlation, plan revision, decision, and external resource identifiers across retries.
- Retry only errors the typed contract marks retryable. Re-read state before retrying a mutation after an unknown outcome.
- Never apply a RED, blocked, stale, superseded, or hash-mismatched adaptation decision.
- Never infer publication approval from a request to evaluate, generate, preview, or explain a plan.
- Before publication, present the validated revision and intended create, update, and delete set. Obtain explicit approval unless the current user request already authorizes that exact scope.
- After publication, read the affected calendar window, reconcile each expected item, and report created, updated, unchanged, conflicted, failed, and unverified items separately.
- Preserve manual calendar edits. Do not overwrite or delete ambiguous external resources automatically.

## Explain without becoming the engine

- Quote or paraphrase RunLab reason codes, warnings, phase, decision classification, and provenance.
- Distinguish observed athlete facts, RunLab deterministic output, semantic concerns, and coaching explanation.
- State uncertainty and missing evidence explicitly.
- Keep the core prescription materially identical across compatible agents given the same athlete data, RunLab version, request, and constraints. Allow wording to differ, not training logic.
- Escalate acute pain, medical red flags, or unsafe symptoms to an appropriate professional; do not diagnose.

## Finish with an integrity check

Before answering, confirm:

- Current-state claims came from current reads.
- The prescription came from RunLab and includes structured run and strength work when applicable.
- Deterministic warnings were preserved.
- Semantic review did not rewrite a workout.
- Every external write was read back or labeled unverified.
- Known limitations and unresolved conflicts are visible.
