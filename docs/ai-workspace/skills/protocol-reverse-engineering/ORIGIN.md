# protocol-reverse-engineering — Origin & License

## 来源（已字节比对验证）

| 项 | 值 |
|---|---|
| 名称（frontmatter `name`）| `protocol-reverse-engineering` |
| 唯一可信源 | `https://github.com/wshobson/agents/tree/e66c24f24d47/plugins/reverse-engineering/skills/protocol-reverse-engineering` |
| 上游 commit | `e66c24f24d47`（2026-12-07 push，活跃维护） |
| 字节比对 | 三文件全部与上游 raw 源逐字节一致：SKILL.md `89e4f51f398554ce…`(6,023B)、`references/binary-encryption-analysis.md` `621f8502cca0214b…`(4,822B)、`references/protocol-documentation.md` `af898a09814143b7…`(4,173B)，字节数与 GitHub Contents API 报告完全相同 |
| 落地文件数 | 4 个（3 个上游内容文件 + LICENSE.txt） |
| License | **MIT**（LICENSE.txt 1,068 字节，取自上游仓库根） |
| 仓库规模 | 43,342 stars / 4,588 forks / MIT |
| 安装日期 | 2026-12-08 |

## 为什么补装这一项

本仓库的 `reverse-engineering` 同源四技能此前只取了 `binary-analysis-patterns` 一个。缺的这一项恰好对上项目的核心资产提取路径——从采集器里还原私有工业协议的帧结构、字段边界与加密封装。项目侧的对口证据：

- 工作区已装 `HslCommunication.dll`（4.4MB，Fanuc/Melsec 等协议封装层，本机版有协议限制已知）
- 采集器目标含 MQTT 通联与厂商私有帧
- 既有产出 `docs/reports/2026-09-27-360-desktoplite-classification-reverse-engineering-report.md` 走过同类还原流程

## 设计要点

- **覆盖**：抓包分析、协议 dissect、字段/边界推断、加密封装识别（`binary-encryption-analysis.md`）、协议文档成文模板（`protocol-documentation.md`）
- **触发**：分析网络流量、理解私有协议、调试通信问题
- **无脚本**：纯 Markdown，无命令执行、无网络调用

## 与本项目其他 skill 的关系

| 技能 | 关系 |
|---|---|
| `ctf-malware` | `c2-and-protocols.md` 与本技能在"自定义加密协议"上有重叠；网络侧帧还原优先本技能，样本行为侧用 ctf-malware |
| `ctf-reverse` | 互补——本技能看"线上跑的字节流"，ctf-reverse 看"文件里的指令" |

## 已知缺口（诚实记录）

本技能是**方法层**，不含工业协议知识库：Modbus/S7/Fanuc/Melsec 的报文格式、地址映射、异常码语义，上游没有，本仓库也仍缺。这类知识目前只散落在任务与报告文档里，未沉淀为技能。需要时应在 `docs/ai-workspace/skills/` 自建一个项目专属的工业协议逆向技能，而不是再去外部找。

## 维护建议

- 与 `binary-analysis-patterns` 同上游，按季一并比对
- 安装走"唯一源实体 + Junction"惯例；`npx skills update` 后用 `Get-Item.Force.Attributes` 复查是否被实体副本覆盖
