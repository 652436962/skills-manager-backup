#!/usr/bin/env python3
"""解析 Windows USBPcap / Wireshark(另存为 pcap) 抓到的 DP100 HID 升级帧。

用法:
    python3 parse_usbpcap.py dp100_upgrade.pcap
    python3 parse_usbpcap.py dp100_upgrade.pcap --func 0x11,0x12,0x13,0x14,0x15
    python3 parse_usbpcap.py dp100_upgrade.pcap --hex

只提取 USB interrupt 传输的 payload，按 DP100 帧格式
[addr, func, seq, dataLen, data..., CRC16-LE] 解析并校验 CRC16。
若 Wireshark 保存的是 .pcapng，请先「文件 → 另存为 → pcap」或改用 USBPcapCMD 直接产出 .pcap。
"""
import sys
import struct
import argparse

FUNC = {
    0x10: "DEVICE_INFO", 0x11: "FIRM_INFO(升级)", 0x12: "START_TRANS(升级)",
    0x13: "DATA_TRANS(升级)", 0x14: "END_TRANS(升级)", 0x15: "DEV_UPGRADE(升级)",
    0x30: "BASIC_INFO(遥测)", 0x35: "BASIC_SET", 0x40: "SYSTEM_INFO",
    0x45: "SYSTEM_SET", 0x50: "SCAN_OUT", 0x55: "SERIAL_OUT",
    0x80: "DISCONNECT", 0xFF: "NONE",
}
TRANSFER = {0: "isoch", 1: "interrupt", 2: "control", 3: "bulk"}
MAGICS = {
    b"\xd4\xc3\xb2\xa1": "<",   # little-endian, usec
    b"\xa1\xb2\xc3\xd4": ">",   # big-endian, usec
    b"\x4d\x3c\xb2\xa1": "<",   # little-endian, nsec
    b"\xa1\xb2\x3c\x4d": ">",   # big-endian, nsec
}


def crc16(data, init=0xFFFF, poly=0xA001):
    crc = init
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ poly if crc & 1 else crc >> 1
    return crc


def parse_frame(raw):
    if not raw:
        return None
    # 去掉 report ID = 0x00 前缀。Windows HID 报文可能是 65 字节(带前缀)
    # 或 64 字节(不带)，用「首字节 0 + 次字节是合法设备地址」判断，比按长度更稳。
    if len(raw) >= 5 and raw[0] == 0x00 and raw[1] in (0xFA, 0xFB):
        raw = raw[1:]
    if len(raw) < 6:
        return None
    addr, func, seq, dlen = raw[0], raw[1], raw[2], raw[3]
    if dlen > 56 or 4 + dlen + 2 > len(raw):
        return None
    data = raw[4:4 + dlen]
    stored = struct.unpack_from("<H", raw, 4 + dlen)[0]
    return {"addr": addr, "func": func, "seq": seq, "dlen": dlen,
            "data": data, "crc": stored, "crc_ok": stored == crc16(raw[:4 + dlen])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pcap")
    ap.add_argument("--func", help="只显示指定功能码, 如 0x13 或 0x11,0x13")
    ap.add_argument("--hex", action="store_true", help="仅输出原始 payload hex")
    ap.add_argument("--all-transfers", action="store_true", help="也显示非 interrupt 传输")
    args = ap.parse_args()

    only = {int(x, 0) for x in args.func.split(",")} if args.func else None
    blob = open(args.pcap, "rb").read()
    if blob[:4] == b"\x0a\x0d\x0d\x0a":
        print("错误：这是 pcapng 格式。请用 Wireshark「另存为 pcap」或 USBPcapCMD 产出 .pcap。")
        return 1
    endian = MAGICS.get(blob[:4])
    if not endian:
        print("错误：不是 libpcap 文件（magic=%s）" % blob[:4].hex())
        return 1

    linktype = struct.unpack_from(endian + "I", blob, 20)[0]
    print(f"pcap: {len(blob)} 字节, linktype={linktype} "
          f"({'✅ USBPCAP' if linktype == 249 else '⚠️ 非 USBPCAP，仍尝试解析'})\n")

    off, n, shown = 24, 0, 0
    print(f"{'#':>4} {'方向':<4} {'bus/dev/ep':<12} {'类型':<10} {'长度':>5}  帧解析")
    print("-" * 110)
    while off + 16 <= len(blob):
        ts_s, ts_u, incl, orig = struct.unpack_from(endian + "IIII", blob, off)
        off += 16
        if incl > 1 << 20 or off + incl > len(blob):
            break
        rec = blob[off:off + incl]
        off += incl
        n += 1

        if len(rec) < 27:
            continue
        hlen, irp, status, function, info, bus, dev, ep, xfer, dlen = \
            struct.unpack_from("<HQIH BHHBBI", rec, 0)
        if hlen < 27 or hlen > len(rec):
            hlen = 27
        if xfer != 1 and not args.all_transfers:
            continue
        payload = rec[hlen:hlen + dlen]
        if not payload:
            continue
        direction = "IN " if ep & 0x80 else "OUT"
        bde = f"{bus}/{dev}/{ep & 0x7f:02x}"
        tname = TRANSFER.get(xfer, str(xfer))

        if args.hex:
            print(f"{n:4d} {direction:<4} {bde:<12} {tname:<10} {len(payload):5d}  {payload.hex(' ')}")
            shown += 1
            continue
        f = parse_frame(payload)
        if f is None:
            desc = f"(非 DP100 帧) {payload[:24].hex(' ')}"
        else:
            if only and f["func"] not in only:
                continue
            name = FUNC.get(f["func"], f"0x{f['func']:02X}")
            ck = "OK" if f["crc_ok"] else f"BAD(算得={crc16(payload[:4+f['dlen']]):04X})"
            desc = (f"addr=0x{f['addr']:02X} func=0x{f['func']:02X}({name}) "
                    f"seq={f['seq']} dlen={f['dlen']} CRC={f['crc']:04X}/{ck} "
                    f"data={f['data'].hex(' ')}")
        print(f"{n:4d} {direction:<4} {bde:<12} {tname:<10} {len(payload):5d}  {desc}")
        shown += 1
    print("-" * 110)
    print(f"共 {n} 条 pcap 记录, 输出 {shown} 条")
    return 0


if __name__ == "__main__":
    sys.exit(main())
