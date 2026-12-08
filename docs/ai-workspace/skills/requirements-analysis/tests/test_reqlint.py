"""reqlint 校验器测试（先于实现编写，测试即格式契约）。

黄金文档 = 合法样例；变异用例 = 每种结构违规各一条，全部必须被拒绝。
运行：python tests/test_reqlint.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import reqlint  # noqa: E402

GOLDEN = """---
format-version: 1
feature: 断网补传可视化
gate: draft
date: 2026-09-22
---

## 1. 背景与业务目标
设备断网期间采集消息丢失导致数据链路断裂。本特性保证断网期间消息零丢失，运维人员可见补传结果。

## 2. 干系人
| 姓名 | 角色 | 职责 | 影响力 |
|------|------|------|--------|
| 王主管 | 客户运营负责人 | 拍板验收方式 | 高 |
| 张工 | 现场运维 | 补传视图日常使用者 | 高 |

## 3. 业务目标与成功指标
断网后补传全自动，运维免人工核对。
- SM-01 断网30分钟后消息丢失率为0
- SM-02 补传结果报告覆盖全部补传批次

## 4. 故事地图
### 骨干活动
| ID | 活动 |
|----|------|
| BA-01 | 离线缓冲 |
| BA-02 | 恢复补传 |

### 发布切片
| 切片 | 名称 | BA-01 | BA-02 |
|------|------|-------|-------|
| RS-001 | 最小闭环 | X | X |

## 5. 用户故事
### US-001 设备断网后消息零丢失
```yaml
id: US-001
slice: RS-001
priority: Must
invest: {independent: true, negotiable: true, valuable: true, estimable: true, small: true, testable: true}
```
作为运维人员，我希望断网期间采集消息被暂存本地，以便网络恢复后不丢数据。

**AC-US-001-1 短时断网正常补传**
- Given 设备已连接 broker 并持续发布
- When 网络中断30秒后恢复
- Then 全部消息按序到达且无重复

**AC-US-001-2 超长断网缓冲上限保护**
- Given 设备断网且缓冲已满
- When 新消息到达
- Then 滚动丢弃最旧消息并记录告警

### US-002 补传记录批量导出
```yaml
id: US-002
slice: RS-001
priority: Wont
invest: {independent: true, negotiable: true, valuable: true, estimable: true, small: true, testable: false}
```
作为运维人员我希望批量导出补传记录。本期不实现，登记下阶段。

## 6. 非功能需求
| 维度 | 指标化要求 | 验证方式 |
|------|------------|----------|
| 可靠性 | 断网30分钟内消息0丢失 | 故障注入测试 |
| 性能 | 恢复后补传速率不低于正常发布速率2倍 | 压测报告 |

## 7. 约束
| 类型 | 内容 | 来源 |
|------|------|------|
| 技术 | 缓冲仅用本地磁盘不依赖外部队列 | 嵌入式环境无网保证 |
| 时间 | 随V5.2版本九月交付 | 项目例会 |

## 8. 范围声明（WON'T）
- 补传记录批量导出：本期无数据导出通道需求，登记下阶段

## 9. 对标覆盖矩阵
| 对标项目 | 版本或提交 | 功能 | 引用锚点 | 处置 | 理由 |
|----------|------------|------|----------|------|------|
| emqx | v5.8.4 | 离线消息磁盘缓冲 | https://docs.emqx.com/ | 采纳 | 对应US-001 |
| nng | v1.9.0 | 零拷贝消息队列 | https://github.com/nanomsg/nng | 有意不做 | 嵌入式内存预算不允许 |

## 10. 跨切面决策
| 维度 | 结论 | 理由 | ADR |
|------|------|------|-----|
| 后台管理 | 本期不需要 | 纯嵌入式侧功能无运营面板 | 无 |
| 权限模型 | 单账号本地访问 | 现场单机运行 | 无 |
| 多租户 | 单租户 | 每客户独立部署一套网关 | 无 |

## 11. 假设与开放问题
### 假设台账
| ID | 内容 | 已确认 | 负责人 |
|----|------|--------|--------|
| ASM-01 | 缓冲容量5万条足够覆盖平均断网时长 | N | 张工 |

