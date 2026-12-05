#!/usr/bin/env python3
"""解析 hidsnoop.so 抓到的二进制日志，输出 DP100 HID 帧。

用法:
    python3 parse_snoop.py <log.bin> [--raw] [--hex]
"""
import sys, struct, argparse

FUNC = {
    0x10: "DEVICE_INFO", 0x11: "FIRM_INFO(升级)", 0x12: "START_TRANS(升级)",
    0x13: "DATA_TRANS(升级)", 0x14: "END_TRANS(升级)", 0x15: "DEV_UPGRADE(升级)",
    0x30: "BASIC_INFO(遥测)", 0x35: "BASIC_SET", 0x40: "SYSTEM_INFO",
    0x45: "SYSTEM_SET", 0x50: "SCAN_OUT", 0x55: "SERIAL_OUT",
    0x80: "DISCONNECT", 0xFF: "NONE",
}


def crc16(data, init=0xFFFF, poly=0xA001):
    crc = init
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ poly if crc & 1 else crc >> 1
    return crc


def parse_frame(raw):
    """解析 64 字节 HID 帧（可能带 1 字节 report ID 前缀）。"""
    if not raw:
        return None
    # 去掉 report ID = 0x00 前缀
    if raw[0] == 0x00 and len(raw) >= 65:
        raw = raw[1:]
    if len(raw) < 6:
        return None
    addr, func, seq, dlen = raw[0], raw[1], raw[2], raw[3]
    if dlen > 56 or 4 + dlen + 2 > len(raw):
        return None
    data = raw[4:4 + dlen]
    crc_stored = struct.unpack_from("<H", raw, 4 + dlen)[0]
    crc_calc = crc16(raw[:4 + dlen])
    return {
        "addr": addr, "func": func, "seq": seq, "dlen": dlen,
        "data": data, "crc": crc_stored, "crc_ok": crc_stored == crc_calc,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--raw", action="store_true", help="输出完整原始字节")
    ap.add_argument("--hex", action="store_true", help="仅输出 hex")
    ap.add_argument("--func", help="只显示指定功能码, 如 0x13 或 0x10,0x13")
    args = ap.parse_args()

    only = None
    if args.func:
        only = {int(x, 0) for x in args.func.split(",")}

    blob = open(args.log, "rb").read()
    off = 0
    n = 0
    print(f"日志大小: {len(blob)} 字节\n")
    print(f"{'#':>4} {'方向':<4} {'时间(us)':>14} {'长度':>4}  帧解析")
    print("-" * 100)
    while off + 17 <= len(blob):
        magic = struct.unpack_from("<I", blob, off)[0]
        if magic != 0x44503130:  # "DP10"
            off += 1
            continue
        d = blob[off + 4]
        us = struct.unpack_from("<Q", blob, off + 5)[0]
        dlen = struct.unpack_from("<I", blob, off + 13)[0]
        off += 17
        if dlen > 4096 or off + dlen > len(blob):
            break
        data = blob[off:off + dlen]
        off += dlen
        n += 1

        f = parse_frame(data)
        if args.hex:
            print(f"{n:4d} {'W' if d == 0 else 'R'}  {us:14d}  {dlen:4d}  {data.hex(' ')}")
            continue
        if f is None:
            desc = f"(非标准帧) {data[:24].hex(' ')}"
        else:
            if only and f["func"] not in only:
                continue
            name = FUNC.get(f["func"], f"0x{f['func']:02X}")
            crc = "OK" if f["crc_ok"] else f"BAD(计算={crc16(data[:4+f['dlen']]):04X})"
            desc = (f"addr=0x{f['addr']:02X} func=0x{f['func']:02X}({name}) "
                    f"seq={f['seq']} dlen={f['dlen']} CRC={f['crc']:04X}/{crc} "
                    f"data={f['data'].hex(' ')}")
            if args.raw:
                desc += f"\n      raw={data.hex(' ')}"
        print(f"{n:4d} {'W' if d == 0 else 'R'}  {us:14d}  {dlen:4d}  {desc}")
    print("-" * 100)
    print(f"共 {n} 条记录")


if __name__ == "__main__":
    main()
