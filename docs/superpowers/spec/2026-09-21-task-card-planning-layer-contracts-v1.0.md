# 任务卡规划层改造 — 接口契约 v1.0

> 状态：**冻结（frozen）**
> 日期：2026-09-21
> 配套规格：docs/superpowers/spec/2026-09-21-task-card-planning-layer-spec-v1.0.md
> 本文件是实现方（M3）的**唯一接口依据**。实现方不得自行变更函数签名、返回结构、错误消息关键字、文件格式。

---

## 0. 冻结声明

本契约一经冻结，实现方只能"实现"，不能"重新设计"。遇到契约与代码冲突时：

1. 停下，不改契约
2. 在任务卡的 notes 中记录冲突点
3. 转人工裁定

**禁止**：为了让代码跑通而修改本文件。

---

## 1. 模块与职责

| 模块 | 路径 | 职责 | 本批是否改动 |
|---|---|---|---|
| 校验器 | `.harness/scripts/validate-task-card.py` | 卡级 + 集合级校验 | 改 |
| Schema | `.harness/schema/task-card.schema.json` | 字段定义 | 改 |
| 需求登记表 | `.harness/registry/requirements.yaml` | 需求 ID 唯一源 | 新建 |
| 契约登记表 | `.harness/registry/contracts.yaml` | 契约 ID 唯一源 | 新建 |
| 卡生成器 | `.harness/scripts/gen-task-cards.py` | 从测试文件生成卡 | 新建 |
| CI | `.github/workflows/ci.yml` | 接线 harness_tests gate | 改 |

**不得改动**：dispatch / pipeline / poll / loop / replan / runs / coord / ownership / modelswap。

---

## 2. 函数签名（必须逐字实现）

### 2.1 保留并扩展

```python
def validate_card(card_path, schema, repo_root=None):
    """卡级校验。
    card_path: Path
    schema: dict
    repo_root: Path | None  —— 非 None 时启用 acceptance_tests 存在性检查
    返回: list[str]，空列表 = 通过
    """
```

- 现有行为（schema 校验 + 业务规则 2.1~2.4）**不得改变**
- 新增：`repo_root` 非 None 时，`acceptance_tests` 中每个路径必须在 `repo_root` 下存在
- 现有函数签名向后兼容：`repo_root` 有默认值，老调用方不传也能跑

### 2.2 新增（全部为纯函数，禁止 IO）

```python
def check_test_sharing(cards, threshold=2):
    """同一测试文件被 >= threshold 张卡引用 -> 报错。
    cards: list[dict]（每张卡已解析为 dict）
    返回: list[str]
    """

def check_dependency_graph(cards, known_ids):
    """自依赖 / 悬空依赖 / 环检测。
    cards: list[dict]
    known_ids: set[str]  —— active + archive 的全部 TASK-ID
    返回: list[str]
    """

def check_requirement_refs(cards, registry):
    """covers 字段引用完整性。
    registry: dict  —— requirements.yaml 解析结果
    返回: list[str]
    """

def check_contract_refs(cards, registry):
    """contracts 字段引用完整性 + frozen 检查。
    registry: dict  —— contracts.yaml 解析结果
    返回: list[str]
    """

def load_registry(repo_root, name):
    """读 .harness/registry/<name>.yaml。
    name: "requirements" | "contracts"
    返回: dict，文件不存在时返回 {"schema_version": 1, "items": []}
    """
```

**为什么是纯函数**：集合级检查需要跨卡视角，用纯函数可以让测试直接用内存里的 card dict 构造场景，不需要建临时仓库。这是本批测试可执行性的前提。

### 2.3 返回消息格式（固定）

集合级检查返回的每条消息**必须**是：

```
"<TASK-ID>: <message>"
```

例：`"TASK-042: acceptance_tests shared by 3 cards"`

---

## 3. 错误消息关键字（测试依赖，不得改动）

| 检查项 | 消息中必须包含的关键字（ASCII） |
|---|---|
| 测试路径根非法 | `acceptance_tests root not allowed` |
| 测试文件不存在 | `acceptance_tests file not found` |
| 测试文件被多卡共享 | `acceptance_tests shared by` |
| 自依赖 | `self-dependency` |
| 悬空依赖 | `unknown dependency` |
| 依赖成环 | `dependency cycle` |
| 未知需求 ID | `unknown requirement` |
| 未覆盖需求 | `uncovered requirement` |
| 未知契约 ID | `unknown contract` |
| 契约未冻结 | `contract not frozen` |

