# RunLab Skill — Rev. 0

A minimal, portable agent skill for operating [RunLab](https://github.com/dataaga/run-lab-agentasasrc) without turning the language model into a second training engine.

RunLab owns deterministic training decisions. The skill owns intent, current-data policy, tool orchestration, semantic review, explanation, and verified Intervals.icu publication.

## What Rev. 0 guarantees

- No current athlete-state claim without a current external data read.
- No LLM-authored substitute workout when RunLab is available.
- Running and strength remain one structured RunLab plan.
- Semantic concerns return to RunLab for validation, repair, or regeneration.
- Calendar publication is complete only after Intervals.icu MCP read-back and reconciliation.
- Compatible agents may explain differently, but must preserve the same deterministic prescription.

## Requirements

- A host that supports the open Agent Skills `SKILL.md` format.
- A typed RunLab adapter exposing the capabilities needed by the requested workflow.
- An Intervals.icu MCP server for current athlete data and calendar operations. Rev. 0 was reviewed against [hhopke/intervals-icu-mcp](https://github.com/hhopke/intervals-icu-mcp).

Do not place athlete exports, API keys, tokens, or private RunLab configuration in this repository.

## Install

Clone the repository into a skill directory named `run-lab`.

### Codex

Codex discovers user skills under `$HOME/.agents/skills` and repository skills under `.agents/skills`. For a user install:

```bash
git clone https://github.com/dataaga/run-lab-skill.git "$HOME/.agents/skills/run-lab"
```

On PowerShell:

```powershell
git clone https://github.com/dataaga/run-lab-skill.git "$env:USERPROFILE\.agents\skills\run-lab"
```

Invoke it with `$run-lab`, or let Codex select it from the description. See the official [ChatGPT and Codex skill documentation](https://learn.chatgpt.com/docs/build-skills).

### Claude Code

Claude Code discovers personal skills under `~/.claude/skills` and project skills under `.claude/skills`:

```bash
git clone https://github.com/dataaga/run-lab-skill.git "$HOME/.claude/skills/run-lab"
```

Invoke it with `/run-lab`, or let Claude select it when relevant. See the official [Claude Code skill documentation](https://code.claude.com/docs/en/skills).

### ChatGPT and other hosts

Standalone skills are available in the ChatGPT desktop app through the Skills interface. For ChatGPT web/mobile distribution, package the skill with its connectors as a plugin; plugin packaging is outside Rev. 0. Other compatible hosts should point their Agent Skills loader at this repository root.

## Configure tools

Expose tools with least privilege:

- RunLab read, feedback, preview, apply, and any additional typed capabilities required for synchronization, feasibility, plan generation, validation/repair, completed-training review, and publication preparation.
- Intervals.icu MCP reads for profile, fitness, activities, wellness, zones, and calendar state.
- Intervals.icu MCP writes only when publication is requested.

Tool names vary by adapter. The skill discovers capabilities and fails closed when a required deterministic capability is missing. See [the tool contract](references/tool-contract.md).

## Use

Example requests:

```text
Evaluate my current training and create the appropriate next plan.
Review what I completed this week and ask RunLab whether the remaining plan should change.
Explain RunLab's latest adaptation decision.
Publish the validated next week to Intervals.icu and verify every event.
```

Planning does not imply publication. Publication needs explicit scope and post-write verification.

## Known limitations

The RunLab MCP catalog observed during Rev. 0 exposes nine guarded tools for status, plan and analytics reads, feedback, weekly adaptation, and publication. It does not expose initial plan generation, explicit synchronization/freshness, completed-week review, or external read-back reconciliation through that catalog. Those behaviors exist elsewhere in RunLab's typed application/API/CLI surfaces, but a compatible bounded adapter must expose them to the host.

When only the nine-tool catalog is available, the skill deliberately refuses unsupported initial-generation or fully reconciled publication workflows. It does not bypass the boundary with direct HTTP, SQL, shell, filesystem access, or invented training logic.

## Validate

```bash
python scripts/validate_skill.py
```

For Codex authoring environments that include `skill-creator`, also run its `quick_validate.py` against this directory. Behavioral scenarios are in [references/evaluation-scenarios.md](references/evaluation-scenarios.md).

## License and attribution

Released under the [MIT License](LICENSE). Design provenance and third-party acknowledgements are in [references/attribution.md](references/attribution.md).

This repository is released as **Rev. 0**, not v1.
