# TASK-063 证据：本机工具状态忽略规则

日期：2026-12-08 ｜ 分支：feat/isolation-revision

## 1. 红态（规则缺失）

新增行为测试后、修改 .gitignore 前运行：

```text
Ran 2 tests
FAILED (failures=6)
```

6 个失败分别对应 `.ecc/` 两条、`.qoder/`、`opencode.json`、`skills-lock.json`、
`fix-skills-drift.bat`，失败原因均为 `git check-ignore` 返回 1（未被忽略）。
对照组项目文档返回 1（未被误拦），符合预期。

## 2. 修法

在根 `.gitignore` 的既有 AI/IDE 本机状态段增加：

```gitignore
/.ecc/
/.qoder/
/opencode.json
/skills-lock.json
/fix-skills-drift.bat
```

根文件用 `/` 锚定，避免误伤子目录同名文件；目录规则只匹配仓库根的本机状态。

## 3. 绿态（规则生效）

```text
Ran 2 tests
OK
```

真实 Git 判定：

```text
.gitignore:100:/.ecc/              .ecc/project/.gitignore
.gitignore:101:/.qoder/            .qoder/settings.json
.gitignore:102:/opencode.json      opencode.json
.gitignore:103:/skills-lock.json   skills-lock.json
.gitignore:104:/fix-skills-drift.bat fix-skills-drift.bat
```

`git status --short` 不再列出上述本机状态；三份待评审文档仍保持未跟踪，
证明规则没有误拦项目文档。

## 4. 边界

- 不删除、不移动本机文件；只改变 Git 跟踪判定。
- 不提交 `.ecc/`、`.qoder/`、个人工具配置、锁文件或一次性管理脚本。
- 待评审的规划层规格与自驱引擎设计/计划继续留在工作区，等架构师裁决。
- 本地 .NET 测试按已批准的环境性放行跳过，云端 CI 为权威验收。
