# ctf-reverse — Origin & License

## 来源（已字节比对验证）

| 项 | 值 |
|---|---|
| 名称（frontmatter `name`）| `ctf-reverse` |
| 唯一可信源 | `https://github.com/ljagiello/ctf-skills/tree/dc851bc2769c/ctf-reverse` |
| 上游 commit | `dc851bc2769c`（2026-12-05 push，活跃维护） |
| SKILL.md 字节比对 | SHA256(TrimEnd CR) `f8df1575e6e0d245…`，与上游 raw 源逐字节一致 |
| 落地文件数 | 24 个（23 个上游内容文件 + LICENSE.txt） |
| License | **MIT**（LICENSE.txt 1,072 字节，随上游 tarball 落地） |
| 仓库规模 | 3,851 stars / 454 forks / 6 contributors |
| 修复日期 | 2026-12-08 |

## 修复与同步记录（2026-12-08）

1. **断链根因**：本目录曾被改成指向 `C:\Users\admin\.minimax\skills\ctf-reverse` 的符号链接，该目录随 MiniMax 一起被删除 → 工作树里 20 个文件全部读不到，git status 显示为已删除。同一天中间跳 `C:\Users\admin\.agents\skills` 也被清空，导致 `~/.qoder/skills` 与 `~/.claude/skills` 的两跳链接同时失效。
2. **恢复**：摘除断链 → `git checkout HEAD --` 取回实体文件（git 索引里一直是 100644 普通文件，内容未丢）。
3. **同步上游**：我们存的是旧快照（20 文件 / SKILL.md 13,279 字节），上游已增长到 23 文件 / 15,934 字节。本次新增 `mba-simplification.md`、`radare2-r2pipe.md`、`tools-mcp.md`，并覆盖更新全部旧文件。
4. **链接重建**：唯一源实体 + Junction 指向本目录，三处（`.agents/skills`、`.qoder/skills`、`.claude/skills`）全部解析验证通过。

## 设计要点

- **类型**：逆向工程技术库（静态/动态分析、脱壳、反调试、多语言与多平台模式识别）
- **触发边界**（frontmatter 明示）：主体工作是"看懂被混淆/加壳/虚拟化的目标"时用；漏洞已明确、只剩打弹壳时转 `pwn`；纯 Web 流程、磁盘取证、独立密码学题不用
- **体量**：SKILL.md 为索引，深度内容在 22 个同级 `.md`（`tools-mcp.md` 43,746 字节是 MCP 工具链专章）
- **前置依赖**：angr / unicorn / capstone / qiling / z3-solver / radare2 / Ghidra

## 与本项目其他 skill 的关系

| 技能 | 关系 |
|---|---|
| `binary-analysis-patterns` | 互补——后者是汇编模式识别基础，本技能是完整逆向流程与工具箱 |
| `ctf-malware` | 互补——恶意样本/协议侧走 ctf-malware，通用二进制逆向走本技能 |
| `protocol-reverse-engineering` | 协议帧还原用后者，单文件内部逻辑用本技能 |

## 维护建议

- 上游活跃，建议每季度拉 tarball 做逐字节比对；同步时**只覆盖上游 `.md`，保留本地 `LICENSE.txt` 与本文件**
- `npx skills add/update` 会用实体副本覆盖 Junction，更新后须复查链接类型（见 lessons-learned 第 74 行）
- 本项目目标为 .NET + Go + 原生 C++ 采集器，本技能偏 CTF 取向（angr/pwn 段落用不上），使用时按 `.tools` 双轨工具链裁剪
