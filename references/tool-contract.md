# Tool and capability contract

Load this reference only when discovering tools, checking current-data sufficiency, handling errors, or publishing.

## Select by capability

Require a typed capability with bounded inputs and outputs for each material step. Tool names may vary by runtime.

| Capability | Owner | Required behavior |
| --- | --- | --- |
| Read operational status | RunLab | Return health, active plan/revision, pending decisions, and relevant sync or freshness state. |
| Synchronize athlete state | RunLab | Ingest the supplied or externally retrieved athlete facts through a supported adapter and rebuild derived state deterministically. |
| Evaluate current state | RunLab | Return deterministic metrics, sufficiency, provenance, warnings, and reason codes. |
| Evaluate goal feasibility | RunLab | Accept the goal, athlete state, constraints, and as-of time; return feasibility or a typed rejection. |
| Generate an integrated plan | RunLab | Return one revision containing structured running and strength work, phases, taper, provenance, warnings, and validation status. |
| Validate, repair, or regenerate | RunLab | Validate mechanically and produce a new deterministic revision when repair is allowed. Never require the agent to edit a workout. |
| Review completed training | RunLab | Compare persisted planned and completed training and return deterministic findings for the next decision. |
| Preview and apply adaptation | RunLab | Bind previews to athlete, plan revision, decision hash, and approval policy; reject stale or unsafe application. |
| Explain a decision | RunLab | Return stable reason codes, warnings, policy/version provenance, and affected resources. |
| Prepare publication | RunLab | Return validated external payloads, stable identities, hashes, and an expected-state manifest without bypassing plan ownership. |
| Read current athlete data | Intervals.icu MCP | Return athlete profile, recent activities, wellness, zones/settings, fitness history, and calendar state as needed. |
| Write and read calendar state | Intervals.icu MCP | Create or update only the approved events, then read the affected window and individual events for reconciliation. |

Reject untyped natural-language tools for deterministic decisions. Reject any adapter that exposes direct SQL, arbitrary filesystem access, arbitrary shell access, or unrestricted HTTP as its domain interface.

## Observed RunLab MCP baseline

The authoritative checkout inspected for Rev. 0 exposed this frozen MCP catalog at RunLab commit `f362db2`:

- `runlab_get_status`
- `runlab_get_current_plan`
- `runlab_get_analytics_summary`
- `runlab_submit_feedback`
- `runlab_preview_week`
- `runlab_get_planning_decision`
- `runlab_apply_adaptation`
- `runlab_reject_adaptation`
- `runlab_publish_weekly_plan`

Verify the live catalog before use. The observed executor binds owner and athlete identity from the authenticated principal, uses strict inputs, preserves request and correlation IDs, fences publication by scope and trust stage, and returns typed errors.

Do not assume the observed nine-tool catalog supports the complete Rev. 0 workflow:

- It does not expose initial goal feasibility or plan generation.
- Its analytics response identifies persisted RunLab state but does not prove that state is current.
- It does not expose a RunLab synchronization capability through MCP.
- Completed-week review exists in RunLab's typed CLI/application surface, not in the observed MCP catalog.
- Its weekly publication tool reports local persistence and Intervals acceptance but does not perform Intervals MCP read-back reconciliation.

Use an equivalent typed RunLab adapter when it exposes these existing RunLab capabilities safely. Otherwise, stop that workflow and report the limitation. Do not call a private route or CLI through arbitrary shell or HTTP as a hidden fallback.

## Observed Intervals.icu MCP baseline

At Rev. 0, the `hhopke/intervals-icu-mcp` reference exposes relevant tools in these groups. Discover the live schemas instead of hard-coding arguments.

- Identity and current configuration: `icu_list_athletes`, `icu_get_athlete_profile`, `icu_get_sport_settings`
- Current fitness: `icu_get_fitness_summary`, `icu_get_fitness_chart`
- Activities: `icu_get_recent_activities`, `icu_get_activities_by_date`, `icu_get_activity_details`
- Wellness: `icu_get_wellness_data`, `icu_get_wellness_for_date`
- Calendar reads: `icu_get_calendar_events`, `icu_get_upcoming_workouts`, `icu_get_event`
- Calendar writes: `icu_create_event`, `icu_update_event`, `icu_bulk_create_events`

Use the least destructive tool. Do not use event or activity deletion to resolve a mismatch automatically. An Intervals event and a completed activity are distinct records.

## Establish current-data sufficiency

For each decision, create an internal evidence manifest containing:

- athlete identity and timezone;
- retrieval time and source tool;
- source timestamps and effective dates;
- requested and returned date coverage;
- latest relevant completed activity;
- wellness coverage when readiness matters;
- effective zones/settings when targets depend on them;
- race and manual calendar events across the planning horizon;
- missing, malformed, contradictory, or future-dated fields.

Treat evidence as insufficient when the source timestamp is absent or implausible, coverage misses the decision period, the athlete identity is ambiguous, a required field is missing, or RunLab cannot ingest/rebuild it. Do not invent a universal freshness duration; determine freshness from the decision horizon and the source's own timestamps.

## Handle typed errors

| Error class | Action |
| --- | --- |
| Validation, authorization, or policy blocked | Do not retry unchanged input. Explain the required correction or authority. |
| Not found | Re-resolve owner-scoped identity or resource once. Do not probe other athletes. |
| Version, hash, idempotency, ownership, or external-edit conflict | Read current RunLab and Intervals state, preserve the conflict, and request a new deterministic decision when needed. |
| Lock contention, timeout, rate limit, or dependency unavailable | Follow the contract's retryable flag. Before retrying a mutation with an unknown outcome, read current state. |
| Internal or malformed response | Fail closed, retain correlation identifiers, and avoid exposing secrets or raw foreign errors. |

Reuse the same request identity only for byte-equivalent intent. Use a new identity when the requested input changes.

## Reconcile publication

Require RunLab to produce a validated expected-state manifest. For each event, retain:

- RunLab plan and revision;
- RunLab workout/resource identity;
- intended action;
- target date and time semantics;
- content hash or equivalent canonical fingerprint;
- expected external identity when one already exists.

Then:

1. Read the target calendar window before writing and classify manual edits, ownership ambiguity, duplicates, and removed mappings.
2. Show the exact create, update, and delete set. Do not infer approval.
3. Write through Intervals.icu MCP using stable external identities where supported.
4. Read the complete affected window and any returned event identities.
5. Match expected to observed by stable identity first, then by the deterministic manifest. Do not reconcile by title alone.
6. Report every item as created, updated, unchanged, conflicted, failed, or unverified.
7. On a partial or unknown outcome, preserve confirmed successes and retry only unresolved items after a fresh read.

Success means expected external state was observed. A successful tool response without read-back is only an accepted or attempted write.
