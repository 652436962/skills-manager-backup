---
name: dp100-power-supply
description: 通过 Linux 原生 hidraw 控制正点原子 ATK-DP100 / ATK-MDP100 数控电源（VID 2E3C:AF01），读取设备信息、当前状态、输入电压 VIN / 输出电压 / 输出电流、系统参数、预设组，以及设置输出电压电流、开关输出、读写/调出预设组。无需 Windows DLL、pythonnet、hidapi 或第三方 Python 包。触发词：DP100、MDP100、数控电源、ATK-DP100DLL、设置电源输出电压、读取电源输入电压 VIN、开/关电源输出、电源预设组、hidraw 电源控制。当用户需要以命令行或脚本方式查询或控制这台 DP100 电源时使用。
agent_created: true
---

# DP100 数控电源控制

## 用途

在 Linux 上直接通过 `/dev/hidraw` 控制正点原子 DP100 数控电源。协议由 `ATK-DP100DLL(x64)_2.0.dll` 逆向得到，不依赖 Windows DLL、pythonnet、hidapi 或任何第三方 Python 包（仅标准库），可跨项目使用。

配套 CLI：`scripts/dp100.py`。完整协议参考：`references/protocol.md`。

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

## 环境准备

设备需通过 USB 接入，且当前用户能访问 `/dev/hidrawN`。若无权限，安装 udev 规则（一次性）：

```text
# /etc/udev/rules.d/99-dp100.rules
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="2e3c", ATTRS{idProduct}=="af01", MODE="0666"
```

执行 `sudo udevadm control --reload-rules && sudo udevadm trigger`，重新插拔设备。
先跑 `dp100.py info` 确认设备可访问；若报 "not found"，检查接线与 udev 权限。

## 关键协议要点

- VID/PID = `2E3C:AF01`，64 字节 HID 帧，report ID 0，小端序，CRC16(poly=0xA001, init=0xFFFF)。
- 命令码：`0x10` 设备信息、`0x35` 基本参数/预设组、`0x40` 系统参数、`0x30` 遥测。
- **电压编码有特殊规则**：`OpenOut/CloseOut` 用 `round(V*100)*10`，`SetGroupInfo` 用 `round(V*1000)`，不要混用。
- **遥测必须显式请求**：设备不主动推送，每次 `read` 发一次 `0x30` 才返回一帧；VIN 在 payload 偏移 0（mV）。
- **0x40 系统参数长度随固件变化**：APP V1.2 返回 6 字节（反接保护/自动输出两字节不存在，需 APP≥1.3），脚本已按实际长度自适应；不要写死 8 字节。
- **无输入电流**：硬件/协议不提供输入电流采样，只有 VIN + 输出电压/电流。若用户要输入电流，说明这是估算值，不要当实测值输出。

完整帧格式、字段偏移、9 条真实帧样例、逆向方法见 `references/protocol.md`。需要深入协议细节时再读取该文件。

## 安全须知

- `set` / `on` / `preset set` / `preset use` / `set-settings` 会改动真实硬件状态；设置前确认电压电流在负载安全范围内。
- `off` 与安全查询（`info`/`status`/`read`/`settings`/`preset get`）无副作用。
- 设备若接有贵重载荷，改动输出前先向用户确认。
- 关闭输出的实现仿照上游，会发两次关断帧（间隔 0.04s）以保证生效。

## 故障排查

- `连接 DP100 失败: ... not found` → 设备未插入或 udev 权限未生效，见"环境准备"。
- `DP100 command 0x?? timed out` → 设备无响应或固件返回长度与预期不符；用 `-v` 看日志，对照 `references/protocol.md` 检查命令长度匹配。
- 读数异常 → 用 `--samples 5` 多次采样，确认不是单次抖动；输出关断时 VOUT/IOUT 为 0 属正常。
