#!/usr/bin/python3
"""ploxOS Web 桌面壳：GTK3 + WebKit2，作为桌面层窗口常驻最底层。"""
import json
import os
import subprocess
import threading
import time
import urllib.request

READY_FLAG = "/tmp/ploxos-shell-ready"
ALIVE_FLAG = "/tmp/ploxos-shell-alive"
# 在加载 GTK/WebKit（低配/TCG 下较慢）之前就写入进程存活标记，
# 任务栏据此区分「桌面壳仍在启动」与「桌面壳根本没有拉起来」。
try:
    with open(ALIVE_FLAG, "w") as _af:
        _af.write(str(int(time.time() * 1000)) + "\n")
    os.chmod(ALIVE_FLAG, 0o644)
except Exception:
    pass

os.environ.setdefault("WEBKIT_DISABLE_COMPOSITING_MODE", "1")
# v4.35：QEMU/软渲染下禁用 DMABUF，优先 llvmpipe，修复桌面壳黑屏只剩任务栏的问题。
os.environ.setdefault("WEBKIT_DISABLE_DMABUF_RENDERER", "1")
try:
    if not os.path.exists("/dev/dri/renderD128"):
        os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")
except Exception:
    pass

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.0")
from gi.repository import Gtk, Gdk, WebKit2, GLib

URL = os.environ.get("NOVA_SHELL_URL", "http://127.0.0.1:8765/")
BOOT_BG = (0xe9 / 255.0, 0xef / 255.0, 0xf9 / 255.0, 1.0)


def _write_ready(source="shell"):
    """通知任务栏/会话：Web 桌面第一帧已经画出，可以按顺序显示底部任务栏。"""
    if os.path.exists(READY_FLAG):
        return False
    try:
        with open(READY_FLAG, "w") as f:
            f.write(str(int(time.time() * 1000)) + " " + source + "\n")
        os.chmod(READY_FLAG, 0o644)
        with open("/tmp/ploxos-boot.log", "a") as lf:
            lf.write("first_paint_fallback_epoch_ms=%d\n" % int(time.time() * 1000))
    except Exception:
        pass
    return False


