#!/usr/bin/python3
"""ploxOS 任务栏（Windows 11 风格）：整条贴底、图标居中、右侧托盘显示天气与时间。

设计约束：
- 不依赖合成器：整条栏用不透明深色，绝不用半透明（无合成器时 alpha 会变黑边）。
- 占满屏幕宽度，高度 48px，贴底；Openbox 的 <margins> 把工作区让出 48px，
  所以最大化窗口不会压到任务栏（不重叠）。
- 类型提示 DOCK + keep_above，保证盖在应用窗口之上；不接受焦点、不进任务栏。
"""
import cairo
import json
import os
import subprocess
import threading
import time
import urllib.request

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk

API = "http://127.0.0.1:8765"
BAR_H = 48

ITEMS = [
    ("nova", "应用中心", "apps", "panel", "apps"),
    ("market", "应用市场", "panel", "market"),
    ("files", "文件", "panel", "files"),
    ("terminal", "终端", "panel", "terminal"),
    ("browser", "浏览器", "launch", "browser"),
    ("settings", "设置", "panel", "settings"),
]


def post(path, payload):
    """所有后端请求都放到后台线程，GTK 主循环绝不等网络。"""
    def worker():
        try:
            req = urllib.request.Request(API + path, data=json.dumps(payload).encode(),
                                         headers={"Content-Type": "application/json"},
                                         method="POST")
            urllib.request.urlopen(req, timeout=2).read()
        except Exception:
            pass
    threading.Thread(target=worker, daemon=True).start()


def icon_desk(cr, s):
    """任务视图：两个叠起来的窗口。"""
    r = s * 0.10
    for x, y, w, h in ((s * 0.08, s * 0.26, s * 0.56, s * 0.50),
                       (s * 0.34, s * 0.14, s * 0.58, s * 0.52)):
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -1.5708, 0)
        cr.arc(x + w - r, y + h - r, r, 0, 1.5708)
        cr.arc(x + r, y + h - r, r, 1.5708, 3.1416)
        cr.arc(x + r, y + r, r, 3.1416, 4.7124)
        cr.close_path()
        cr.stroke()


def icon_nova(cr, s):
    """四个小方块 + 中心方块，呼应桌面 logo。"""
    r = s * 0.12
    cell = s * 0.34
    for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        x = s * 0.11 + dx * (cell + s * 0.09)
        y = s * 0.11 + dy * (cell + s * 0.09)
        cr.new_sub_path()
        cr.arc(x + r, y + r, r, 3.14159, 2.0944)
        cr.arc(x + cell - r, y + r, r, 4.7124, 3.6652)
        cr.arc(x + cell - r, y + cell - r, r, 0.0, 5.236)
        cr.arc(x + r, y + cell - r, r, 1.5708, 0.5236)
        cr.close_path()
    cr.fill()


def icon_files(cr, s):
    """文件夹。"""
    cr.new_sub_path()
    cr.move_to(s * 0.10, s * 0.28)
    cr.line_to(s * 0.42, s * 0.28)
    cr.line_to(s * 0.50, s * 0.18)
    cr.line_to(s * 0.90, s * 0.18)
    cr.line_to(s * 0.90, s * 0.82)
    cr.line_to(s * 0.10, s * 0.82)
    cr.close_path()
    cr.fill()


def icon_terminal(cr, s):
    """>_ 终端。"""
    cr.set_line_width(s * 0.10)
    cr.set_line_cap(1)  # cairo.LINE_CAP_ROUND
    cr.move_to(s * 0.16, s * 0.28)
    cr.line_to(s * 0.40, s * 0.50)
    cr.line_to(s * 0.16, s * 0.72)
    cr.stroke()
    cr.move_to(s * 0.50, s * 0.72)
    cr.line_to(s * 0.84, s * 0.72)
    cr.stroke()


def icon_browser(cr, s):
    """地球：圆 + 经纬线。"""
    c = s / 2
    cr.set_line_width(s * 0.085)
    cr.arc(c, c, s * 0.38, 0, 6.2832)
    cr.stroke()
    cr.save()
    cr.translate(c, c)
    cr.scale(0.55, 1.0)
    cr.arc(0, 0, s * 0.38, 0, 6.2832)
    cr.restore()
    cr.stroke()
    cr.move_to(s * 0.12, c)
    cr.line_to(s * 0.88, c)
    cr.stroke()


