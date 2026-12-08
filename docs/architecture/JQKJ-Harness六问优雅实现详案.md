# JQKJ Harness 六问优雅实现详案（对标 2026-09 开源先进思路）

> 版本：v1.0（2026-09-21）。用户已明确允许讲实现技术细节，本文越透越细。
> 顺序：先 5、6，再 3，然后 4，最后 1、2。判定是地基。
> 总纲：**六问等于一问——“怎么算对”。“怎么算对”一旦写成一条真跑的命令，测和证据同时有了。**
> 对标源：harness-pi（kernel 极简 + hook-first + plugin/controller/adapter 分离）、pi AgentHarness v2（intent-first + tree+lanes + effects 边界 + 单写者）、superpowers（描述只写何时用 + 渐进披露 + 清单驱动）。

## 0. 核实口径（2026-09-21 实测，本文断言的证据基）

- `.harness/runs/RUNS.jsonl` 共 15 行，verdict 分布为 fail-exec 12、fail-gate 1、pass 2，**0 条 done**；2 条 pass 处于 awaiting-review 等人工，无一条走完验收归档。
- `.harness/runs/PIPELINE.jsonl` **文件不存在**：九阶段管线从未产出过一条运行记录；分析/规格/计划三段无人启用。
- `.harness/registry/requirements.yaml` 与 `contracts.yaml` 的 `items: []`：需求与契约登记表均为空，`covers` 无从引用。
- `.harness/dispatch.yaml` 的 `concurrency: 1`：并发锁死在 1。
- 生成器自测挂 1 条：`test_gen_task_cards_integrity` 报 deny 吞掉 allow 的具体文件（字面包含 vs glob 语义不一致）。
- `poll.py::check_scope_and_scale` 只查范围与规模，从不执行验收；`pipeline.py` 的检查段查文件存在与触碰；机器判定为零工艺验证——“假测/假验”方向成立。

## 1. 第一性原理（三条公理，全部实现已有影子）

1. **状态只能追加**：已有 `RunsStore` 的 append + 原子覆写（tmp+fsync+os.replace）。对标 pi 的 intent-first：任何外部效果先落一条意图记录，再动手，崩在任意两行之间都只有两种状态（没记=没接受；记了没做完=重放继续）。新证据账本沿用同一写法，不发明第二种持久化。
2. **并发靠隔离不靠锁**：已有每任务一分支一目录（`ensure_worktree` + `feat/<TASK>`）。对标 pi 的 tree+lanes：树是被动的、只追加的；车道是主动的执行位置，坏一条不影响其他。锁只应保护“账本追加”这一个临界区，不应保护整个派发流程。
3. **知识按触发渐进暴露**：已有 `skills.py` 按卡声明内联加预算截断。对标 superpowers：描述只写何时用、不写怎么做；平时只记触发条件，用时才展开清单与例子。验收命令同理：卡上只写一条命令，怎么做由命令自己讲。

## 2. 核心改动（一字段一账本，其余全是挂件）

### 2.1 卡上新增唯一判定字段 `accept_cmd`（string，必填）

- 语义：**“怎么算对”就是这条命令**。跑过（退出码 0）= 对；跑不过 = 不许完成。用户不需要会写测试框架，只需要会写一条命令（如跑某个单测、跑某段校验脚本、跑某次探活）。
- Schema（`.harness/schema/task-card.schema.json`）：新增 `accept_cmd: {type: string, minLength: 1}`，列入 required；`acceptance_tests` 降为可选（过渡期兼容，老卡仍可读；新卡必须有 `accept_cmd`，两者可并存但判定只认命令）。
- 校验器（`validate-task-card.py`）：加两条规则——① `accept_cmd` 非空且不含换行外的控制字符；② 若含路径参数，路径必须存在于仓库（防手滑写错）。其余不动。
- 第一版谁写：**人写起步**。承诺变为“你写一条命令，剩下交给我”。机器写验收是第二层裁判问题，等有了一批真实记录再谈。

### 2.2 新证据账本 `.harness/runs/EVIDENCE.jsonl`（append-only，不可改）

- 每行：`{task_id, attempt, cmd, exit_code, stdout_tail(限2KB留尾）, stderr_tail(限2KB留尾）, stdout_sha1, started_at, finished_at}`。只追加，更新用同一原子写法；任何人不许改历史行（归档脚本拒绝含改写的操作）。
- 证据不再是交付物，是副产品：机器每跑一次验收自动追加一条，人不再产出证据，人只看它。验收记录（`docs/verification/VERIFY-*.md`）改为从该账本摘录，不再手写。
- 对标 harness-pi 的 SessionStore 与 adapter 分离：账本只管存，展示走摘录；以后要接外部存储只换 sink，不改判定。

