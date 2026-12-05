#!/usr/bin/env python3
"""DP100 数控电源 Linux 原生控制 CLI。

直接通过 /dev/hidraw 控制正点原子 ATK-DP100 / ATK-MDP100 电源，
不依赖 Windows DLL、pythonnet、hidapi 或第三方 Python 包（仅标准库）。

协议逆向自 ATK-DP100DLL(x64)_2.0.dll，详见 references/protocol.md。

用法示例：
  dp100.py info                      查看设备信息
  dp100.py status                    查看当前状态（预设组/输出/设定值）
  dp100.py read                      读取遥测（输入电压 VIN / 输出电压 / 输出电流）
  dp100.py set 5.0 1.0               设定输出电压 5.0V、限流 1.0A（保持当前开关状态）
  dp100.py on 3.3 0.5 --preset 1     用预设组 1 开输出，3.3V / 0.5A
  dp100.py off                       关闭输出（安全）
  dp100.py settings                  查看系统参数
  dp100.py preset get 2              读取预设组 2
  dp100.py preset set 2 5 1 6 2      写预设组 2：5V/1A/OVP6V/OCP2A
  dp100.py preset use 2              调出预设组 2

所有命令可加 --json 输出机器可读结果。设置类命令会改动真实硬件，请谨慎。
"""

import argparse
import glob
import json
import logging
import os
import queue
import select
import struct
import sys
import threading
import time
from typing import Callable, Optional

logger = logging.getLogger("dp100")

VID = 0x2E3C
PID = 0xAF01

CMD_GET_DEV_INFO = 0x10
CMD_SET_BASIC = 0x35
CMD_GET_SYS = 0x40
CMD_SET_SYS = 0x40
CMD_TELEMETRY = 0x30

HOST_ADDR = 0xFB
REPORT_SIZE = 64

FLAG_SET_BASIC = 0x20
FLAG_WRITE_PRESET = 0x40
FLAG_USE_PRESET = 0x80
FLAG_GET_CURRENT = 0x80

LEN_DEV_INFO = 40
LEN_BASIC_STATE = 10
LEN_SYS_INFO = 8
LEN_ACK = 1


def crc16(data: bytes) -> int:
    """CRC16 poly=0xA001, init=0xFFFF (Modbus variant)."""
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc & 0xFFFF


def build_frame(func: int, data: bytes, seq: int = 0, addr: int = HOST_ADDR) -> bytes:
    head = bytes([addr & 0xFF, func & 0xFF, seq & 0xFF, len(data) & 0xFF])
    crc = crc16(head + data)
    frame = head + data + struct.pack("<H", crc)
    if len(frame) > REPORT_SIZE:
        raise ValueError(f"frame too long: {len(frame)}")
    return frame + b"\x00" * (REPORT_SIZE - len(frame))


def parse_frame(raw: bytes) -> Optional[tuple]:
    """Parse a 64-byte HID report -> (addr, func, seq, payload) or None."""
    if len(raw) < 6:
        return None
    addr, func, seq, dlen = raw[0], raw[1], raw[2], raw[3]
    if dlen > REPORT_SIZE - 6:
        return None
    payload = raw[4 : 4 + dlen]
    crc_recv = struct.unpack("<H", raw[4 + dlen : 6 + dlen])[0]
    if crc16(raw[: 4 + dlen]) != crc_recv:
        return None
    return addr, func, seq, payload


