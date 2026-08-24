#!/usr/bin/env python3
"""Dependency-free structural and portability checks for RunLab Skill Rev. 1."""

from __future__ import annotations

import ast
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
    ROOT / "engine" / "__init__.py",
    ROOT / "engine" / "runlab_engine.py",
    ROOT / "engine" / "evaluation.py",
    ROOT / "engine" / "race.py",
    ROOT / "engine" / "planning.py",
    ROOT / "engine" / "strength.py",
    ROOT / "engine" / "adaptation.py",
    ROOT / "engine" / "validation.py",
    ROOT / "scripts" / "run_engine.py",
    ROOT / "references" / "engine-contract.md",
    ROOT / "references" / "engine-provenance.md",
    ROOT / "references" / "attribution.md",
    ROOT / "tests" / "fixtures" / "runtime-proof-input.json",
    ROOT / "tests" / "fixtures" / "complete-evaluation-input.json",
    ROOT / "tests" / "fixtures" / "complete-evaluation-output.sha256",
)
FORBIDDEN_IMPORT_ROOTS = {
    "requests", "urllib", "http", "socket", "sqlite3", "psycopg", "psycopg2",
    "sqlalchemy", "subprocess", "random", "secrets", "uuid",
}


def frontmatter(text: str, errors: list[str]) -> dict[str, str]:
    match = re.match(r"\A---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        errors.append("SKILL.md must start with YAML frontmatter")
        return {}
    values: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            errors.append(f"invalid frontmatter line: {line}")
            continue
        key, value = line.split(":", 1)
        values[key.strip()] = value.strip()
    if set(values) != {"name", "description"}:
        errors.append("frontmatter must contain only name and description")
    return values


def validate_links(path: Path, errors: list[str]) -> None:
    text = path.read_text(encoding="utf-8")
    for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
        if "://" in target or target.startswith("#"):
            continue
        resolved = (ROOT / target).resolve()
        try:
            resolved.relative_to(ROOT.resolve())
        except ValueError:
            errors.append(f"link escapes skill root: {target}")
            continue
        if not resolved.exists():
            errors.append(f"broken local link in {path.name}: {target}")


def validate_python(errors: list[str]) -> None:
    for path in sorted((ROOT / "engine").glob("*.py")):
        source = path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(source, filename=str(path))
        except SyntaxError as error:
            errors.append(f"invalid Python in {path.relative_to(ROOT)}: {error}")
            continue
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for name in names:
                if name.split(".", 1)[0] in FORBIDDEN_IMPORT_ROOTS:
                    errors.append(f"forbidden dependency in {path.relative_to(ROOT)}: {name}")
        for pattern in (r"\bdate\.today\s*\(", r"\bdatetime\.now\s*\(", r"\btime\.time\s*\(", r"\bopen\s*\(", r"process\.env", r"\bfetch\s*\("):
            if re.search(pattern, source):
                errors.append(f"forbidden state or nondeterminism in {path.relative_to(ROOT)}: {pattern}")


def main() -> int:
    errors: list[str] = []
    for path in REQUIRED_FILES:
        if not path.is_file():
            errors.append(f"missing required file: {path.relative_to(ROOT)}")
    if errors:
        print("\n".join(f"ERROR: {item}" for item in errors))
        return 1

    skill_text = SKILL.read_text(encoding="utf-8")
    values = frontmatter(skill_text, errors)
    if values.get("name") != "run-lab":
        errors.append("skill name must be run-lab")
    if len(values.get("description", "")) < 100:
        errors.append("description must explain scope and trigger conditions")
    if len(skill_text.splitlines()) > 180:
        errors.append("SKILL.md is not lean")
    for phrase in (
        "NO CURRENT DATA = NO CLAIM ABOUT CURRENT ATHLETE STATE",
        "Never add, remove, reorder, or edit a workout",
        "python <skill-directory>/scripts/run_engine.py",
        "Do not call Intervals.icu, MCP, HTTP, SQL",
        "Pass `decision_date` explicitly",
    ):
        if phrase not in skill_text:
            errors.append(f"required boundary is missing: {phrase}")

    active_text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (SKILL, ROOT / "README.md", ROOT / "references" / "engine-contract.md", ROOT / "references" / "engine-provenance.md")
    )
    if re.search(r"\bTODO\b|\bTBD\b", active_text, re.IGNORECASE):
        errors.append("unfinished TODO or TBD marker found")
    if "Rev. 1 candidate" not in (ROOT / "README.md").read_text(encoding="utf-8"):
        errors.append("README must identify the branch as a Rev. 1 candidate")
    if "tag `rev-0`" not in (ROOT / "README.md").read_text(encoding="utf-8"):
        errors.append("README must identify the immutable Rev. 0 tag")

    metadata = (ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8")
    if 'default_prompt: "Use $run-lab ' not in metadata:
        errors.append("agents/openai.yaml must explicitly invoke $run-lab")
    digest = (ROOT / "tests" / "fixtures" / "complete-evaluation-output.sha256").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        errors.append("golden digest must be one lowercase SHA-256 value")

    validate_links(SKILL, errors)
    validate_links(ROOT / "README.md", errors)
    validate_python(errors)

    if errors:
        print("\n".join(f"ERROR: {item}" for item in errors))
        return 1
    print("PASS: RunLab Skill Rev. 1 structure, ownership, and portability validated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