### 开放问题
- 运维需要的补传报告格式待确认
"""


def mutate(doc, old, new):
    assert old in doc, "变异锚点不存在: " + old
    return doc.replace(old, new, 1)


class TestGolden(unittest.TestCase):
    def test_golden_passes(self):
        errors, warnings = reqlint.lint_text(GOLDEN)
        self.assertEqual([], errors)
        # US-002 testable:false 应产生警告而非错误
        self.assertTrue(any("US-002" in w for w in warnings))


class TestMutationsRejected(unittest.TestCase):
    def assert_error(self, doc, code_part):
        errors, _ = reqlint.lint_text(doc)
        self.assertTrue(
            any(code_part in e for e in errors),
            "期望包含 %s 的错误, 实际: %s" % (code_part, errors),
        )

    def test_heading_renamed(self):
        self.assert_error(mutate(GOLDEN, "## 2. 干系人", "## 2. 干系人分析"), "HEADING")

    def test_heading_missing(self):
        i = GOLDEN.index("## 7. 约束")
        j = GOLDEN.index("## 8. 范围声明")
        self.assert_error(GOLDEN[:i] + GOLDEN[j:], "HEADING")

    def test_orphan_ac(self):
        self.assert_error(mutate(GOLDEN, "**AC-US-001-1 短时断网正常补传**",
                                 "**AC-US-999-1 短时断网正常补传**"), "AC_STORY")

    def test_must_without_ac(self):
        i = GOLDEN.index("**AC-US-001-1")
        j = GOLDEN.index("### US-002")
        self.assert_error(GOLDEN[:i] + GOLDEN[j:], "AC_MISSING")

    def test_slice_undefined(self):
        self.assert_error(mutate(GOLDEN, "slice: RS-001", "slice: RS-777"), "SLICE")

    def test_priority_not_enum(self):
        self.assert_error(mutate(GOLDEN, "priority: Must", "priority: Might"), "PRIORITY")

    def test_yaml_extra_key(self):
        self.assert_error(mutate(GOLDEN, "slice: RS-001", "owner: 我\nslice: RS-001"),
                          "YAML_KEYS")

    def test_invest_not_bool(self):
        self.assert_error(mutate(GOLDEN, "testable: true", "testable: 是的"), "INVEST")

    def test_duplicate_story_id(self):
        self.assert_error(mutate(GOLDEN, "### US-002", "### US-001"), "DUP_ID")

    def test_coverage_matrix_empty_cell(self):
        self.assert_error(mutate(GOLDEN, "| RS-001 | 最小闭环 | X | X |",
                                 "| RS-001 | 最小闭环 | X |  |"), "COVERAGE")

    def test_nfr_not_quantified(self):
        self.assert_error(mutate(GOLDEN, "| 可靠性 | 断网30分钟内消息0丢失 | 故障注入测试 |",
                                 "| 可靠性 | 系统很可靠 | 故障注入测试 |"), "QUANT")

    def test_benchmark_missing_citation(self):
        self.assert_error(mutate(GOLDEN, "| emqx | v5.8.4 | 离线消息磁盘缓冲 | https://docs.emqx.com/ | 采纳 | 对应US-001 |",
                                 "| emqx | v5.8.4 | 离线消息磁盘缓冲 |  | 采纳 | 对应US-001 |"), "CITE")

    def test_benchmark_disposition_enum(self):
        self.assert_error(mutate(GOLDEN, "| 有意不做 |", "| 待办 |"), "DISPOSITION")

    def test_crosscut_dimension_missing(self):
        i = GOLDEN.index("| 多租户 |")
        j = GOLDEN.index("## 11.")
        self.assert_error(GOLDEN[:i] + "\n" + GOLDEN[j:], "CROSSCUT")

    def test_gate_not_enum(self):
        self.assert_error(mutate(GOLDEN, "gate: draft", "gate: shipped"), "GATE")

    def test_frontmatter_missing(self):
        self.assert_error(GOLDEN[GOLDEN.index("\n---\n", 4) + 5:], "FRONT_MATTER")

    def test_yaml_not_after_heading(self):
        block = "```yaml\nid: US-001\nslice: RS-001\npriority: Must\ninvest: {independent: true, negotiable: true, valuable: true, estimable: true, small: true, testable: true}\n```\n"
        self.assert_error(mutate(GOLDEN, "### US-001 设备断网后消息零丢失\n" + block,
                                 "### US-001 设备断网后消息零丢失\n先说点别的\n" + block),
                          "YAML_BLOCK")

    def test_ac_missing_then(self):
        i = GOLDEN.index("**AC-US-001-2")
        j = GOLDEN.index("### US-002")
        self.assert_error(GOLDEN[:i] + "**AC-US-001-2 超长断网缓冲上限保护**\n- Given 设备断网且缓冲已满\n- When 新消息到达\n\n" + GOLDEN[j:],
                          "AC_GWT")

    def test_yaml_subset_violation(self):
        self.assert_error(
            mutate(GOLDEN, "slice: RS-001", "slice:\n  - RS-001"), "YAML_SUBSET")

    def test_stakeholder_header_drift(self):
        self.assert_error(mutate(GOLDEN, "| 姓名 | 角色 | 职责 | 影响力 |",
                                 "| 姓名 | 角色 | 职责 | 影响力 | 优先级 |"), "TABLE_HEADER")

    def test_wont_section_empty(self):
        i = GOLDEN.index("## 8.")
        j = GOLDEN.index("## 9.")
        self.assert_error(GOLDEN[:i] + "## 8. 范围声明（WON'T）\n\n" + GOLDEN[j:], "WONT")


class TestCli(unittest.TestCase):
    def test_freeform_baseline_rejected(self):
        """无技能约束的 AI 自由发挥产物（真实样本）必须被门禁拒绝。"""
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "rejected_baseline.md")
        with open(path, encoding="utf-8") as f:
            errors, _ = reqlint.lint_text(f.read())
        self.assertGreaterEqual(len(errors), 5)

    def test_cli_exit_codes(self):
        import subprocess
        here = os.path.dirname(os.path.abspath(__file__))
        tmp_ok = os.path.join(here, "_tmp_golden.md")
        tmp_bad = os.path.join(here, "_tmp_bad.md")
        with open(tmp_ok, "w", encoding="utf-8") as f:
            f.write(GOLDEN)
        with open(tmp_bad, "w", encoding="utf-8") as f:
            f.write(GOLDEN.replace("## 2. 干系人", "## 2. 干系人分析"))
        py = sys.executable
        tool = os.path.join(os.path.dirname(here), "reqlint.py")
        r_ok = subprocess.run([py, tool, tmp_ok], capture_output=True, text=True,
                              encoding="utf-8")
        r_bad = subprocess.run([py, tool, tmp_bad], capture_output=True, text=True,
                               encoding="utf-8")
        os.remove(tmp_ok)
        os.remove(tmp_bad)
        self.assertEqual(0, r_ok.returncode, r_ok.stdout + r_ok.stderr)
        self.assertEqual(1, r_bad.returncode)
        self.assertIn("L", r_bad.stdout)  # 报告行号


if __name__ == "__main__":
    unittest.main(verbosity=2)