class DP100:
    """Native DP100 controller, API-compatible with the upstream Python wrapper."""

    def __init__(self, path: Optional[bytes] = None) -> None:
        self._fd: Optional[int] = None
        self._path = path
        self._connected = False
        self._callback: Optional[Callable] = None
        self._io_lock = threading.Lock()
        self._rx_queue: queue.Queue = queue.Queue()
        self._telemetry_frame: Optional[bytes] = None
        self._telemetry_lock = threading.Lock()
        self._telemetry_pending = False
        self._last_vin = 0.0
        self._reader_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._last_state = {
            "preset": 0, "output": False, "v_set": 0.0,
            "i_set": 0.0, "ovp": 0.0, "ocp": 0.0,
        }
        self._device_info: Optional[dict] = None
        self._settings: Optional[dict] = None

    def __enter__(self) -> "DP100":
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.disconnect()

    def __del__(self) -> None:
        try:
            self.disconnect()
        except Exception:
            pass

    @property
    def connected(self) -> bool:
        return self._connected

    # ------------------------------------------------------------------ HID

    @staticmethod
    def find_hidraw() -> str:
        for hiddev in glob.glob("/sys/bus/hid/devices/*"):
            try:
                with open(os.path.join(hiddev, "uevent")) as f:
                    uevent = f.read()
                if f"HID_ID=0003:{VID:04X}:{PID:04X}" not in uevent and \
                   f"HID_ID=0003:{VID:08X}:{PID:08X}" not in uevent:
                    continue
                for p in glob.glob(os.path.join(hiddev, "hidraw", "hidraw*")):
                    dev = "/dev/" + os.path.basename(p)
                    if os.path.exists(dev):
                        return dev
            except (OSError, PermissionError):
                continue
        raise FileNotFoundError(
            f"DP100 HID device {VID:04X}:{PID:04X} not found. "
            "检查设备是否插入，以及 udev 权限规则是否已安装。"
        )

    def _open_device(self) -> None:
        path = self._path or self.find_hidraw()
        self._fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)
        self._stop_event.clear()
        self._drain()
        self._reader_thread = threading.Thread(
            target=self._reader_loop, daemon=True, name="dp100-reader"
        )
        self._reader_thread.start()
        logger.debug("opened %s, reader thread started", path)

    def _drain(self) -> None:
        while True:
            r, _, _ = select.select([self._fd], [], [], 0)
            if not r:
                break
            try:
                os.read(self._fd, REPORT_SIZE + 1)
            except OSError:
                break

    def _reader_loop(self) -> None:
        """Single reader: route 0x30 to telemetry, everything else to queue."""
        while not self._stop_event.is_set() and self._fd is not None:
            try:
                r, _, _ = select.select([self._fd], [], [], 0.05)
                if not r:
                    continue
                data = os.read(self._fd, REPORT_SIZE + 1)
                if not data:
                    continue
                raw = bytes(data[1:]) if len(data) >= REPORT_SIZE + 1 else bytes(data)
                parsed = parse_frame(raw)
                if not parsed:
                    continue
                addr, func, seq, payload = parsed
                if func == CMD_TELEMETRY:
                    with self._telemetry_lock:
                        self._telemetry_frame = payload
                        self._last_vin = self._decode_vin(payload)
                    if self._telemetry_pending and self._callback:
                        self._telemetry_pending = False
                        try:
                            vout, iout, _ = self._decode_telemetry(payload)
                            self._callback(vout, iout)
                        except Exception as e:
                            logger.warning("telemetry callback error: %s", e)
                else:
                    self._rx_queue.put(parsed)
            except (OSError, BlockingIOError):
                if self._stop_event.is_set():
                    break
            except Exception as e:
                logger.warning("reader error: %s", e)

    @staticmethod
    def _decode_vin(data: bytes) -> float:
        """Input voltage in volts (telemetry offset 0, unit mV)."""
        if len(data) < 2:
            return 0.0
        return struct.unpack_from("<H", data, 0)[0] / 1000.0

    @staticmethod
    def _decode_telemetry(data: bytes) -> tuple:
        # BasicInfo: vin(u16), vout(u16), iout(u16), vo_max(u16), ...
        if len(data) < 6:
            return 0, 0, 0.0
        vout = struct.unpack_from("<H", data, 2)[0]
        iout = struct.unpack_from("<H", data, 4)[0]
        vin = DP100._decode_vin(data)
        return vout, iout, vin

    def _write(self, frame: bytes) -> None:
        os.write(self._fd, b"\x00" + frame)

    def _command(
        self, func: int, data: bytes, timeout_ms: int = 1000,
        expect_len: Optional[int] = None,
    ) -> bytes:
        """Send a command and wait for a response matching func AND length."""
        with self._io_lock:
            while True:
                try:
                    self._rx_queue.get_nowait()
                except queue.Empty:
                    break
            frame = build_frame(func, data)
            self._write(frame)
            deadline = time.monotonic() + timeout_ms / 1000.0
            while time.monotonic() < deadline:
                remain = deadline - time.monotonic()
                try:
                    addr, rfunc, seq, payload = self._rx_queue.get(
                        timeout=max(0.001, min(0.05, remain))
                    )
                except queue.Empty:
                    continue
                if rfunc != func:
                    continue
                if expect_len is not None and len(payload) != expect_len:
                    self._rx_queue.put((addr, rfunc, seq, payload))
                    time.sleep(0.001)
                    continue
                return payload
            raise TimeoutError(f"DP100 command 0x{func:02X} timed out")

    # -------------------------------------------------------------- public

    def connect(self) -> None:
        if self._connected:
            return
        self._open_device()
        self._connected = True
        logger.info("DP100 connected via native hidraw")
        try:
            self.get_device_info()
        except Exception as e:
            logger.warning("initial get_device_info failed: %s", e)
        try:
            self.get_state()
        except Exception as e:
            logger.warning("initial get_state failed: %s", e)

    def disconnect(self) -> None:
        if not self._connected and self._fd is None:
            return
        self._stop_event.set()
        if self._reader_thread and self._reader_thread.is_alive():
            self._reader_thread.join(timeout=1)
        self._reader_thread = None
        if self._fd is not None:
            try:
                os.close(self._fd)
            except OSError:
                pass
            self._fd = None
        self._connected = False
        logger.info("DP100 disconnected")

    def _assert_connected(self) -> None:
        if not self._connected or self._fd is None:
            raise ConnectionError("DP100 is not connected")

    def get_device_info(self) -> dict:
        self._assert_connected()
        data = self._command(CMD_GET_DEV_INFO, b"", 2000, LEN_DEV_INFO)
        dev_type = bytes(data[0:16]).split(b"\x00")[0].decode("ascii", errors="replace")
        hdw_ver = struct.unpack_from("<H", data, 16)[0] / 10.0
        app_ver = struct.unpack_from("<H", data, 18)[0] / 10.0
        run_area = data[22]
        sn = bytes(data[23:31]).hex().upper()
        self._device_info = {
            "device_name": dev_type,
            "hardware_version": f"V{hdw_ver:.1f}",
            "application_version": f"V{app_ver:.1f}",
            "device_SN": sn,
            "device_status": "APP" if run_area == 170 else "BOOT",
        }
        return dict(self._device_info)

    def get_state(self) -> dict:
        self._assert_connected()
        idx = self._last_state["preset"] | FLAG_GET_CURRENT
        data = self._command(CMD_SET_BASIC, bytes([idx]), 1000, LEN_BASIC_STATE)
        index, state, vo, io, ovp, ocp = struct.unpack_from("<BBHHHH", data, 0)
        self._last_state = {
            "preset": index & 0x1F,
            "output": bool(state),
            "v_set": vo / 1000.0,
            "i_set": io / 1000.0,
            "ovp": ovp / 1000.0,
            "ocp": ocp / 1000.0,
        }
        return dict(self._last_state)

    def get_preset(self, index: int) -> dict:
        self._assert_connected()
        assert 0 <= index <= 9, "Preset group index must be between 0-9"
        data = self._command(CMD_SET_BASIC, bytes([index]), 1000, LEN_BASIC_STATE)
        _, _, vo, io, ovp, ocp = struct.unpack_from("<BBHHHH", data, 0)
        return {
            "v_set": vo / 1000.0,
            "i_set": io / 1000.0,
            "ovp": ovp / 1000.0,
            "ocp": ocp / 1000.0,
        }

    def set_preset(
        self, index: int, v_set: float, i_set: float, ovp: float, ocp: float
    ) -> None:
        self._assert_connected()
        assert 0 <= index <= 9, "Preset group index must be between 0-9"
        payload = struct.pack(
            "<BBHHHH",
            FLAG_WRITE_PRESET | FLAG_SET_BASIC | index,
            0,
            round(v_set * 1000) & 0xFFFF,
            round(i_set * 1000) & 0xFFFF,
            round(ovp * 1000) & 0xFFFF,
            round(ocp * 1000) & 0xFFFF,
        )
        self._command(CMD_SET_BASIC, payload, 1000, LEN_ACK)

    def use_preset(self, index: int) -> None:
        self._assert_connected()
        assert 0 <= index <= 9, "Preset group index must be between 0-9"
        payload = struct.pack(
            "<BBHHHH", FLAG_USE_PRESET | FLAG_SET_BASIC | index, 0, 0, 0, 0, 0
        )
        self._command(CMD_SET_BASIC, payload, 1000, LEN_ACK)

    def set_output(
        self,
        output: Optional[bool] = None,
        v_set: Optional[float] = None,
        i_set: Optional[float] = None,
        preset: Optional[int] = None,
    ) -> None:
        self._assert_connected()
        if output is None or v_set is None or i_set is None or preset is None:
            state = self.get_state()
            output = state["output"] if output is None else output
            v_set = state["v_set"] if v_set is None else v_set
            i_set = state["i_set"] if i_set is None else i_set
            preset = state["preset"] if preset is None else preset
        # Vendor wrapper encodes voltage as round(v*100)*10 (not round(v*1000))
        vo = (round(float(v_set) * 100) * 10) & 0xFFFF
        io = round(float(i_set) * 1000) & 0xFFFF
        idx = (int(preset) | FLAG_SET_BASIC) & 0xFF
        payload = struct.pack("<BBHHHH", idx, int(bool(output)), vo, io, 0, 0)
        self._command(CMD_SET_BASIC, payload, 1000, LEN_ACK)
        if not output:
            # Vendor wrapper sends CloseOut(preset,0,0) then CloseOut(preset,v,i)
            time.sleep(0.04)
            self._command(
                CMD_SET_BASIC,
                struct.pack("<BBHHHH", idx, 0, 0, 0, 0, 0),
                1000, LEN_ACK,
            )
            self._command(CMD_SET_BASIC, payload, 1000, LEN_ACK)
        self._last_state.update(
            output=bool(output), v_set=float(v_set),
            i_set=float(i_set), preset=int(preset),
        )

    def get_settings(self) -> dict:
        self._assert_connected()
        # 响应长度随固件变化：APP V1.2 返回 6 字节（含 otp/opp/背光/音量），
        # 其中反接保护/开机自动输出需 APP >= 1.3 才有后两字节。
        # 不写死 expect_len，接受设备实际返回的长度。
        data = self._command(CMD_GET_SYS, b"", 2000)
        otp, opp = struct.unpack_from("<HH", data, 0)
        blk_lev, vol_lev = data[4], data[5]
        en_rep = data[6] if len(data) > 6 else 0
        en_auto = data[7] if len(data) > 7 else 0
        self._settings = {
            "backlight": blk_lev, "volume": vol_lev,
            "opp": opp / 10.0, "otp": otp,
            "reverse_protect": bool(en_rep), "auto_output": bool(en_auto),
            "raw_len": len(data),
        }
        return dict(self._settings)

    def set_settings(
        self, backlight: Optional[int] = None, volume: Optional[int] = None,
        opp: Optional[float] = None, otp: Optional[int] = None,
        reverse_protect: Optional[bool] = None,
        auto_output: Optional[bool] = None,
    ) -> None:
        self._assert_connected()
        s = dict(self._settings or self.get_settings())
        if backlight is not None: s["backlight"] = backlight
        if volume is not None: s["volume"] = volume
        if opp is not None: s["opp"] = opp
        if otp is not None: s["otp"] = otp
        if reverse_protect is not None: s["reverse_protect"] = reverse_protect
        if auto_output is not None: s["auto_output"] = auto_output
        fields = [
            int(s["otp"]) & 0xFFFF,
            round(float(s["opp"]) * 10) & 0xFFFF,
            int(s["backlight"]) & 0xFF,
            int(s["volume"]) & 0xFF,
        ]
        # 仅当设备实际支持 8 字节系统参数（APP >= 1.3）才追加两个开关字节
        raw_len = s.get("raw_len", 8)
        if raw_len >= 8:
            fields += [int(bool(s["reverse_protect"])), int(bool(s["auto_output"]))]
        payload = struct.pack("<HHBB" + "BB" * (len(fields) - 4), *fields)
        self._command(CMD_SET_SYS, payload, 1000, LEN_ACK)
        self._settings = s

    def register_output_info_callback(self, callback) -> None:
        assert callable(callback), "Callback function must be callable"
        self._callback = callback

    def unregister_output_info_callback(self) -> None:
        self._callback = None

    def get_input_voltage(self) -> float:
        """Return the latest input (bus) voltage in volts from telemetry."""
        with self._telemetry_lock:
            return self._last_vin

    def get_output_info(self) -> None:
        """Request one telemetry sample (mirrors vendor GetBasicInfo)."""
        self._assert_connected()
        with self._telemetry_lock:
            self._telemetry_frame = None
            self._telemetry_pending = bool(self._callback)
        with self._io_lock:
            self._write(build_frame(CMD_TELEMETRY, b""))
            deadline = time.monotonic() + 0.5
            while time.monotonic() < deadline:
                with self._telemetry_lock:
                    frame = self._telemetry_frame
                    if frame is not None:
                        self._telemetry_frame = None
                        self._telemetry_pending = False
                        break
                time.sleep(0.002)
        if frame is not None:
            with self._telemetry_lock:
                self._last_vin = self._decode_vin(frame)
            if self._callback:
                try:
                    vout, iout, _ = self._decode_telemetry(frame)
                    self._callback(vout, iout)
                except Exception as e:
                    logger.warning("telemetry callback error: %s", e)


