"""TASK-061: 需求分析技能接入 L3 Harness Tests。

断点：技能目录被删、测试发现失效、或 reqlint 行为回归时，本测试必须失败。
直接运行技能自身的 unittest 套件，不复制测试逻辑、不 mock。
"""
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL_TESTS = (ROOT / "docs" / "ai-workspace" / "skills"
               / "requirements-analysis" / "tests")


class TestRequirementsAnalysisSkill(unittest.TestCase):
    def test_skill_suite_runs_and_passes(self):
        self.assertTrue(SKILL_TESTS.is_dir(),
                        f"requirements-analysis tests missing: {SKILL_TESTS}")
        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "discover",
             "-s", str(SKILL_TESTS), "-p", "test_*.py", "-v"],
            cwd=str(ROOT), capture_output=True, text=True,
            encoding="utf-8", errors="replace", env=env, timeout=120)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0,
                         f"requirements-analysis suite failed:\n{output}")
        match = re.search(r"Ran (\d+) tests?", output)
        self.assertIsNotNone(match, f"no unittest summary in output:\n{output}")
        self.assertGreater(int(match.group(1)), 0,
                           f"skill suite discovered zero tests:\n{output}")


if __name__ == "__main__":
    unittest.main()
