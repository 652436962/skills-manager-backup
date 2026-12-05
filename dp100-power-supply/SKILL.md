---
name: dp100-power-supply
description: 通过 Linux 原生 hidraw 控制正点原子 ATK-DP100 / ATK-MDP100 数控电源（VID 2E3C:AF01），读取设备信息、当前状态、输入电压 VIN / 输出电压 / 输出电流、系统参数、预设组，以及设置输出电压电流、开关输出、读写/调出预设组；另提供固件版本查询与升级指南、升级协议逆向与 hidraw 抓包工具。无需 Windows DLL、pythonnet、hidapi 或第三方 Python 包。触发词：DP100、MDP100、数控电源、ATK-DP100DLL、设置电源输出电压、读取电源输入电压 VIN、开/关电源输出、电源预设组、hidraw 电源控制、DP100 固件升级、APP 版本、V1.4、.atk 固件、刷固件、救砖 BOOT、升级协议、抓包。当用户需要以命令行或脚本方式查询或控制这台 DP100 电源，或询问其固件版本与升级时使用。
agent_created: true
---

# DP100 数控电源控制

## 用途

在 Linux 上直接通过 `/dev/hidraw` 控制正点原子 DP100 数控电源。协议由 `ATK-DP100DLL(x64)_2.0.dll` 逆向得到，不依赖 Windows DLL、pythonnet、hidapi 或任何第三方 Python 包（仅标准库），可跨项目使用。

配套 CLI：`scripts/dp100.py`；抓包工具：`scripts/hidsnoop.c` + `scripts/parse_snoop.py`。

## 使用方式

直接描述需求，运行 `scripts/dp100.py` 对应子命令。CLI 位于本 skill 的 `scripts/` 目录：

```bash
SKILL_SCRIPTS="$HOME/.workbuddy/skills/dp100-power-supply/scripts"
python3 "$SKILL_SCRIPTS/dp100.py" <命令> [参数]
```

用系统 `python3` 即可（无第三方依赖）。所有命令支持 `--json` 输出机器可读结果，`-v` 显示调试日志，`--device /dev/hidrawN` 手动指定设备。

## 命令总览

| 命令 | 作用 | 形式 |
|------|------|------|
| `info` | 设备信息（型号/硬件/APP 版本/SN/运行区） | `dp100.py info` |
| `status` | 当前状态（预设组/输出开关/设定电压电流/保护值） | `dp100.py status` |
| `read` | 遥测：输入电压 VIN + 输出电压 + 输出电流 | `dp100.py read [--samples N]` |
| `set` | 设定电压/电流，保持当前输出开关状态 | `dp100.py set <电压V> <电流A> [--preset N]` |
| `on` | 打开输出并设定电压/电流 | `dp100.py on <电压V> <电流A> [--preset N]` |
| `off` | 关闭输出（安全） | `dp100.py off [--preset N]` |
| `settings` | 系统参数（背光/音量/过功率/过热/保护开关） | `dp100.py settings` |
| `set-settings` | 设置系统参数（未给项保持不变） | `dp100.py set-settings [--backlight 0-4] [--volume 0-4] [--opp W] [--otp ℃] [--reverse-protect 0\|1] [--auto-output 0\|1]` |
| `preset get` | 读取预设组 | `dp100.py preset get <0-9>` |
| `preset set` | 写入预设组（1-9，0 只读） | `dp100.py preset set <1-9> <V> <A> <OVP_V> <OCP_A>` |
| `preset use` | 调出预设组（1-9） | `dp100.py preset use <1-9>` |

## 需求示例与处理

