#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
parse_usbmon.py —— 解析 usbmon 文本（1u 格式）抓包，提取 DP100 HID 帧。

配合 start-usbmon.sh 使用（上位机已在运行、LD_PRELOAD 无法注入时的主方案）：

    ./start-usbmon.sh                          # 另开终端，输出 ~/dp100_upgrade_usbmon.txt
    python3 parse_usbmon.py ~/dp100_upgrade_usbmon.txt
    python3 parse_usbmon.py ~/dp100_upgrade_usbmon.txt --func 0x11,0x12,0x13,0x14,0x15
    python3 parse_usbmon.py ~/dp100_upgrade_usbmon.txt --stats
    python3 parse_usbmon.py ~/dp100_upgrade_usbmon.txt --hex > frames.txt

usbmon 1u 文本行示例（数据在 '=' 之后，hex 可带空格分组）：
    e9c2c780 3608577074 S Io:3:005:1 -115:1 64 = fb 10 00 00 30 c5 00 ...
    e9c2c780 3608577099 C Ii:3:005:1 0:1     64 = fa 30 00 10 ...
    - S=submit（主机发出，OUT 帧数据通常在此行）
    - C=complete（设备回应，IN 帧数据通常在此行）
    - pipe 第二字母：i=设备→主机(IN)，o=主机→设备(OUT)