def icon_settings(cr, s):
    """齿轮（八齿简化版）。"""
    import math
    c = s / 2
    r_out = s * 0.38
    r_in = s * 0.28
    cr.new_sub_path()
    for i in range(8):
        a0 = i * math.pi / 4
        for a, r in ((a0 - 0.20, r_in), (a0 - 0.11, r_out),
                     (a0 + 0.11, r_out), (a0 + 0.20, r_in)):
            cr.line_to(c + math.cos(a) * r, c + math.sin(a) * r)
    cr.close_path()
    cr.fill()
    cr.set_source_rgb(*HOLE)
    cr.arc(c, c, s * 0.13, 0, 6.2832)
    cr.fill()


def icon_store(cr, s):
    """购物袋：袋身 + 提手。"""
    import math
    w, h = s * 0.66, s * 0.52
    x, y = (s - w) / 2, s * 0.36
    rrect(cr, x, y, w, h, s * 0.10)
    cr.fill()
    cr.set_line_width(s * 0.075)
    cr.arc(s / 2, y + s * 0.04, s * 0.18, math.pi * 1.06, math.pi * 1.94)
    cr.stroke()


HOLE = [0.5, 0.5, 0.5]

ICONS = {"desk": icon_desk, "nova": icon_nova, "market": icon_store, "files": icon_files,
         "terminal": icon_terminal, "browser": icon_browser, "settings": icon_settings}


COLORS = {
    "nova": ("#c0a8ff", "#7c5cff"),
    "market": ("#ffd08a", "#ff8a3d"),
    "files": ("#7fb2ff", "#3b6bff"),
    "terminal": ("#4a5568", "#1d2433"),
    "browser": ("#ffb36b", "#ff7a3d"),
    "settings": ("#a9b8cc", "#6b7a94"),
    "desk": ("#dfe8f7", "#c3d3ec"),
}


def hexrgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def rrect(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -1.5708, 0)
    cr.arc(x + w - r, y + h - r, r, 0, 1.5708)
    cr.arc(x + r, y + h - r, r, 1.5708, 3.1416)
    cr.arc(x + r, y + r, r, 3.1416, 4.7124)
    cr.close_path()


class IconButton(Gtk.Button):
    """用 cairo 画图标：桌面同款彩色渐变圆角方块 + 白色图形，不依赖图标主题与字体。"""

    def __init__(self, kind, size=40):
        super().__init__()
        self.set_relief(Gtk.ReliefStyle.NONE)
        self.set_size_request(size, size)
        self.get_style_context().add_class("tb-btn")
        self.area = Gtk.DrawingArea()
        self.area.set_size_request(size, size)
        self.area.connect("draw", self.on_draw, kind)
        self.add(self.area)

    def on_draw(self, w, cr, kind):
        alloc = w.get_allocation()
        s = min(alloc.width, alloc.height)
        ox = (alloc.width - s) / 2
        oy = (alloc.height - s) / 2
        c1, c2 = COLORS[kind]
        if kind == "desk":
            cr.set_source_rgb(0.30, 0.36, 0.47)
            ICONS[kind](cr, s * 0.62)
            return False
        grad = cairo.LinearGradient(ox, oy, ox + s, oy + s)
        grad.add_color_stop_rgb(0, *hexrgb(c1))
        grad.add_color_stop_rgb(1, *hexrgb(c2))
        cr.set_source(grad)
        rrect(cr, ox, oy, s, s, s * 0.27)
        cr.fill()
        a, b = hexrgb(c1), hexrgb(c2)
        HOLE[:] = [(a[i] + b[i]) / 2 for i in range(3)]
        cr.save()
        cr.translate(ox + s * 0.19, oy + s * 0.19)
        cr.set_source_rgba(1, 1, 1, 0.96)
        ICONS[kind](cr, s * 0.62)
        cr.restore()
        return False


