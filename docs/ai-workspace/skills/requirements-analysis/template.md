---
format-version: 1
feature: TODO-特性名
gate: draft
date: TODO-YYYY-MM-DD
---

## 1. 背景与业务目标
TODO：现状问题一句话 + 本特性要达成的业务结果（为什么值得做）。

## 2. 干系人
| 姓名 | 角色 | 职责 | 影响力 |
|------|------|------|--------|
| TODO | 决策人 | 拍板验收 | 高 |

## 3. 业务目标与成功指标
TODO：目标叙述。
- SM-01 TODO 可量化成功指标（含数字与口径）

## 4. 故事地图
### 骨干活动
| ID | 活动 |
|----|------|
| BA-01 | TODO 用户活动1 |
| BA-02 | TODO 用户活动2 |

### 发布切片
| 切片 | 名称 | BA-01 | BA-02 |
|------|------|-------|-------|
| RS-001 | TODO 最小可演示闭环 | X | X |

## 5. 用户故事
### US-001 TODO 一句话能力
```yaml
id: US-001
slice: RS-001
priority: Must
invest: {independent: true, negotiable: true, valuable: true, estimable: true, small: true, testable: true}
```
作为 TODO角色，我希望 TODO能力，以便 TODO价值。

**AC-US-001-1 TODO 场景名**
- Given TODO 前置状态
- When TODO 动作
- Then TODO 可验证结果

## 6. 非功能需求
| 维度 | 指标化要求 | 验证方式 |
|------|------------|----------|
| TODO 可靠性/性能/安全 | TODO 必须含数字 | TODO |

## 7. 约束
| 类型 | 内容 | 来源 |
|------|------|------|
| TODO 技术/时间/预算 | TODO | TODO 谁/哪次会议 |

## 8. 范围声明（WON'T）
- TODO 本期明确不做项：理由（没有排除项时写 `- 本期无排除项：<理由>`）

## 9. 对标覆盖矩阵
| 对标项目 | 版本或提交 | 功能 | 引用锚点 | 处置 | 理由 |
|----------|------------|------|----------|------|------|
| TODO 写死项目名 | TODO 版本/commit | TODO 功能 | https://TODO 必须真实URL | 采纳/有意不做/待议 | TODO（采纳须回指US-nnn） |

## 10. 跨切面决策
| 维度 | 结论 | 理由 | ADR |
|------|------|------|-----|
| 后台管理 | TODO 可以是"不需要" | TODO | 无 或 ADR-nnnn |
| 权限模型 | TODO | TODO | 无 |
| 多租户 | TODO | TODO | 无 |

## 11. 假设与开放问题
### 假设台账
| ID | 内容 | 已确认 | 负责人 |
|----|------|--------|--------|
| ASM-01 | TODO 未确认的推断 | N | TODO |

### 开放问题
- TODO 待干系人裁决的问题
