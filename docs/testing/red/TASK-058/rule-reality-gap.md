# TASK-058 红绿证据：卡校验规则与验证现实的脱节

## 结论

L3 卡校验长期红灯的根因是：**已入库校验器的两条规则表达不了云端实际存在的验证方式**。
规则修正后，全部 active 卡 32/32 通过；反向单测证明放宽没有变成放水。

## 1. 红态（修补前，已入库版本）

校验器（HEAD 版本）对治理类卡的两条判据与事实冲突：

- 2.3 验收路径只认 `tests/` 与 `*.Tests/`，不认治理测试目录 `.harness/tests/`；
- valid_gates 不含 `harness_tests`，而云端确有名为 L3 Harness Tests 的任务在实跑该目录。

复现（仓库外沙箱，HEAD 版本校验器 + HEAD 全部卡片 + 新卡）：

```
$ python validate-task-card.py <TASK-058 卡>
[FAIL] TASK-058.yaml
       - acceptance_tests must start with tests/ or live in a *.Tests/ project: .harness/tests/test_validate_task_card.py
       - done_when references unknown gate: harness_tests
2 error(s) total

$ python validate-task-card.py <TASK-053 卡>
[FAIL] TASK-053.yaml
       - acceptance_tests must start with tests/ or live in a *.Tests/ project: .harness/tests/test_gen_task_cards_integrity.py
       - acceptance_tests must start with tests/ or live in a *.Tests/ project: .harness/tests/test_gen_task_cards.py
       - done_when references unknown gate: harness_tests

$ python validate-task-card.py --all
[FAIL] TASK-053.yaml
[FAIL] TASK-054.yaml
[FAIL] TASK-055.yaml
[FAIL] TASK-056.yaml
[FAIL] TASK-058.yaml
15 error(s) total
```

云端对照（run 48084986706，本次技能面推送）：

- L3 Validate Task Cards：failure（唯一红灯）
- L3 Harness Tests：success（被规则拒绝的目录，云端实跑且全绿）
- Architecture Tests / L2-A 构建 / L1-alpha / F6 / L4-A：success
即：红线不是"代码坏了"，是"尺子不认识现实"。

## 2. 绿态（修补后）

修补内容（最小弥合，不新增第二套判据）：
1. 2.3 允许根追加 `.harness/tests/`，按前缀严格匹配；
2. valid_gates 追加 `harness_tests`；
3. 单测钉死四件事（见下）。

```
$ python validate-task-card.py --all        # 补丁版本，含全部 active 卡
32 张 [OK]，0 张 [FAIL] -> all task cards validated OK

$ python -m unittest ... test_validate_task_card.py
Ran 14 tests ... OK
```

## 3. 防放水的反向证明（单测）

| 用例 | 断言 | 含义 |
|---|---|---|
| 治理测试路径 `.harness/tests/test_x.py` | 通过 | 新规则放行真路径 |
| 近似目录 `.harness/testsX/test_x.py` | 仍被拒 | 前缀匹配严格，近似目录不借道 |
| 门禁名 `ci: harness_tests` | 通过 | 新门禁名合法 |
| 错名门禁 `ci: harness_tests_typo` | 仍被拒 | 白名单未被放宽成自由文本 |

## 4. 为什么不回改四张旧卡

TASK-053/054/055/056 的写法（治理测试作验收 + harness_tests 门禁）本就是对的，
云端也在执行。把它们的验收锚改成无关的 .NET 工程，等于为了让红灯消失而让卡片失真。
改规则、不改历史卡，是唯一不失真的修法。

## 5. 尚未处理（另案）

工作树中 2026-09-20 的未入库漂移（校验器 +249 / 模式 +59 / 测试 +36 行）含测试根白名单之外的
需求登记交叉校验、依赖图环检测、共享测试检出，并依赖未入库的登记目录。其规模与依赖均超出
本卡（本卡上限 200 行）所需，保持原样不动，留待其归属方另案处理。
