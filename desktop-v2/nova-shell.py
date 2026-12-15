#!/usr/bin/python3
"""ploxOS Web 桌面壳：GTK3 + WebKit2，作为桌面层窗口常驻最底层。"""
import json
import os
import threading
import urllib.request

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
    # 桌面壳必须能接收键盘焦点，否则 AI 输入框、搜索框和文件重命名都收不到按键。
    # 它仍然 keep_below，不会盖住应用窗口，只是允许点击桌面时获得焦点。
    win.set_accept_focus(True)
    win.set_focus_on_map(True)
    # 用普通窗口 + keep_below 代替 DESKTOP 类型：
    # WebKit 会把 DESKTOP 窗口当成「不可见」而挂起页面定时器与网络请求，
    # 换回 NORMAL 后页面里的轮询、时钟才正常跑，同时仍然沉在其他窗口下面。
    win.set_type_hint(Gdk.WindowTypeHint.NORMAL)
    win.set_skip_taskbar_hint(True)
    win.set_skip_pager_hint(True)
    win.set_accept_focus(True)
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
        # 登录页/锁屏时任务栏会隐藏，桌面壳临时铺满全屏，避免底部露出 48px 空白。
        target = h if os.path.exists("/tmp/ploxos-gate") else max(240, h - 48)
        win.set_size_request(w, target)   # 同时限制最小高度，防止 WebView 把窗口撑成全屏
        win.unmaximize()
        win.resize(w, target)
        win.move(0, 0)

    fit_screen()
    scr.connect("size-changed", fit_screen)

    gate_state = {"on": None}

    def apply_gate_layer():
        """登录/锁屏时把桌面壳提到所有窗口之上；解锁后沉回桌面层。"""
        on = os.path.exists("/tmp/ploxos-gate")
        if gate_state["on"] == on:
            return
        gate_state["on"] = on
        try:
            if on:
                win.set_keep_below(False)
                win.set_keep_above(True)
                win.present()
                # 任务栏在另一个进程里延后隐藏，可能顺手带走焦点；
                # 再补两次 present，确保登录/锁屏页第一次点击就能落在输入框上。
                def _refocus():
                    try:
                        win.present()
                    except Exception:
                        pass
                    return False
                GLib.timeout_add(350, _refocus)
                GLib.timeout_add(1300, _refocus)
            else:
                win.set_keep_above(False)
                win.set_keep_below(True)
        except Exception:
            pass

    def enforce_size():
        """兜底：登录时铺满全屏；平时高度不超过 屏幕-48，避免盖住任务栏。"""
        try:
            apply_gate_layer()
            w, h = scr.get_width(), scr.get_height()
            want = h if os.path.exists("/tmp/ploxos-gate") else max(240, h - 48)
            if win.get_height() != want or win.get_width() != w:
                fit_screen()
        except Exception:
            pass
        return True

    GLib.timeout_add_seconds(1, enforce_size)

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

    desk_state = {"cur": None, "busy": False}

    def apply_desk(cur):
        """只在 GTK 主线程改 UI；网络请求永远不在这里做。"""
        try:
            if cur is None:
                return
            if desk_state["cur"] is None:
                desk_state["cur"] = cur
                if cur:
                    view.load_uri(URL + "?d=%d" % cur)
            elif cur != desk_state["cur"]:
                desk_state["cur"] = cur
                # 同一文档内切页：CSS 用 display 控制显示，配合整窗重绘即可，
                # 不重新加载页面（重载会丢图标、闪白）。
                view.run_javascript("window.__setDesk && window.__setDesk(%d);" % cur,
                                    None, None, None)
        finally:
            desk_state["busy"] = False

    def poll_worker():
        cur = None
        try:
            with urllib.request.urlopen("http://127.0.0.1:8765/api/desk", timeout=1.2) as r:
                cur = json.loads(r.read().decode()).get("current")
        except Exception:
            cur = None
        GLib.idle_add(apply_desk, cur)

    def watch_desk():
        """后台线程轮询虚拟桌面，绝不阻塞 GTK/WebKit 主循环。

        旧版在 timeout 回调里同步 urlopen(timeout=2)，server.py 忙或 AI 加载时
        每 1.2 秒冻结桌面 2 秒，表现为整个界面卡死、关闭按钮无响应。
        """
        if not desk_state["busy"]:
            desk_state["busy"] = True
            threading.Thread(target=poll_worker, daemon=True).start()
        return True

    view.connect("load-changed", on_load)
    view.connect("button-press-event", lambda *_a: (view.grab_focus(), False)[1])
    GLib.timeout_add_seconds(2, watch_desk)
    GLib.idle_add(lambda: (view.grab_focus(), False)[1])
    Gtk.main()


if __name__ == "__main__":
    main()