| 用户说 | 处理 |
|--------|------|
| "看一下 DP100 的状态" | `status`，必要时加 `info` |
| "读一下电源的输入电压/输出电压/电流" | `read`（VIN 即输入电压） |
| "把 DP100 输出设成 5V 1A" | `set 5 1`（若当前输出关闭则仅改设定，不开输出） |
| "开输出，3.3V 0.5A" | `on 3.3 0.5` |
| "关掉电源输出" | `off` |
| "读/写/切换到预设组 N" | `preset get/set/use N` |
| "查/改背光、音量、过温过功率保护" | `settings` / `set-settings` |
| "用脚本取数据" | 加 `--json`，如 `python3 dp100.py --json read` |
| "DP100 有新固件吗 / 现在什么版本" | `info` 读 APP 版本，对照 `references/firmware-upgrade.md` 的官方版本表 |
| "怎么升级固件 / 升级成功了吗" | 读 `references/firmware-upgrade.md`；验证用 `info` + `--json settings` |
| "抓升级包 / 升级协议是什么" | 读 `references/upgrade-protocol.md`（含实测确认的帧序列）；需要时用 `scripts/` 下抓包工具 |
| "解析 usbmon / pcap 抓包文件" | `scripts/parse_usbmon.py`（usbmon 文本）或 `scripts/parse_usbpcap.py`（USBPcap） |

## 环境准备

设备需通过 USB 接入，且当前用户能访问 `/dev/hidrawN`。若无权限，安装 udev 规则（一次性）：

```text
# /etc/udev/rules.d/99-dp100.rules
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="2e3c", ATTRS{idProduct}=="af01", MODE="0666"
```

执行 `sudo udevadm control --reload-rules && sudo udevadm trigger`，重新插拔设备。
先跑 `dp100.py info` 确认设备可访问；若报 "not found"，检查接线与 udev 权限。

## 固件升级

- **版本判断**：`info` 输出含硬件版本与 **APP 版本**（升级改的是 APP 版本）。官方最新为 **V1.4**；V1.2 / V1.3 / V1.4 三档 `.atk` 固件见 `references/firmware-upgrade.md`。
- **升级需官方上位机 `ATK-DP100.exe`**（.NET 4.0）：Windows 原生，或 Linux 下经 **deepin-wine10-stable / deepin-wine-builder** 等兼容层（2026-12-05 已实测在 Linux 上跑通并完成 V1.4 升级）。需 **USB-A to USB-A** 数据线、设备 USB 口设为 **USBD 从机模式**、Type-C 供电。本 skill 的常规控制协议**不含升级命令**，不能直接刷固件（但升级协议已实测还原，见下节）。
- **升级收益**：APP ≥ 1.3 解锁反接保护与开机自动输出；`0x40` 系统参数由 6 字节变 8 字节。
- **升级后验证**：`info` 看 APP 版本；`dp100.py --json settings` 看 `raw_len`（V1.2 = 6，V1.3+ = 8）与新增的 `reverse_protect` / `auto_output`。升级会重置预设组 0 设定值，但输出保持关闭。
- **救砖**：拔 Type-C 与 A 口线 → 按住左键 → 插 A 口线 → 松手进 BOOT → 上位机重刷。"进不去菜单"要先刷 V1.2 再刷最新版。
- 详细步骤、下载地址、OSS 防盗链、文件校验值与实测记录见 `references/firmware-upgrade.md`。

## 升级协议与抓包

> **2026-12-05 已完成一次真实升级抓包（usbmon 内核层），协议基本还原完毕。**

- **升级专用功能码**：`0x11` FIRM_INFO / `0x12` START_TRANS / `0x13` DATA_TRANS / `0x14` END_TRANS / `0x15` DEV_UPGRADE，与常规协议**复用同一帧格式**（`[0xFB/0xFA, func, seq, dlen, data…, CRC16-LE]`）。
- **实测真实流程**：`0x15`（APP 模式下触发进 BOOT，**第一步**）→ 设备重枚举 → `0x11`（下发 `.atk` 前 32 字节头）→ `0x12`（空帧）→ `0x13` ×1073 包（每包 58 字节、末包 8 字节，共 62184 字节 = `bin_size`，`seq` 单字节循环，每包一 ACK）→ `0x14`（空帧）→ 设备重枚举回 APP。
- **实测推翻的静态推测**：固件数据为**明文**（与 `.atk` 逐字节一致，无 AES/字节混淆）、无 SN/License 校验、`0x12/0x13` 带复杂元数据的推测不成立、BOOT 模式 **VID/PID 不变**（仅 USB 地址 `005→006→007`）。
- `.atk` 头 `dataLen = 0x3A = 58` 即分包大小；`bin_crc16` 算法仍未解（可直接复制官方值）。
- **抓包工具（`scripts/`）**：
  - `hidsnoop.c` + `parse_snoop.py`：LD_PRELOAD 用户态，需在上位机**启动前**注入，零 root、帧最干净。
  - `parse_usbmon.py`：解析 usbmon 文本 `3u` 日志，含 32 字节截断兼容、`--stats`/`--func`/`--hex`；**上位机已运行或需覆盖 BOOT 重枚举时用**（实测即此方案）。
  - `parse_usbpcap.py`：解析 Windows USBPcap 的 `.pcap`。
  - usbmon 命令：`pkexec sh -c "modprobe usbmon; exec cat /sys/kernel/debug/usb/usbmon/3u" > cap.txt`（总线号以 `udevadm` 的 `busnum` 为准）。
