# TASK-057 环境红态取证：本机 `dotnet test` 通道整体不可用

日期：2026-12-08（本地会话）｜分支：`feat/isolation-revision`｜结论级别：**环境性阻断，与本卡改动无关**

## 0. 结论

- 本机 `dotnet test` 对**所有**测试工程都无法完成：`tests/ArchitectureTests`（Test.Sdk 17.8.0）与
  `tests/GenDashboard.Tests`（Test.Sdk 17.11.1）失败点完全相同，故与 testhost 包版本无关。
- 失败发生在**被测代码执行之前**，两种形态随启动上下文切换：
  1. 由 Git Bash / 其派生 PowerShell 启动：testhost 抛
     `System.ComponentModel.Win32Exception (5)`（打不开父进程句柄）后崩溃；
  2. 由计划任务的干净登录会话启动：无该异常，改为 vstest.console **等待 testhost 回连超时**
     （`VSTEST_CONNECTION_TIMEOUT` 从 90s 提到 300s 仍超时）。
- 同一台机器、同一命令，两种上下文出现两种不同故障 → 故障源在系统层，不在仓库。
- 因此本卡的 `ci: build` 可由 `dotnet build` 独立验证，`ci: harness_tests`（Python 侧）已本地全绿；
  被卡住的只有 `pre-commit` 第 5 步与 `pre-push` 的 .NET 测试步骤。

## 1. 故障原文（形态 1）

```
源"F:\JQKJ\tests\ArchitectureTests\bin\Release\net8.0\ArchitectureTests.dll"的 Testhost 进程已退出，但出现错误:
Unhandled exception. System.ComponentModel.Win32Exception (5): ?????
   at System.Diagnostics.ProcessManager.OpenProcess(Int32 processId, Int32 access, Boolean throwIfExited)
   at System.Diagnostics.Process.GetProcessHandle(Int32 access, Boolean throwIfExited)
   at System.Diagnostics.Process.GetOrOpenProcessHandle()
   at System.Diagnostics.Process.EnsureWatchingForExit()
   at System.Diagnostics.Process.set_EnableRaisingEvents(Boolean value)
   at ...ProcessHelper.SetExitCallback(Int32 processId, Action`1) .../common/System/ProcessHelper.cs:line 281
   at ...DefaultEngineInvoker.SetParentProcessExitCallback(...) .../src/testhost.x86/DefaultEngineInvoker.cs:line 230
   at ...DefaultEngineInvoker.Invoke(...) .../src/testhost.x86/DefaultEngineInvoker.cs:line 132