# --------------------------------------------------------------------- CLI

def emit(data: dict, as_json: bool, human: str) -> None:
    if as_json:
        print(json.dumps(data, ensure_ascii=False))
    else:
        print(human)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="dp100.py",
        description="DP100 数控电源 Linux 原生控制工具（/dev/hidraw，无需 Windows DLL）",
    )
    p.add_argument("--json", action="store_true", help="输出 JSON（便于脚本解析）")
    p.add_argument("--device", help="指定 hidraw 设备路径（默认自动探测）")
    p.add_argument("-v", "--verbose", action="store_true", help="显示调试日志")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("info", help="查看设备信息")

    sub.add_parser("status", help="查看当前状态（预设组/输出/设定值/保护值）")

    r = sub.add_parser("read", help="读取遥测：输入电压 VIN / 输出电压 / 输出电流")
    r.add_argument("--samples", type=int, default=1,
                   help="采样次数（默认 1；>1 则逐次打印间隔 0.2s）")

    s = sub.add_parser("set", help="设定输出电压/电流（保持当前输出开关状态）")
    s.add_argument("voltage", type=float, help="电压 V")
    s.add_argument("current", type=float, help="限流 A")
    s.add_argument("--preset", type=int, help="预设组号 0-9（默认跟随当前）")

    on = sub.add_parser("on", help="打开输出并设定电压/电流")
    on.add_argument("voltage", type=float, help="电压 V")
    on.add_argument("current", type=float, help="限流 A")
    on.add_argument("--preset", type=int, help="预设组号 0-9（默认跟随当前）")

    off = sub.add_parser("off", help="关闭输出（安全操作）")
    off.add_argument("--preset", type=int, help="预设组号 0-9（默认跟随当前）")

    sub.add_parser("settings", help="查看系统参数（背光/音量/过功率/过热/保护开关）")

    ss = sub.add_parser("set-settings", help="设置系统参数（未给出的项保持不变）")
    ss.add_argument("--backlight", type=int, choices=range(0, 5), metavar="0-4")
    ss.add_argument("--volume", type=int, choices=range(0, 5), metavar="0-4")
    ss.add_argument("--opp", type=float, help="过功率保护 W")
    ss.add_argument("--otp", type=int, help="过热保护 ℃ (50-80)")
    ss.add_argument("--reverse-protect", type=int, choices=[0, 1], metavar="0|1")
    ss.add_argument("--auto-output", type=int, choices=[0, 1], metavar="0|1")

    preset_p = sub.add_parser("preset", help="预设组操作（get/set/use）")
    pre = preset_p.add_subparsers(dest="preset_cmd")
    pg = pre.add_parser("get", help="读取预设组")
    pg.add_argument("index", type=int, help="组号 0-9")
    ps = pre.add_parser("set", help="写入预设组（组号 1-9，0 只读）")
    ps.add_argument("index", type=int, help="组号 1-9")
    ps.add_argument("voltage", type=float, help="电压 V")
    ps.add_argument("current", type=float, help="电流 A")
    ps.add_argument("ovp", type=float, help="过压保护 V")
    ps.add_argument("ocp", type=float, help="过流保护 A")
    pu = pre.add_parser("use", help="调出预设组（组号 1-9）")
    pu.add_argument("index", type=int, help="组号 1-9")

    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s %(message)s",
    )

    # 连接设备
    path = os.fsencode(args.device) if args.device else None
    try:
        dev = DP100(path=path)
        dev.connect()
    except Exception as e:
        print(f"连接 DP100 失败: {e}", file=sys.stderr)
        return 2

    try:
        cmd = args.cmd
        if cmd == "info":
            data = dev.get_device_info()
            emit(data, args.json,
                 f"设备: {data['device_name']}  硬件 {data['hardware_version']}  "
                 f"APP {data['application_version']}  SN {data['device_SN']}  "
                 f"状态 {data['device_status']}")

        elif cmd == "status":
            data = dev.get_state()
            state = "开" if data["output"] else "关"
            emit(data, args.json,
                 f"预设组 {data['preset']}  输出 {state}  "
                 f"设定 {data['v_set']:.3f}V / {data['i_set']:.3f}A  "
                 f"OVP {data['ovp']:.3f}V  OCP {data['ocp']:.3f}A")

        elif cmd == "read":
            results = []
            box = {}
            def cb(v, i):
                box["vout"] = v
                box["iout"] = i
            dev.register_output_info_callback(cb)
            for n in range(max(1, args.samples)):
                box.clear()
                dev.get_output_info()
                row = {
                    "vin": round(dev.get_input_voltage(), 3),
                    "vout_mV": box.get("vout", 0),
                    "iout_mA": box.get("iout", 0),
                }
                results.append(row)
                if not args.json:
                    print(f"[{n+1}] VIN {row['vin']:.3f}V  "
                          f"VOUT {row['vout_mV']}mV  IOUT {row['iout_mA']}mA")
                if n + 1 < max(1, args.samples):
                    time.sleep(0.2)
            if args.json:
                print(json.dumps(results if len(results) > 1 else results[0],
                                 ensure_ascii=False))

        elif cmd == "set":
            st = dev.get_state()
            dev.set_output(output=st["output"], v_set=args.voltage,
                           i_set=args.current, preset=args.preset)
            data = {"ok": True, "voltage": args.voltage, "current": args.current,
                    "output_kept": st["output"]}
            emit(data, args.json,
                 f"已设定 {args.voltage:.3f}V / {args.current:.3f}A"
                 f"（输出保持 {'开' if st['output'] else '关'}）")

        elif cmd == "on":
            dev.set_output(output=True, v_set=args.voltage,
                           i_set=args.current, preset=args.preset)
            data = {"ok": True, "output": True, "voltage": args.voltage,
                    "current": args.current}
            emit(data, args.json, f"输出已打开：{args.voltage:.3f}V / {args.current:.3f}A")

        elif cmd == "off":
            dev.set_output(output=False, preset=args.preset)
            data = {"ok": True, "output": False}
            emit(data, args.json, "输出已关闭")

        elif cmd == "settings":
            data = dev.get_settings()
            emit(data, args.json,
                 f"背光 {data['backlight']}  音量 {data['volume']}  "
                 f"过功率 {data['opp']:.1f}W  过热 {data['otp']}℃  "
                 f"反接保护 {'开' if data['reverse_protect'] else '关'}  "
                 f"开机自动输出 {'开' if data['auto_output'] else '关'}")

        elif cmd == "set-settings":
            kwargs = {}
            for key in ("backlight", "volume", "opp", "otp",
                        "reverse_protect", "auto_output"):
                val = getattr(args, key, None)
                if val is not None:
                    kwargs[key] = bool(val) if key in ("reverse_protect", "auto_output") else val
            dev.set_settings(**kwargs)
            data = {"ok": True, "settings": dev.get_settings()}
            emit(data, args.json, f"系统参数已更新：{kwargs}")

        elif cmd == "preset":
            if args.preset_cmd == "get":
                data = dev.get_preset(args.index)
                emit({"index": args.index, **data}, args.json,
                     f"预设组 {args.index}：{data['v_set']:.3f}V / "
                     f"{data['i_set']:.3f}A  OVP {data['ovp']:.3f}V  OCP {data['ocp']:.3f}A")
            elif args.preset_cmd == "set":
                dev.set_preset(args.index, args.voltage, args.current,
                               args.ovp, args.ocp)
                data = {"ok": True, "index": args.index, "voltage": args.voltage,
                        "current": args.current, "ovp": args.ovp, "ocp": args.ocp}
                emit(data, args.json, f"预设组 {args.index} 已写入")
            elif args.preset_cmd == "use":
                dev.use_preset(args.index)
                data = {"ok": True, "index": args.index}
                emit(data, args.json, f"已调出预设组 {args.index}")
            else:
                build_parser().parse_args(["preset", "--help"])
                return 1
        else:
            build_parser().print_help()
            return 1
        return 0
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1
    finally:
        dev.disconnect()


if __name__ == "__main__":
    sys.exit(main())