- 完整实测帧字节、数据结构修正、差异对照见 `references/upgrade-protocol.md`（第 1.1 / 7.2 / 9.1 / 11 节）与工作区 `DP100-升级协议实测报告.md`。**抓包意味着真跑一次强制升级，有变砖风险，执行前必须向用户确认。**

## 关键协议要点

- VID/PID = `2E3C:AF01`，64 字节 HID 帧，report ID 0，小端序，CRC16(poly=0xA001, init=0xFFFF)。
- 命令码：`0x10` 设备信息、`0x35` 基本参数/预设组、`0x40` 系统参数、`0x30` 遥测；升级专用 `0x11`~`0x15` 见上节。
- **电压编码有特殊规则**：`OpenOut/CloseOut` 用 `round(V*100)*10`，`SetGroupInfo` 用 `round(V*1000)`，不要混用。
- **遥测必须显式请求**：设备不主动推送，每次 `read` 发一次 `0x30` 才返回一帧；VIN 在 payload 偏移 0（mV）。
- **0x40 系统参数长度随固件变化**：APP V1.2 返回 6 字节（反接保护/自动输出两字节不存在，需 APP≥1.3），脚本已按实际长度自适应；不要写死 8 字节。
- **无输入电流**：硬件/协议不提供输入电流采样，只有 VIN + 输出电压/电流。若用户要输入电流，说明这是估算值，不要当实测值输出。

完整帧格式、字段偏移、9 条真实帧样例、逆向方法见 `references/protocol.md`。需要深入协议细节时再读取该文件。

## 参考文档

| 文件 | 何时读取 |
|------|----------|
| `references/protocol.md` | 常规控制协议的帧格式、CRC、字段偏移、帧样例、逆向方法 |
| `references/firmware-upgrade.md` | 固件版本、升级步骤、救砖、下载地址、升级后验证 |
| `references/upgrade-protocol.md` | 升级命令码、实测帧序列、数据结构、.atk 格式、抓包方法、未解决项 |

## 安全须知

- `set` / `on` / `preset set` / `preset use` / `set-settings` 会改动真实硬件状态；设置前确认电压电流在负载安全范围内。
- `off` 与安全查询（`info`/`status`/`read`/`settings`/`preset get`）无副作用。
- 设备若接有贵重载荷，改动输出前先向用户确认。
- 关闭输出的实现仿照上游，会发两次关断帧（间隔 0.04s）以保证生效。
- **固件升级有变砖风险**：需由用户用官方上位机 `ATK-DP100.exe` 执行（Windows 原生，或 Linux 下经 deepin-wine 等兼容层 —— 2026-12-05 已实测 deepin-wine 可跑通升级）；本 skill 不得擅自触发；抓包所需的强制重刷同版本也有风险，须单独确认。

## 故障排查

- `连接 DP100 失败: ... not found` → 设备未插入或 udev 权限未生效，见"环境准备"。
- `DP100 command 0x?? timed out` → 设备无响应或固件返回长度与预期不符；用 `-v` 看日志，对照 `references/protocol.md` 检查命令长度匹配。
- `settings` 超时 → 常见于 APP V1.2 的 6 字节 `0x40` 响应；确认脚本为 6/8 字节自适应版本，并用 `info` 核对固件版本。
- 读数异常 → 用 `--samples 5` 多次采样，确认不是单次抖动；输出关断时 VOUT/IOUT 为 0 属正常。