```

命令：`dotnet test tests/ArchitectureTests/ArchitectureTests.csproj -c Release --no-build --nologo -v quiet`
（即 `.githooks/pre-commit` 第 5 步原文，`.githooks/pre-push:46,66` 同族）

## 2. 逐条排除（含对照实验）

| # | 假设 | 实验 | 结果 | 判定 |
|---|---|---|---|---|
| 1 | 本次改动引入 | 改动集内无任何 C#（`deny_write` 含 `src/**`/`tests/**`），且失败在被测代码之前 | 同命令同栈 | 排除 |
| 2 | 父 PID 失效/复用竞态 | 手工直接起 testhost，分别喂活着的 explorer PID(3388)、启动者自身 PowerShell PID、PID 0、不存在的 PID(64000) | 前三者一律 `Win32Exception(5)`；**不存在的 PID 反而不报错** | 排除（不是 stale PID） |
| 3 | testhost 17.8.0 无 try/catch 保护，升级即解 | 换用 Test.Sdk **17.11.1** 的 `GenDashboard.Tests` | 崩溃栈一致（同一 `DefaultEngineInvoker.cs:230`） | 排除 |
| 4 | 常驻构建节点脏了 | `dotnet build-server shutdown` 后 MSBuild/Roslyn 节点清零，再从 bash 重跑 | 仍崩溃 | 排除 |
| 5 | 内存/CPU 压力（报"计算机性能较低"） | `Win32_OperatingSystem`：空闲 6.0GB/总 15.7GB，提交余量 27GB，最大进程工作集 400MB | 资源充足 | 排除 |
| 6 | 令牌/完整性级别异常 | `whoami /groups`：Medium Mandatory Level、`ADMIN: False`、NTLM/INTERACTIVE | 正常非提权令牌 | 排除 |
| 7 | Smart App Control / ASR 规则拦截 | 注册表 `CI\Policy\VerifiedAndReputablePolicyState = 0`（关闭）；`Get-MpPreference` ASR 规则列表为空 | 无策略拦截 | 排除 |
| 8 | 回环网络被堵（通用） | PowerShell 子进程连 127.0.0.1 监听 | `CONNECTED=True` 且监听端 `ACCEPTED` | 排除（通用回环可用） |
| 9 | Git Bash(cygwin) 血统的进程对象 DACL 过严 | 自建 net8.0 控制台 apphost（探针）从 bash 血统打开：bash 派生 PowerShell(15228)、explorer(3388)、WorkBuddy-app(10384) | **三种掩码全 OK** | 排除（受害者与发起者血统都不是原因） |
| 10 | .NET 进程普遍打不开其它进程 | 同上探针内 `Process.GetProcessById(...).EnableRaisingEvents=true` | 成功 | 排除——**受限的只有 testhost.exe 这一个映像** |
| 11 | 与启动上下文无关 | 计划任务干净会话跑同一条命令 | 异常消失，改为 testhost 300s 不回连 | 反证：上下文影响故障形态，两层干扰同时存在 |

对照细节（第 9/10 项探针输出，探针为 `net8.0` apphost、runtime 8.0.34）：

```
target 15228 managed=OK powershell | native: SYNC|QLIMIT=OK ALL=OK SYNC|QLIMIT|VM_READ=OK QUERY_INFORMATION=OK
target 3388  managed=OK explorer   | native: ...=OK
target 10384 managed=OK WorkBuddy-app | native: ...=OK
target 4     managed=FAIL Win32Exception | native: DENIED(5)      # System 进程，非管理员被拒属正常
target 75    managed=FAIL ArgumentException | native: DENIED(87)  # 75 是 MSYS2 POSIX PID，非 Windows PID
```

## 3. 本机在跑的第三方拦截层（形态 1 的最可能来源，未闭环）

```
DRV: HwOs2ECx64 => \??\C:\Program Files\Huawei\PCManager\HwOs2EC10x64.sys   （非 Windows 目录、状态 Running）
PROC: 360DesktopLite64 pid=22516                                            （服务 360DesktopLiteApp 已 Stopped，进程仍在）
SVC: MBAMainService(Running, Huawei PCManager) HwPCCoreService(Running) HiConnectivityService(Running)
```

- 该层按映像名限制进程句柄访问，可解释"只有 testhost.exe 打不开任何进程"。
- 停用/加排除需要管理员权限（本机当前令牌为非提权 Medium），故**未在本会话内做破坏性验证**（不擅自停安全服务）。
- 证伪方法（管理员一次即可判定）：临时停用 PC Manager 防护后重跑第 1 节命令；若异常消失即定性。
  注：`HwOs2EC10x64.sys` 属华为电脑管家旧驱动，若同时启用内存完整性/易受攻击驱动阻止列表，建议一并核对。

## 4. 独立隐患：动态端口保留区间与 vstest 监听端口冲突（形态 2 的候选来源）

```
netsh int ipv4 show dynamicport tcp     : Start 49152, Count 16384   （即 49152–65535）
netsh int ipv4 show excludedportrange tcp: 49727–49826, 50000–50159, 50289–50388, 50599–50698（含 50000–50059 管理式保留）
```

- 保留区间落在动态区间内：在该区间内 `TcpListener.Start()` 实测抛
  `WSAEACCES(10013) An attempt was made to access a socket in a way forbidden by its access permissions`（端口 49777）。
- vstest 的 testhost 回连端口取自动态区间（历史实测取到 49394），存在撞保留区间的可能；
  这类保留通常由 Hyper-V/WinNAT（本机存在 `docker-users` 组）切走。
- 缓解方向（管理员）：`netsh int ipv4 add excludedportrange protocol=tcp startport=49152 numberofports=...` 复位，
  或把动态区间整体抬高避开保留块。

## 5. harness 套件本地实跑记录（入库前自查后降级为「非本卡验收锚」）

> **更正（2026-12-08）**：本节原标题为「本卡真实验收（已通过）」，登记有误。核查结论：
> `test_skills.py` 测的是 harness 的技能加载脚本（文本截断 / 证据命中 / 候选排序），
> 与本卡交付物（技能文档入库）无因果关系；另两个模块是 2026-09-20 遗留在工作树的
> **未跟踪**文件，不属本卡变更集，推送后仓库中并不存在。三者均不能作为本卡验收锚。
> 本卡验收锚已改为 CI 实跑的两个 .NET 测试工程（非回归锚），详见 TASK-057 卡 notes
> 「验收锚点更正」段。以下实跑结果仅作本地 harness 套件健康度记录保留。

```
$ cd .harness && PYTHONUTF8=1 python -m unittest discover -s tests -t . -p test_skills.py                  → Ran 13 tests ... OK
$ ... -p test_card_traceability.py                        → Ran 13 tests ... OK
$ ... -p test_card_acceptance_integrity.py                → Ran 14 tests ... OK
```

全量套件：`Ran 259 tests ... FAILED (failures=1, skipped=1)`

- 需带 `PYTHONUTF8=1`：不带时 10 个用例因管道下 stdout 退化为 cp1252 而无法打印中文（`UnicodeEncodeError`），
  属本地控制台编码现象（AGENTS 规则 3 同源），CI 上不复现。
- 唯一残留失败 `test_gen_task_cards_integrity.test_generated_card_has_no_allow_deny_overlap`
  涉及 `gen-task-cards.py` 与其测试文件，二者在本工作树中均为 **未跟踪（`??`）**、属并行会话半成品，
  不在 HEAD 也不在本卡提交范围内 → 不影响本卡 CI。

## 6. 门禁各步现状

| 门禁步 | 命令 | 状态 |
|---|---|---|
| 0 会话归属 | `check_session_registration.py` | 通过（前序提交已连续通过） |
| 1 卡校验 | `validate-task-card.py --all` | **更正**：当时跑的是工作树校验器（含未入库的 9 月扩展），故报通过。以**已入库**版本复核时，原卡因验收路径与门禁名被判红；卡片更正后以已入库版本复跑 → TASK-057 `[OK]`。同批仍有 TASK-053/054/055/056 判红（存量，非本卡引入，见 §8.2） |
| 2 本地 scope | `check-local-scope.py` | 通过：覆盖卡解析为 TASK-057，`37 file(s), 3869 line(s)` 在上限内 |
| 3 契约一致 | `check-contract-consistency.py` | 通过（前序提交已连续通过） |
| 4 构建 | 9 个工程 `dotnet build -c Release` | 通过（此前跑到第 5 步即证第 4 步全绿） |
| 5 架构测试 | `dotnet test tests/ArchitectureTests` | **被第 1–4 节环境问题阻断** |

## 7. 复现脚本（最小）

```bash
cd .harness && python -m unittest discover -s tests -t . -p test_card_acceptance_integrity.py   # 绿
cd F:/JQKJ && dotnet test tests/ArchitectureTests/ArchitectureTests.csproj -c Release --no-build --nologo -v quiet  # 形态 1
```

```powershell
# 形态 1 的定性探针（不依赖 vstest）
$b = "F:\JQKJ\tests\ArchitectureTests\bin\Release\net8.0"
Start-Process "$b\testhost.exe" -ArgumentList "--runtimeconfig `"$b\ArchitectureTests.runtimeconfig.json`" --depsfile `"$b\ArchitectureTests.deps.json`" --port 49996 --endpoint 127.0.0.1:49996 --role client --parentprocessid $PID --telemetryoptedin false" -NoNewWindow -RedirectStandardError th.err
Get-Content th.err -First 6     # 可见 Win32Exception(5)
```

## 8. 入库前自查追加发现（2026-12-08）

### 8.1 云端 CI 已证本地阻断属环境问题

最近一次推送（run 38984484188）逐任务结论：

| 云端任务 | 结论 |
|---|---|
| Architecture Tests | **success** |
| L3 Harness Tests | **success** |
| L2-A deterministic compile gates | success |
| L1-alpha contract consistency | success |
| L2-B Mutation Test (Stryker) | success |
| F6 Parallel Substrate Verify | success |
| L3 Validate Task Cards | **failure（唯一红灯）** |

即：本文 §1–§4 所阻断的 .NET 测试在云端全绿，本地失败与改动集无关。
放行依据 = 项目负责人 2026-12-08 会话批准原话「批准」，针对的提问是
「是否批准按本地第 5 步以已登记的环境性放行依据跳过、由云端补跑的方式提交这两笔」。

### 8.2 已入库校验器无法表达 harness 测试类验收（存量红灯根因）

已入库校验器两条规则：验收路径须以 `tests/` 开头或落在 `*.Tests/` 工程内；门禁名须落在
固定集合内（不含 `harness_tests`）。而云端确有 `L3 Harness Tests` 任务在跑 `.harness/tests/`，
判据与事实对不上 → 凡把 harness 测试登记为验收的卡都判红。

以已入库版本复核全部 active 卡（在仓库外沙箱运行，未改动工作树）：27 张 `[OK]`，
4 张 `[FAIL]`：TASK-053 / TASK-054 / TASK-055 / TASK-056。均为存量，非本卡引入。

工作树中存在一份 2026-09-20 的未入库改动（校验器 +249 行 / schema +59 行 / 其测试 +36 行），
内容含测试根白名单、`harness_tests` 门禁名、需求登记交叉校验、依赖图环检测等，
正是为弥合上述缺口而写，但本卡不提交它，理由三条：

1. 不属 TASK-033 内容（该卡主体已随 6bf56b2 入库），且 362 行超出 TASK-033 的 200 行上限；
2. TASK-057 的 deny_write 覆盖 `.harness/{scripts,schema,tests}`，本卡无权提交；
3. 其中的需求登记交叉校验依赖同样未入库的 `.harness/registry/`，一并提交会引入未完成依赖。

故仅登记事实，是否另立卡做最小弥合交负责人裁定。
