#!/usr/bin/env python3
"""Run the bundled deterministic RunLab engine with JSON input."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.runlab_engine import ENGINE_REVISION, EngineInputError, canonical_json, execute_canonical


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        help="Path to a UTF-8 JSON request. Reads stdin when omitted.",
    )
    return parser.parse_args()


def read_request(path: Path | None) -> Any:
    raw = path.read_text(encoding="utf-8") if path is not None else sys.stdin.read()
    try:
        return json.loads(raw)
    except json.JSONDecodeError as error:
        raise EngineInputError("INVALID_JSON", f"Input is not valid JSON: {error.msg}.") from error


def main() -> int:
    args = parse_args()
    try:
        sys.stdout.buffer.write(execute_canonical(read_request(args.input)).encode("utf-8"))
        return 0
    except (EngineInputError, OSError, TypeError, ValueError) as error:
        code = error.code if isinstance(error, EngineInputError) else "INPUT_READ_ERROR" if isinstance(error, OSError) else "INVALID_INPUT"
        output = canonical_json({
            "engine_revision": ENGINE_REVISION,
            "error": {"code": code, "message": str(error)},
            "schema_version": 1,
            "status": "error",
        }) + "\n"
        sys.stdout.buffer.write(output.encode("utf-8"))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
