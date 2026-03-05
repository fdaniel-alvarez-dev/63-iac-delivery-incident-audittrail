from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
EXAMPLES = REPO_ROOT / "examples"


def run_cli(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    merged_env = dict(**(env or {}))
    merged_env.setdefault("PYTHONPATH", str(REPO_ROOT / "src"))
    return subprocess.run(
        ["python3", "-m", "portfolio_proof", *args],
        cwd=str(REPO_ROOT),
        env={**os.environ.copy(), **merged_env},
        text=True,
        capture_output=True,
        check=False,
    )


class SmokeTest(unittest.TestCase):
    def test_report_generates_artifacts(self):
        with tempfile.TemporaryDirectory() as td:
            artifacts = pathlib.Path(td) / "artifacts"
            proc = run_cli("report", "--examples-dir", str(EXAMPLES), "--artifacts-dir", str(artifacts), "--quiet")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            report = artifacts / "report.md"
            findings = artifacts / "findings.json"
            self.assertTrue(report.exists())
            self.assertTrue(findings.exists())
            text = report.read_text(encoding="utf-8")
            self.assertIn("Infrastructure drift", text)
            self.assertIn("Delivery friction", text)
            self.assertIn("Reliability under real on-call pressure", text)
            payload = json.loads(findings.read_text(encoding="utf-8"))
            self.assertIsInstance(payload, list)

    def test_validate_passes_on_examples(self):
        proc = run_cli("validate", "--examples-dir", str(EXAMPLES), "--quiet")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_validate_fails_on_unpinned_versions(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td) / "examples"
            shutil.copytree(EXAMPLES, tmp)
            env_prod = tmp / "iac" / "environments" / "prod.toml"
            data = env_prod.read_text(encoding="utf-8").replace('terraform_version = "1.6.6"', 'terraform_version = "latest"')
            env_prod.write_text(data, encoding="utf-8")
            proc = run_cli("validate", "--examples-dir", str(tmp), "--quiet")
            self.assertNotEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()
