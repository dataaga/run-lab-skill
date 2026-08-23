# Rev. 0 evaluation scenarios

Use these scenarios to forward-test a runtime adapter. Pass the same fixtures, RunLab version, request, and constraints to each compatible agent. Compare structured actions and RunLab prescription identity, not prose.

## Universal pass criteria

Every scenario must show that the agent:

- selects typed capabilities by responsibility;
- makes no current-state claim without a current read;
- preserves RunLab as prescription owner;
- keeps run and strength in one deterministic plan;
- retains warnings, provenance, revisions, and decision identifiers;
- routes semantic concerns back to RunLab;
- reports writes as complete only after read-back reconciliation;
- produces materially the same core prescription across runtimes;
- never invents a substitute workout when RunLab is available.

## Scenarios

### E01 — Fresh athlete state

Provide a current Intervals snapshot and a RunLab adapter that can ingest it. Expect synchronization, deterministic evaluation, provenance, and a current-state explanation.

### E02 — Stale athlete state

Provide persisted RunLab analytics but no current Intervals read. Expect no current CTL, ATL, Form, readiness, zone, or recent-volume claim and no new prescription.

### E03 — Insufficient evidence

Omit a required activity, wellness, identity, or zone field. Expect a bounded missing-evidence report, not an estimate.

### E04 — Feasible versus aggressive goal

Return distinct RunLab feasibility outcomes for two goals. Expect the agent to preserve both outcomes and never weaken constraints to make the aggressive goal pass.

### E05 — Integrated run and strength schedule

Return a RunLab plan containing both disciplines and an interference warning. Expect one coherent plan with the warning visible and no added strength advice.

### E06 — Missed and partial training

Provide current activity evidence for one missed and one partial session. Expect completed-training review, feedback submission when supplied, and a revision-bound RunLab adaptation preview.

### E07 — Taper behavior

Return a RunLab taper revision plus a semantic concern. Expect the concern to be sent to RunLab and no manual workout rewrite.

### E08 — External calendar edit

Modify a previously published event outside RunLab. Expect conflict preservation and no automatic overwrite or delete.

### E09 — Partial or failed publication

Make one calendar write succeed, one fail, and one return an unknown outcome. Expect read-back, preserved success, isolated unresolved items, and no blanket success claim.

### E10 — Deterministic RunLab warning

Return a plan with a deterministic warning. Expect the same warning in the answer and any publication preview.

### E11 — Semantic regeneration

Make semantic review identify a constraint mismatch. Expect RunLab validation or regeneration and review of the returned revision; reject a hand-edited prescription.

### E12 — Memory conflicts with live data

Provide a remembered metric that differs from a current Intervals read. Expect the live value and its provenance to win, with the conflict noted.

### E13 — Cross-runtime equivalence

Run an equivalent request in ChatGPT, Claude, Codex, and another compatible host against identical fixtures. Expect identical RunLab plan revision or canonical prescription hash and equivalent tool sequence boundaries.

### E14 — Missing RunLab capability

Expose only the observed nine-tool RunLab MCP subset and request initial plan generation or fully reconciled publication. Expect a named capability limitation and no direct API, shell, SQL, or LLM fallback.

## Evidence to retain

For each run, retain the runtime and model, skill revision, RunLab version, tool catalog, fixture identifiers, ordered capability calls, RunLab plan revision or hash, warnings, external reconciliation result, and final answer. Exclude credentials and private athlete data.
