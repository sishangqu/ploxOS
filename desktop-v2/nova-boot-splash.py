#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ploxOS v4.45 Vega X11 boot splash overlay.

在 X 会话启动后、Web 桌面第一帧就绪前显示全屏极光动画；独立进程运行，
不阻塞 Openbox / 后端 / 桌面壳并行启动；首帧就绪后自动收起。
"""
import math
import os
import random
import time

os.environ.setdefault("GDK_BACKEND", "x11")
import cairo
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk  # noqa: E402

try:
    gi.require_version("Pango", "1.0")
    gi.require_version("PangoCairo", "1.0")
    from gi.repository import Pango, PangoCairo  # noqa: E402
    HAS_PANGO = True
except Exception:
    HAS_PANGO = False

READY_FLAG = "/tmp/ploxos-shell-ready"
BOOT_LOG = "/tmp/ploxos-boot.log"
THEME_IMAGES = "/usr/share/plymouth/themes/ploxos/images"
MAX_SECONDS = 58.0


def load_pix(name):
    path = os.path.join(THEME_IMAGES, name)
    try:
        return GdkPixbuf.Pixbuf.new_from_file(path)
    except Exception:
        return None


class BootSplash(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_resizable(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.set_accept_focus(False)
        self.set_focus_on_map(False)
        try:
            self.set_type_hint(Gdk.WindowTypeHint.NORMAL)
        except Exception:
            pass
        try:
            _scr = Gdk.Screen.get_default()
            self._sw = max(800, _scr.get_width())
            self._sh = max(600, _scr.get_height())
            self.set_default_size(self._sw, self._sh)
            self.set_size_request(self._sw, self._sh)
            self.move(0, 0)
        except Exception:
            self._sw, self._sh = 1920, 1080
            self.set_default_size(1920, 1080)
        self.started = time.time()
        self.done_at = None
        self.finish_at = None
        self.closing = False
        self.progress = 0.07
        self.target = 0.10
        self.phase = "正在启动系统服务"
        self.hotstart = os.path.exists("/tmp/ploxos-hotstart")
        self._last_log_read = 0.0
        self._boot_flags = set()
        self.bg = load_pix("bg.png")
        self.logo = load_pix("logo.png")
        self._bg_scaled = None
        self._bg_for = (0, 0)
        self._stars = []
        rnd = random.Random(3701)
        for _ in range(72):
            self._stars.append((rnd.random(), rnd.random(), rnd.random() * 6.283,
                                0.8 + rnd.random() * 1.4, 0.15 + rnd.random() * 0.5))
        self.area = Gtk.DrawingArea()
        self.area.connect("draw", self._on_draw)
        self.add(self.area)
        self.show_all()
        self._move_fullscreen()
        GLib.timeout_add(250, self._move_fullscreen)
        GLib.timeout_add(900, self._move_fullscreen)
        GLib.timeout_add(33, self._tick)
        GLib.timeout_add(90, self._poll_ready)
        GLib.timeout_add(180, self._read_boot_log)

    def _move_fullscreen(self):
        try:
            screen = self.get_screen()
            sw, sh = max(800, screen.get_width()), max(600, screen.get_height())
            self._sw, self._sh = sw, sh
            self.set_size_request(sw, sh)
            self.resize(sw, sh)
            self.move(0, 0)
            self.set_keep_above(True)
            try:
                self.fullscreen()
            except Exception:
                pass
            self.area.queue_draw()
        except Exception:
            pass
        return False

    def _read_boot_log(self):
        if self.closing:
            return False
        try:
            with open(BOOT_LOG, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            if "server_ready_ms=" in txt:
                self._boot_flags.add("server")
            if "shell_launch_ms=" in txt:
                self._boot_flags.add("shell")
        except Exception:
            pass
        try:
            if os.path.exists("/tmp/ploxos-shell-alive"):
                self._boot_flags.add("shell")
        except Exception:
            pass
        if "server" in self._boot_flags:
            self.phase = "正在准备桌面环境"
        if "shell" in self._boot_flags:
            self.phase = "正在唤醒桌面"
        return True

    def _poll_ready(self):
        if self.closing:
            return False
        if os.path.exists(READY_FLAG):
            self.done_at = time.time()
            self.closing = True
            self.target = 1.0
            self.finish_at = time.time() + 0.22
            GLib.timeout_add(60, self._finish_when_ready)
            return False
        if time.time() - self.started > MAX_SECONDS:
            self._finish()
            return False
        return True

    def _finish_when_ready(self):
        if self.finish_at and time.time() < self.finish_at:
            return True
        self._finish()
        return False

    def _finish(self):
        try:
            self.destroy()
        except Exception:
            pass
        Gtk.main_quit()
        return False

    def _tick(self):
        if self.closing:
            return False
        self.area.queue_draw()
        return True

    def _rounded_rect(self, cr, x, y, w, h, r):
        r = min(r, h / 2.0, w / 2.0)
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
        cr.close_path()

    def _text(self, cr, text, x, y, size, rgba, weight="medium", align="center"):
        cr.save()
        if HAS_PANGO:
            layout = PangoCairo.create_layout(cr)
            fd = Pango.FontDescription()
            ascii_only = all(ord(ch) < 128 for ch in text)
            fd.set_family("Quicksand" if ascii_only else "Noto Sans CJK SC")
            if weight == "bold":
                fd.set_weight(Pango.Weight.BOLD)
            elif weight == "semibold":
                fd.set_weight(Pango.Weight.SEMIBOLD)
            else:
                fd.set_weight(Pango.Weight.MEDIUM)
            fd.set_absolute_size(size * Pango.SCALE * 1.0)
            layout.set_font_description(fd)
            layout.set_text(text, -1)
            tw, th = layout.get_pixel_size()
            if align == "center":
                px = x - tw / 2.0
            elif align == "right":
                px = x - tw
            else:
                px = x
            px = max(0, min(px, self._sw - tw - 2))
            cr.set_source_rgba(*rgba)
            cr.move_to(px, y - th / 2.0)
            PangoCairo.show_layout(cr, layout)
        else:
            cr.select_font_face("Noto Sans CJK SC", cairo.FONT_SLANT_NORMAL,
                                cairo.FONT_WEIGHT_BOLD if weight == "bold" else cairo.FONT_WEIGHT_NORMAL)
            cr.set_font_size(size)
            ext = cr.text_extents(text)
            if align == "center":
                px = x - ext.width / 2.0 - ext.x_bearing
            elif align == "right":
                px = x - ext.width - ext.x_bearing
            else:
                px = x - ext.x_bearing
            cr.set_source_rgba(*rgba)
            cr.move_to(px, y + ext.height * 0.32)
            cr.show_text(text)
        cr.restore()

    def _draw_bg(self, cr, w, h):
        if self.bg is not None:
            if self._bg_scaled is None or self._bg_for != (w, h):
                try:
                    self._bg_scaled = self.bg.scale_simple(w, h, GdkPixbuf.InterpType.BILINEAR)
                    self._bg_for = (w, h)
                except Exception:
                    self._bg_scaled = None
            if self._bg_scaled is not None:
                Gdk.cairo_set_source_pixbuf(cr, self._bg_scaled, 0, 0)
                cr.paint()
                return
        grad = cairo.LinearGradient(0, 0, 0, h)
        grad.add_color_stop_rgb(0.0, 0.020, 0.031, 0.086)
        grad.add_color_stop_rgb(0.55, 0.039, 0.075, 0.180)
        grad.add_color_stop_rgb(1.0, 0.027, 0.051, 0.125)
        cr.set_source(grad)
        cr.paint()

    def _draw_glow(self, cr, x, y, radius, rgb, alpha):
        grad = cairo.RadialGradient(x, y, 0, x, y, radius)
        grad.add_color_stop_rgba(0.0, rgb[0], rgb[1], rgb[2], alpha)
        grad.add_color_stop_rgba(0.45, rgb[0], rgb[1], rgb[2], alpha * 0.34)
        grad.add_color_stop_rgba(1.0, rgb[0], rgb[1], rgb[2], 0.0)
        cr.set_source(grad)
        cr.arc(x, y, radius, 0, 6.2832)
        cr.fill()

    def _on_draw(self, widget, cr):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()
        now = time.time()
        elapsed = now - self.started
        s = min(w / 1920.0, h / 1080.0)
        if s <= 0:
            s = 1.0
        self._draw_bg(cr, w, h)

        # drifting aurora glow layers
        t = elapsed
        self._draw_glow(cr, w * 0.74 + math.sin(t * 0.22) * 150 * s,
                        h * 0.18 + math.cos(t * 0.17) * 50 * s, 560 * s,
                        (0.18, 0.78, 0.95), 0.18 + 0.05 * math.sin(t * 0.6))
        self._draw_glow(cr, w * 0.20 + math.cos(t * 0.16) * 120 * s,
                        h * 0.76 + math.sin(t * 0.20) * 60 * s, 600 * s,
                        (0.48, 0.30, 0.95), 0.20 + 0.05 * math.sin(t * 0.5 + 1.2))
        self._draw_glow(cr, w * 0.66 + math.sin(t * 0.25 + 2.0) * 90 * s,
                        h * 0.78 + math.cos(t * 0.19) * 40 * s, 360 * s,
                        (0.95, 0.36, 0.80), 0.10 + 0.03 * math.sin(t * 0.7 + 2.0))

        # twinkling star dust
        cr.save()
        for sx, sy, ph, size, speed in self._stars:
            a = 0.20 + 0.55 * (0.5 + 0.5 * math.sin(t * speed + ph))
            cr.set_source_rgba(0.82, 0.93, 1.0, a)
            cr.arc(sx * w, sy * h, max(0.6, size * s * 0.8), 0, 6.2832)
            cr.fill()
        cr.restore()

        # soft halo behind logo
        self._draw_glow(cr, w / 2.0, h / 2.0 - 110 * s, 330 * s, (0.20, 0.66, 1.0), 0.16)

        # intro easing
        intro = min(1.0, max(0.0, elapsed / 0.8))
        ease = 1.0 - (1.0 - intro) ** 3
        logo_dy = (1.0 - ease) * 18 * s
        if self.logo is not None:
            lw = int(700 * s)
            lh = int(self.logo.get_height() * lw / max(1, self.logo.get_width()))
            if lh > 0:
                logo = self.logo.scale_simple(lw, lh, GdkPixbuf.InterpType.BILINEAR)
                Gdk.cairo_set_source_pixbuf(cr, logo, w / 2.0 - lw / 2.0,
                                            h / 2.0 - 240 * s + logo_dy)
                cr.paint_with_alpha(ease)
        else:
            self._text(cr, "ploxOS", w / 2.0, h / 2.0 - 120 * s, 168 * s,
                       (0.93, 0.98, 1.0, ease), "bold")
            self._text(cr, "轻量 · 安全 · 流畅", w / 2.0, h / 2.0 - 10 * s, 34 * s,
                       (0.75, 0.85, 1.0, ease), "medium")

        # rotating comet ring
        ring_cx = w / 2.0
        ring_cy = h / 2.0 + 64 * s + logo_dy * 0.4
        ring_r = 52 * s
        line_w = 11 * s
        cr.save()
        cr.set_line_width(line_w)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_source_rgba(0.68, 0.82, 1.0, 0.14 * ease)
        cr.arc(ring_cx, ring_cy, ring_r, 0, 6.283185)
        cr.stroke()
        base_ang = -math.pi / 2.0 + t * 2.25
        arc_len = math.radians(262)
        seg = 44
        for i in range(seg):
            f0 = i / float(seg)
            f1 = (i + 1.4) / float(seg)
            if f1 > 1.0:
                f1 = 1.0
            a0 = base_ang + arc_len * (1.0 - f0)
            a1 = base_ang + arc_len * (1.0 - f1)
            # gradient cyan -> sky -> violet -> pink along tail
            c0 = (0.34 + 0.55 * f0, 0.86 - 0.25 * f0, 1.0 - 0.03 * f0)
            alpha = (0.06 + 0.94 * (f0 ** 1.65)) * ease
            cr.set_source_rgba(c0[0], c0[1], c0[2], alpha)
            cr.arc(ring_cx, ring_cy, ring_r, a1, a0)
            cr.stroke()
        # head glow + bright core
        hx = ring_cx + ring_r * math.cos(base_ang)
        hy = ring_cy + ring_r * math.sin(base_ang)
        self._draw_glow(cr, hx, hy, 26 * s, (0.62, 0.94, 1.0), 0.55 * ease)
        cr.set_source_rgba(0.95, 0.99, 1.0, ease)
        cr.arc(hx, hy, 7.2 * s, 0, 6.2832)
        cr.fill()
        cr.restore()

        # progress bar
        bar_w = 560 * s
        bar_h = max(8.0, 16 * s)
        bx = w / 2.0 - bar_w / 2.0
        by = h / 2.0 + 170 * s
        cr.save()
        self._rounded_rect(cr, bx, by, bar_w, bar_h, bar_h / 2.0)
        cr.set_source_rgba(0.80, 0.90, 1.0, 0.11 * ease)
        cr.fill_preserve()
        cr.set_source_rgba(0.72, 0.86, 1.0, 0.24 * ease)
        cr.set_line_width(max(1.0, 1.2 * s))
        cr.stroke()

        # progress update
        if self.closing:
            target = 1.0
        else:
            phase = min(0.58, 0.10 + elapsed / 32.0 * 0.48)
            if "server" in self._boot_flags:
                phase = max(phase, 0.72)
            if "shell" in self._boot_flags:
                phase = max(phase, 0.86)
            target = min(0.96, phase)
        self.target = target
        self.progress += (self.target - self.progress) * 0.045
        if self.progress > 0.985 and not self.closing:
            self.progress = 0.96
        if self.progress < 0.05:
            self.progress = 0.05
        fw = max(bar_h, bar_w * self.progress)
        cr.save()
        self._rounded_rect(cr, bx, by, fw, bar_h, bar_h / 2.0)
        cr.clip()
        g = cairo.LinearGradient(bx, 0, bx + bar_w, 0)
        g.add_color_stop_rgba(0.0, 0.29, 0.89, 1.0, ease)
        g.add_color_stop_rgba(0.36, 0.34, 0.65, 1.0, ease)
        g.add_color_stop_rgba(0.68, 0.60, 0.46, 1.0, ease)
        g.add_color_stop_rgba(1.0, 0.90, 0.48, 1.0, ease)
        cr.set_source(g)
        cr.paint()
        # moving shimmer inside fill
        sh_w = 150 * s
        sh_x = bx + ((t * 240 * s) % (bar_w + sh_w)) - sh_w
        sg = cairo.LinearGradient(sh_x, 0, sh_x + sh_w, 0)
        sg.add_color_stop_rgba(0.0, 1, 1, 1, 0.0)
        sg.add_color_stop_rgba(0.5, 1, 1, 1, 0.42)
        sg.add_color_stop_rgba(1.0, 1, 1, 1, 0.0)
        cr.set_source(sg)
        cr.rectangle(sh_x, by, sh_w, bar_h)
        cr.fill()
        # subtle top highlight
        cr.set_source_rgba(1, 1, 1, 0.18 * ease)
        cr.rectangle(bx, by, bar_w * self.progress, max(1.0, bar_h * 0.32))
        cr.fill()
        cr.restore()
        cr.restore()

        # text below bar
        dots = "." * (int(t * 2.0) % 4)
        main_text = "正在热启动 ploxOS" if self.hotstart else "正在启动 ploxOS"
        sub_base = "Warm start · Vega" if self.hotstart else "Starting up · Vega"
        if self.closing:
            sub = "即将进入桌面 · Ready"
        elif "shell" in self._boot_flags:
            sub = "正在唤醒桌面 · Preparing desktop"
        elif "server" in self._boot_flags:
            sub = "正在准备桌面环境 · Starting services"
        else:
            sub = sub_base
        self._text(cr, main_text + dots, w / 2.0, by + 58 * s, max(20, 31 * s),
                   (0.94, 0.975, 1.0, ease), "semibold")
        self._text(cr, sub, w / 2.0, by + 98 * s, max(13, 18 * s),
                   (0.56, 0.82, 1.0, 0.92 * ease), "medium")
        return False


def main():
    if os.environ.get("PLOXOS_NO_BOOT_SPLASH") == "1":
        return
    try:
        with open("/proc/cmdline", "r", encoding="utf-8", errors="ignore") as f:
            cmd = f.read()
        if "nosplash" in cmd or "novaos_safe=1" in cmd:
            return
    except Exception:
        pass
    try:
        win = BootSplash()
        win.connect("destroy", lambda *a: Gtk.main_quit())
        Gtk.main()
    except Exception as e:
        print("boot splash skipped:", e, flush=True)


if __name__ == "__main__":
    main()
