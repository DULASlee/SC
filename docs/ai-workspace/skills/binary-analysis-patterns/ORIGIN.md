# binary-analysis-patterns — Origin & License

## 来源（已字节比对验证）

| 项 | 值 |
|---|---|
| 名称（frontmatter `name`）| `binary-analysis-patterns` |
| 唯一可信源 | `https://github.com/wshobson/agents/blob/e66c24f24d47/plugins/reverse-engineering/skills/binary-analysis-patterns/SKILL.md` |
| 上游 commit | `e66c24f24d47`（2026-12-07 push，活跃维护） |
| SKILL.md 字节比对 | SHA256(TrimEnd CR) `895c49228f3ed121…`；上游 raw 为 7,856 字节，工作树 8,207 字节差值来自 git 的 LF→CRLF 换行转换，归一后一致 |
| 落地文件数 | 2 个（SKILL.md + references/details.md） |
| License | **MIT**（上游仓库级 LICENSE，未在本目录单独落地，见下） |
| 仓库规模 | 43,342 stars / 4,588 forks |
| 修复日期 | 2026-12-08 |

## 修复记录（2026-12-08）

断链根因与处置同 `ctf-reverse`（指向已删除的 `~\.minimax\skills\`，已从 git HEAD 恢复实体并重建三处 Junction）。

**版本核查结论**：上游 SKILL.md 现为 7,856 字节，与我们持有的完全一致——本技能**未落后上游**，无需同步（与 ctf 系技能不同）。

## 设计要点

- **内容**：反汇编基础、控制流模式（条件分支/循环/switch 表）、数据结构惯用法、编译器引入的模式（栈金丝雀、PIC 蹦床、vtable 分派）、从编译码还原高层逻辑
- **结构说明**：原 2,047 字节的一节被拆到 `references/details.md`，为的是塞进 Codex 的 8 KB 技能正文上限（SKILL.md 自述）
- **触发**：分析未知可执行文件、识别汇编惯用法、无 IDA/Binja 时的模式化人工/半自动逆向

## 与本项目其他 skill 的关系

| 技能 | 关系 |
|---|---|
| `ctf-reverse` | 本技能是"读汇编的语法层"，ctf-reverse 是"完整作业流程层" |
| `protocol-reverse-engineering` | 互补，无重叠 |

## 同源未装项（有意保留缺口）

wshobson 的 `reverse-engineering` 插件共 4 个技能，本仓库取 3 个（1 个明确不取）：

| 技能 | 上游体积 | 状态 |
|---|---|---|
| binary-analysis-patterns | 7,856 | ✅ 已装 |
| protocol-reverse-engineering | 6,023 | ✅ 2026-12-08 补装 |
| memory-forensics | 8,426 | ❌ 未装——本项目不做内存取证（无内存镜像来源、未装 Volatility） |
| anti-reversing-techniques | 3,931 | ✅ 2026-12-08 补装（**决策已改**）：原判断"目标是我们自己解，不是防别人解"只覆盖了"防御视角"，漏掉了项目自己在报告里挂账的未验证风险——`.NET 混淆未测试` + `ILSpyCmd 对混淆 .NET 效果差`。该 skill 提供的是"识别保护→选脱壳/模拟路径"的判定链，见其 `ORIGIN.md` |

## 维护建议

- 上游 `npx skills update` 会用实体副本覆盖 Junction，更新后复查链接类型
- 若发现上游漂移，先报上游 issue，不本地 patch
