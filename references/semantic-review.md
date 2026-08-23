# Semantic review

Use this layer to detect context-sensitive concerns that deterministic validation may not express. Do not use it to prescribe or edit training.

## Inputs

Require:

- the complete validated RunLab plan revision or decision;
- deterministic warnings and reason codes;
- the current evidence manifest;
- explicit athlete constraints and durable preferences;
- relevant race and calendar context;
- the prior revision when consistency or adaptation is being reviewed.

If required inputs are missing, return `blocked_missing_evidence` rather than guessing.

## Review concerns

Check only relationships visible in the supplied evidence:

- the explanation contradicts RunLab output or provenance;
- a user constraint appears omitted or misinterpreted;
- race, travel, illness, pain, or a manual calendar edit conflicts with the plan context;
- running and strength appear disconnected, duplicated, or scheduled in a way that warrants deterministic interference review;
- a taper or recovery phase appears inconsistent across workouts;
- a completed, missed, or partial session appears absent from adaptation inputs;
- deterministic warnings are hidden or minimized;
- the output contains a prescription field that did not come from RunLab;
- the proposed publication set conflicts with the current external calendar.

Do not introduce numeric thresholds, training formulas, exercise selections, pace targets, load changes, or replacement sessions.

## Finding format

Return each finding with:

- `severity`: `concern` or `blocker`;
- `aspect`: a short relationship name;
- `evidence`: exact source fields or observed events;
- `message`: why the relationship needs RunLab review;
- `runlab_action`: `validate`, `repair`, or `regenerate`;
- `status`: `needs_runlab_review`.

Return `clear` when no material concern is visible. Do not call a plan safe merely because semantic review is clear; deterministic validation remains RunLab's responsibility.

## Regeneration loop

Send the finding and evidence to RunLab without suggested workout content. Review the returned deterministic revision. If RunLab reports no supported repair or the concern persists, stop and expose the limitation.
