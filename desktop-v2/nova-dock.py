#!/usr/bin/python3
"""ploxOS Dock：常驻最上层的独立 GTK 窗口，可折叠。"""
import json
import urllib.request

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk

API = "http://127.0.0.1:8765"

ITEMS = [
    ("文件", "文", "#4b8bff", "panel", "files"),
    ("应用中心", "应", "#8a6bff", "panel", "apps"),
    ("终端", "终", "#2b3448", "panel", "terminal"),
    ("文档", "档", "#3f7cff", "exec", "abiword"),
    ("表格", "表", "#12a05c", "exec", "gnumeric"),
    ("PDF", "P", "#e0392f", "exec", "evince"),
    ("设置", "设", "#6b7a94", "panel", "settings"),
]


def post(path, payload):
    try:
        data = json.dumps(payload).encode()
        req = urllib.request.Request(API + path, data=data,
                                     headers={"Content-Type": "application/json"},
                                     method="POST")
        urllib.request.urlopen(req, timeout=4).read()
    except Exception:
        pass


class Dock(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.POPUP)
        self.set_decorated(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.set_app_paintable(False)
        self.collapsed = False

        screen = self.get_screen()

        base = Gtk.CssProvider()
        base.load_from_data(b"""
        .dockbox {
          background-color: #f5f8ff;
          border: 1px solid #c9d6ee;
          border-radius: 0;
          padding: 9px 14px;
        }
        .toggle {
          min-width: 30px; min-height: 30px;
          border: none; border-radius: 15px;
          background: rgba(16,26,46,0.08);
          color: #33415c; font-size: 15px;
        }
        """)
        Gtk.StyleContext.add_provider_for_screen(screen, base,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        self.outer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.outer.get_style_context().add_class("dockbox")

        self.items_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        for label, glyph, color, kind, target in ITEMS:
            btn = Gtk.Button(label=glyph)
            btn.set_size_request(46, 46)
            btn.set_tooltip_text(label)
            btn.set_relief(Gtk.ReliefStyle.NONE)
            css = Gtk.CssProvider()
            css.load_from_data(("""
            button {
              background-image: none;
              background-color: %s;
              color: #ffffff;
              border: none;
              border-radius: 15px;
              font-size: 17px;
              font-weight: 600;
              box-shadow: none;
              text-shadow: none;
            }
            """ % color).encode())
            btn.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            btn.connect("clicked", self.on_item, kind, target)
            self.items_box.pack_start(btn, False, False, 0)

        self.outer.pack_start(self.items_box, False, False, 0)

        self.toggle = Gtk.Button(label="⌄")
        self.toggle.get_style_context().add_class("toggle")
        self.toggle.set_tooltip_text("折叠 / 展开 Dock")
        self.toggle.connect("clicked", self.on_toggle)
        self.outer.pack_end(self.toggle, False, False, 0)

        self.add(self.outer)
        self.connect("size-allocate", lambda *_: self.reposition())
        self.connect("destroy", Gtk.main_quit)
        self.show_all()
        GLib.idle_add(self.reposition)

    def on_item(self, _btn, kind, target):
        if kind == "panel":
            post("/api/panel", {"id": target})
        else:
            post("/api/app", {"exec": target})

    def on_toggle(self, _btn):
        self.collapsed = not self.collapsed
        self.items_box.set_visible(not self.collapsed)
        self.toggle.set_label("⌃" if self.collapsed else "⌄")
        GLib.timeout_add(60, self.reposition)

    def reposition(self):
        display = Gdk.Display.get_default()
        mon = display.get_primary_monitor() or display.get_monitor(0)
        geo = mon.get_geometry()
        w, h = self.get_size()
        x = geo.x + (geo.width - w) // 2
        y = geo.y + geo.height - h - 18
        self.move(x, y)
        return False


if __name__ == "__main__":
    Gtk.init(None)
    Dock()
    Gtk.main()
