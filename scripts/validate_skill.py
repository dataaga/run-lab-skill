#!/usr/bin/env python3
"""Dependency-free structural and invariant checks for RunLab Skill Rev. 0."""

from __future__ import annotations

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "SKILL.md"
REQUIRED_FILES = (
    SKILL,
    ROOT / "README.md",
    ROOT / "LICENSE",
    ROOT / "agents" / "openai.yaml",
    ROOT / "references" / "tool-contract.md",
    ROOT / "references" / "workflows.md",
    ROOT / "references" / "semantic-review.md",
    ROOT / "references" / "evaluation-scenarios.md",
    ROOT / "references" / "attribution.md",
)


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def frontmatter(text: str, errors: list[str]) -> dict[str, str]:
    match = re.match(r"\A---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        fail(errors, "SKILL.md must start with YAML frontmatter")
        return {}
    values: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            fail(errors, f"invalid frontmatter line: {line}")
            continue
        key, value = line.split(":", 1)
        values[key.strip()] = value.strip()
    if set(values) != {"name", "description"}:
        fail(errors, "frontmatter must contain only name and description")
    return values


def validate_links(text: str, errors: list[str]) -> None:
    for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
        if "://" in target or target.startswith("#"):
            continue
        path = (ROOT / target).resolve()
        try:
            path.relative_to(ROOT.resolve())
        except ValueError:
            fail(errors, f"link escapes skill root: {target}")
            continue
        if not path.exists():
            fail(errors, f"broken local link: {target}")


def main() -> int:
    errors: list[str] = []
    for path in REQUIRED_FILES:
        if not path.is_file():
            fail(errors, f"missing required file: {path.relative_to(ROOT)}")
    if errors:
        print("\n".join(f"ERROR: {item}" for item in errors))
        return 1

    skill_text = SKILL.read_text(encoding="utf-8")
    values = frontmatter(skill_text, errors)
    if values.get("name") != "run-lab":
        fail(errors, "skill name must be run-lab")
    if len(values.get("description", "")) < 80:
        fail(errors, "description must explain scope and trigger conditions")
    if len(skill_text.splitlines()) > 500:
        fail(errors, "SKILL.md exceeds 500 lines")
    if "NO CURRENT DATA READ = NO CLAIM ABOUT CURRENT ATHLETE STATE" not in skill_text:
        fail(errors, "current-data invariant is missing")
    for phrase in (
        "Never replace, edit, or complete a RunLab workout",
        "read-back and reconciliation",
        "Treat running and strength as one structured plan",
        "direct SQL",
    ):
        if phrase not in skill_text:
            fail(errors, f"required boundary is missing: {phrase}")

    all_markdown = "\n".join(
        path.read_text(encoding="utf-8")
        for path in ROOT.rglob("*.md")
        if ".git" not in path.parts
    )
    if re.search(r"\bTODO\b|\bTBD\b", all_markdown, re.IGNORECASE):
        fail(errors, "unfinished TODO or TBD marker found")
    forbidden_formulae = (
        r"\b(?:CTL|ATL|TSS|TRIMP|ACWR)\s*=",
        r"\b\d+\s*%\s+(?:weekly|volume|intensity|load)",
        r"\b\d+\s*[x×]\s*\d+\s+(?:reps?|sets?)",
    )
    for pattern in forbidden_formulae:
        if re.search(pattern, all_markdown, re.IGNORECASE):
            fail(errors, f"possible independent training formula found: {pattern}")

    validate_links(skill_text, errors)
    validate_links((ROOT / "README.md").read_text(encoding="utf-8"), errors)

    scenarios = (ROOT / "references" / "evaluation-scenarios.md").read_text(encoding="utf-8")
    expected_ids = {f"E{number:02d}" for number in range(1, 15)}
    observed_ids = set(re.findall(r"^### (E\d{2})\b", scenarios, re.MULTILINE))
    if observed_ids != expected_ids:
        fail(errors, f"scenario coverage mismatch: expected {sorted(expected_ids)}, got {sorted(observed_ids)}")

    metadata = (ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8")
    if 'default_prompt: "Use $run-lab ' not in metadata:
        fail(errors, "agents/openai.yaml must explicitly invoke $run-lab")
    if "Rev. 0" not in (ROOT / "README.md").read_text(encoding="utf-8"):
        fail(errors, "README must identify the release as Rev. 0")

    if errors:
        print("\n".join(f"ERROR: {item}" for item in errors))
        return 1
    print("PASS: RunLab Skill Rev. 0 structure and invariants validated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