## 3. 问5：测得透（把“查文件在不在”换成“真跑一条命令”）

现状：`poll.py` 回收时调 `check_scope_and_scale`（范围+规模），`pipeline.py` 检查段查文件存在与触碰——均不执行。

改动（集中在 `poll.py`，约 60 行净增）：

1. 在 scope+规模通过之后，加一步 `run_accept_cmd(card, worktree)`：
   - 用现有 `run-exec.py` 落盘语义复用：在 `<run_dir>/accept/` 下跑 `accept_cmd`（cwd=该任务 worktree，经同一垫片解析 `.cmd/.bat→cmd.exe、.ps1→pwsh`，`encoding=utf-8/errors=replace`，超时按 `dispatch.yaml` 新增 `accept_timeout_seconds: 300` 熔断）。
   - 自身退出码恒为记录值，任务成败只认落盘的 `exitcode.txt`（沿用现有解耦，避免“包装器崩”与“任务败”混淆）。
2. `exit==0` → 维持原 `pass` 路径进 awaiting-review；`exit!=0` 或超时 → `fail-accept`，走现有 `replan.plan_retry` 同一重试规划（首次同模型重试、二次升级换备选、三次转人工），`failure_note` 自动带上 stderr 尾部（沿用 2000 字符留尾预算）。
3. 上游故障指纹（`UPSTREAM_PATTERNS`）同样适用于验收命令：命中则不耗预算不记病理，与执行失败同权。
4. 测试：沿用现有 `test_poll.py` 风格加 4 条——真跑通过、真跑失败、超时熔断、上游指纹命中；复用 `createFakeModel` 式假命令（`sys.executable -c "exit 0/1"`），不依赖外部模型。

优雅点：**判定从“两个查文档动作”收敛为“一条真跑命令”**；用户心智从“学测试框架”降为“写一条命令”。

## 4. 问6：证据充分（证据=命令+真实输出的不可改记录）

现状：机器只查文档里有没有固定字样，证据靠人手写；全仓仅 3 份验收记录且均为人工产出。

改动：

1. 每次 `run_accept_cmd` 落盘后，由 `poll.py` 同步向 `EVIDENCE.jsonl` 追加一行（含输出 sha1，防事后篡改输出文件）。
2. `verify-all.py` 加 `--from-evidence` 模式：人类验收时不再手写证据段，直接从该账本摘取最近一条通过记录的命令与输出；无对应通过记录则拒绝标 done（结构上杜绝假验）。
3. `archive-task.py` 归档前检查：该卡在证据账本中至少有一条 `exit_code==0` 记录，否则拒绝归档。
4. 测试：加 3 条——追加行不可改（二次读一致）、无通过记录拒归档、摘录内容与账本一致。

优雅点：**证据从“人写的交付物”变为“机器跑的副产品”**，与 harness-pi 的 metric sink 思想一致：判定与记录解耦。

## 5. 问3：循环执行（一轮=取卡→派发→真跑验收→记录→归档，九阶段全删）

现状：`loop.py` 每轮顺序调派发→管线→回收；管线九阶段中六段只是查文档在不在，且账本从未产出。

改动：

1. `loop.py` 一轮改为 `dispatch → poll`（管线调用整段删除，`pipeline.py` 移入 `scripts/retired/`，测试同步移入并标记 skip，不删除测试——遵守禁删测试铁律）。
2. `dispatch.py` 的 `is_eligible` 删掉 `pipeline:true` 跳过分支（管线卡语义废止）；`poll.py` 删掉“已转管线跳过”分支。
3. 问1、问2落地前，设计与拆分仍由人做：架构师手写卡（含 `accept_cmd`），机器只负责跑通一轮。一轮的定义收敛为五步，任何新步骤必须回答“它跑哪条命令”否则不许加。
4. 对标 harness-pi 的 controller 思想：loop 是最小的编排控制器，只做调度不做判定；判定全部下沉到 poll 的钩子链（见 §7）。

优雅点：**删掉 9 留下 5，且每步都有真跑命令背书**；代码行数净减少（删管线约 600 行，加验收约 60 行）。

## 6. 问4：多会话隔离循环（保留隔离，删大锁，并发 1→3）

现状：隔离已做（每任务一目录一分支），但 `coord.lock` 把整个“读→检查→预留→写”包成大临界区 + `loop.lock` 单实例 + `concurrency: 1`，三重保险锁死吞吐。

改动（对标 pi 单写者 + 车道零协调）：

