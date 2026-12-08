# ghidra-mcp 实操手册（本机已验证）

> 端点/参数全部来自 2026-12-08 实测（GhidraMCP 7.1.0 + Ghidra 12.2 + JDK 25.0.5.1 +
> bridge 1.30.0）。权威来源登记在 `docs/ai-workspace/mcp/README.md`；本文件只写"怎么用"。

## 1. 启动与自检

```powershell
# 常驻启动（必须脱离会话跟踪，否则 10 分钟被杀）
Start-Process powershell.exe -ArgumentList @(
  '-NoProfile','-ExecutionPolicy','Bypass',
  '-File','F:\JQKJ\.tools\bin\ghidra-mcp-headless.ps1') -WindowStyle Hidden `
  -RedirectStandardOutput  "$env:TEMP\ghidra_mcp_server.log" `
  -RedirectStandardError   "$env:TEMP\ghidra_mcp_server.err.log"
```

自检（三项全绿才开始干活）：

| 检查 | 命令 | 通过标准 |
|---|---|---|
| 服务起来了 | `GET http://127.0.0.1:8089/check_connection` | `{"status":"ok","server_kind":"headless"}` |
| 版本对 | `GET http://127.0.0.1:8089/mcp/health` | `version.ghidra_version=12.2`、`java_version=25.0.5.1`、`endpoint_count=201` |
| 工具注册 | Qoder 侧连接器状态 / bridge `list_tool_groups` | 默认 77 个工具 |

**`endpoint_count=201` 是"服务真起来"的硬证据**——README 宣传 216/220 是含 GUI 插件全量，
headless 少若干。别拿 README 数字当基线。

## 2. 工具组按需加载

默认已载组：`program`(34) + `function`(23) + `listing`(13) + 7 个控制工具 = 77。

| 需要 | 加载 | 增量 |
|---|---|---|
| 交叉引用 / 调用图 | `load_tool_group(group="xref")` | +8 |
| 结构体 / 类型系统 | `load_tool_group(group="datatype")` | +33 |
| 完整性分析 / 字节模式 / P-Code | `load_tool_group(group="analysis")` | +21 |
| 反分析识别 | `load_tool_group(group="malware")` | +5 |
| 文档化 / 跨二进制比对 | `load_tool_group(group="documentation")` | +11 |

全量 17 组 / 200 工具。**禁止**为省事开 `--no-lazy`。

## 3. 端点速查（实测过的）

```
POST /create_project   {parentDir, name}                 # parentDir 不能含点开头目录名
POST /import_file      {file_path, project_folder,       # auto_analyze 默认 true
                        language, compiler_spec, auto_analyze}
GET  /mcp/schema                                           # 全端点参数定义（先读再调）
GET  /list_open_programs
GET  /get_function_count
GET  /find_functions     ?name_pattern=&limit=&is_thunk=&regex=
GET  /force_decompile    ?function=<addr|name>&variant=
GET  /list_program_items ?kind=<exports|imports|classes|methods|namespaces|
                                  data_items|segments|equates|external_locations>
                                                        # 注意是复数：kind=exports，写 export 会报错
GET  /get_struct_layout  ?struct_name=                    # 参数名不是 name
GET  /get_xrefs_to       ?address=                        # 需 xref 组
GET  /search_strings     ?search_term=&min_length=&encoding=
POST /rename_function    {old_name, new_name, strict_mode}  # 有内置命名质量门禁
POST /save_program       {program}
```

MCP 侧同名工具走 `mcp__ghidra-mcp__*`，参数一致。

## 4. 常见失败 → 真原因

| 现象 | 真原因 | 处置 |
|---|---|---|
| `{"error":"Failed to create project"}` | 路径含 `.` 开头目录名（HTTP 体不给原因） | 翻 `ghidra_mcp_server.log`；换无点路径 |
| 工具在、调用报连接失败 | Java 服务没起（bridge 独立进程） | 先 `/mcp/health` |
| 分析到一半服务没了 | 后台任务超时被回收 | 用 `Start-Process` 脱离启动 |
| `Unknown kind: export` | kind 必须是复数 | `exports` |
| `params must have required property 'struct_name'` | 参数名按 schema，不是猜 | 读 `/mcp/schema` |
| 类加载不到 / `ClassNotFoundException` | JVM 参数被 shell 拆坏 | 参数进数组 + `@` 展开 |
| robocopy 报 `Invalid Parameter #3 : E:/` | Git Bash 把 `/E` 路径化改写 | `MSYS2_ARG_CONV_EXCL='*' robocopy ...` |
| PowerShell 报 `Missing expression after ','` | 内联命令里的 `$false` 被 Bash 吞掉 | 写成 `.ps1` 脚本文件再执行 |
| `Script execution disabled` | 有意默认关闭 | 别开；改走 `analyzeHeadless.bat` |

## 5. 工程与产物落盘

- Ghidra 工程：%LOCALAPPDATA%\Temp\ 或另一处无点目录；**不要**写进仓库（体积大、含绝对路径）。
- 反编译产物：需要的函数逐个 `force_decompile` 存进
  `docs/testing/red/TASK-XXX/` 或报告附录；**不要**整库导出（`decompile_tree_*` 会产数百文件，
  本项目单目标一般只需 10–40 个关键函数）。
- 结束前 `save_program` + `close_program(save=true)`，避免下次会话拿到脏状态。
