# DHH04 / MknEdmRm1201.dll —— CRmTcp 帧格式取证

> 对象：`DHH04\MknEdmRm1201.dll`（x86 PE，镜像基址 `0x10000000`，Ghidra 12.2 全量自动分析，
> 595 函数 / 498 导出）。本文只写**从反编译码直接读到的**内容，每条带函数地址；
> 推断一律单列在 §5「未证项」，并给出证伪方法。
> 取证日期：2026-12-08。取证的调用序列见 §6。

## 0. 一句话结论

**这不是标准 MELSEC 3E 报文头，是厂商自定义的 TCP 帧**：44 字节定长头 + 变长负载，
头前 2 字节魔数 `0xCD 0xCD`，整帧长度写在 +0x08，请求与响应**用同一套偏移**，
靠 +0x04 的事件 ID 做请求-响应配对。发包路径最终是裸 `send()`，收包路径必须做流式拆帧。

对采集器重写的意义：**帧层可以照本文直接实现**；负载语义（+0x2c 之后是什么）还缺真机流量佐证。

## 1. 请求帧布局（全部有地址证据）

| 偏移 | 宽度 | 取值/含义 | 证据 |
|---|---|---|---|
| `+0x00` | WORD | 魔数 `0xCD CD`（写成 `*(ushort*)buf = 0xcdcd`） | `CRmTcp::SendMelNet` @ `0x10009400`；接收侧强制校验见 §3 |
| `+0x04` | DWORD | 事件 ID / 请求-响应关联键 | `SendMelNet` 由 `CMelMemPool::SetEvent(pool=this+0x45c, &handle, &flag, p2, p3)` 取得后写入；接收侧 `FUN_10009210` 读 `frame+4` 回查句柄 |
| `+0x08` | DWORD | **整帧长度** = `+(0x28)` 的值 + `0x2c` | `SendMelNet`：`*(buf+8) = *(buf+0x28) + 0x2c`；接收侧 `FUN_10008710` 读 `+8` 作为定界长度 |
| `+0x0c` | DWORD | 常量 `0x100C9` | `SendMelNet` 无条件写入 |
| `+0x1c` | DWORD | `GetTickCount()` 时间戳（**仅当 `SendMelNet` 第 4 参 ≠ 0**，写前先 `Sleep(5)`） | `SendMelNet` |
| `+0x28` | DWORD | 负载长度 | `SendMelNet` 用它算总长；接收侧 `if (*(int*)(frame+0x28) != 0) CMelMemPool::RemoveData(...)` |
| `+0x2c` | 变长 | 负载 | `CRmTcp::MelMakePacket` @ `0x100096b0`：先拷 **11 个 DWORD = 44 字节**公共头，再从 `+0x2c` 追加负载 |

`MelMakePacket` 签名：`ulong __thiscall(CRmTcp *this, uchar *out, _MEL_PKT_COMN *comn, void *payload, ulong *len)`。

注意 `0x2c` 与「11 DWORD」严格相等——包头大小和负载起始偏移自洽，这条是本帧格式最硬的内在证据。

**别把 `MelMakePacket` 里的 `len>>2` / `len&3` 当成两个长度字段**：那是
"按字拷 + 按字节补尾巴"的对齐安全拷贝循环，`FUN_100086b0` 里有一模一样的写法。

## 2. 发包链（自顶向下）

```
CMelLt::RecvDataNet @0x10002910        ← 业务入口（名字有误导，实为"发请求并等回应"）
  └─ CRmTcp::MelMakePacket @0x100096b0  ← 组帧：44B 头 + 负载
  └─ CRmTcp::SendMelNet    @0x10009400  ← 填魔数/事件ID/总长/常量/时间戳，然后发+等
       ├─ CRmTcp::SendPkt  @0x10009650  ← 裸 send() 部分发送循环
       └─ WaitForSingleObject(handle, GetTimeOut(this))
```

`SendPkt` @ `0x10009650` 的全部实质：`send(*(SOCKET*)(this+0x438), buf, len, 0)`，
`-1` 返回 `0xFFFFFFFD`(-3)，否则按已写字节数推进直到发完，成功返回 0。
**没有任何再封装**——缓冲区里是什么，线上就是什么。

`SendMelNet` 的等待与重试：
- 超时返回 `0xFFFFFBFF`(-1025)，同时 `this+0x458` 计数自增；
- 计数 **> 3** 触发虚表 `+0x18` 分支（重连路径）；
- 出口统一 `CMelMemPool::ClrEvId(...)` 释放关联键；
- 发送侧有临界区 `this+0x408`，即**单 socket 上请求串行化**。

`RecvDataNet` 里可见一个极简请求的常量样例：头字段被赋 `0x20 / 0 / 9 / 0`、负载长度 `0`，
且 `SendMelNet` 第 4 参传 `0` → **该路径不打时间戳**。成功时返回 `*(ulong*)param_1`，
即**响应缓冲区第一个 DWORD 是状态/返回值**。

## 3. 收包线程与拆帧状态机

`CRmTcp::CreateRecvTh` @ `0x10009130` 起一个线程（`CreateThread(FUN_10009210, ctx)`），
ctx 是 6 个 DWORD：socket、内存池 `this+0x45c`、HWND、消息号、wParam、lParam；
用 `CreateEventA` + `WaitForSingleObject(..., INFINITE)` 等线程就绪信号。

`FUN_10009210` @ `0x10009210` 的循环，等价于：

