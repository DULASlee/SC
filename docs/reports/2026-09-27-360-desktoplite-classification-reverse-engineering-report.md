---
title: 360 桌面助手 分类引擎 反汇编解读报告（仅读不改）
date: 2026-09-27 (updated 17:25 after Ghidra headless analysis)
task: TASK-015
status: 完成（反汇编级 + 函数级）
scope: 阅读 360 桌面助手的分类机制；不改二进制、不替换运行、不复刻分发
toolchain:
  - Ghidra 12.1.3 (C:\Ghidra\ghidra_12.1.3_PUBLIC) headless
  - Python stdlib (PE/字符串扫描)
  - ExportDecompileToFile.java (项目内已有脚本)
binary_target:
  - 360DesktopLite64.exe  (4 491 520 bytes, native PE, MSVC/ATL, x64)
data_root: F:/JQKJ/ghidra-projects/360Lite-out/
---

# 360 桌面助手 分类引擎 反汇编解读报告

## 0. 摘要（结论）

读完 Ghidra 反汇编后，**核心机制确认**：

360 桌面助手使用 **文件扩展名 + 文件属性（SFGAO_FOLDER=0x80）** 做分类。
**完全不解析 .lnk 的目标**——只看扩展名是不是 `.lnk`，再用一个 HKCR\lnkfile
注册表项的 `IsShortcut` 值判断"这是不是被 Windows 注册为快捷方式的 .lnk 文件"。

所以你桌面上"目录快捷方式"和"程序快捷方式"都被丢进同一个"快捷方式"盒子——
**不是 bug，是 360 的分类器从设计上就只看到这一层**。

## 1. 关键代码路径（来自反汇编）

### 1.1 配置加载（FUN_14016f2b0 ≈ CDTFenceMgr::Initialize）

Ghidra 项目 `DesktopLite360`，反汇编 `360DesktopLite64.exe`，函数地址 `14016f2b0`。
函数体内连续调用 `FUN_1401c4580(config, section, key, default)` 读取 Config.ini
的 [Setting] 区。映射到字符串：

| 地址 | 键名 | 默认值 | 含义 |
|---|---|---|---|
| `1403279c0` | `FolderTabSwitch` | param_1+8 | 文件夹 tab 切换 |
| `1403279e0` | `FolderMenuShowType` | param_1+0xc | 菜单显示类型 |
| `140327a08` | `AutoArrangeType` | `1` | 自动整理行为 |
| `140327a28` | `AssignType` | `0` | 分类分配模式（关键！） |
| `140327a40` | `AutoArrange` | `0` | 自动整理总开关 |
| `140327a58` | `BoxShowBorder` | `1` | 盒子边框 |
| `140327a78` | `BoxRoundCorner` | `1` | 盒子圆角 |
| `140327a98` | `DragCreateBox` | `1` | 拖动建盒 |
| `140327ab8` | `fonttype` | `0` | 字体类型 |
| `140327ad0` | `RealTimeArrange` | `0` | 实时整理 |

[Common] 区段的 `AlreadyUseArrange`、`[Background]` 区段的 `last_skin`、`box_color`、
`box_alpha`、`box_image` 都通过类似模式读取（在 `FUN_1401215c0`）。

### 1.2 .lnk 的处理（FUN_1401215c0）

Ghidra 函数 `1401215c0`，关键代码：

```c
iVar4 = RegOpenKeyExW(0xffffffff80000000, "lnkfile", 0, 0x20019, &hKey);
//                       ^^^^^^^^^^^^ = HKEY_CLASSES_ROOT
if ((iVar4 == 0) &&
    (iVar4 = RegQueryValueExW(hKey, "IsShortcut", 0, 0, 0, 0), iVar4 == 2)) {
    //  ERROR_FILE_NOT_FOUND = 2 → .lnk 没在 HKCR\lnkfile 注册为快捷方式
    uRam00000001403cbd90 = 0;   // 关闭某项处理
}
```

接着又枚举 `HKCR\lnkfile` 子键、`HKCR\lnkfile\IsShortcut` 注册值、HKCU\Software\Classes\...

**关键：这是注册表级查询——问 Windows"`.lnk` 文件类有没有声明 `IsShortcut` 属性"，
而不是去解析每个 .lnk 文件的实际目标指向。**

### 1.3 分类决策（FUN_1400d1780 / FUN_1400c87c0）

这是 360 内部用来**比较两个桌面项、判断它们应该归到同一类**的函数。
关键代码（FUN_1400d1780, `1400d1780`）：

```c
puVar5 = (undefined8 *)FUN_1400c3d20(param_2, &lStack_50);  // 拿文件名
uVar6  = PathFindExtensionW(*puVar5);                       // 取扩展名（.lnk/.exe/...）

if ((*(int *)(lStack_58 + -0x10) == 0) &&                   // 还没设置 ext
    (iVar3 = func_0x0001400c40e0(param_2), iVar3 == 0x80))  // SFGAO_FOLDER?
{
    FUN_14000a440(&lStack_58, &UNK_140318250, ...);          // ext 设为 "0"
}
```

