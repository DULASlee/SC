---
name: requirements-analysis
description: Use when a raw feature request, product idea, or a brainstorming design spec needs to be turned into an approved, machine-verifiable requirements specification (需求规格/需求分析/验收标准/范围界定/分期交付). Triggers on 需求分析、需求说明书、验收标准、MoSCoW、用户故事、story map、对标检查. NOT for design/architecture work (use brainstorming) or implementation planning (use writing-plans).
---

# Requirements Analysis（brainstorming 的 BA 叠加层）

**底座继承（强制）**：先完整加载 `superpowers:brainstorming`，其 9 步 checklist、
HARD-GATE、单问纪律、spec 自审、User Review Gate、终点=writing-plans **全部生效，
禁止复制改写**。本 skill 只定义三个叠加补丁。若输入已是 brainstorming 产出的设计
规格（`docs/superpowers/spec/*-design.md`），从第 6 步切入并把其内容作为素材；
否则从第 3 步完整走。

## 补丁 1 —— 第 3 步的提问框架（一次一问，BA 版顺序）

按此顺序把澄清问题问完，每个维度有答案才进下一个：
1. **干系人与拍板人**（谁的验收算数）
2. **业务目标与成功指标**（为什么值得做，SM 必须量化）
3. **骨干活动序列**（用户从进到出的完整旅程 → 故事地图第 4 节）
4. **每条需求的优先级与本期排除项**（MoSCoW，WON'T 必须当场问出来）
5. **跨切面三问**（后台管理/权限模型/多租户——先判是否命中再展开；微服务不在此问，它是 ADR 阶段决定）
6. **对标确认**（让用户点名 1-3 个同类项目+版本；不点名则用联网检索补齐，禁止凭记忆编造功能清单）

## 补丁 2 —— 第 6 步的产物（模板替换设计文档）

产物为《需求分析说明书》：复制本 skill 目录 `template.md`，规则全在 `spec-format.md`
（章节枚举/表头/ID 模式/yaml 子集）。位置：`docs/superpowers/spec/YYYY-MM-DD-<topic>-req.md`。
设计文档如已存在（brainstorming 正常流程），二者并存、互相引用编号。

## 补丁 3 —— 第 7 步自审前先过硬闸（顺序不可反）

```bash
python <skill目录>/reqlint.py <说明书.md>    # 有 ERROR 退出码 1，逐条带行号
```

- **reqlint 未过 = 禁止进入 spec 自审和用户审阅**。校验器输出就是修复清单，改到零 ERROR 为止。
- 禁止改校验器来"过"文档（校验器对作者只读，与 tests/ 同待遇）。
- 之后照旧执行 brainstorming 四维自审（占位符/一致性/范围/歧义），再请用户审阅。
- front-matter `gate` 单向推进：draft→validated(reqlint 绿)→reviewed(用户过)→approved(移交 writing-plans)。

## 针对 AI 典型错误的门禁（每条都有机器或流程兜底）

| AI 失败模式 | 兜底机制 |
|-------------|----------|
| 隐含假设补全 | 假设台账强制：无编号的猜测不允许入文（ASM-nn） |
| 需求写实现方案 | 需求只写 WHAT；技术方案留给 brainstorming 设计节 |
| 多轮对话规则遗忘（实测均值退化 39%，arXiv 2505.06120） | 约束不靠对话记忆，全部硬化在文档结构+校验器 |
| 交付"看着齐全但实质缺字段" | reqlint 严格子集解析，渲染正常≠合法 |
| 静默省略核心功能 | 对标矩阵每行必须 URL 引用+三态处置，省略=显式决定 |
| 功能做完但产品拼不起来 | 切片×骨干覆盖矩阵不许有空洞，每片可端到端演示 |
| 讨好性范围蔓延 | WON'T 清单强制存在；新诉求先进台账下轮裁决 |
| 自审橡皮图章 | 机器裁决先行（退出码不可伪造），模型软审在后 |

## Red flags——出现即停下重来

- "文档很全了，校验器小问题绕过吧" → 信任来自门禁，不来自格式。修文档。
- "我先写内容再套格式" → 从 template.md 起步，边写边合规。
- "对标项目我记得它们有什么功能" → 禁止凭记忆，必须检索+留 URL 锚点。
- reqlint 报错看不懂 → 对照 spec-format.md；仍不明 = 校验器缺陷，改测试再改脚本。

## 文件

| 文件 | 用途 |
|------|------|
| `template.md` | 说明书骨架（第 6 步复制起步） |
| `spec-format.md` | 格式契约全文（章节/表头/ID/yaml 子集/错误码） |
| `reqlint.py` | 校验器（标准库零依赖；`python reqlint.py <md>`） |
| `tests/test_reqlint.py` | 校验器自身红测试（改规则先改测试） |
