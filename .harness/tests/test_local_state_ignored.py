"""TASK-063: 本机工具状态必须被 Git 忽略，项目文件不得被误拦。

断点：忽略规则被删除（本机状态重新出现在 git status），或规则写得过宽
（项目文档也被忽略）。直接检查 Git 的真实 ignore 判定，不扫描 .gitignore 文本。
"""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL_STATE_PATHS = (
    ".ecc/project/.gitignore",
    ".ecc/team/lessons/mem_20261116_15cb43208407486c8b2e.md",
    ".qoder/settings.json",
    "opencode.json",
    "skills-lock.json",
    "fix-skills-drift.bat",
)


class TestLocalStateIgnored(unittest.TestCase):
    def check_ignore(self, path):
        return subprocess.run(
            ["git", "check-ignore", "-q", "--", path],
            cwd=str(ROOT), capture_output=True, text=True,
            encoding="utf-8", errors="replace", check=False)

    def test_local_state_paths_are_ignored(self):
        for path in LOCAL_STATE_PATHS:
            with self.subTest(path=path):
                self.assertEqual(
                    self.check_ignore(path).returncode, 0,
                    f"local state path is not ignored: {path}")

    def test_project_document_is_not_ignored(self):
        path = "docs/ai-workspace/skills/requirements-analysis/SKILL.md"
        self.assertEqual(
            self.check_ignore(path).returncode, 1,
            f"project file must not be ignored: {path}")


if __name__ == "__main__":
    unittest.main()
