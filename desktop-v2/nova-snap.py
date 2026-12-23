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
X11.XCreateSimpleWindow.restype = ctypes.c_ulong
X11.XCreateSimpleWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_ulong, ctypes.c_ulong]
X11.XDestroyWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
X11.XMapWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
X11.XUnmapWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
X11.XMoveResizeWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int,
                                  ctypes.c_uint, ctypes.c_uint]
X11.XFlush.argtypes = [ctypes.c_void_p]
X11.XDefaultColormap.restype = ctypes.c_ulong
X11.XDefaultColormap.argtypes = [ctypes.c_void_p, ctypes.c_int]
X11.XDefaultDepth.restype = ctypes.c_int
X11.XDefaultDepth.argtypes = [ctypes.c_void_p, ctypes.c_int]
X11.XChangeWindowAttributes.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p]
X11.XInternAtom.restype = ctypes.c_ulong
X11.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
X11.XChangeProperty.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong,
                                ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
X11.XParseColor.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_char_p, ctypes.c_void_p]
X11.XAllocColor.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]


class _XColor(ctypes.Structure):
    _fields_ = [("pixel", ctypes.c_ulong), ("red", ctypes.c_ushort), ("green", ctypes.c_ushort),
                ("blue", ctypes.c_ushort), ("flags", ctypes.c_ubyte), ("pad", ctypes.c_ubyte)]


class _XSetWindowAttributes(ctypes.Structure):
    _fields_ = [("background_pixmap", ctypes.c_ulong), ("background_pixel", ctypes.c_ulong),
                ("border_pixmap", ctypes.c_ulong), ("border_pixel", ctypes.c_ulong),
                ("bit_gravity", ctypes.c_int), ("win_gravity", ctypes.c_int),
                ("backing_store", ctypes.c_int), ("backing_planes", ctypes.c_ulong),
                ("backing_pixel", ctypes.c_ulong), ("save_under", ctypes.c_int),
                ("event_mask", ctypes.c_long), ("do_not_propagate_mask", ctypes.c_long),
                ("override_redirect", ctypes.c_int), ("colormap", ctypes.c_ulong),
                ("cursor", ctypes.c_ulong)]


