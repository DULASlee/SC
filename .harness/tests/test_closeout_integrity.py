"""TASK-060 收口卡结构自检（本卡专属验收，避免复用共享测试触发 sharing 判红）。

钉死三件事：
1. TASK-057/058 收口后 status 必须为 done 且 approver 非空；
2. 两卡 allow_write 含自身 basename（归档 rename 的自覆盖证据，check_approval 生命周期规则依赖）；
3. 收口承载卡 TASK-060 的 allow_write 覆盖两卡 active/archive 四条路径。
"""
import re
import unittest
from pathlib import Path

import yaml

HARNESS = Path(__file__).resolve().parent.parent
ACTIVE = HARNESS / "tasks" / "active"
ARCHIVE = HARNESS / "tasks" / "archive"


def load(card_dir, tid):
    p = card_dir / f"{tid}.yaml"
    if not p.is_file():
        return None
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


class TestCloseoutCardIntegrity(unittest.TestCase):
    def _closeout(self):
        c = load(ACTIVE, "TASK-060")
        self.assertIsNotNone(c, "TASK-060 收口卡必须存在")
        return c

    def test_closed_cards_are_done_with_approver(self):
        for tid in ("TASK-057", "TASK-058"):
            card = load(ACTIVE, tid) or load(ARCHIVE, tid)
            self.assertIsNotNone(card, f"{tid} 卡缺失")
            self.assertEqual(card.get("status"), "done", f"{tid} 收口后必须 done")
            self.assertTrue(str(card.get("approver") or "").strip(),
                            f"{tid} approver 不得为空")

    def test_closed_cards_self_cover_basename(self):
        for tid in ("TASK-057", "TASK-058"):
            card = load(ACTIVE, tid) or load(ARCHIVE, tid)
            allow = (card.get("scope") or {}).get("allow_write") or []
            base = f"{tid}.yaml"
            self.assertTrue(any(str(p).rsplit("/", 1)[-1] == base for p in allow),
                            f"{tid} allow_write 须含 {base}（归档自覆盖证据）")

    def test_closeout_covers_archive_paths(self):
        card = self._closeout()
        allow = [str(p) for p in (card.get("scope") or {}).get("allow_write") or []]
        for tid in ("TASK-057", "TASK-058"):
            for d in ("active", "archive"):
                p = f".harness/tasks/{d}/{tid}.yaml"
                self.assertIn(p, allow, f"TASK-060 allow_write 须覆盖 {p}")

    def test_closeout_status_and_approver(self):
        card = self._closeout()
        self.assertIn(card.get("status"), ("ready", "in-progress"))
        self.assertTrue(str(card.get("approver") or "").strip())


if __name__ == "__main__":
    unittest.main()