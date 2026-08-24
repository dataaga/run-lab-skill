# RunLab Skill — Rev. 1 candidate

A portable Agent Skill that bundles a deterministic RunLab training engine. It evaluates explicitly supplied athlete evidence, recommends a feasible race goal, generates one integrated running-and-strength plan, validates it, and produces guarded adaptation or regeneration results without a network dependency.

Rev. 0 remains reproducible at Git tag `rev-0` and is not modified by this branch.

## Runtime

- Python 3.10 or newer.
- A Skill host able to execute bundled scripts.
- No Node packages, server, database, MCP server, Intervals.icu connection, or network access is required for planning.

Run a complete fixture:

```bash
python scripts/run_engine.py --input tests/fixtures/complete-evaluation-input.json
```

The CLI writes one canonical JSON line to stdout. Identical engine revision and input produce byte-identical output.

## Deterministic ownership

The bundled engine owns evidence sufficiency, athlete evaluation, race prediction and feasibility, phases, progression, recovery, taper, structured run and strength prescription, scheduling interference, guarded adaptation, validation, reason codes, hashes, and provenance. The LLM may collect evidence, request validation or regeneration, review meaning, and explain the result; it may not calculate or edit training.

Missing current evidence fails closed. The engine never infers athlete facts from memory or fetches them from an external service.

See [the engine contract](references/engine-contract.md), [source provenance](references/engine-provenance.md), and [attribution](references/attribution.md).

## Validate

```bash
python -m unittest discover -s tests -p "test_*.py" -v
python scripts/validate_skill.py
```

The end-to-end fixture is executed repeatedly and checked against a frozen canonical SHA-256 digest.

## Explicitly deferred

Rev. 1 does not implement Intervals.icu API or MCP access, OAuth or API-key handling, live reads, calendar publication, read-back reconciliation, Hermes, OpenClaw, SQL, web UI, or an application server. A future integration may supply the same structured input and consume the same structured output without entering the deterministic core.

## Status

This branch is a Rev. 1 release candidate. Do not release it until runtime, regression, portability, scope, and Rev. 0 preservation checks all pass.
