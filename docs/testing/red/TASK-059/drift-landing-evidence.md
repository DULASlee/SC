# TASK-059 红态证据：2026-09-20 治理增强漂移未入库（本次收口落地）

日期：2026-12-08 ｜ 分支：feat/isolation-revision ｜ 结论级别：漂移已完成度核验 + 落地授权

## 1. 红态（漂移滞留工作区，长期未入库）

工作区自 2026-09-20 起滞留一批治理增强改动（文件 mtime 2026-09-20/10-05 为证），从未提交：

| 文件 | 状态 | 内容 |
|---|---|---|
| .harness/schema/task-card.schema.json | 修改（+69 行级） | 卡 schema 扩展（covers/registry 相关字段） |
| .harness/scripts/validate-task-card.py | 修改（+261 行级） | 校验器增强：registry 交叉校验、依赖图、共享测试检出、验收根放开（含 TASK-050 注释与 .harness/tests/ 允许根） |
| .harness/tests/test_validate_task_card.py | 修改 | 配套单测 |
| .harness/registry/{contracts,known-shared-tests,requirements}.yaml | 未跟踪 | 校验器依赖的登记目录 |
| .harness/scripts/gen-task-cards.py | 未跟踪 | 卡生成器 |
| .harness/tests/test_card_{acceptance_integrity,dependency_graph,traceability}.py、test_gen_task_cards{,_integrity}.py | 未跟踪 | 生成器/完整性/依赖图/可追溯性单测 |

滞留原因（2026-09 会话记录 + 本次核验）：改动远超当时在库任何单的规模上限，且依赖未入库的登记目录，无单可承载，遂滞留。

## 2. 漂移与已入库 TASK-058 修复的关系（关键核验）

漂移版校验器**已含** TASK-058 同款修复（ALLOWED_TEST_ROOTS 含 .harness/tests/、valid_gates 含 harness_tests、TASK-050 注释）。即 9 月漂移与 12 月 TASK-058 根因修复在"验收根/门禁名"上同源；落地漂移不会丢失 TASK-058 成果。

但漂移版单测**缺** TASK-058 的反放宽用例（近似目录 .harness/testsX/ 被拒）。本次已补回（test_near_miss_directory_rejected）。

## 3. 落地前红态单测（漂移原样，未修）

`python -m unittest discover -s .harness/tests -t .harness`：259 tests，FAILED (failures=1, skipped=1)。

唯一失败：test_gen_task_cards_integrity.py::TestAllowDenyOverlap::test_generated_card_has_no_allow_deny_overlap
——生成器默认 deny 含 .harness/**，当清单 allow_write 指向 .harness/ 下脚本时 deny 吞掉 allow，生成器未检测即落盘，产出"allow 形同虚设"的卡。

## 4. 修复（本次）

1. 生成器 build_card：新增 _deny_covers 判定，deny 吞掉 allow 条目时整批 SystemExit 拒绝（不静默削弱 deny，与"deny 优先"语义一致；测试允许"直接拒绝生成也算合规"）。
2. 生成器单测夹具：good_task/base_task 的 allow_write 由 .harness/scripts/* 改为 docs/testing/red/* 路径——夹具原本就与 ALWAYS_DENY 矛盾（允许写被全局 deny 的路径），属夹具缺陷，非生成器行为回归。
3. 补回 TASK-058 反放宽用例（近似目录被拒）。

## 5. 绿态（修复后）

- `python -m unittest discover -s .harness/tests -t .harness`：260 tests，OK (skipped=1)。
- `python .harness/scripts/validate-task-card.py --all`：全部 active 卡 OK（含 TASK-053/054/055/056/057/058，漂移版校验器下长期红灯消除）。
- `python scripts/check-contract-consistency.py`：L1-alpha OK。
- 云端 CI（run 48087072660，TASK-058 提交）：全绿，含 L3 Harness Tests / L2-A / Architecture Tests。

## 6. 本地 .NET 测试门禁环境性阻断（沿用已批准放行）

本机 dotnet test 仍被环境阻断（testhost.exe Win32Exception(5)，见 docs/testing/red/TASK-057/dotnet-test-host-blockage.md）。本次提交沿用项目负责人 2026-12-08 已批准的"本地 .NET 测试步骤环境性放行"，仅跳过该步骤；其余门禁（卡校验/范围/契约/构建）本地实跑通过，.NET 测试权威结论以云端 CI 为准。

## 7. 边界

- 不提交工作区其他未跟踪半成品（.ecc/、.qoder/、requirements-analysis 技能目录、docs/architecture|reports|superpowers|项目harness工程构建 下未跟踪文档、fix-skills-drift.bat、opencode.json、skills-lock.json）——另案。
- 三处 docs 内 plans/→plan/ 路径更正（ADR-004、ADR-006、2026-09-17 反编译报告）随本卡入库：属同一 9 月会话的目录规范更正，与 AGENTS.md 文档目录速查一致。