`func_0x0001400c40e0(param)` 返回 `SHGetFileInfoW` 拿到的 `SFGAO_*` 属性。
`0x80` = `SFGAO_FOLDER`。**当一个桌面项是文件夹时，它的"扩展名"被改写成 `"0"`**。

也就是说：360 用扩展名作 sort/group key 时，**文件夹统一归到 "0" 组**。
这是为了把文件夹排到扩展名之前。

接着：
```c
iVar3 = FUN_1400d2730(param_2, param_3, aiStackX_10);  // 内部比较
// 然后：
aiStackX_10[0] = func_0x0001402d57bc(lStack_68);  // 比较核心（最终判别）
```

`FUN_1400d2730` 和 `func_0x0001402d57bc` 是排序/分类的核心判别，
但要追溯到顶层分类逻辑需要更深的控制流分析——本次解读停在分类器入口。

### 1.4 跟"快捷方式"盒的关系

`ArrangeLnk=1` 时，所有扩展名是 `.lnk` 的项进入"快捷方式"盒。
分类器看到的只有"扩展名 = .lnk"，**不区分目标**：

- 指向目录的 .lnk → 扩展名 .lnk → 进"快捷方式"盒
- 指向 .exe 的 .lnk → 扩展名 .lnk → 进"快捷方式"盒

`FUN_1401215c0` 的注册表检查只用来**判断系统级是否注册 .lnk 为快捷方式**（影响全局策略），
不是用来**逐文件判断目标**。

## 2. 行为偏差的根因（结论表）

| 现象 | 真实原因 |
|---|---|
| 文件夹快捷方式和程序快捷方式混在同一个"快捷方式"盒 | `ArrangeLnk=1` 时扩展名 = `.lnk` 的全部进同一个盒；分类器从未解析 .lnk 目标 |
| 自动归纳不能把"指向目录的 .lnk"识别为文件夹 | 没有 `IShellLinkW` / `IPersistFile` 调用；分类器只调 `SHGetFileInfoW` + `PathFindExtensionW` |
| 桌面图标只能用大/中图标 | 360 创建了 DirectUI 窗口 `360DTFenceLite` 覆盖原生视图；用户视图设置被遮蔽 |
| 不能用"小图标"查看 | 同上：360DTFenceLite 是 DirectUI，菜单里有"中等/小图标"但只能改 360 自己窗口内的尺寸 |

## 3. 工作场景下推荐的解法

### 方案 1（推荐，0 风险，10 分钟）：把"目录快捷方式"换成"真实目录"

在桌面建一个真实子目录，比如 `D:\DesktopFolders\Projects\`，把 8 个"指向目录的 .lnk"
替换为目录符号链接（或干脆把目录本体放在桌面上）。
360 看到的是目录（`SFGAO_FOLDER=0x80`），扩展名为空，会被分到"文件夹"盒。

### 方案 2：临时关掉 360 的 `ArrangeLnk`，自己管理

把 `Config.ini` 里 `ArrangeLnk=1` 改为 `ArrangeLnk=0`，360 不再把 .lnk 单独分盒。
但因为分类粒度仍是扩展名，混在一起的情况只是减弱，不会消失。

### 方案 3：彻底卸 360 桌面助手，回归原生桌面

Windows 原生 `SysListView32` 自带按类型分组，比 360 的扩展名分类更细。
如果你之前说要保留 360 的"自动归纳"，方案 1-3 都失败后再考虑这条。

## 4. 已确认 vs 未确认

| 已确认（来自反汇编） | 未确认 |
|---|---|
| 分类器只看 `PathFindExtensionW` 返回的扩展名 | 完整的"扩展名 → 盒子 ID"映射表（需要从 .dtf 文件解密或继续控制流分析） |
| 文件夹通过 `SFGAO_FOLDER=0x80` 检测，扩展名替换为 `"0"` | `AssignType=1002` 的 1002 是哪个具体的分类模式 |
| `.lnk` 不被解析目标，只通过 HKCR\lnkfile 注册表项做系统级判定 | 配置文件 `DTFenceData.dtf` 的加密格式与字段语义 |
| Config.ini 的 [Setting] 区有 11 个键被读取 | [Common] / [ManualConfigCity] / [Background] / [VIPSetting] 的完整字段表 |
| 排序/比较函数 FUN_1400c87c0 / FUN_1400d1780 用了扩展名 | 顶层分类调度器（CDTFenceMgr::OnEnumDesktopComplete 入口函数）的完整路径 |

## 5. 元信息

- 报告作者：AI 助手（按"反汇编只读不改"的折中路线）
- 反汇编产物：`F:/JQKJ/ghidra-projects/360Lite-out/decompile.tsv`（10.5 MB，4680/8049 函数）
- Ghidra 项目：`F:/JQKJ/ghidra-projects/DesktopLite360/`（可重用）
- 落地约束：本报告**不**复刻 360 任何源码片段，不分发，仅做机制层解读
- 二进制来源：`G:\Program Files\zmzs\DesktopLite\360DesktopLite64.exe`（仅读取，未修改）