> 关键字一律 ASCII（本仓既有约定：hook 与校验器输出只用 ASCII，见 AGENTS.md 工作原则 4）。

---

## 4. 数据结构

### 4.1 任务卡新增字段（可选）

```yaml
covers: [REQ-001, REQ-002]      # 本卡承接的需求 ID
contracts: [CTR-001]            # 本卡依赖的契约 ID
```

- 两者均**可选**，缺省视为空数组
- Schema 中 `covers` 的 items pattern：`^REQ-[0-9]{3,}$`
- Schema 中 `contracts` 的 items pattern：`^CTR-[0-9]{3,}$`

### 4.2 `.harness/registry/requirements.yaml`

```yaml
schema_version: 1
items:
  - id: REQ-001
    title: <一句话需求描述>
    source: <来源文档路径或 ADR ID>
    status: active        # active | done | dropped
```

### 4.3 `.harness/registry/contracts.yaml`

```yaml
schema_version: 1
items:
  - id: CTR-001
    title: <契约名>
    path: <契约文件路径>
    frozen: true          # true | false
    frozen_at: 2026-09-21T00:00:00Z
```

---

## 5. 常量

```python
ALLOWED_TEST_ROOTS = ("tests/", ".harness/tests/")
ALLOWED_TEST_SUFFIX_DIR = ".Tests/"      # 路径中含此片段即视为 .NET 测试工程
SHARED_TEST_THRESHOLD = 2                # 同一测试文件允许的最大卡数
VALID_GATES = { ...现有集合..., "harness_tests" }   # 新增一个 gate 名
```

---

## 6. 行为规格（判定表）

### 6.1 `check_test_sharing`

| 场景 | 期望 |
|---|---|
| 每个测试文件只被 1 张卡引用 | 无错误 |
| 同一文件被 2 张卡引用（阈值=2） | 无错误 |
| 同一文件被 3 张卡引用（阈值=2） | 报错，关键字 `acceptance_tests shared by` |
| 卡没有 acceptance_tests | 不参与统计，不报错 |

### 6.2 `check_dependency_graph`

| 场景 | 期望 |
|---|---|
| A -> B -> C（无环） | 无错误 |
| A -> A | 报错，关键字 `self-dependency` |
| A -> TASK-999（不存在） | 报错，关键字 `unknown dependency` |
| A -> B -> A | 报错，关键字 `dependency cycle`，消息含环路径 |
| depends_on 为空或缺失 | 无错误 |

### 6.3 `check_requirement_refs`

| 场景 | 期望 |
|---|---|
| covers 引用已登记的 REQ | 无错误 |
| covers 引用未登记的 REQ-999 | 报错，关键字 `unknown requirement` |
| 无卡 covers 的 active 需求 | 报错，关键字 `uncovered requirement` |
| 无卡 covers 的 done/dropped 需求 | 无错误（已关闭的需求不要求覆盖） |
| covers 缺失 | 视为空数组，不报错 |

### 6.4 `check_contract_refs`

| 场景 | 期望 |
|---|---|
| contracts 引用已登记且 frozen 的 CTR | 无错误 |
| contracts 引用未登记的 CTR-999 | 报错，关键字 `unknown contract` |
| contracts 引用已登记但 frozen=false 的 CTR | 报错，关键字 `contract not frozen` |
| contracts 缺失 | 视为空数组，不报错 |

---

## 7. 禁止事项

实现方**不得**：

1. 修改本契约文件
2. 改变 §2 中的函数签名或返回类型
3. 改变 §3 中的错误消息关键字
4. 把纯函数改成带 IO 的实现（§2.2 的四条必须无 IO）
5. 在校验器中加入"语义推断"类规则（如猜测卡是否"只做一件事"）
6. 触碰现有 27 张 active 卡
7. 修改 dispatch / pipeline / poll / loop / replan

---

## 8. 验收

本契约的实现验收 = `.harness/tests/test_card_acceptance_integrity.py`、`test_card_dependency_graph.py`、`test_card_traceability.py` 三个文件全绿。

测试对 §6 判定表逐行覆盖。**测试通过即契约实现完成，不需要人工判断。**
