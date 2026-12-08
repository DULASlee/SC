"""validate-task-card 单测（TASK-030：功能验证 + 输出 ASCII 断言）。

覆盖：
1. 合法卡通过（0 错误）
2. 缺必填字段 / 非法 gate / 2.3 违例 → 报错（拦截真触发）
3. CLI 运行输出无非 ASCII 字符（024 C3 余面归零判据）
"""
import importlib.util
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "validate-task-card.py"
SCHEMA = Path(__file__).resolve().parent.parent / "schema" / "task-card.schema.json"


def load_mod():
    spec = importlib.util.spec_from_file_location("harness_validate_task_card_030", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def valid_card_dict():
    return {
        "id": "TASK-901",
        "title": "ascii output test card",
        "status": "ready",
        "created": "2026-09-19T00:00:00Z",
        "created_by": "architect",
        "scope": {"allow_write": ["mod/a.txt"], "deny_write": ["src/**"]},
        "acceptance_tests": ["tests/GenCollector.Tests/LessonsIndexTests.cs"],
        "done_when": ["ci: build"],
    }


def write_card(path: Path, card: dict):
    import yaml
    path.write_text(yaml.safe_dump(card, allow_unicode=True), encoding="utf-8")


class TestValidateCard(unittest.TestCase):
    def setUp(self):
        self.mod = load_mod()
        self.schema = json.loads(SCHEMA.read_text(encoding="utf-8"))

    def test_valid_card_passes(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "TASK-901.yaml"
            write_card(p, valid_card_dict())
            self.assertEqual(self.mod.validate_card(p, self.schema), [])

    def test_missing_required_field_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            card = valid_card_dict()
            del card["acceptance_tests"]
            p = Path(tmp) / "TASK-901.yaml"
            write_card(p, card)
            errors = self.mod.validate_card(p, self.schema)
            self.assertTrue(errors, "缺必填字段必须报错")

    def test_bad_acceptance_path_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            card = valid_card_dict()
            card["acceptance_tests"] = ["docs/rules/lessons.md"]
            p = Path(tmp) / "TASK-901.yaml"
            write_card(p, card)
            errors = self.mod.validate_card(p, self.schema)
            self.assertTrue(any("tests/" in e for e in errors))

    def test_unknown_gate_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            card = valid_card_dict()
            card["done_when"] = ["ci: nonexistent_gate"]
            p = Path(tmp) / "TASK-901.yaml"
            write_card(p, card)
            errors = self.mod.validate_card(p, self.schema)
            self.assertTrue(errors)


class TestHarnessRootsAccepted(unittest.TestCase):
    """isolation-revision 根因修：harness 自身的真实测试必须可被引用，
    同时旧拦截（野路径、野 gate）必须仍然变红——只放行真实测试，
    不放宽其他任何东西。"""

    def setUp(self):
        self.mod = load_mod()
        self.schema = json.loads(SCHEMA.read_text(encoding="utf-8"))

    def _errors(self, **kw):
        import tempfile
        card = valid_card_dict()
        card.update(kw)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "TASK-901.yaml"
            write_card(p, card)
            return self.mod.validate_card(p, self.schema)

    def test_harness_tests_root_accepted(self):
        errs = self._errors(
            acceptance_tests=[".harness/tests/test_coord.py"])
        self.assertEqual(errs, [])

    def test_harness_tests_gate_accepted(self):
        errs = self._errors(done_when=["ci: harness_tests"])
        self.assertEqual(errs, [])

    def test_near_miss_directory_rejected(self):
        # TASK-058 反放宽：前缀严格匹配，.harness/testsX/ 不得借道 .harness/tests/
        errs = self._errors(
            acceptance_tests=[".harness/testsX/test_x.py"])
        self.assertTrue(errs)

    def test_wild_path_still_rejected(self):
        errs = self._errors(acceptance_tests=["docs/notes.md"])
        self.assertTrue(errs)

    def test_wild_gate_still_rejected(self):
        errs = self._errors(done_when=["ci: whatever_gate"])
        self.assertTrue(errs)


class TestCliOutputAscii(unittest.TestCase):
    def test_all_mode_output_is_ascii(self):
        r = subprocess.run(
            [sys.executable, str(SCRIPT), "--all"],
            cwd=SCRIPT.parents[2], capture_output=True, text=True,
            encoding="utf-8", errors="replace",
            env={"PYTHONIOENCODING": "utf-8", "PATH": os.environ["PATH"]},
        )
        out = r.stdout + r.stderr
        self.assertTrue(out.isascii(), f"非 ASCII 输出残留: {out!r}")

    def test_bare_invocation_docstring_is_ascii(self):
        r = subprocess.run(
            [sys.executable, str(SCRIPT)],
            cwd=SCRIPT.parents[2], capture_output=True, text=True,
            encoding="utf-8", errors="replace",
            env={"PYTHONIOENCODING": "utf-8", "PATH": os.environ["PATH"]},
        )
        out = r.stdout + r.stderr
        self.assertTrue(out.isascii(), f"裸运行输出非 ASCII: {out!r}")

    # ---- TASK-033 判据 4/5：检测面自检回路（schema 与数据分叉必须被拦下）----

    def test_ghost_field_rejected_by_detection_surface(self):
        import tempfile
        mod = load_mod()
        card = valid_card_dict()
        card["ghost_field"] = "schema 未声明"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "TASK-901.yaml"
            write_card(p, card)
            errors = mod.validate_card(p, mod.load_schema())
            # 判据 5：幽灵字段必被拦（jsonschema 主防线 或 检测面点名层，任一生效即合规）
            self.assertTrue(errors, "幽灵字段未被任何防线拦截")
            self.assertTrue(
                any("ghost_field" in e for e in errors),
                f"拦截未点名 ghost_field（笼统报错可接受，点名更优）: {errors}")

    def test_approver_enum_violation_rejected(self):
        import tempfile
        mod = load_mod()
        card = valid_card_dict()
        card["approver"] = "Architec"  # 拼写幽灵（枚举外）
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "TASK-901.yaml"
            write_card(p, card)
            errors = mod.validate_card(p, mod.load_schema())
            self.assertTrue(errors, f"枚举外 approver 未被拒: {errors}")

    # 4. 判据 5 补场景 A3（架构师追加：枚举内但语义错误值，信息量高于 A2）：
    #    若未来枚举扩到多值（architect/strong-model），A3 才能区分「合法值走通」
    #    与「合法值但填错角色」——单值枚举下 A2 退化，A3 是真实增量。
    def test_approver_semantic_value_distinguishable(self):
        import tempfile
        mod = load_mod()
        card = valid_card_dict()
        card["approver"] = "strong-model"  # 假设未来枚举含 strong-model（当前非合法值 → 应被拒）
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "TASK-901.yaml"
            write_card(p, card)
            errors = mod.validate_card(p, mod.load_schema())
            self.assertTrue(errors, "非合法 approver 值未被拒（枚举约束失效）")

    def test_declared_fields_pass_detection_surface(self):
        import tempfile
        mod = load_mod()
        card = valid_card_dict()
        card["approver"] = "architect"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "TASK-901.yaml"
            write_card(p, card)
            self.assertEqual(mod.validate_card(p, mod.load_schema()), [])


if __name__ == "__main__":
    unittest.main()