class SnapPreview:
    """原生 X11 吸附预览：4 条细边框 + 顶部半透明提示条，override-redirect 不抢焦点。"""

    def __init__(self, dpy, root):
        self.dpy = dpy
        self.root = root
        self.wins = []
        self.visible = False
        self.color = self._alloc_color("#5b7cff")
        self.hint_color = self._alloc_color("#3b6bff")
        for _ in range(5):
            win = X11.XCreateSimpleWindow(dpy, root, 0, 0, 1, 1, 0, self.color, self.color)
            self._override(win)
            self._opacity(win, 0x88 if len(self.wins) < 4 else 0xd8)
            self.wins.append(win)

    def _alloc_color(self, name):
        try:
            cmap = X11.XDefaultColormap(self.dpy, 0)
            c = _XColor()
            X11.XParseColor(self.dpy, cmap, name.encode(), ctypes.byref(c))
            X11.XAllocColor(self.dpy, cmap, ctypes.byref(c))
            return int(c.pixel)
        except Exception:
            return 0xFFFFFF

    def _override(self, win):
        try:
            attrs = _XSetWindowAttributes()
            attrs.override_redirect = 1
            attrs.background_pixel = self.color
            X11.XChangeWindowAttributes(self.dpy, win, (1 << 1) | (1 << 9), ctypes.byref(attrs))
        except Exception:
            pass

    def _opacity(self, win, alpha):
        try:
            atom = X11.XInternAtom(self.dpy, b"_NET_WM_WINDOW_OPACITY", 0)
            val = ctypes.c_ulong(alpha)
            X11.XChangeProperty(self.dpy, win, atom, 6, 32, 0, ctypes.byref(val), 1)
        except Exception:
            pass

    def show(self, x, y, w, h, label=""):
        t = 6
        rects = [
            (x, y, w, t), (x, y + h - t, w, t),
            (x, y, t, h), (x + w - t, y, t, h),
            (x + max(8, w // 2 - 90), y + 10, min(180, max(60, w - 16)), 28),
        ]
        for i, (rx, ry, rw, rh) in enumerate(rects):
            win = self.wins[i]
            X11.XMoveResizeWindow(self.dpy, win, int(rx), int(ry), max(1, int(rw)), max(1, int(rh)))
            X11.XMapWindow(self.dpy, win)
        self.visible = True
        X11.XFlush(self.dpy)

    def hide(self):
        if not self.visible:
            return
        for win in self.wins:
            X11.XUnmapWindow(self.dpy, win)
        X11.XFlush(self.dpy)
        self.visible = False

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
    if mode == "top":
        return place(wid, ax, top, aw, top + (limit - top) // 2)
    if mode == "bottom":
        return place(wid, ax, top + (limit - top) // 2 + 4, aw, limit)
    if mode in ("topleft", "tl"):
        return place(wid, ax, top, half - 4, top + (limit - top) // 2)
    if mode in ("topright", "tr"):
        return place(wid, ax + half + 4, top, half - 4, top + (limit - top) // 2)
    if mode in ("bottomleft", "bl"):
        return place(wid, ax, top + (limit - top) // 2 + 4, half - 4, limit)
    if mode in ("bottomright", "br"):
        return place(wid, ax + half + 4, top + (limit - top) // 2 + 4, half - 4, limit)
    return False


def run_cli(mode, wid=None):
    wid = wid or active_window()
    if not wid:
        return 1
    wm("-i", "-a", wid)
    time.sleep(0.2)
    snap(wid, mode)
    return 0


def zone_rect(zone, ax, ay, aw, ah):
    top = ay + 2
    limit = ay + ah
    half = aw // 2
    mid = top + (limit - top) // 2
    if zone == "max":
        return ax, top, aw, limit - top
    if zone == "left":
        return ax, top, half - 4, limit - top
    if zone == "right":
        return ax + half + 4, top, half - 4, limit - top
    if zone == "top":
        return ax, top, aw, mid - top
    if zone == "bottom":
        return ax, mid + 4, aw, limit - mid - 4
    if zone in ("tl", "topleft"):
        return ax, top, half - 4, mid - top
    if zone in ("tr", "topright"):
        return ax + half + 4, top, half - 4, mid - top
    if zone in ("bl", "bottomleft"):
        return ax, mid + 4, half - 4, limit - mid - 4
    if zone in ("br", "bottomright"):
        return ax + half + 4, mid + 4, half - 4, limit - mid - 4
    return None


def zone_at(x, y, W, H):
    EDGEZ = 16
    CORNER = 120
    if x <= CORNER and y <= CORNER:
        return "tl"
    if x >= W - CORNER and y <= CORNER:
        return "tr"
    if x <= CORNER and y >= H - CORNER:
        return "bl"
    if x >= W - CORNER and y >= H - CORNER:
        return "br"
    if x <= EDGEZ:
        return "left"
    if x >= W - EDGEZ - 1:
        return "right"
    if y <= EDGEZ:
        return "top"
    if y >= H - EDGEZ - 1:
        return "bottom"
    return ""


def daemon():
    dpy = X11.XOpenDisplay(None)
    if not dpy:
        return 1
    root = X11.XDefaultRootWindow(dpy)
    root_ret = ctypes.c_ulong()
    child = ctypes.c_ulong()
    rx, ry, wx, wy = (ctypes.c_int() for _ in range(4))
    mask = ctypes.c_uint()
    preview = SnapPreview(dpy, root)

    pressed = False
    start_geom = None
    start_pt = (0, 0)
    start_t = 0.0
    last_move_t = 0.0
    current_zone = ""
    last_snap_t = 0.0
    wid = None

    while True:
        try:
            X11.XQueryPointer(dpy, root, ctypes.byref(root_ret), ctypes.byref(child),
                              ctypes.byref(rx), ctypes.byref(ry), ctypes.byref(wx),
                              ctypes.byref(wy), ctypes.byref(mask))
            left = bool(mask.value & (1 << 8))
            now = time.time()
            px, py = wx.value, wy.value
            if left and not pressed:
                pressed = True
                wid = active_window()
                start_geom = geom(wid) if wid else None
                start_pt = (px, py)
                start_t = now
                last_move_t = now
                current_zone = ""
            elif left:
                if now - last_move_t > 0.05:
                    last_move_t = now
                # 拖动过程中实时显示吸附预览：以指针移动距离判定（小窗口拖到边缘也能触发）
                if start_geom and wid and now - start_t > 0.10:
                    dx, dy = px - start_pt[0], py - start_pt[1]
                    ax, ay, aw, ah = workarea()
                    # 工作区坐标：底部贴任务栏上沿，四角/边缘都按真实可用区计算
                    zone = zone_at(px - ax, py - ay, aw, ah)
                    if (dx * dx + dy * dy > 18 * 18) or (abs(px - start_pt[0]) + abs(py - start_pt[1]) > 24):
                        if zone != current_zone:
                            current_zone = zone
                            if zone:
                                rect = zone_rect(zone, ax, ay, aw, ah)
                                if rect:
                                    preview.show(*rect)
                            else:
                                preview.hide()
                    elif current_zone:
                        current_zone = ""
                        preview.hide()
            elif pressed:
                pressed = False
                preview.hide()
                if current_zone and wid and start_geom:
                    if now - last_snap_t > 0.35:
                        g = geom(wid)
                        dx, dy = px - start_pt[0], py - start_pt[1]
                        pointer_dragged = (dx * dx + dy * dy) > 18 * 18
                        win_moved = bool(g and (abs(g[0] - start_geom[0]) > 20 or
                                                abs(g[1] - start_geom[1]) > 20 or
                                                abs(g[2] - start_geom[2]) > 30 or
                                                abs(g[3] - start_geom[3]) > 30))
                        if pointer_dragged or win_moved:
                            last_snap_t = time.time()
                            snap(wid, current_zone)
                current_zone = ""
                wid = None
        except Exception:
            preview.hide()
        time.sleep(0.06)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "daemon":
        sys.exit(daemon())
    elif len(sys.argv) > 1:
        sys.exit(run_cli(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