```python
chunk = bytearray(0x400)   # 每次 recv 的暂存
acc   = bytearray(0x1000)  # 累加缓冲（FUN_100086b0 追加，上限 4096）
frame = bytearray(0x1000)  # 解出的整帧（FUN_10008740 拷出）
while True:
    n = recv(sock, chunk, 0x400, 0)
    if n <= 0:                                   # 断链
        free(chunk); free(frame)
        if hwnd: PostMessageA(hwnd, msg, wParam, lParam)   # 通知所有者
        pool.ResetSrchExitTh()
        while (ev, h) := pool.GetSrchExitTh(): SetEvent(h) # 唤醒全部等待者
        return
    if append(acc, chunk[:n]) == -2: Sleep(0)     # 溢出保护：累加会超 4096
    while True:
        L = next_frame_len(acc)                   # FUN_10008710
        if L in (0, -3): break                    # 无数据 / 帧不完整 → 继续 recv
        if L == -1 or L < 0: fr_error(acc); break # 魔数不符 → 视为流错位
        extract(acc, frame, L)                    # FUN_10008740
        ev_id = u32(frame, 4)                     # ← 与请求 +0x04 对称
        if u32(frame, 0x28) != 0: pool.RemoveData(ev_id, frame)
        SetEvent(pool.GetHandle(ev_id))           # 唤醒对应的 SendMelNet
```

`FUN_10008710` @ `0x10008710` 全文只有三件事，**这就是帧定界的权威定义**：

```c
if (len_buffered == 0)            return 0;         // 无数据
if (*(short*)buf != (short)0xcdcd) return 0xffffffff; // 魔数不符 → -1
total = *(uint*)(buf + 8);                          // (short*)buf + 4 == buf+8
if (len_buffered < total)         return 0xfffffffd; // 不全 → -3
return total;
```

于是两条重要工程结论：
1. **`0xCD CD` 是真魔数，不是调试堆填充**（接收侧显式比对，不符即报错）。
   注意它同时也是 MSVC 调试堆的未初始化填充值，容易误判为残留——本案有比对代码，可排除。
2. **魔数不符按"流错位"处理，不是跳一字节重找**。重写时若照搬，一次错位就整条连接作废；
   建议改成扫描重同步，但要在报告里标明这是与原实现的**有意偏差**。

## 4. 硬约束（重写必须遵守）

| 约束 | 值 | 出处 |
|---|---|---|
| 单帧上限 | 4096 字节 → 负载 ≤ 4052 | `FUN_100086b0` 的 `0x1000` 上限、`operator_new(0x1000)` |
| recv 块大小 | 1024 字节 | `recv(..., 0x400, 0)` |
| 必须流式拆帧 | 一次 recv ≠ 一帧 | §3 累加缓冲模型 |
| 请求-响应配对 | 事件 ID @ `+0x04`，单 socket 串行发 | `SetEvent`/`GetHandle` + 临界区 `this+0x408` |
| 重连触发 | 超时累计 > 3 次 | `this+0x458` |
| 断链通知 | 向所有者窗口 `PostMessageA` | `FUN_10009210` 的 `recv<=0` 分支 |
| 时间戳 | 打戳前 `Sleep(5)` | `SendMelNet` |

## 5. 未证项与证伪方法（不得当结论用）

| # | 未证内容 | 现状证据 | 怎么证 |
|---|---|---|---|
| 1 | `_MEL_PKT_COMN` 各字段**名称与语义** | `get_struct_layout("_MEL_PKT_COMN")` 返回 `size:1, fields:[]` → 仅前向声明，无定义 | 遍历 `MelMakePacket` 的 **102 个 xref**（`get_xrefs_to 0x100096b0`），逐点反编译统计每个偏移写入的是常量还是变量；常量集合即可反推字段用途 |
| 2 | `+0x0c = 0x100C9` 的含义 | 只有无条件写入，无消费侧证据 | 在接收侧/上层找读 `+0xc` 的位置；或抓真机流量看该 4 字节是否恒定 |
| 3 | `+0x2c` 之后是否为标准 MELSEC 3E 二进制头 | `search_strings("MELSEC")` → 0 命中；无 3E 特征串 | 抓一次真机报文，比对 `+0x2c` 起 9 字节（副命令/数据长度/串行号/网络号/PLC站号/IO号/站号）；或用 `GetAlmStatus` 的 4 字节负载做已知报警码对照 |
| 4 | 响应 `+0x28` 到底是"负载长度"还是"有数据标志" | 发送侧明确是长度；接收侧只做 `!= 0` 判断 | 找一个负载已知的调用点（如报警读取），看响应 `+0x28` 是否等于实际字节数 |
| 5 | `FUN_10008740` 是否做去头/搬移消费 | 只见调用，未见内部实现 | `force_decompile("10008740")` + `100087a0`，确认消费指针推进与错误恢复 |
| 6 | 混淆/加壳 | 无 | `anti-reversing-techniques` 的识别链（本 DLL 导出 498 个、修饰名完整，基本可排除托管混淆与加壳） |

## 6. 复现取证的调用序列

```
open_program / import_file     → MknEdmRm1201.dll（工程放无点路径，见 playbook 陷阱 1）
find_functions name_pattern    → SendPkt / Recv / SendMelNet / MelMakePacket
force_decompile 10009400       → SendMelNet（魔数、事件ID、总长、常量、时间戳、超时重试）
force_decompile 10009650       → SendPkt（裸 send 循环）
force_decompile 100096b0       → MelMakePacket（44B 头 + 负载拼接）
force_decompile 10002910       → RecvDataNet（业务侧组帧样例与返回码）
force_decompile 10009130/210   → 接收线程（累加缓冲、按 +4 配对、SetEvent 唤醒）
force_decompile 100086b0/710   → 追加器与帧定界（0xcdcd 校验、+8 定长）
get_struct_layout _MEL_PKT_COMN → 证明字段名未证（size:1 fields:[]）
```
