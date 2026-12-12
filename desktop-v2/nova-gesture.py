#!/usr/bin/python3
"""三指横向滑动切换桌面。

直接读 /dev/input/event* 的多点触控事件（需要 root）：统计同时按下的触点，
三指一起横向移动超过阈值、并在 1 秒内抬起，就切到下一个/上一个桌面。
QEMU 里没有触摸板，本进程会空转；真机笔记本触摸板可用。
"""
import glob
import os
import select
import struct
import subprocess
import time

EV_SYN, EV_KEY, EV_ABS = 0, 1, 3
SYN_REPORT = 0
ABS_MT_SLOT = 0x2f
ABS_MT_TRACKING_ID = 0x39
ABS_MT_POSITION_X = 0x35
FMT = "llHHi"
SIZE = struct.calcsize(FMT)

THRESHOLD = 140      # 三指平均位移超过这个像素算一次滑动
MAX_MS = 1200        # 超过这个时长不算滑动
COOLDOWN = 1.2


def touch_devices():
    """从 /proc/bus/input/devices 里挑出带 ABS_MT_SLOT 的输入设备。"""
    out, devs, buf = [], [], {}
    try:
        with open("/proc/bus/input/devices", encoding="utf-8", errors="replace") as f:
            text = f.read()
    except Exception:
        return []
    for block in text.split("\n\n"):
        if "Handlers=" not in block:
            continue
        name = ""
        for line in block.splitlines():
            if line.startswith("N: Name="):
                name = line.split("=", 1)[1].strip('"')
        if not any(k in name.lower() for k in ("touchpad", "touch pad", "synaptics", "elan",
                                               "alps", "trackpad", "precision")):
            continue
        for line in block.splitlines():
            if line.startswith("H: Handlers="):
                for tok in line.split("=", 1)[1].split():
                    if tok.startswith("event"):
                        devs.append("/dev/input/" + tok)
    return devs


def run(action):
    try:
        subprocess.run(["nova-desk", action], timeout=3,
                       env=dict(os.environ, DISPLAY=os.environ.get("DISPLAY", ":0")))
    except Exception:
        pass


def main():
    fds = {}
    for path in touch_devices():
        try:
            fds[os.open(path, os.O_RDONLY | os.O_NONBLOCK)] = {"slots": {}, "cur": 0}
        except Exception:
            continue
    if not fds:
        print("no touchpad found; gesture daemon idle", flush=True)
        while True:
            time.sleep(3600)

    print("gesture daemon watching: %d device(s)" % len(fds), flush=True)
    start = None
    last_fire = 0.0
    while True:
        try:
            ready, _, _ = select.select(list(fds), [], [], 1.0)
        except Exception:
            time.sleep(0.2)
            continue
        for fd in ready:
            st = fds[fd]
            try:
                data = os.read(fd, SIZE * 64)
            except Exception:
                continue
            for off in range(0, len(data) - SIZE + 1, SIZE):
                _, _, etype, code, value = struct.unpack(FMT, data[off:off + SIZE])
                if etype == EV_ABS:
                    if code == ABS_MT_SLOT:
                        st["cur"] = value
                    elif code == ABS_MT_TRACKING_ID:
                        slot = st["slots"].setdefault(st["cur"], {"x": 0, "on": False})
                        slot["on"] = value >= 0
                    elif code == ABS_MT_POSITION_X:
                        slot = st["slots"].setdefault(st["cur"], {"x": 0, "on": False})
                        slot["x"] = value
                elif etype == EV_SYN and code == SYN_REPORT:
                    active = [s for s in st["slots"].values() if s["on"]]
                    n = len(active)
                    now = time.time()
                    if n >= 3:
                        cx = sum(s["x"] for s in active[:3]) / 3
                        st["last_cx"] = cx
                        if start is None:
                            start = (cx, now)
                    elif start is not None and n < 3:
                        dx = st.get("last_cx", start[0]) - start[0]
                        if n == 0 and abs(dx) >= THRESHOLD and (now - start[1]) * 1000 < MAX_MS:
                            if now - last_fire > COOLDOWN:
                                run("next" if dx > 0 else "prev")
                                last_fire = now
                        start = None
        time.sleep(0.002)


if __name__ == "__main__":
    main()
