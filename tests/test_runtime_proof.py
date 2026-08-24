from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_engine.py"
FIXTURE = ROOT / "tests" / "fixtures" / "runtime-proof-input.json"


class RuntimeProofTest(unittest.TestCase):
    def invoke(self, cwd: Path) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--input", str(FIXTURE)],
            cwd=cwd,
            check=False,
            capture_output=True,
        )

    def test_bundled_script_is_byte_deterministic_across_repeated_executions(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            cwd = Path(temporary_directory)
            results = [self.invoke(cwd) for _ in range(20)]

        self.assertTrue(all(result.returncode == 0 for result in results))
        self.assertTrue(all(result.stderr == b"" for result in results))
        self.assertEqual({result.stdout for result in results}, {results[0].stdout})

        output = json.loads(results[0].stdout)
        self.assertEqual(output["status"], "ok")
        self.assertEqual(output["operation"], "runtime_proof")
        self.assertEqual(output["result"]["ordered_values"], [5, 5, 8, 13, 21])
        self.assertEqual(output["result"]["sum"], 52)
        self.assertRegex(output["result"]["input_sha256"], r"^[0-9a-f]{64}$")

    def test_missing_evidence_fails_with_typed_structured_output(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            cwd=ROOT,
            input=b'{"schema_version":1,"operation":"runtime_proof","payload":{}}',
            check=False,
            capture_output=True,
        )

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr, b"")
        output = json.loads(result.stdout)
        self.assertEqual(output["status"], "error")
        self.assertEqual(output["error"]["code"], "INVALID_VALUES")


if __name__ == "__main__":
    unittest.main()
