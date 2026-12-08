# anti-reversing-techniques — Origin & License

## 来源（已字节比对验证）

| 项 | 值 |
|---|---|
| 名称（frontmatter `name`）| `anti-reversing-techniques` |
| 唯一可信源 | `https://github.com/wshobson/agents/tree/e66c24f24d47/plugins/reverse-engineering/skills/anti-reversing-techniques` |
| 上游 pin | commit `e66c24f24d47`（与 `protocol-reverse-engineering` 同仓库同提交，便于整插件一次性校验） |
| 字节比对 | CR 归一化后 SHA256（2026-12-08 安装即校验，尺寸与上游 Contents API 报的 size 完全一致）：<br>`SKILL.md` 3,931B `fd203065f4eec2c2021e9a01…`<br>`references/advanced-techniques.md` 10,615B `26c83acb0e254368cdc0a039…`<br>`references/details.md` 11,382B `84195ac22703c85236e2d099…` |
| License | **MIT**（`LICENSE.txt` 1,068B `f89abb55d9f073f38f1703e4…`，与 `protocol-reverse-engineering` 同源同文件） |
| 安装日期 | 2026-12-08（TASK-041 授权面内的 RE skill 补齐，负责人指令"1+2+3 全部执行"续做） |
| 落地路径 | `docs/ai-workspace/skills/anti-reversing-techniques/`（唯一源），agent 目录只放 Junction |

## 为什么装它（不是"顺手补齐"）

判定依据是本项目自己的反编译对象，不是 star 数：

1. **混淆/保护是本项目管理中的未验证风险，不是我的猜测**：项目自己的记录里两条并列——
   `docs/superpowers/reports/2026-09-17-decompile-analysis.md:326` 把".NET 混淆未测试
   （ConfuserEx 等会大幅降低可读性）"列为风险；
   `docs/superpowers/plan/2026-09-17-decompile-toolchain-install.md:448` 记着
   "ILSpyCmd 对混淆 .NET（如 ConfuserEx）效果差"。**当前样本无混淆 = 风险尚未被样本触发，
   不代表不会遇到**（厂商 DLL 分布 15+ 个，仅验过 2 个）。本 skill 给的正是
   "识别保护 → 选择脱壳/模拟路径"的判定链，补的是这条空白，而不是重复已有的干净路径。
2. **上下文代价极低**：SKILL.md 仅 3,931B，两个 references 按需再读（合计 21,997B），
   比一次误判导致的整文件重读便宜得多。
3. **补全上游 RE 插件 = 维护可校验**：装齐后 `wshobson/agents` 的 reverse-engineering 插件
   4 个 skill 中 3 个在库，季度校验只需比对该插件目录，不必逐文件解释"为什么少一个"。

## 为什么**不装** memory-forensics（同期评估的另一个缺口）

上游同一插件下的 `memory-forensics`（8,426B）经评估**主动不装**，理由记录于此以免下轮重复讨论：

- 该 skill 主体是 Volatility 内存镜像取证（RAM acquisition / 进程注入提取 / 事件响应）。
  本项目的取证对象是**磁盘上的静态二进制**（`DHH04/*.dll`、Go 主网关、HslCommunication.dll），
  没有任何内存镜像来源，也不做应急响应。
- 工具链不存在：本机未装 Volatility，引入它还附带 Python 2/3 兼容层维护成本。
- 时序库/内存分析类组件在本机的历史部署已清理，不为一个用不上的 skill 复活依赖。

**若将来场景改变**（例如需要从上位机运行时抓未落盘的配置或密钥），再按本文件同样的
字节比对 + Junction 流程安装，不要绕过唯一源铁律。

## 授权边界（本 skill 自带的前置声明）

SKILL.md 开头是上游内置的 **AUTHORIZED USE ONLY** 声明。对本项目的适用性判定：

- 我们分析的是自有/已购且有权分析的遗留软件（逆向目的是源码重建，非绕过授权），
  满足其"analyzing software you own/have rights to"合法用例。
- 该 skill 含双用途技术（anti-debug、虚拟化检测绕过）。**禁止**将其方法用于任何第三方
  在线服务或非本项目范围的软件。
- **注意：本项目没有 `docs/ai-workspace/rules/governance.md`**（AGENTS.md 该行标注"如已建立"，
  实测 `rules/` 下只有 README / engineering-rules.mdc / lessons-learned.md）。因此上述边界
  当前依据是：AGENTS.md 工作原则 + 每张逆向 TASK 卡的目标清单（如
  `docs/superpowers/plan/2026-09-17-decompile-toolchain-install.md` 的真实目标列表）。
  若要把它升级为成文治理规则，需负责人另行批准，不由本 skill 自行宣告。

## 与其他 RE skill 的关系

| skill | 关系 |
|---|---|
| `ctf-reverse` | 重叠但侧重不同：ctf-reverse 面向"解题拿 flag"，本 skill 面向"识别保护机制并选对策"。遇加壳目标先用本 skill 判定，再回 ctf-reverse 的解包 SOP |
| `binary-analysis-patterns` | 互补：后者给控制流/代码模式判读框架，本 skill 给"为什么模式看不出来"的解释 |
| `protocol-reverse-engineering` | 互补：协议字段被混淆时，先按本 skill 判定保护层，再走协议还原 |

## 维护建议

- 每季度与上游 `plugins/reverse-engineering/skills/anti-reversing-techniques/` 做 CR 归一化字节比对
- 上游漂移 → 先提 issue，不本地 patch（见 `docs/ai-workspace/rules/lessons-learned.md` [skill-install] 条目）
