# DP100 固件升级协议逆向与抓包

> 来源：`ATK-DP100.exe` v1.0.10.0（.NET Framework 4.0，PE32+ x64）的 CLR 元数据 +
> 官方固件 `DP100_V1.2/1.3/1.4.atk` 二进制交叉验证。
> 方法：dnfile 解析 TypeDef/Field/Constant 表，dncil 反编译 IL。
> 相关文档：[常规控制协议](protocol.md)、[固件升级指南](firmware-upgrade.md)。

## 目录

- [1. 结论摘要](#1-结论摘要)
- [2. 逆向对象与加壳限制](#2-逆向对象与加壳限制)
- [3. 升级命令码](#3-升级命令码)
- [4. 通用帧结构](#4-通用帧结构)
- [5. 升级数据结构](#5-升级数据结构)
- [6. ATK 固件文件格式](#6-atk-固件文件格式)
- [7. 升级流程还原](#7-升级流程还原)
- [8. 状态码](#8-状态码)
- [9. 加密与校验](#9-加密与校验)
- [10. 抓包方法与工具](#10-抓包方法与工具)
- [11. 未解决项与下一步](#11-未解决项与下一步)

---

## 1. 结论摘要

> **2026-12-05 更新：已完成一次真实升级抓包（usbmon 内核层，deepin-wine 运行官方上位机）**，
> 下文第 7/9/11 节的静态推测已被实测修正。**先看本节「实测确认」表**，
> 完整数据见工作区 `DP100-升级协议实测报告.md`。

### 1.1 实测确认（以此为准）

| 项目 | 实测结果 |
|---|---|
| 真实命令顺序 | **`0x15 → 0x11 → 0x12 → 0x13 ×1073 → 0x14`**（`0x15` 是第一步，先进 BOOT） |
| 帧格式 | 复用常规 `[0xFB/0xFA, func, seq, dlen, data…, CRC16-LE]` |
| `0x11` 数据区 | `.atk` 文件**前 32 字节头原样下发** |
| `0x13` 数据 | `.atk` 主体按 **58 字节/包**切片，共 1073 包 / 62184 字节，**明文**（XOR 恒 0） |
| `0x12` / `0x14` | 均为 `dlen=0` 空帧，无 `CMDFileStart` 元数据 |
| `0x13` 帧内 | 仅 `seq(1B) + 裸数据`，无 `Package_Size/CheckSum/Packet_Num` |
| 传输层加密 | **无**；AES/License/SN 校验在本次升级中未出现 |
| ACK | 统一 `fa <func> <seq> 01 01 <crc>`，`data=0x01` 成功；每包一问一答 |
| BOOT 模式 VID/PID | **不变**（`2E3C:AF01`），USB 地址 `005 → 006 → 007` |
| CRC | 常规 CRC16（`0xA001`/`0xFFFF`），所有完整帧校验通过 |

**修正要点**：静态推测把 `0x15` 当成"传输结束后触发写入"，实测是**第一步触发进 BootLoader**；
静态推测的 AES 加密、SN/License 校验、复杂分包元数据，实测**均不存在**。
命令码 `0x11`~`0x15`、`.atk` 32 字节头格式、帧结构、CRC 算法 —— 静态逆向全部正确，
错的只是"如何组合使用"（方法体被加壳抽空导致）。

### 1.2 静态逆向阶段状态（历史记录）

| 项目 | 状态 |
|---|---|
| 升级命令码 `0x11`~`0x15` | ✅ 已从枚举常量确认 |
| 通用帧结构 | ✅ 与常规协议一致（已实机验证 `0x10/0x30/0x35/0x40`） |
| 升级阶段数据结构（字段定义） | ✅ 已从 CLR 元数据提取 |
| `.atk` 固件头 32 字节格式 | ✅ 三份固件交叉验证通过 |
| 具体分包逻辑、加密算法、CRC | ✅ 已由真实抓包补齐（见 1.1） |
| Linux 侧抓包条件 | ✅ LD_PRELOAD 与 usbmon 两种方案均已实机验证 |

**关键判断**：上位机代码经过 .NET 加壳（方法体被替换为 `nop + ldnull + ret`，真实逻辑在 `.cctor` 调用运行时解密）。
静态分析只能拿到**元数据**（命令码、字段名、类型、常量），拿不到**实现细节**。
补齐加密/分包/校验的唯一可靠路径是抓一次真实升级流量，见 [第 10 节](#10-抓包方法与工具)。

## 2. 逆向对象与加壳限制

- 程序集：`ATK-DP100.exe`，151 个 TypeDef、3806 个 MethodDef。
- 上位机复用 **ATK_P400** 系列代码（类名前缀 `ATK_P400.*`），DP100 与 P400 共用 HID 协议栈。
- 加壳迹象：大量方法名为随机串（如 `UfwFcwSw1p7Rmoemsf`）；关键方法 `UpdateFW.UpdateFw`、
  `IntoBootloader`、`GetOrSetParameter.SetFwInfo/SetStartSendFW/SetSendData/SetSendDataEnd/SetBoot`、
  `ATKFile.GetDataOfSeq`、`ManageProtocal.ConvertFrameEntityToBytes` 的 IL 全被替换成
  `nop / ldnull / unbox.any / ret`，`.cctor` 中调用形如 `CcHZl53jD` 的运行时还原函数。
- 但 **CLR 元数据未加密**：TypeDef、Field、Constant、枚举值完整可读，这是全部静态成果的来源。

## 3. 升级命令码

来自 `FunctionType` 枚举的 `Constant` 表（类型 `0x05` = u1）：

| 常量 | 值 | 方向 | 说明 | 常规协议中 |
|---|---|---|---|---|
| `FRAME_DEVICE_INFO` | `0x10` | 读 | 设备信息 | ✅ 已实现 |
| **`FRAME_FIRM_INFO`** | **`0x11`** | 写 | 下发固件信息（FirmInfo） | 🆕 升级专用 |
| **`FRAME_START_TRANS`** | **`0x12`** | 写 | 开始传输（CMDFileStart） | 🆕 |
| **`FRAME_DATA_TRANS`** | **`0x13`** | 写 | 数据包传输（CMDFIlePackInfo + 数据） | 🆕 |
| **`FRAME_END_TRANS`** | **`0x14`** | 写 | 传输结束 | 🆕 |
| **`FRAME_DEV_UPGRADE`** | **`0x15`** | 写 | 触发设备升级 / 跳转 | 🆕 |
| `FRAME_BASIC_INFO` | `0x30` | 读 | 遥测（VIN/VOUT/IOUT…） | ✅ 已实现 |
| `FRAME_BASIC_SET` | `0x35` | 双向 | 设定 / 预设 / 输出开关 | ✅ 已实现 |
| `FRAME_SYSTEM_INFO` | `0x40` | 读 | 系统参数 | ✅ 已实现 |
| `FRAME_SYSTEM_SET` | `0x45` | 写 | 系统参数设置 | 已识别 |
| `FRAME_SCAN_OUT` | `0x50` | 双向 | 扫描输出 | 已识别 |
| `FRAME_SERIAL_OUT` | `0x55` | 双向 | 串行输出 | 已识别 |
| `FRAM_DISCONNECT` | `0x80` | 双向 | 断开 | 已识别 |
| `NONE` | `0xFF` | — | 空 | 保留 |

> 交叉印证：已实机验证的 `0x10`、`0x30`、`0x35`、`0x40` 与枚举值完全一致，
> 说明这份枚举就是设备真实功能码表，`0x11`~`0x15` 可信度很高。

对应 .NET 侧封装方法（`ATK_P400.USBHID.USBOperat.GetOrSetParameter`）：
`SetFwInfo` → `0x11`、`SetStartSendFW` → `0x12`、`SetSendData` → `0x13`、
`SetSendDataEnd` → `0x14`、`SetBoot` → `0x15`（推测，方法体被抽空）。

## 4. 通用帧结构

`ATK_P400.USBHID.FrameEntity` 字段定义：

| 字段 | 类型 | 说明 |
|---|---|---|
| `deviceAddr` | u1 | 设备地址（请求 `0xFB`，响应 `0xFA`） |
| `functionType` | FunctionType | 功能码（见第 3 节） |
| `sequence` | u1 | 序号 |
| `dataLenght` | u1 | 数据长度 |
| `data` | u1[] | 数据区 |
| `check` | u2 | CRC16（低字节在前） |

与 [常规控制协议](protocol.md) 中已实机验证的
`[0xFB, func, seq, dataLen, data..., CRC16-LE]` 完全一致——**升级复用同一帧格式**，
只是功能码换成 `0x11`~`0x15`、数据区换成第 5 节的结构。

## 5. 升级数据结构

> ⚠️ 本节为 **CLR 元数据静态提取**（字段名/类型），实测发现部分字段并未出现在真实帧中。
> 真实帧布局见 [7.2 节](#72-真实流程2026-12-05-实机抓包确认)：`0x11` 直接下发 `.atk` 头，
> `0x12/0x14` 空帧，`0x13` 仅 `seq + 裸数据`。其中 `FirmInfo.dataLen` 实际是**分包大小 58**。

### 5.1 FirmInfo（固件信息，`0x11` 的数据区）

| 字段 | 类型 | 说明 |
|---|---|---|
| `dev_type` | u1[] | 设备型号（`ATK-DP100`） |
| `dataLen` | u1 | 数据长度 |
| `encrypt_pos` | u1 | 加密位置/偏移 |
| `hdw_ver` | u2 | 硬件版本 |
| `app_ver` | u2 | APP 版本 |
| `bin_crc16` | u2 | 固件二进制 CRC16 |
| `bin_size` | u4 | 固件二进制大小 |
| `year` / `month` / `day` | u2 / u1 / u1 | 固件日期 |

### 5.2 CMDFileStart（开始传输，`0x12`）

| 字段 | 类型 |
|---|---|
| `NA` | u1[] |
| `FileSize` | i4 |
| `FileName` | u1[] |

### 5.3 CMDFIlePackInfo（数据包信息，`0x13`）

| 字段 | 类型 | 说明 |
|---|---|---|
| `NA` | u1[] | 保留 |
| `Package_Size` | u4 | 本包大小 |
| `Package_CheckSum` | u4 | 本包校验和 |
| `Packet_Num` | u4 | 包序号 |

### 5.4 其他 CMD 结构

| 类型 | 字段 |
|---|---|
| `CMDFwVer` | `NA`(u1), `fwVer`(u1[]), `hardVer`(u1) |
| `CMDDeviceInBootLoader` | `Enable`(u1) — 切换进 BootLoader |
| `CMDDeviceConfigMode` | `Enable`(u1) |
| `CMDEncryptDecode` | `frameSize`(i4), `encriptionConst`(i4), `encriptionByteLoc`(u1), `encriptionData`(u1) |
| `CMDLienceData` | `licenceData`(u1[]), `crc`(u4) |
| `CMDPasswordModel` | `PassWorkModel`(u1), `NA`(u1), `PassWord`(u1[]) |
| `CMDProductSN` / `CMDEnterRadonSeriesNumber` | SN / 随机数（授权校验） |

### 5.5 辅助类

- `ATK_P400.ATKFile`：`firmInfo`(FirmInfo)、`filebuffer`、`fwData`、`GetDataOfSeq()`（按序取分包数据）。
- `ATK_P400.USBHID.ManageProtocal`：`sendEntity` / `activeFrame` / `devFrame` / `isActiveFrame`，
  `ConvertFrameEntityToBytes()` / `ConvertByteToFrameEntity()`（帧序列化，方法体被抽空）。
- `ATK_P400.ATKUtils.CRC32`、`AESCryptUtils`、`MD5Utils` — 校验与加密工具。

## 6. ATK 固件文件格式

三份官方固件头部 32 字节按 `FirmInfo` 字段解析，**全部交叉吻合**：

| 偏移 | 长度 | 字段 | V1.2 | V1.3 | V1.4 |
|---|---|---|---|---|---|
| 0 | 16 | `dev_type` | `ATK-DP100` | 同 | 同 |
| 16 | 1 | `dataLen` | `0x3A` | `0x3A` | `0x3A` |
| 17 | 1 | `encrypt_pos` | `0x1C` | `0x21` | `0x18` |
| 18 | 2 | `hdw_ver` | 11 | 12 | 12 |
| 20 | 2 | `app_ver` | **12** | **13** | **14** |
| 22 | 2 | `bin_crc16` | `0x804A` | `0xDB2E` | `0x92B7` |
| 24 | 4 | `bin_size` | 60528 | 62096 | 62184 |
| 28 | 2 | `year` | 2022 | 2023 | 2023 |
| 30 | 1 | `month` | 12 | 8 | 10 |
| 31 | 1 | `day` | 8 | 8 | 20 |

**验证依据：**

- `app_ver` = 12/13/14，与文件名 V1.2/1.3/1.4 一一对应；
- `bin_size` = 文件总长 − 32（60560−32=60528、62128−32=62096、62216−32=62184），**三份全部精确相等**；
- 32 字节之后即固件二进制主体（`fwData`），按 `CMDFIlePackInfo.Package_Size` 分包传输。

> ⚠️ `bin_crc16` **不是**常规协议用的 CRC16（poly `0xA001`/init `0xFFFF`）。
> 已排除：Modbus CRC16 各 init/poly/refin 变体、CRC32 低 16 位、简单累加和；
> 且 `CMDEncryptDecode` 提示固件数据经过加密，CRC 可能算在加密前或另有算法。需抓真实升级流量确认。

## 7. 升级流程还原

> ⚠️ 以下 7.1 为**静态推测（已被实测推翻）**，保留作对照；**真实流程以 7.2 为准**。

### 7.1 静态推测（错误，历史记录）

```text
0x10 读版本 → 0x11 FirmInfo → 0x12 Start → 0x13 ×N → 0x14 End → 0x15 触发进 BOOT
```
（把 `0x15` 放在最后、认为 `0x12/0x13` 带 FileSize/PackInfo 元数据 —— 实测均不成立）

### 7.2 真实流程（2026-12-05 实机抓包确认）

```text
USB dev=005 (APP 模式，正常轮询 0x10/0x30/0x35)
   │
   ├─ 0x15 DEV_UPGRADE   fb 15 00 00 20 c4       ← 第一步：触发进 BootLoader
   │   └─ ACK            fa 15 00 01 01 38 48
   ╞══ 设备重新枚举 dev 005 → 006 (BOOT 模式) ═══
   ├─ 0x10 DEV_INFO      读取 BOOT 设备信息
   ├─ 0x11 FIRM_INFO     data = .atk 前 32 字节头
   │   └─ ACK            fa 11 00 01 01 39 78
   ├─ 0x12 START_TRANS   fb 12 00 00 91 05（空帧）
   │   └─ ACK            fa 12 00 01 01 39 3c
   ├─ 0x13 DATA_TRANS × 1073 包（每包一问一答）
   │     fb 13 <seq> 3a <58B 数据> <crc>  →  fa 13 <seq> 01 01 <crc>
   │     seq 0..255 循环 4 轮 + 49，末包 seq=48 / dlen=8，累计 62184 字节
   ├─ 0x14 END_TRANS     fb 14 00 00 71 04（空帧）
   │   └─ ACK            fa 14 00 01 01 39 b4
   ╞══ 设备重新枚举 dev 006 → 007 (回到 APP) ═══
USB dev=007 (APP V1.4，恢复 0x30 遥测，输出关)
```

**各帧精确格式：**

| 命令 | 请求 | 响应 | 说明 |
|---|---|---|---|
| `0x15` | `fb 15 00 00 20 c4` | `fa 15 00 01 01 38 48` | APP 模式下发，`dlen=0` |
| `0x11` | `fb 11 00 20 <32B> <crc>` | `fa 11 00 01 01 39 78` | 32 字节 = `.atk` 头原样 |
| `0x12` | `fb 12 00 00 91 05` | `fa 12 00 01 01 39 3c` | 空帧 |
| `0x13` | `fb 13 <seq> <dlen> <data> <crc>` | `fa 13 <seq> 01 01 <crc>` | `dlen=58`（末包 8），`seq` 单字节循环 |
| `0x14` | `fb 14 00 00 71 04` | `fa 14 00 01 01 39 b4` | 空帧 |

`.atk` 头字段（实测校正）：`dataLen=0x3A` 是**分包大小 58**（不是信息长度）；
`bin_size=62184` = `58×1072 + 8` 恰好等于 1073 包总字节；`encrypt_pos` 本固件未启用。

**BOOT 模式救砖**（手册 5.3.2 注②，与 `CMDDeviceInBootLoader.Enable` 呼应）：
拔 Type-C 与 A 口线 → 按住左键 → 插 A 口线 → 松手 → 设备强制进入 BOOT → 上位机重刷。

## 8. 状态码

`ApplicationStatus` 枚举（部分）：

| 常量 | 值 | 含义 |
|---|---|---|
| `CMD_STATUS_OK` | `0x0000` | 成功 |
| `CMD_STATUS_TIMEOUT` | `0x0001` | 超时 |
| `CMD_STATUS_TASKRUN` | `0x0002` | 任务运行中 |
| `CMD_SEND_ERROR` / `CMD_STAUS_ERROR` | `0x0003/4` | 发送/状态错误 |
| `CMD_STATUS_CANCEL` | `0x0010` | 取消 |
| `CMD_SENDFILE_*` | `0x0020`~`0x0028` | 文件地址/重叠/加载错误 |
| `CMD_SENDFILE_NONE` | `0x0030` | 无文件 |
| `CMD_FILE_SUFFIX_ERROR` | `0x0031` | 文件后缀错误 |
| `CMD_SN_NULL` | `0x0038` | SN 为空 |
| `CMD_PARAMETER_ERROR` | `0x0040` | 参数错误 |
| `CMD_DEV_CLOSE` / `CMD_DEV_NONE` | `0x0100/0101` | 设备关闭/未找到 |
| `CMD_DEV_BootLoader` | `0x0102` | 设备处于 BootLoader |
| `CMD_DEV_APP` | `0x0103` | 设备处于 APP |
| `CMD_DEV_INITBOOLTLADER_ERR` | `0x0104` | 初始化 BootLoader 失败 |
| `CMD_SW_GETFWDATA_NET_ERR` | `0x0200` | 在线获取固件失败 |
| `CMD_ERROR_UNKNOW` | `0x1000` | 未知错误 |

`DevType` 枚举：`P400=0`、`P400L=1`、`MINIPRO=2`、`P100=3`。

## 9. 加密与校验

### 9.1 实测结论：升级通道为明文

**抓包否定**了静态推测的加密机制：

```text
抓包 0x13 首包数据  9d 25 7d 5d fa 0e 7d 75 10 11 7d 75 …
.atk 文件 [32:]     9d 25 7d 5d fa 0e 7d 75 10 11 7d 75 …
逐字节 XOR          00 … 00 （全 0）
```

- 前 3 包 / 174 字节逐字节一致，XOR 恒为 0 → **固件数据明文传输**，无 AES、无字节混淆。
  这些字节看似随机只是因为 `.atk` 主体本就是编译后的 ARM 二进制。
- 本次升级**未出现** SN / License / 随机数 / 密码相关帧。
- `CMDFIlePackInfo.Package_CheckSum` 未出现在 `0x13` 帧内 —— 每包仅 `seq + 裸数据`。
- `encrypt_pos`（V1.2/1.3/1.4 = `0x1C/0x21/0x18`）本次未观察到任何变换效果；
  加密类可能服务于其他型号（P400 系列）或授权功能。

### 9.2 已确认的校验

- **帧 CRC16**：poly `0xA001` / init `0xFFFF`（Modbus 变体），低字节在前。
  所有可见完整帧（常规 `0x10/0x30/0x35/0x40` + 升级控制帧）校验 100% 通过。
  例 `fb 15 00 00` → CRC `0xC420` → 字节 `20 c4`。
- **ACK**：`fa <func> <seq> 01 01 <crc>`，`data=0x01` 成功；每个 `0x13` 包都有 ACK，
  上位机按「发一包等一 ACK」串行传输。
- **`bin_crc16`**（`0x92B7`）：`.atk` 头里随 `0x11` 下发的固件完整性校验，由设备端验证，
  与帧 CRC 无关，算法未解（见 [第 11 节](#11-未解决项与下一步)）。
  自研工具可直接复制官方 `.atk` 头里的值，无需自行计算。

### 9.3 静态发现的机制（历史记录，本次升级未启用）

- `CMDEncryptDecode`：`frameSize`、`encriptionConst`、`encriptionByteLoc`、`encriptionData`。
- `CRC32`、`CRC16`、`AESCryptUtils`、`MD5Utils` 均在程序集中。
- `CMDProductSN` / `CMDEnterRadonSeriesNumber` / `CMDLienceData` / `CMDPasswordModel`
  —— 存在 SN、随机数、License、密码校验机制。

## 10. 抓包方法与工具

### 10.1 结论：Wine 场景能抓

上位机无论跑在 Wine 还是原生 Windows，对 DP100 的 HID 通信最终都落到本机
`/dev/hidraw*` 的 `read/write`。启动时注入用户态拦截库即可记录每一帧 64 字节 HID 报文，
**不需要 root、不需要内核模块、也不依赖上位机是否被加壳**。

工具已在真机验证：包裹本 skill 的 CLI 做只读操作时，14 条收发帧全部被捕获并正确解析，CRC 全部通过。

### 10.2 工具清单（本 skill `scripts/` 目录）

| 文件 | 说明 |
|---|---|
| `scripts/hidsnoop.c` | LD_PRELOAD 拦截库源码，拦截 `read/write` / `__read_chk`，只记录 `/dev/hidraw*` 帧 |
| `scripts/parse_snoop.py` | LD_PRELOAD 日志解析，识别功能码（含升级码 `0x11`~`0x15`）、校验 CRC16，支持 `--func` / `--hex` / `--raw` |
| `scripts/parse_usbmon.py` | **usbmon 文本日志解析**（`3u` 接口），含 32 字节截断兼容、CRC16 校验，支持 `--stats` / `--func` / `--hex` |
| `scripts/parse_usbpcap.py` | Windows USBPcap `.pcap` 解析（DLT 249），提取 interrupt 报文并解析 DP100 帧 |

**选型建议**：上位机**尚未启动** → LD_PRELOAD（`hidsnoop.so` 包裹启动命令，零 root 权限，帧最干净）；
上位机**已运行**或需覆盖 BOOT 重枚举 → **usbmon 内核层**（实测成功，见 10.6）。

编译（产物不纳入 skill，现场生成即可）：

```bash
cd "$HOME/.workbuddy/skills/dp100-power-supply/scripts"
gcc -shared -fPIC -O2 -o hidsnoop.so hidsnoop.c -ldl
```

LD_PRELOAD 日志为二进制追加格式，环境变量 `DP100_SNOOP_LOG` 指定路径（默认 `/tmp/dp100_hidsnoop.bin`），多进程安全。
记录格式：`magic(4, "DP10") + dir(1, 0=W 1=R) + timestamp_us(8) + dlen(4) + data`。

usbmon 抓包与解析（**实测推荐**，需一次 pkexec 授权）：

```bash
# BUS 用 udevadm info -a -n /dev/hidrawN | grep busnum 确认
pkexec sh -c "modprobe usbmon; exec cat /sys/kernel/debug/usb/usbmon/3u" > dp100_upgrade_usbmon.txt
python3 "$HOME/.workbuddy/skills/dp100-power-supply/scripts/parse_usbmon.py" dp100_upgrade_usbmon.txt --stats
python3 "$HOME/.workbuddy/skills/dp100-power-supply/scripts/parse_usbmon.py" dp100_upgrade_usbmon.txt --func 0x11,0x12,0x13,0x14,0x15
```

### 10.3 操作步骤

前置条件：Wine + .NET Framework 4.0（winetricks `dotnet40`）或 Mono；上位机 `ATK-DP100.exe`；
DP100 设为 **USBD 从机模式**、A-A 数据线连接；udev 规则已配好（见 [固件升级指南](firmware-upgrade.md)）。

> 注意：部分 Linux 发行版软件源中可能没有 `wine` 候选；可选 `bisheng-engine`、flatpak、docker，
> 或直接在 Windows 上用 USBPcap 抓。

```bash
SK="$HOME/.workbuddy/skills/dp100-power-supply/scripts"
export DP100_SNOOP_LOG=/home/$USER/dp100_upgrade_capture.bin
export LD_PRELOAD="$SK/hidsnoop.so"
rm -f "$DP100_SNOOP_LOG"

# 用实际的 Wine 命令替换下面这行
wine "/path/to/ATK-DP100.exe"
```

在上位机里点 **固件升级 → Local → 选 `DP100_V1.4.atk` → Start**。
若设备已是 V1.4，同版本时上位机会提示「取消/强制升级」，选**强制升级**才能产生完整升级流量。

解析：

```bash
python3 "$SK/parse_snoop.py" "$DP100_SNOOP_LOG"
python3 "$SK/parse_snoop.py" "$DP100_SNOOP_LOG" --func 0x11,0x12,0x13,0x14,0x15
python3 "$SK/parse_snoop.py" "$DP100_SNOOP_LOG" --hex      # 完整原始字节
```

重点关注的帧：

| 功能码 | 含义 | 关注点 |
|---|---|---|
| `0x11` | FIRM_INFO | FirmInfo 各字段字节序与 padding |
| `0x12` | START_TRANS | FileSize / FileName 布局 |
| `0x13` | DATA_TRANS | **出现次数最多**，含 Package_Size / CheckSum / Packet_Num 与分包数据 |
| `0x14` | END_TRANS | 结束帧内容 |
| `0x15` | DEV_UPGRADE | 触发跳转 BootLoader |

### 10.4 备选：usbmon 内核层

若 LD_PRELOAD 因 Wine 的 .NET 运行时不走 libc `read/write` 而漏帧，用内核层抓：

```bash
pkexec modprobe usbmon
pkexec cat /sys/kernel/debug/usb/usbmon/3u > /home/$USER/dp100_usbmon.txt
```

DP100 所在总线号以实机 `udevadm info -a -n /dev/hidrawN` 的 `busnum` 为准（实测曾为总线 3、设备 `3-2`）。
usbmon 能覆盖设备在 BOOT 模式下**重新枚举**的过程，这是 LD_PRELOAD 可能丢失的部分。

### 10.5 风险与注意事项

1. **变砖风险**：抓包意味着真跑一次固件升级。设备即使强制重刷同版本，仍有中断变砖的可能；救砖方法见 [固件升级指南](firmware-upgrade.md)。
2. **Wine 的 HID 支持是最大不确定性**：.NET 上位机通过 `hid.dll` + SetupAPI 枚举设备，Wine 对该路径支持不完整，可能根本连不上设备。抓包工具本身没问题，但「Wine 能否跑通升级」需实测。
3. **设备重枚举**：升级中设备切到 BootLoader 并可能换 VID/PID，Wine/HID 路径容易在此断开，usbmon 对此更稳健。
4. **不抓包也能用**：常规控制协议已完整（见 [protocol.md](protocol.md)），Linux 侧 skill 控制不受影响；升级包只影响「自研 Linux 刷固件工具」这个可选项。

### 10.6 验证记录

- 2026-12-05：用 `DP100_SNOOP_LOG + LD_PRELOAD` 包裹 skill CLI（info/read），
  捕获 14 条帧，解析出 `0x10/0x30/0x35` 请求与响应，CRC16 全部 OK。
- 设备信息响应中 `app_ver = 0x0E`（14），与升级后 APP V1.4 一致。
- `hidsnoop.so` 编译通过（gcc, ELF64 shared object, 16 KB），未纳入 skill（可由源码重建）。
- **2026-12-05 15:03：真实升级抓包成功** —— 用户用 deepin-wine10-stable 运行官方上位机，
  因进程已启动无法注入 LD_PRELOAD，改用 usbmon 内核层 `3u`（pkexec 加载 usbmon）。
  捕获 4920 行 / 420 KB、2380 帧，完整包含 `0x15 → 0x11 → 0x12 → 0x13 ×1073 → 0x14`
  与设备 `005 → 006 → 007` 两次重枚举。CRC 有效 1294 帧，其余为 usbmon 32 字节截断帧。
  由此确认：明文传输、58 字节分包、无复杂元数据、无 SN/License 校验、BOOT 不换 VID/PID。
  详见 [第 1.1 节](#11-实测确认以此为准) 与工作区 `DP100-升级协议实测报告.md`。

## 11. 未解决项与下一步

### 11.1 已由实测解决（2026-12-05）

| # | 原未解决项 | 结论 |
|---|---|---|
| 1 | `0x11`~`0x15` 精确字节布局 | ✅ 见 [7.2 节](#72-真实流程2026-12-05-实机抓包确认)，全部为简洁帧，无复杂字段 |
| 2 | 分包大小 / 包数 | ✅ 58 字节/包 × 1072 + 末包 8 字节 = 1073 包 / 62184 字节 |
| 3 | 加密算法 | ✅ 传输层**无加密**，明文 |
| 4 | BOOT 是否换 VID/PID | ✅ **不换**，仍 `2E3C:AF01`，仅 USB 地址 `005→006→007` |
| 5 | SN/License 是否必须 | ✅ 本次升级**未出现**相关帧，升级通道无需 |
| 6 | `Package_CheckSum` | ✅ 帧内不存在该字段 |

### 11.2 仍未解决

1. **`bin_crc16` 算法**：目标 `0x92B7`（对 62184 字节固件）。已排除 CRC16 各
   init/poly/refin 变体、CRC32 低/高 16 位、Adler32、简单累加和。
   `crc32(fw)=0x3334ED03`、`adler32=0x2426CA25`、`sum16=0xC3B2` 均不匹配。
   推测为设备端自定义或部分数据校验；**不影响自研工具**（直接复制 `.atk` 头的值）。
2. **`encrypt_pos` 语义**：三份固件 `0x1C/0x21/0x18`，本次未观察到加密效果。
3. **usbmon 32 字节截断**：每包仅可见前 28 字节数据，帧尾 CRC 未捕获。
   协议已完整还原；如需逐字节校验，改用 usbmon 二进制接口 `0u` 重抓。
4. **BOOT 内部写入时序**：`0x14` 后设备自行重启，跳转细节不在 HID 层。

### 11.3 下一步（可选）

自研 Linux 升级工具现已具备全部必要信息：按 [7.2 节](#72-真实流程2026-12-05-实机抓包确认)
的帧序列，读取 `.atk` 头 → 发 `0x15` → 等重枚举 → 发 `0x11` → `0x12` →
按 `dataLen` 切片发 `0x13`（每包等 ACK）→ `0x14` → 等回到 APP 复核版本。
注意升级有变砖风险，务必准备救砖流程（见 [固件升级指南](firmware-upgrade.md)）。

---

**相关文档**：[常规控制协议](protocol.md) · [固件升级指南](firmware-upgrade.md)
