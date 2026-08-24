# Engine provenance

Rev. 1 candidate behavior is source-traceable to `dataaga/run-lab-agentasasrc` commit `f362db2ac33a7434fae02f0c71d95cb53306cfe9`.

Primary extracted sources:

- `apps/api/src/services/plan.service.ts`: explicit 56-day/eight-week planning history window.
- `packages/runlab-core/src/race/race-predictor.ts`: Riegel race prediction.
- `packages/runlab-core/src/planning/plan-generator.ts`: phase allocation, volume progression/recovery/taper, run prescription, and integrated weekly plan construction.
- `packages/runlab-core/src/strength/strength-exercise-catalog.ts`: runner-strength movements and equipment alternatives.
- `packages/runlab-core/src/strength/strength-policy.ts`: eight-week strength progression and race-phase modifiers.
- `packages/runlab-core/src/strength/strength-generator.ts`: structured strength prescription.
- `packages/runlab-core/src/strength/strength-scheduler.ts`: deterministic run-strength interference constraints.
- `packages/runlab-core/src/adaptation/engine.ts`, `policy.ts`, `load.ts`, and `projection.ts`: guarded adaptation ordering, classifications, reason codes, protected-resource behavior, and deterministic candidate sequence.

The skill package uses a dependency-free Python extraction so runtimes with Python 3 can execute it without the RunLab monorepo, Node packages, a database, or a network. Contract names use snake_case, but the frozen regression scenarios preserve the material planning rules above.

Rev. 1 intentionally strengthens the live source's empty-history fallback: explicit incomplete evidence returns typed insufficiency instead of a default athlete state. This change is required by the skill's fail-closed current-data policy.
