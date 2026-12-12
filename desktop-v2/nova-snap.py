#!/usr/bin/python3
"""ploxOS 窗口吸附：拖到屏幕边缘松手即分屏；也可用命令行触发。

用法：
  nova-snap.py daemon        后台监听拖拽，释放时吸附
  nova-snap.py left|right|max|center|topleft|topright  作用于当前活动窗口
"""
import ctypes
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

DOCK_RESERVE = 56    # 底部任务栏 48 + 8 间隙
EDGE = 12            # 距边缘多少像素内算触发

X11 = ctypes.CDLL("libX11.so.6")
X11.XOpenDisplay.restype = ctypes.c_void_p
X11.XDefaultRootWindow.restype = ctypes.c_ulong
X11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
X11.XQueryPointer.argtypes = [ctypes.c_void_p, ctypes.c_ulong,
                              ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong),
                              ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
                              ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
                              ctypes.POINTER(ctypes.c_uint)]
X11.XDisplayWidth.argtypes = [ctypes.c_void_p, ctypes.c_int]
X11.XDisplayHeight.argtypes = [ctypes.c_void_p, ctypes.c_int]

DISPLAY = os.environ.get("DISPLAY", ":0")
ENV = dict(os.environ, DISPLAY=DISPLAY)


def wm(*args, timeout=4):
    try:
        return subprocess.run(["wmctrl"] + list(args), capture_output=True, text=True,
                              timeout=timeout, env=ENV).stdout
    except Exception:
        return ""


def screen_size():
    try:
        xr = subprocess.run(["xrandr"], capture_output=True, text=True, timeout=4,
                            env=ENV).stdout
        m = re.search(r"current (\d+) x (\d+)", xr)
        if m:
            return int(m.group(1)), int(m.group(2))
    except Exception:
        pass
    out = wm("-d")
    m = re.search(r"DG: (\d+)x(\d+)", out)
    if m:
        return int(m.group(1)), int(m.group(2))
    return 1920, 1080


def active_window():
    try:
        out = subprocess.run(["xprop", "-root", "_NET_ACTIVE_WINDOW"], capture_output=True,
                             text=True, timeout=3, env=ENV).stdout
        m = re.search(r"(0x[0-9a-fA-F]+)", out)
        return m.group(1) if m else None
    except Exception:
        return None


def workarea():
    """读 _NET_WORKAREA：窗口可用的区域（任务栏已占掉底部 48px）。"""
    try:
        out = subprocess.run(["xprop", "-root", "_NET_WORKAREA"], capture_output=True,
                             text=True, timeout=3, env=ENV).stdout
        nums = [int(x) for x in re.findall(r"-?\d+", out)]
        if len(nums) >= 4 and nums[2] > 0 and nums[3] > 0:
            return nums[0], nums[1], nums[2], nums[3]
    except Exception:
        pass
    W, H = screen_size()
    return 0, 0, W, H - DOCK_RESERVE


def geom(wid):
    for line in wm("-lG").splitlines():
        p = line.split(None, 7)
        if len(p) >= 7 and p[0] == wid:
            return int(p[2]), int(p[3]), int(p[4]), int(p[5])
    return None


def move(wid, x, y, w, h, tries=4):
    if wid:
        wm("-i", "-a", wid)
        time.sleep(0.15)
    for _ in range(tries):
        wm("-i", "-r", wid, "-b", "remove,maximized_vert,maximized_horz,fullscreen")
        wm("-i", "-r", wid, "-e", "0,%d,%d,%d,%d" % (x, y, w, h))
        time.sleep(0.35)
        g = geom(wid)
        if g and abs(g[2] - w) <= 40 and abs(g[3] - h) <= 40:
            return True
    return False


def place(wid, x, top, w, limit):
    """把窗口放到 x/top，宽 w，并保证「含标题栏的整窗」底边不超过 limit。

    wmctrl 的 y 作用于窗框、height 作用于客户区，所以要先放一次量出标题栏高度，
    再按 limit 反推客户区高度——否则窗口下沿会伸进任务栏里。
    """
    move(wid, x, top, w, max(200, limit - top - 40), tries=2)
    g = geom(wid)
    if not g:
        return False
    off = max(0, g[1] - top)
    h = max(200, limit - top - off)
    if abs(h - g[3]) <= 4:
        return True
    move(wid, x, top, w, h, tries=3)
    g = geom(wid)
    return bool(g) and g[1] + g[3] <= limit + 2


def snap(wid, mode):
    ax, ay, aw, ah = workarea()
    top = ay + 2
    limit = ay + ah              # 底边紧贴任务栏上沿，不留缝
    half = aw // 2
    if mode == "max":
        return place(wid, ax, top, aw, limit)
    if mode == "left":
        return place(wid, ax, top, half - 4, limit)
    if mode == "right":
        return place(wid, ax + half + 4, top, half - 4, limit)
    if mode == "center":
        w = int(aw * 0.47)
        return place(wid, ax + (aw - w) // 2, top + 24, w, limit)
    if mode == "topleft":
        return place(wid, ax, top, half - 4, top + (limit - top) // 2)
    if mode == "topright":
        return place(wid, ax + half + 4, top, half - 4, top + (limit - top) // 2)
    return False


def run_cli(mode, wid=None):
    wid = wid or active_window()
    if not wid:
        return 1
    wm("-i", "-a", wid)
    time.sleep(0.2)
    snap(wid, mode)
    return 0


def daemon():
    dpy = X11.XOpenDisplay(None)
    if not dpy:
        return 1
    root = X11.XDefaultRootWindow(dpy)
    root_ret = ctypes.c_ulong()
    child = ctypes.c_ulong()
    rx, ry, wx, wy = (ctypes.c_int() for _ in range(4))
    mask = ctypes.c_uint()

    pressed = False
    start_geom = None
    last_move = 0

    while True:
        X11.XQueryPointer(dpy, root, ctypes.byref(root_ret), ctypes.byref(child),
                          ctypes.byref(rx), ctypes.byref(ry), ctypes.byref(wx),
                          ctypes.byref(wy), ctypes.byref(mask))
        left = bool(mask.value & (1 << 8))
        if left and not pressed:
            pressed = True
            wid = active_window()
            start_geom = geom(wid) if wid else None
            last_move = time.time()
        elif left:
            last_move = time.time()
        elif pressed:
            pressed = False
            if time.time() - last_move > 0.6 and start_geom:
                W, H = screen_size()
                x, y = wx.value, wy.value
                wid = active_window()
                if wid and geom(wid):
                    g = geom(wid)
                    moved = g and (abs(g[0] - start_geom[0]) > 60 or abs(g[1] - start_geom[1]) > 60)
                    if moved:
                        if x <= EDGE:
                            snap(wid, "left")
                        elif x >= W - EDGE - 1:
                            snap(wid, "right")
                        elif y <= EDGE:
                            snap(wid, "max")
        time.sleep(0.12)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "daemon":
        sys.exit(daemon())
    elif len(sys.argv) > 1:
        sys.exit(run_cli(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
