# skills

AI 工具 skills（按场景组织的可复用能力描述）。唯一源目录；agent 目录（如 `.agents/skills/`）只允许 Junction 符号链接指向此处。

## 技能发现路由规则（2026-12-08 重写）

两个"找技能" meta-skill 并存，按用户意图路由，触发词重叠时级联：

| 用户意图 | 路由到 |
|---|---|
| 盘点本地资产（"我们有什么技能"/"browse skills"） | `skill-find`（本地：project + personal + corporate 私有库，只读） |
| 远程采购（"帮我找/装一个新技能"） | `find-skills`（skills.sh 生态 + `npx skills add` 安装） |
| 歧义（"is there a skill for X"） | **级联**：先 `skill-find` 查本地，无匹配再 `find-skills` 远程 |

安装落地铁律：外部 CLI 安装的技能，实体必须在 `docs/ai-workspace/skills/<name>/`
（SKILL.md + LICENSE + ORIGIN.md 含字节比对），agent 目录只放 Junction。

## 已装清单

### 项目自有（本项目撰写，内容不可从上游获得）

| Skill | 体积(SKILL.md) | 附件 | ORIGIN | 用途 |
|---|---|---|---|---|
| `ics-collector-reverse` | 8,165B | 2 | — | **本仓库逆向入口**：A/B 轨分流、本机工具位、5 个坑、取证契约，含 `MknEdmRm1201.dll` 实测帧格式 |

### 上游 `wshobson/agents`（reverse-engineering 插件，MIT，commit `e66c24f24d47`）

| Skill | 体积 | 文件数 | ORIGIN | 用途 |
|---|---|---|---|---|
| `binary-analysis-patterns` | 7,856B | 3 | ✅ | 读汇编的语法层：控制流/编译器惯用法/vtable 分派 |
| `ctf-reverse` | 15,934B | 25 | ✅ | 完整作业流程层：加壳、VM、固件、APK |
| `ctf-malware` | 9,190B | 7 | ✅ | 恶意样本：IOC、YARA、C2 流量、内存取证 |
| `protocol-reverse-engineering` | 6,023B | 5 | ✅ | 协议逆向方法论：抓包、报文结构、自定义协议文档化 |
| `anti-reversing-techniques` | 3,931B | 5 | ✅ | 保护层识别→脱壳/模拟路径判定链（含混淆 .NET） |
| ~~`memory-forensics`~~ | 8,426B | — | — | **有意不装**：本项目无内存镜像来源、未装 Volatility |

### 其他

| Skill | 来源 | 体积 | ORIGIN | 用途 |
|---|---|---|---|---|
| `find-skills` | vercel-labs/skills（skills.sh #1） | 5,613B | ✅ | 远程技能发现与安装引导 |
| `skill-find` | artemrudenko/skill-governance-toolkit | 10,189B | ✅ | 本地技能盘点（detect-only） |
| `skill-evaluate` | artemrudenko/skill-governance-toolkit | 19,436B | ✅ | 单 skill 9 维评分（0-100） |
| `discernment-nudge` | Anthropic 官方示例 | 10,799B | ❌ 缺 | 回答后辨析推动（每会话最多一次） |
| `unified-memory` | 外部 junction（指向 `~/.claude/skills`） | 6,176B | ❌ 缺 | 跨会话记忆 |
| `requirements-analysis` | 项目自有 | 4,510B | ❌ 不适用 | 需求分析 |
| `superpowers` | 上游 Superpowers 插件（无顶层 SKILL.md） | — | — | 流程技能集合（brainstorming 等） |

## 逆向任务路由（本仓库）

```
逆向 DHH04/*.dll、Go 网关、HslCommunication.dll、厂商工业二进制
   → 先 ics-collector-reverse（分流 + 工具位 + 已证事实 + 取证契约）
      ├─ 看不懂汇编        → binary-analysis-patterns
      ├─ 加壳/VM/固件      → ctf-reverse
      ├─ 疑似保护层/混淆   → anti-reversing-techniques
      ├─ 抓包与报文结构    → protocol-reverse-engineering
      └─ 恶意样本特征      → ctf-malware
```

**不要**跳过 `ics-collector-reverse` 直接用通用 CTF 技能：上游那份没有本机的 Ghidra/JDK 位置、
不含已实测的帧格式（44B 头 / `0xCD CD` 魔数 / `+0x08` 定长 / 4096 上限），
也不含本项目的证据交付要求。

## 已知缺口（挂账，未自行修复）

1. `discernment-nudge`、`unified-memory` 无 `ORIGIN.md` —— 违反本目录铁律（来源与字节比对未登记）。
2. `unified-memory` 实体不在仓库内（junction 指向 `~/.claude/skills`），换机器即失效。
3. **Junction 不等于"不入 git"**（2026-12-08 实测，与 TASK-041 卡内记录的假设相反）：
   `.agents/` **未被 `.gitignore` 覆盖**，`git add -An -- .agents` 会逐个列出 junction 背后的真实文件
   （`add '.agents/skills/ics-collector-reverse/SKILL.md'` 等），即 **git 会跟随 junction**。
   后果：一旦有人 `git add -A`，同一份内容会以两条路径入库（唯一源 + junction 副本），
   指向仓库外的 junction 更会把第三方内容整体导入。
   → 待拍板：把 `.agents/`（及各 agent 目录）加进 `.gitignore`，或改用 git 视为链接的 symlink。