class Taskbar(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_accept_focus(False)
        self.set_focus_on_map(False)
        self.set_keep_above(True)
        self.stick()

        css = Gtk.CssProvider()
        css.load_from_data(b"""
        window, .tbbar { background-color: #f6f9ff; }
        .tbbar { border-top: 1px solid #e2eaf7; }
        .tb-btn { background: transparent; border: none; border-radius: 9px;
                  padding: 0; box-shadow: none; }
        .tb-btn:hover { background-color: #e2ecfb; }
        .tb-btn:active { background-color: #d2e0f7; }
        .tray { color: #4a5a74; font-size: 12px; }
        .clock { color: #1f2c40; font-size: 13px; }
        .sub { color: #7c8ca5; font-size: 11px; }
        .ime-btn { background: #e8f0fd; color: #1f4f8f; border: 1px solid #cfe0f7;
                   border-radius: 8px; padding: 1px 7px; font-size: 13px; min-height: 26px; }
        .ime-btn:hover { background: #d7e7fc; }
        .panic-btn { background: #fff0ee; color: #b3261e; border: 1px solid #f3c7c1;
                     border-radius: 8px; padding: 1px 7px; font-size: 13px; min-height: 26px; }
        .panic-btn:hover { background: #ffe0db; }
        """)
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(), css,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        # 底部整条底色
        self.w = 1920
        self.bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.bar.get_style_context().add_class("tbbar")

        # 居中的图标区
        center = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        center.set_halign(Gtk.Align.CENTER)
        center.set_valign(Gtk.Align.CENTER)
        self.pager = IconButton("desk", 38)
        self.pager.set_tooltip_text("任务视图（切换桌面）")
        self.pager.connect("clicked", lambda *_: post("/api/desk/switch", {"delta": 1}))
        center.pack_start(self.pager, False, False, 0)

        for item in ITEMS:
            kind, tip, action, target = item[0], item[1], item[-2], item[-1]
            btn = IconButton(kind)
            btn.set_tooltip_text(tip)
            btn.connect("clicked", self.on_click, action, target)
            center.pack_start(btn, False, False, 0)

        # 右侧托盘：天气 + 时间日期
        tray = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        tray.set_halign(Gtk.Align.END)
        tray.set_valign(Gtk.Align.CENTER)
        tray.set_margin_end(16)

        # 输入法 / 虚拟键盘 / 重启所有应用：任务栏原生按钮不依赖 Web 后端。
        self.ime = Gtk.Button(label="中")
        self.ime.get_style_context().add_class("ime-btn")
        self.ime.set_tooltip_text("切换中文输入法（fcitx5）")
        self.ime.set_focus_on_click(False)
        self.ime.connect("clicked", lambda *_: self.toggle_ime())
        tray.pack_start(self.ime, False, False, 0)

        self.kbd = Gtk.Button(label="⌨")
        self.kbd.get_style_context().add_class("ime-btn")
        self.kbd.set_tooltip_text("打开屏幕键盘")
        self.kbd.set_focus_on_click(False)
        self.kbd.connect("clicked", lambda *_: self.open_keyboard())
        tray.pack_start(self.kbd, False, False, 0)

        self.panic = Gtk.Button(label="↻")
        self.panic.get_style_context().add_class("panic-btn")
        self.panic.set_tooltip_text("重启所有应用（Ctrl+Alt+R）")
        self.panic.set_focus_on_click(False)
        self.panic.connect("clicked", lambda *_: self.panic_all())
        tray.pack_start(self.panic, False, False, 0)

        self.wx = Gtk.Label(label="--°")
        self.wx.get_style_context().add_class("tray")
        tray.pack_start(self.wx, False, False, 0)

        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.clock = Gtk.Label(label="")
        self.clock.get_style_context().add_class("clock")
        self.clock.set_halign(Gtk.Align.END)
        self.date = Gtk.Label(label="")
        self.date.get_style_context().add_class("sub")
        self.date.set_halign(Gtk.Align.END)
        right.pack_start(self.clock, False, False, 0)
        right.pack_start(self.date, False, False, 0)
        tray.pack_start(right, False, False, 0)

        overlay = Gtk.Overlay()
        overlay.add(center)
        overlay.add_overlay(tray)
        self.bar.pack_start(overlay, True, True, 0)
        self.add(self.bar)

        self.connect("destroy", Gtk.main_quit)
        self.gate_hidden = False
        self._shown = False
        self._reveal_t0 = time.time()
        self._slide_step = 0
        self._last_clock = (None, None)
        # v4.24：先不显示任务栏，等 Web 桌面首帧就绪（/tmp/ploxos-shell-ready）后再滑入；
        # 开机显示顺序固定为：壁纸/桌面内容 → 顶栏与灵动岛 → 底部任务栏。
        self.tick()
        GLib.timeout_add(150, self.wait_shell_ready)
        GLib.timeout_add(900, self.tick_desk)
        GLib.timeout_add(500, self.fetch_weather)
        GLib.timeout_add_seconds(5, self.tick)
        GLib.timeout_add_seconds(600, self.fetch_weather)
        GLib.timeout_add_seconds(2, self.guard)
        GLib.timeout_add_seconds(1, self.watch_gate)

    def wait_shell_ready(self):
        """等 Web 桌面真正画出首帧后再显示任务栏（避免先出任务栏+空白桌面）。

        兜底规则（v4.24 修复）：只有 nova-shell 进程尚未存活超过 8 秒，
        或等待超过 75 秒仍未收到就绪标记时才兜底显示；不再用 3 秒硬超时，
        否则 TCG/低配机器上 WebKit 首帧较慢时任务栏会抢在桌面前面出现。
        """
        if self._shown:
            return False
        try:
            if os.path.exists("/tmp/ploxos-gate"):
                # 有账户且处于锁屏/登录门禁：任务栏保持隐藏，由 watch_gate 接管
                self.gate_hidden = True
                self._shown = True
                return False
            if os.path.exists("/tmp/ploxos-shell-ready"):
                self.reveal()
                return False
            waited = time.time() - self._reveal_t0
            shell_alive = os.path.exists("/tmp/ploxos-shell-alive")
            if (not shell_alive and waited > 8.0) or waited > 75.0:
                self.reveal()
                return False
        except Exception:
            pass
        return True

    def reveal(self):
        """任务栏滑入动画（6 步 16ms，约 100ms），随后登记 strut 占位。"""
        if self._shown and getattr(self, "_reveal_done", False):
            return
        self._shown = True
        self._reveal_done = True
        try:
            w, h = self.screen_size()
            self.set_size_request(w, BAR_H)
            self.move(0, h - BAR_H + 34)
            self.show_all()
            self.set_keep_above(True)
            self._slide_step = 0
            GLib.timeout_add(16, self._slide_step_cb)
        except Exception:
            try:
                self.show_all()
                self.reposition()
            except Exception:
                pass
        try:
            with open("/tmp/ploxos-boot.log", "a") as f:
                f.write("taskbar_reveal_epoch_ms=%d\n" % int(time.time() * 1000))
        except Exception:
            pass

    def _slide_step_cb(self):
        self._slide_step += 1
        total = 6
        p = min(1.0, self._slide_step / float(total))
        ease = 1 - (1 - p) ** 2
        try:
            w, h = self.screen_size()
            self.move(0, int((h - BAR_H + 34) - 34 * ease))
            if p >= 1:
                self.reposition()
                return False
        except Exception:
            return False
        return True

    def watch_gate(self):
        """登录页/锁屏时隐藏原生任务栏，避免盖在 Web 锁屏上方。"""
        try:
            hidden = os.path.exists("/tmp/ploxos-gate")
            if hidden != self.gate_hidden:
                self.gate_hidden = hidden
                if hidden:
                    self.hide()
                else:
                    self.show_all()
                    self.reposition()
                    self.set_keep_above(True)
        except Exception:
            pass
        return True

    def screen_size(self):
        d = Gdk.Display.get_default()
        mon = d.get_primary_monitor() or d.get_monitor(0)
        g = mon.get_geometry()
        return g.width, g.height

    def set_strut(self):
        """把任务栏登记成「占位条」，Openbox 因此把工作区让出 48px，窗口最大化不会压到栏上。"""
        try:
            gw = self.get_window()
            if not gw:
                return
            wid = hex(gw.get_xid())
            width = self.w
        except Exception:
            return
        def worker():
            try:
                spec = "32c"
                vals = "0,0,0,%d,0,0,0,0,0,0,%d,%d" % (BAR_H, 0, max(0, width - 1))
                subprocess.run(["xprop", "-id", wid, "-f", "_NET_WM_STRUT_PARTIAL", spec,
                                "-set", "_NET_WM_STRUT_PARTIAL", vals],
                               capture_output=True, timeout=3)
                subprocess.run(["xprop", "-id", wid, "-f", "_NET_WM_STRUT", spec,
                                "-set", "_NET_WM_STRUT", "0,0,0,%d" % BAR_H],
                               capture_output=True, timeout=3)
            except Exception:
                pass
        threading.Thread(target=worker, daemon=True).start()

    def reposition(self):
        w, h = self.screen_size()
        self.w = w
        self.set_size_request(w, BAR_H)
        self.resize(w, BAR_H)
        self.move(0, h - BAR_H)
        self.present()
        self.set_strut()
        return False

    def guard(self):
        """任务栏自愈：被平铺/移动后 2 秒内回到屏幕底部，并保持置顶。"""
        if getattr(self, "gate_hidden", False) or not getattr(self, "_shown", False):
            return True
        if getattr(self, "_reveal_done", False) and self._slide_step < 6 and getattr(self, "_slide_step", 0) > 0:
            return True
        try:
            w, h = self.screen_size()
            pos = self.get_position()
            size = self.get_size()
            if pos != (0, h - BAR_H) or size != (w, BAR_H):
                self.reposition()
                self.set_keep_above(True)
        except Exception:
            pass
        return True

    def reposition_once(self):
        w, h = self.screen_size()
        self.w = w
        self.resize(w, BAR_H)
        self.move(0, h - BAR_H)
        self.set_strut()
        return False

    def tick(self):
        try:
            time.tzset()  # 设置里改了时区后立即生效，无需重启任务栏
        except Exception:
            pass
        clock_txt = time.strftime("%H:%M")
        wd = "一二三四五六日"[int(time.strftime("%w")) - 1]
        date_txt = time.strftime("%Y/%m/%d") + " 周" + wd
        if (clock_txt, date_txt) == self._last_clock:
            return True
        self._last_clock = (clock_txt, date_txt)
        self.clock.set_text(clock_txt)
        self.date.set_text(date_txt)
        return True

    def tick_desk(self):
        def worker():
            text = None
            try:
                with urllib.request.urlopen(API + "/api/desk", timeout=2) as r:
                    d = json.loads(r.read().decode())
                text = "任务视图 · 桌面 %d/%d" % (d["current"] + 1, d["total"])
            except Exception:
                text = None
            if text:
                GLib.idle_add(self.pager.set_tooltip_text, text)
        threading.Thread(target=worker, daemon=True).start()
        return True

    def fetch_weather(self):
        def worker():
            text = None
            try:
                with urllib.request.urlopen(API + "/api/weather?city=%E6%89%AC%E5%B7%9E",
                                            timeout=5) as r:
                    d = json.loads(r.read().decode())
                if d.get("ok"):
                    text = "%s°C  %s" % (round(d.get("temp", 0)), d.get("cond", ""))
            except Exception:
                text = None
            GLib.idle_add(self.wx.set_text, text or "—")
        threading.Thread(target=worker, daemon=True).start()
        return True

    def toggle_ime(self):
        """启动/切换 fcitx5；全部放后台，避免输入法异常时冻结任务栏。"""
        def worker():
            try:
                subprocess.run(["sh", "-c",
                                "pgrep -x fcitx5 >/dev/null 2>&1 || (fcitx5 -d >/dev/null 2>&1 &); "
                                "sleep 0.25; fcitx5-remote -t >/dev/null 2>&1 || true"],
                               timeout=3)
            except Exception:
                pass
        threading.Thread(target=worker, daemon=True).start()

    def open_keyboard(self):
        def worker():
            for cmd in (["onboard"], ["matchbox-keyboard"]):
                try:
                    subprocess.Popen(cmd, start_new_session=True,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return
                except Exception:
                    continue
        threading.Thread(target=worker, daemon=True).start()

    def panic_all(self):
        """独立于 server.py 的硬重启路径：直接调用 root 安装的 panic 脚本。"""
        try:
            subprocess.Popen(["/usr/bin/ploxos-panic"], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            post("/api/panic", {})

    def on_click(self, _btn, action, target):
        if action == "panel":
            post("/api/panel", {"id": target})
        else:
            post("/api/launch", {"app": target})


if __name__ == "__main__":
    Taskbar()
    Gtk.main()