DP100 帧： [0xFB 请求 | 0xFA 响应, func, seq, dlen, data..., CRC16-LE]
CRC16: poly=0xA001, init=0xFFFF（Modbus 变体），低字节在前。
"""

import argparse
import re
import struct
import sys
from collections import Counter

POLY = 0xA001
INIT = 0xFFFF

FUNC = {
    0x10: "DEV_INFO",
    0x11: "FIRM_INFO",
    0x12: "START_TRANS",
    0x13: "DATA_TRANS",
    0x14: "END_TRANS",
    0x15: "DEV_UPGRADE",
    0x30: "BASIC_INFO",
    0x35: "BASIC_SET",
    0x40: "SYSTEM_INFO",
    0x45: "GROUP_SET",
    0x50: "GROUP_GET",
    0x55: "GROUP_USE",
    0x80: "ACK/CTRL",
}


def crc16(data):
    crc = INIT
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ POLY if crc & 1 else crc >> 1
    return crc


def parse_frame(raw, allow_truncated=True):
    """从一段 USB 报文中定位并解析一个 DP100 帧，返回 dict 或 None。

    usbmon 文本接口（3u）每个 URB 只显示前 32 字节数据，而 64 字节 HID 报文
    的完整帧需要 4+dlen+2 字节。dlen 较大时（如升级数据包 dlen=0x3A=58）
    无法看到帧尾 CRC，此时降级为「截断帧」：仍解析帧头并保留可见数据，
    用 truncated=True 标记，CRC 记为 None。
    """
    if not raw:
        return None
    # 去掉 HID report ID（0x00 前缀；65 字节报文 = 1 字节 ID + 64 字节数据）
    if len(raw) >= 2 and raw[0] == 0x00 and raw[1] in (0xFA, 0xFB):
        raw = raw[1:]
    # 帧头可能不在报文第 0 字节（部分实现前置补零）
    start = -1
    for i, b in enumerate(raw):
        if b in (0xFA, 0xFB):
            start = i
            break
    if start < 0:
        return None
    f = raw[start:]
    if len(f) < 4:
        return None
    addr, func, seq, dlen = f[0], f[1], f[2], f[3]
    need = 4 + dlen + 2
    visible = f[4:4 + dlen]          # 实际可见的数据（可能被截断）
    if need > len(f):
        if not allow_truncated or dlen == 0 or addr not in (0xFA, 0xFB):
            return None
        # 截断帧：帧头可信，数据不完整，无法校验 CRC
        return dict(addr=addr, func=func, seq=seq, dlen=dlen,
                    payload=visible, stored=None, calc=None, ok=None,
                    truncated=True)
    core = f[:4 + dlen]
    stored = struct.unpack_from("<H", f, 4 + dlen)[0]
    calc = crc16(core)
    return dict(addr=addr, func=func, seq=seq, dlen=dlen,
                payload=visible, stored=stored, calc=calc,
                ok=(stored == calc), truncated=False)


# URB tag / timestamp / event / pipe:bus:dev:ep
LINE = re.compile(r'^\s*\S+\s+\d+\s+([SCE])\s+([A-Za-z]{2}):(\d+):(\d+):(\d+)')


def iter_records(path):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for lineno, line in enumerate(fh, 1):
            m = LINE.match(line)
            if not m:
                continue
            event, pipe = m.group(1), m.group(2)
            if event not in ("S", "C"):
                continue
            bus, dev, ep = int(m.group(3)), int(m.group(4)), int(m.group(5))
            eq = line.find("=")
            if eq < 0:
                continue
            # 只保留 hex 字符与空白，丢掉尾部 < > 等标记与文字
            hexpart = re.sub(r"[^0-9a-fA-F\s]", " ", line[eq + 1:])
            hx = re.sub(r"\s+", "", hexpart)
            if len(hx) < 12 or len(hx) % 2:
                continue
            try:
                raw = bytes.fromhex(hx)
            except ValueError:
                continue
            fr = parse_frame(raw)
            if not fr:
                continue
            fr.update(direction="IN " if pipe[1:2].lower() == "i" else "OUT",
                      pipe=pipe, bus=bus, dev=dev, ep=ep,
                      event=event, lineno=lineno)
            yield fr


def main():
    ap = argparse.ArgumentParser(description="解析 usbmon 文本抓包中的 DP100 HID 帧")
    ap.add_argument("log", help="usbmon 文本日志（如 ~/dp100_upgrade_usbmon.txt）")
    ap.add_argument("--func", help="只显示指定功能码，逗号分隔，如 0x11,0x12,0x13,0x14,0x15")
    ap.add_argument("--hex", action="store_true", help="导出原始帧 hex（每行一帧）")
    ap.add_argument("--stats", action="store_true", help="只输出统计")
    args = ap.parse_args()

    only = None
    if args.func:
        try:
            only = {int(x, 0) for x in args.func.split(",")}
        except ValueError:
            ap.error("--func 格式错误，示例：0x11,0x12")

    try:
        frames = list(iter_records(args.log))
    except OSError as e:
        print("无法读取日志:", e, file=sys.stderr)
        return 1
    if only:
        frames = [f for f in frames if f["func"] in only]

    if args.hex:
        for f in frames:
            core = bytes([f["addr"], f["func"], f["seq"], f["dlen"]]) + f["payload"]
            print((core + struct.pack("<H", f["stored"])).hex(" "))
        return 0

    if args.stats:
        c = Counter(f["func"] for f in frames)
        print(f"总帧数: {len(frames)}   CRC 有效: {sum(1 for f in frames if f['ok'] is True)}"
              f"   截断帧(usbmon 32B 限制): {sum(1 for f in frames if f.get('truncated'))}")
        for func, n in sorted(c.items()):
            print(f"  0x{func:02X}  {FUNC.get(func, '?'):<14s} {n}")
        return 0

    for i, f in enumerate(frames, 1):
        name = FUNC.get(f["func"], "?")
        if f["ok"] is None:
            crc = f"CRC=-- (截断, 可见{len(f['payload'])}/{f['dlen']}B)"
        else:
            crc = f"CRC={'OK ' if f['ok'] else 'BAD'} {f['stored']:04X}/{f['calc']:04X}"
        print(f"[{i:4d}] L{f['lineno']:<7d} {f['event']} {f['pipe']}:{f['bus']}:{f['dev']:03d}:{f['ep']} "
              f"{f['direction']}  func=0x{f['func']:02X} {name:<14s} seq={f['seq']:<3d} "
              f"dlen={f['dlen']:<3d} {crc}  data={f['payload'].hex(' ')}")
    print(f"\n共 {len(frames)} 帧，CRC 有效 {sum(1 for f in frames if f['ok'] is True)} 帧，"
          f"截断 {sum(1 for f in frames if f.get('truncated'))} 帧")
    if not frames:
        print("（无 DP100 帧：确认抓包已授权启动、设备在本机、且升级流量确实产生）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