def main():
    paint_state = {"reloads": 0, "last_reload": 0.0}
    try:
        if os.path.exists(READY_FLAG):
            os.remove(READY_FLAG)
        with open(ALIVE_FLAG, "w") as af:
            af.write(str(int(time.time() * 1000)) + "\n")
        os.chmod(ALIVE_FLAG, 0o644)
    except Exception:
        pass
    # 窗口在网页绘制前就显示壁纸同色底，消除白屏/灰屏闪烁
    css = Gtk.CssProvider()
    try:
        css.load_from_data(b"window { background-color: #e9eff9; }")
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    except Exception:
        pass
    win = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
    try:
        win.override_background_color(Gtk.StateFlags.NORMAL, Gdk.RGBA(*BOOT_BG))
    except Exception:
        pass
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
        settings.set_property("enable-smooth-scrolling", True)
        settings.set_property("enable-developer-extras", False)
    except Exception:
        pass
    try:
        view.set_background_color(Gdk.RGBA(*BOOT_BG))
    except Exception:
        pass
    view.load_uri(URL)
    try:
        view.set_zoom_level(1.0)
    except Exception:
        pass

    # v4.47：为 Web 桌面的 <input type="file">（上传桌面壁纸）提供原生 GTK 文件选择器
    def on_run_file_chooser(_view, request):
        dlg = None
        try:
            dlg = Gtk.FileChooserDialog(title="选择图片", parent=win,
                                        action=Gtk.FileChooserAction.OPEN)
            dlg.add_button("取消", Gtk.ResponseType.CANCEL)
            dlg.add_button("选择", Gtk.ResponseType.ACCEPT)
            dlg.set_default_response(Gtk.ResponseType.ACCEPT)
            img_f = Gtk.FileFilter()
            img_f.set_name("图片 (JPG / PNG / WebP)")
            for mt in ("image/jpeg", "image/png", "image/webp"):
                img_f.add_mime_type(mt)
            # 部分文件没有 MIME 识别时用后缀兜底
            for pat in ("*.jpg", "*.jpeg", "*.png", "*.webp", "*.JPG", "*.PNG", "*.JPEG", "*.WEBP"):
                img_f.add_pattern(pat)
            dlg.add_filter(img_f)
            all_f = Gtk.FileFilter()
            all_f.set_name("所有文件")
            all_f.add_pattern("*")
            dlg.add_filter(all_f)
            for start in ("/home/nova/Pictures", "/home/nova", os.path.expanduser("~")):
                if os.path.isdir(start):
                    try:
                        dlg.set_current_folder(start)
                    except Exception:
                        pass
                    break
            resp = dlg.run()
            fn = dlg.get_filename() if resp == Gtk.ResponseType.ACCEPT else None
            if fn and os.path.isfile(fn):
                # WebKitFileChooserRequest.select_files 需要本地绝对路径（不是 file:// URI）
                path = os.path.abspath(fn)
                request.select_files([path])
                print("[file-chooser] selected:", path, flush=True)
            else:
                request.cancel()
        except Exception as ex:
            print("[file-chooser] error:", repr(ex), flush=True)
            try:
                request.cancel()
            except Exception:
                pass
        finally:
            if dlg is not None:
                try:
                    dlg.destroy()
                except Exception:
                    pass
        return True
    try:
        view.connect("run-file-chooser", on_run_file_chooser)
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

    # v4.31：把 X11 全局指针坐标喂给前端，用于控制中心「悬停展开 / 移出收回」。
    # VNC、keep_below 或未聚焦窗口下 WebKit 可能不派发 mousemove，这里用 GTK 轮询兜底。
    last_hover = {"pt": None}

    def _plox_hover_tick():
        # v4.35：只有指针坐标变化才跨进程调用 JS；静止时零 WebKit 唤醒，
        # 避免 TCG/低配机器上每 150ms 一次 run_javascript 持续抢占 CPU。
        try:
            d = Gdk.Display.get_default()
            gx = gy = None
            try:
                res = d.get_pointer()
                if isinstance(res, (tuple, list)) and len(res) >= 3:
                    gx, gy = int(res[1]), int(res[2])
            except Exception:
                gx = gy = None
            if gx is None:
                seat = d.get_default_seat()
                dev = seat.get_pointer() if seat else None
                if dev:
                    pos = dev.get_position()
                    if len(pos) == 3:
                        _s, gx, gy = pos
                    else:
                        gx, gy = pos
                    gx, gy = int(gx), int(gy)
            if gx is not None:
                pt = (gx, gy)
                if pt != last_hover["pt"]:
                    last_hover["pt"] = pt
                    wx, wy = win.get_position()
                    js = "window.ploxHoverAt&&window.ploxHoverAt(%d,%d)" % (int(gx - wx), int(gy - wy))
                    view.run_javascript(js, None, None, None)
        except Exception:
            pass
        return True

    GLib.timeout_add(180, _plox_hover_tick)

    def repaint():
        try:
            w, h = win.get_size()
            win.resize(w - 1, h)
            win.resize(w, h)
            view.queue_draw()
        except Exception:
            pass
        return False

    def _paint_watchdog():
        # v4.35：首帧超时不再直接把任务栏放出来盖在黑屏上；先自动重载 WebView，
        # 最多重试 2 次，仍失败才走原来的兜底标记，避免无限 reload 循环。
        if os.path.exists(READY_FLAG):
            return False
        now = time.time()
        if paint_state["reloads"] < 2 and now - paint_state["last_reload"] > 8:
            paint_state["reloads"] += 1
            paint_state["last_reload"] = now
            print("[boot] first-paint-timeout reload=%d %d" % (paint_state["reloads"], int(now * 1000)), flush=True)
            try:
                view.reload()
            except Exception:
                pass
            return False
        _write_ready("load-finished")
        return False

    def on_load(_v, event):
        try:
            if event == WebKit2.LoadEvent.FINISHED:
                try:
                    print("[boot] load-finished", int(time.time() * 1000), flush=True)
                except Exception:
                    pass
                # 给前端双 rAF 绘制留足时间（TCG 软渲染较慢），期间检测首帧是否真正上报。
                GLib.timeout_add(20000, _paint_watchdog)
            elif event == WebKit2.LoadEvent.COMMITTED:
                print("[boot] load-committed", int(time.time() * 1000), flush=True)
            elif event == WebKit2.LoadEvent.STARTED:
                print("[boot] load-started", int(time.time() * 1000), flush=True)
        except Exception:
            pass
        return False

    def on_web_crashed(*_a):
        try:
            print("[boot] web-process-crashed", int(time.time() * 1000), flush=True)
        except Exception:
            pass
        if paint_state["reloads"] < 3:
            paint_state["reloads"] += 1
            paint_state["last_reload"] = time.time()
            try:
                GLib.timeout_add(800, lambda: (view.reload(), False)[1])
            except Exception:
                pass
        return True

    def on_load_failed(_v, _event, uri, err):
        try:
            print("[boot] load-failed", uri, err, int(time.time() * 1000), flush=True)
        except Exception:
            pass
        if paint_state["reloads"] < 2:
            paint_state["reloads"] += 1
            paint_state["last_reload"] = time.time()
            try:
                GLib.timeout_add(1200, lambda: (view.reload(), False)[1])
            except Exception:
                pass
            return True
        return False

    try:
        view.connect("web-process-crashed", on_web_crashed)
    except Exception:
        pass
    try:
        view.connect("load-failed", on_load_failed)
    except Exception:
        pass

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

    def watch_desk_prop():
        """v4.24：用 xprop -spy 监听当前桌面属性，零轮询、切桌面即时生效。"""
        try:
            env = dict(os.environ)
            env.setdefault("DISPLAY", ":0")
            p = subprocess.Popen(["xprop", "-root", "-spy", "_NET_CURRENT_DESKTOP"],
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 text=True, env=env)
            for line in p.stdout:
                if "=" not in line:
                    continue
                try:
                    cur = int(line.rsplit("=", 1)[1].strip())
                except Exception:
                    continue
                GLib.idle_add(apply_desk, cur)
        except Exception:
            pass

    view.connect("load-changed", on_load)
    view.connect("button-press-event", lambda *_a: (view.grab_focus(), False)[1])
    # 首次桌面同步提前到启动后 0.25s，避免先显示主页再跳到桌面
    GLib.timeout_add(250, lambda: (watch_desk(), False)[1])
    # 兜底轮询降为 10s；桌面切换实时性由 xprop -spy 保证
    GLib.timeout_add_seconds(10, watch_desk)
    threading.Thread(target=watch_desk_prop, daemon=True, name="plox-desk-spy").start()
    GLib.idle_add(lambda: (view.grab_focus(), False)[1])
    Gtk.main()


if __name__ == "__main__":
    main()