1. 保留隔离（`ensure_worktree`、归属文件、分支命名不动——这是 tree+lanes 的本地实现，不删）。
2. 锁的作用域收窄为**仅账本追加行**：`RunsStore.append/update` 内部持锁（已有 `_guard`），`dispatch.py` 与 `poll.py` 的外层大临界区删除；容量检查改为“乐观读+追加时校验”（追加时若已满则回滚本次占坑并释放归属，和数据库唯一键冲突同一语义）。
3. `loop.lock` 保留（单实例循环仍是期望语义，防两个循环重复派发），但 `coord.lock` 不再是正确性前提，降级为性能优化。
4. `dispatch.yaml` 的 `concurrency: 1 → 3`（与注释“跑顺再谈放大”衔接：现在判定为真了，可以放大）。
5. 测试：`test_coord.py` 中“双账本容量求和”保留（改测追加时校验），“跨进程争用超时”改为测“超发回滚”；`verify-parallel.py` 的三 worktree 并发验证重跑一次作为放行证据。

优雅点：**从“三把锁保正确”变为“隔离保正确、锁只保账本行”**；用户心智从“同一时刻只跑其一”变为“随便跑，满了会告诉你”。

## 7. 问1：能不能设计（需求登记+卡上承接，两样即可）

现状：登记表空、卡上 `covers` 无从填，设计层 100% 靠人脑。

最小实现（不做九阶段）：

1. `requirements.yaml` 的 `items` 开始真正使用：每项 `{id: REQ-XXX, title, status: active/done/dropped}`；架构师加需求只改这一处。
2. Schema 把 `covers` 从可选改为**必填非空**（至少承接一个需求编号）；`validate-task-card.py` 加规则：`covers` 每个编号必须在登记表中且状态非 dropped；`status=active` 的需求必须被至少一张 active 卡承接（否则校验报“需求无承接”——漏需求机器可查）。
3. 矛盾检查（轻量）：同批 active 卡若 `covers` 相同且 `allow_write` 有重叠文件，报 warning（不阻断，提示人看一眼）——“互相矛盾”先做到提醒，不做自动裁决。
4. 对标 superpowers 的清单驱动：加需求的清单只有三项（编号、标题、状态），承接的清单只有一项（卡上写编号）。

## 8. 问2：能不能拆（人只写“什么算对”，卡由机器生成）

现状：`gen-task-cards.py` 存在但无调用方，且自测挂 1 条（deny 吞 allow）。

最小实现：

1. 先修坏的：把 `validate-task-card.py` 的字面包含检查统一为与 `check-pr-scope.py` 相同的 glob 语义（复用 `glob_to_regex`，已有 `check_local_scope_compat.py` 复用先例），自测变绿后再谈生成。
2. 生成器输入收敛为：人写一份清单，每项 `{id, title, accept_cmd, covers}`（“什么算对”= 命令+需求编号）；`allow_write` 由机器从“在隔离目录里跑一次空验收并观察触碰文件”反推——第一版简化为：人写命令时顺手写 `allow_write`，机器只校验“跑完后实际改动是否落在声明内”（用现有 scope 门禁复用，不新增反推算法，避免做笨重）。
3. `preflight 整批校验` 保留（整批引用完整性、编号不复用、无部分落盘——已有实现，不动）。
4. 对标 pi 的 deferred writes：生成出的卡先落草稿态，经校验绿了才转就绪，不直接可用。

## 9. 落地顺序与验收（每步都是一次真闭环）

1. **P0（判定地基）**：Schema 加 `accept_cmd` + 校验器两规则 + `poll.py` 真跑验收 + `EVIDENCE.jsonl` + 7 条新测试全绿；拿一张真实卡跑出第一条 `exit_code==0` 的证据行——这是全部疗效的起点。
2. **P1（循环闭环）**：删管线调用、一轮五步、归档检查证据；连续三张卡走完“派发→真跑→记录→归档”全程。
3. **P2（放大）**：锁收窄 + 并发提到 3 + 并发验证重跑。
4. **P3（设计与拆）**：登记表启用 + `covers` 必填 + 生成器修绿；需求无承接可查。

每步的放行标准只有一条：**有一条不可改的真实记录证明它跑过**。没有记录的“完成”一律视为假验。

## 10. 与“第一版谁写”决策的衔接

- P0–P2 全部按“人写命令起步”实施：卡模板示例为 `accept_cmd: "python -m pytest tests/<模块> -x -q"`（占位，架构师按卡改写）。
- 机器写验收（强模型写一次、之后复用）的前提条件：证据账本中同类命令的通过记录 ≥10 条且失败模式收敛；复用边界为“输出文件集合一致且退出码语义一致”，任一不一致必须重写——该边界在 P3 时由架构师定，不提前。
