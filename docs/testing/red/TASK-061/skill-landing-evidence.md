# TASK-061 证据：需求分析技能入库

日期：2026-12-08 ｜ 分支：feat/isolation-revision

## 1. 交付前状态

技能已完整实现但从未入库，目录清单已登记，工作区显示为未跟踪：

- `SKILL.md`：brainstorming 的 BA 叠加层，定义提问框架、说明书模板与机器门禁顺序。
- `spec-format.md`：需求说明书格式契约。
- `template.md`：说明书骨架。
- `reqlint.py`：零依赖严格子集校验器，ERROR 退出码 1。
- `tests/accepted_sample.md`：合法样本。
- `tests/rejected_baseline.md`：无约束自由发挥样本，用于证明门禁确实会拒绝坏产物。
- `tests/test_reqlint.py`：24 项单测，覆盖黄金样本、结构违规、引用一致性与 CLI 退出码。

技能自身测试（交付前）：

```text
python -m unittest discover -s docs/ai-workspace/skills/requirements-analysis/tests -p "test_*.py" -v
Ran 24 tests
OK
```

## 2. CI 接线

技能测试目录位于 `docs/`，不属于任务卡允许的验收根，因此新增
`.harness/tests/test_requirements_analysis_skill.py` 作为 L3 入口：

- 直接运行技能自身的 unittest 套件，不复制测试逻辑、不 mock；
- 断言退出码为 0 且发现至少 1 项测试，防止目录丢失或测试发现失效导致假绿；
- subprocess 显式使用 UTF-8，兼容 Windows 与云端环境。

本地集成测试：

```text
python -m unittest discover -s .harness/tests -p "test_requirements_analysis_skill.py" -v
Ran 1 test
OK
```

## 3. 本地门禁结果（2026-12-08）

- 全部 active 卡校验：通过。
- 完整 Harness 单测：265 项，OK（1 skipped）。
- TASK-061 范围校验：10 个文件、1483 行，通过。
- 契约一致性：通过。
- 会话登记：主树提交路径通过。
- 9 个 .NET 工程 Release 构建（warnings-as-errors）：全部通过，0 警告 0 错误。

## 4. .NET 测试环境性放行

本地 .NET 测试仍受 testhost 环境性阻断；沿用项目负责人已批准的本地测试步骤放行，
仅跳过该步骤，其余门禁不跳过。云端 CI 的 Harness Tests、Architecture Tests 与 Build
为权威验收结论。

## 5. 边界

- 不改写技能既有行为，不新增需求分析之外的能力。
- 不提交待评审的自驱引擎设计/计划与规划层规格。
- 不把本机工具状态、个人配置或一次性脚本当作项目交付物。
