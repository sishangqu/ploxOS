#!/usr/bin/python3
"""ploxOS Web 桌面壳：GTK3 + WebKit2，作为桌面层窗口常驻最底层。"""
import os
os.environ.setdefault("WEBKIT_DISABLE_COMPOSITING_MODE", "1")

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.0")
from gi.repository import Gtk, Gdk, WebKit2, GLib

URL = os.environ.get("NOVA_SHELL_URL", "http://127.0.0.1:8765/")


def main():
    win = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
    win.set_decorated(False)
    win.set_skip_taskbar_hint(True)
    win.set_skip_pager_hint(True)
    win.set_accept_focus(False)
    # 用普通窗口 + keep_below 代替 DESKTOP 类型：
    # WebKit 会把 DESKTOP 窗口当成「不可见」而挂起页面定时器与网络请求，
    # 换回 NORMAL 后页面里的轮询、时钟才正常跑，同时仍然沉在其他窗口下面。
    win.set_type_hint(Gdk.WindowTypeHint.NORMAL)
    win.set_skip_taskbar_hint(True)
    win.set_skip_pager_hint(True)
    win.set_accept_focus(False)
    win.set_keep_below(True)
    win.stick()
    scr = Gdk.Screen.get_default()
    win.set_default_size(scr.get_width(), max(240, scr.get_height() - 48))

    view = WebKit2.WebView()
    settings = view.get_settings()
    settings.set_property("enable-write-console-messages-to-stdout", True)
    try:
        settings.set_property("enable-smooth-scrolling", False)
        settings.set_property("enable-developer-extras", False)
    except Exception:
        pass
    view.load_uri(URL)
    try:
        view.set_zoom_level(1.0)
    except Exception:
        pass
    # 用 ScrolledWindow 包住 WebView：禁止它把「内容自然高度」反馈给窗口，
    # 否则窗口会被撑到全屏，正好盖住底部 48px 任务栏。
    sw = Gtk.ScrolledWindow()
    sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.NEVER)
    sw.add(view)
    win.add(sw)
    win.show_all()
    # 不用 fullscreen：全屏层会盖住任务栏；固定尺寸 + keep_below 即可。
    def fit_screen(*_a):
        w, h = scr.get_width(), scr.get_height()
        target = max(240, h - 48)  # 给任务栏留出底部 48px
        win.set_size_request(w, target)   # 同时限制最小高度，防止 WebView 把窗口撑成全屏
        win.unmaximize()
        win.resize(w, target)
        win.move(0, 0)

    fit_screen()
    scr.connect("size-changed", fit_screen)

    def enforce_size():
        """兜底：任何情况下壳高度都不得超过 屏幕-48，避免盖住任务栏。"""
        try:
            w, h = scr.get_width(), scr.get_height()
            if win.get_height() > h - 48 or win.get_width() > w:
                fit_screen()
        except Exception:
            pass
        return True

    GLib.timeout_add_seconds(3, enforce_size)

    def repaint():
        try:
            w, h = win.get_size()
            win.resize(w - 1, h)
            win.resize(w, h)
            view.queue_draw()
        except Exception:
            pass
        return False

    def on_load(_v, event):
        return False

    desk_state = {"cur": None}

    def watch_desk():
        """WebKit 把壁纸层窗口当「被遮挡」处理，DOM 切换不会整屏重绘。
        这里盯着当前虚拟桌面，一变就做一次整窗 resize，逼 WebKit 全量重画。"""
        try:
            import json as _json
            import urllib.request as _u
            with _u.urlopen("http://127.0.0.1:8765/api/desk", timeout=2) as r:
                cur = _json.loads(r.read().decode()).get("current")
            if desk_state["cur"] is None:
                desk_state["cur"] = cur
                if cur:
                    view.load_uri(URL + "?d=%d" % cur)
            elif cur != desk_state["cur"]:
                desk_state["cur"] = cur
                # 同一文档内切页：CSS 用 display 控制显示，配合整窗重绘即可，
                # 不重新加载页面（重载会丢图标、闪白）。
                try:
                    view.run_javascript("window.__setDesk && window.__setDesk(%d);" % cur,
                                        None, None, None)
                except Exception:
                    pass
        except Exception:
            pass
        return True

    view.connect("load-changed", on_load)
    GLib.timeout_add(1200, watch_desk)
    Gtk.main()


if __name__ == "__main__":
    main()
