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

| 项目 | 状态 |
|---|---|
| 升级命令码 `0x11`~`0x15` | ✅ 已从枚举常量确认 |
| 通用帧结构 | ✅ 与常规协议一致（已实机验证 `0x10/0x30/0x35/0x40`） |
| 升级阶段数据结构（字段定义） | ✅ 已从 CLR 元数据提取 |
| `.atk` 固件头 32 字节格式 | ✅ 三份固件交叉验证通过 |
| 具体分包逻辑、加密算法、CRC | ❌ 方法体被加壳抽空，需抓真实升级流量 |
| Linux 侧抓包条件 | ✅ LD_PRELOAD 方案已实机验证；usbmon 内核模块亦存在 |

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

结合 `FwUpdateFrom`（UI）、`UpdateFW`、`GetOrSetParameter` 的方法名与手册 3.3 节：

```text
[上位机]                                    [DP100]
   |                                          |
   |-- 0x10 GetDevInfo 读取当前 APP 版本 ------>|
   |<-- 设备信息 ------------------------------|
   |                                          |
   |  解析 .atk 头 → FirmInfo / bin_size        |
   |                                          |
   |-- 0x11 SetFwInfo (FirmInfo) ------------>|   下发固件元信息
   |<-- ACK ----------------------------------|
   |                                          |
   |-- 0x12 SetStartSendFW (CMDFileStart) ---->|   FileSize / FileName
   |<-- ACK ----------------------------------|
   |                                          |
   |== 循环 N 次 ==============================|
   |-- 0x13 SetSendData (PackInfo + data) ---->|   Package_Size / CheckSum / Packet_Num
   |<-- ACK ----------------------------------|
   |==========================================|
   |                                          |
   |-- 0x14 SetSendDataEnd ------------------>|   传输结束
   |<-- ACK ----------------------------------|
   |                                          |
   |-- 0x15 SetBoot / DevUpgrade ------------>|   切换到 BootLoader 并写入
   |   （设备重新枚举为 BOOT 模式，可能换 VID/PID）
   |                                          |
   |  等待设备回到 APP 模式，重新 0x10 读版本    |
```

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

已确认存在的机制（具体算法未还原）：

- `CMDEncryptDecode`：`frameSize`、`encriptionConst`、`encriptionByteLoc`、`encriptionData`
  —— 传输帧按位置做字节级加密/混淆；`FirmInfo.encrypt_pos` 在三个固件中分别为
  `0x1C / 0x21 / 0x18`，疑似动态加密位置。
- `CRC32`、`CRC16`（`bin_crc16`）、`AESCryptUtils`、`MD5Utils` 均在程序集中。
- `CMDProductSN` / `CMDEnterRadonSeriesNumber` / `CMDLienceData` / `CMDPasswordModel`
  —— 存在 SN、随机数、License、密码校验机制，可能是防止刷入非官方固件。
- `CMDFIlePackInfo.Package_CheckSum`（u4）—— 每包独立校验。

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
| `scripts/parse_snoop.py` | 日志解析，识别功能码（含升级码 `0x11`~`0x15`）、校验 CRC16，支持 `--func` / `--hex` / `--raw` |

编译（产物不纳入 skill，现场生成即可）：

```bash
cd "$HOME/.workbuddy/skills/dp100-power-supply/scripts"
gcc -shared -fPIC -O2 -o hidsnoop.so hidsnoop.c -ldl
```

日志为二进制追加格式，环境变量 `DP100_SNOOP_LOG` 指定路径（默认 `/tmp/dp100_hidsnoop.bin`），多进程安全。
记录格式：`magic(4, "DP10") + dir(1, 0=W 1=R) + timestamp_us(8) + dlen(4) + data`。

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

## 11. 未解决项与下一步

**静态逆向已到极限**，以下必须靠抓真实升级流量补齐：

1. `0x11`~`0x15` 各帧的**精确字节布局**（字段顺序、padding、多字节序）。
2. `bin_crc16` 与 `Package_CheckSum` 的**算法**（已排除常见 CRC16/CRC32/累加和）。
3. `encriptionConst` 常量值与**加密/解密算法**。
4. 分包大小 `Package_Size`、包数、以及 BOOT 模式下是否换 VID/PID。
5. SN/License 校验是否必须参与（决定能否自研 Linux 升级工具）。

拿到 `dp100_upgrade_capture.bin` 后，用 [第 10 节](#10-抓包方法与工具) 的解析脚本导出
`0x11`~`0x15` 帧，即可逐项补全并更新本文档。

---

**相关文档**：[常规控制协议](protocol.md) · [固件升级指南](firmware-upgrade.md)
