---
name: ics-collector-reverse
description: 本项目（GenCollector 数据采集平台）二进制逆向的项目专有流程与已知事实。Use when reverse engineering the legacy collector binaries in this repository — DHH04/*.dll (Melsec/Mitsubishi CNC 采集层), the Go main gateway, HslCommunication.dll, or any vendor-provided native/.NET industrial binary — and when deciding between .NET (ILSpy/dnSpyEx) and native (Ghidra 12.2 headless + ghidra-mcp) tracks, producing source-reconstruction evidence, or documenting an industrial protocol frame (MELSEC / Modbus / S7 / FANUC). Prefer this skill over generic CTF reverse skills for anything in this repo, because it carries the project's own tool paths, verified frame layouts, and evidence requirements.
---

# ICS 采集器二进制逆向（项目专有）

上游通用技能（`ctf-reverse` / `binary-analysis-patterns` / `anti-reversing-techniques` /
`protocol-reverse-engineering`）只给方法论；本技能给**本项目的对象、工具位、已验证事实、
必须踩不到的坑**。逆向动作从本技能开始，方法论再跳上游。

## 0. 先分流（错了这一步，后面全是垃圾输出）

```
目标文件
 ├─ 有 .NET 元数据（`ildasm`/`monodis` 能读，或 PE 里有 mscoree.dll 导入）
 │    → A 轨：ILSpyCmd / ILSpy。不要用 Ghidra 反托管程序集（会得到无意义本机壳，
 │      这是本项目报告里已记录的失败模式）
 │    → 注意：ConfuserEx 类混淆下 ILSpyCmd 效果差（见 docs/superpowers/plan/
 │      2026-09-17-decompile-toolchain-install.md:448），此时转 anti-reversing-techniques 判定保护层
 └─ 原生 PE（VC++/Go/Rust 编译产物）
      → B 轨：Ghidra 12.2 headless + ghidra-mcp（见 references/ghidra-mcp-playbook.md）
      → Go 二进制先跑 Go 符号恢复（gorecon/dss，若工具链不可用则在报告里标"未做符号恢复"，
        不要凭字符串猜函数语义）
```

判定：PE 导入表含 `mscoree.dll` ⇒ 托管，否则按原生处理。**别看扩展名或厂商的说法。**

## 1. 已验证的本机工具位

| 用途 | 位置 | 校验方式 |
|---|---|---|
| Ghidra 12.2 | `F:\JQKJ\.tools\ghidra\ghidra_12.2_PUBLIC`（实体目录，非 Junction） | `support\analyzeHeadless.bat` 存在 |
| JDK 25（Ghidra 12.2 硬要求） | `F:\tools\jdk25\jdk25.0.5_1` | `java -version` → 25.0.5.1 |
| Ghidra 12.1.3（旧，仍被 CLI 包装器引用） | `F:\JQKJ\.tools\ghidra\ghidra_12.1.3_PUBLIC` | — |
| ghidra-mcp 常驻服务 | `F:\JQKJ\.tools\bin\ghidra-mcp-headless.ps1` → `127.0.0.1:8089` | `GET /mcp/health` |
| ILSpyCmd / dnSpyEx | 见 `docs/superpowers/plan/2026-09-17-decompile-toolchain-install.md` | — |

**JDK 版本下限是 25，不是 README 徽章写的 21**（实测 `analyzeHeadless.bat` 报
"JDK 25+ (64-bit) could not be found"）。版本门槛一律跑一次拿报错原文，别信徽章。

## 2. 五个必须踩不到的坑

1. **Ghidra 拒绝任何以 `.` 开头的路径元素**（`Path element starting with '.' is not permitted`）。
   Ghidra 工程目录**不能**放在 `.tools/`、`.local/` 下；REST 侧只回
   `{"error":"Failed to create project"}`，真原因在 Java 进程日志里。
   → 工程放 `%LOCALAPPDATA%\Temp\<name>` 一类无点路径。
2. **ghidra-mcp 是两进程**：Qoder/dsh 管的是 Python bridge（stdio），Java 服务要**单独常驻**。
   Java 没起时 77 个工具照样注册、调用全失败 → 动手前先 `/mcp/health`。
   用 `Start-Process` 脱离启动（被会话跟踪的后台命令有 10 分钟上限，到点服务被杀）。
3. **200 个端点不要一次塞上下文**：bridge 默认 lazy（77 个），按需
   `load_tool_group`。本轮实测：`xref` 8、`datatype` 33。全量 `--no-lazy` 会挤掉分析预算。
4. **Windows shell 会拆坏参数**（三类，全表见 playbook §4）：`-Dghidra.home=$p` 直接拼命令行 →
   `ClassNotFoundException`；Git Bash 把 robocopy 的 `/E` 改写 → 需 `MSYS2_ARG_CONV_EXCL='*'`；
   Bash 内联 PowerShell 的 `$false` 被吞 → 写成脚本文件执行。
5. **`run_script_inline` / `run_ghidra_script` 默认关闭**（实测返回 `Script execution disabled`）。
   这是有意的：本项目 AI 配置入仓，开了等于给每个 agent 一条本机任意代码执行通道。
   需要脚本能力时走 `analyzeHeadless.bat` + 后置 `.py`，不要打开这个开关。

## 3. 标准动作序列（B 轨，已端到端实测）

```
health 检查 → import_file（自动分析）→ list_program_items(exports) → 
find_functions(name_pattern=...) → force_decompile(addr) → 
get_xrefs_to / get_function_call_graph（需 load_tool_group("xref")）→ 
关键结构体：get_struct_layout（若为前向声明=占位，转字段用法分析）
```

成功判据（每条都要留原始返回，不写"看起来对"）：

- `import_file` 回 `auto_analyzed:true` 且 `function_count > 0`
- `list_program_items(kind="exports")` 的 `total` 与报告里写的导出数一致
- `force_decompile` 返回体里 `resolved_function` 非空
- 写进报告的每个字段偏移/语义，都能指到一个函数地址或一条 xref

## 4. 交付物契约（缺一项就是没做完）

1. 报告落 `docs/superpowers/reports/YYYY-MM-DD-<target>.md`；
   红态/失败证据落 `docs/testing/red/TASK-XXX/`。
2. 每个反编译结论标：**地址 + 签名 + 判定依据 + 未证实项**。
   未证实的字段语义写"待证 + 证伪方法"，禁止用行业惯例填空（Goodhart 陷阱）。
3. 命名一律沿用上游修饰名解出来的类名（如 `CMelLt::GetAlmStatus`），
   不要自造"看起来像"的名字——`rename_function` 有内置命名质量门禁，会被拒。
4. 面向负责人的汇报走铁律 16：正文自然语言、结论前置、零文件名/行号/命令，
   取证照单独附。

## 5. 本项目已验证的逆向事实（可直接引用，含证据）

`DHH04\MknEdmRm1201.dll`（135,231B，原生 32 位 PE，image base `0x10000000`）：

- **595 个函数 / 498 个导出 / 4 个业务类**（`CMelLt`、`CRmTcp`、`CVrtMel`、`CMelMemPool`），
  导入 `WS2_32` ⇒ TCP 通信。组帧点 `CRmTcp::MelMakePacket` @ `0x100096b0`，**102 处 xref**
  （全站唯一发包封装点）。
- **44 字节头就是线上帧**：`CRmTcp::SendPkt` @ `0x10009650` 是裸 `send()` 部分发送循环、无再封装。
- **帧字段**（写出点 `CRmTcp::SendMelNet` @ `0x10009400`；全表 `references/dhh04-melsec-frame.md` §1）：
  `+0x00` 魔数 `0xCD CD`｜`+0x04` 事件 ID（请求-响应配对键）｜`+0x08` 整帧长度｜
  `+0x0c` 常量 `0x100C9`｜`+0x1c` 时间戳｜`+0x28` 负载长度｜`+0x2c` 负载起。
- **魔数已由接收侧证实**：拆帧函数 `FUN_10008710` @ `0x10008710` 显式比对 `0xcdcd`、不符即报错。
  （与 MSVC 调试堆填充值同号，但本案有比对代码，可排除巧合。）
- **必须流式拆帧**：接收线程 `FUN_10009210` 把分块 `recv` 追加进 4096B 累加缓冲、再按 `+0x08` 定界
  ⇒ 一次 `recv` ≠ 一帧，单帧 ≤ 4096（负载 ≤ 4052）。
- **未证（不得当结论引用）**：`_MEL_PKT_COMN` 字段名（`get_struct_layout` 回 `size:1, fields:[]`
  ⇒ 仅前向声明）；负载是否为标准 MELSEC 3E（`search_strings("MELSEC")` 0 命中）。
  逐条证伪方法见附件 §5。
- 业务面（导出名直读）：报警 `GetAlmStatus/GetAlmNum/GetAlmNewMsg/GetAlmList`、
  工况 `GetEfctSpCond/GetEfctSpCondData`、加工轨迹 `RnwGetMachDepth` ⇒ 机床侧采集层，
  与 `Edm`（电火花加工）命名一致。

> 引用本节结论时必须带地址。本节内容若与新一次反编译结果冲突，**以新结果为准并回写本文件**。

## 6. 什么时候不要用它

- 纯 .NET 业务代码重构（走 A 轨，直接 ILSpy，不看本技能第 2 节以外的内容）。
- 恶意样本分析（用 `ctf-malware`，本技能不含 IOC/YARA 流程）。
- 只想了解协议概念（用 `protocol-reverse-engineering`；本技能第 5 节是本项目实测，别混引）。
