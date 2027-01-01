#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ploxOS Browser (v4.61 Xenia)

轻量现代浏览器：圆角界面、多标签、书签/历史、查找、缩放、下载、打印，
并接入 ploxOS 本地 AI（PloxAI-0.8B-v13F5）实现网页总结与针对网页提问。
"""
import getpass
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

os.environ.setdefault("GDK_BACKEND", "x11")
os.environ.setdefault("WEBKIT_DISABLE_COMPOSITING_MODE", "1")
os.environ.setdefault("WEBKIT_DISABLE_DMABUF_RENDERER", "1")

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("WebKit2", "4.0")
from gi.repository import Gdk, GLib, Gtk, Pango, WebKit2  # noqa: E402

APP_NAME = "ploxOS 浏览器"
APP_VERSION = "4.61"
API_BASE = "http://127.0.0.1:8765"
HOME_PAGE = "file:///usr/share/ploxos/browser/home.html"
NETSURF_BIN = "/usr/bin/netsurf-gtk3"
CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".config", "ploxos", "browser")
BOOKMARKS_FILE = os.path.join(CONFIG_DIR, "bookmarks.json")
HISTORY_FILE = os.path.join(CONFIG_DIR, "history.json")
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36 ploxOS-Browser/4.61"
)

CSS = r"""
* { font-family: "Noto Sans CJK SC", "Noto Sans SC", "Source Han Sans SC", sans-serif; }
window { background-color: #f4f3fb; }
.browser-root { background-color: #f4f3fb; }
.topbar {
    background-color: #f4f3fb;
    padding: 10px 14px 4px 14px;
}
.nav-btn {
    background-color: transparent;
    background-image: none;
    border: none;
    border-radius: 19px;
    min-width: 38px;
    min-height: 38px;
    padding: 0;
    color: #514b70;
    box-shadow: none;
    -gtk-icon-shadow: none;
}
.nav-btn:hover { background-color: #e7e3fa; color: #3f37a8; }
.nav-btn:active { background-color: #d9d3f7; }
.nav-btn:disabled { color: #bfbbd3; background-color: transparent; }
.bookmark-btn.on { color: #e39a16; background-color: #fff3d6; }
.bookmark-btn.on:hover { background-color: #ffeab8; }
.url-entry {
    background-color: #ffffff;
    background-image: none;
    color: #2f2a4a;
    border: 1px solid #e3dff2;
    border-radius: 20px;
    min-height: 38px;
    padding: 0 14px 0 10px;
    font-size: 14px;
    caret-color: #6c5ce7;
    box-shadow: none;
}
.url-entry:focus {
    border-color: #8575f0;
    background-color: #ffffff;
}
.url-entry selection { background-color: #d9d2ff; color: #2a2348; }
.url-entry image { color: #8b85a8; }
.ai-btn {
    background-color: #6c5ce7;
    background-image: none;
    color: #ffffff;
    border: none;
    border-radius: 19px;
    min-height: 38px;
    padding: 0 16px;
    font-size: 13px;
    font-weight: 600;
    box-shadow: none;
}
.ai-btn:hover { background-color: #5b4bd8; }
.ai-btn:active { background-color: #4f40c4; }
.ai-btn.open { background-color: #4f40c4; }
.progress {
    min-height: 3px;
    background-color: transparent;
    color: #6c5ce7;
}
.progress trough { background-color: transparent; border: none; min-height: 3px; }
.progress progress { background-color: #6c5ce7; border-radius: 2px; min-height: 3px; }
.tabbar-area { background-color: #f4f3fb; padding: 2px 14px 0 14px; }
.tabbar-scroll { background-color: transparent; border: none; }
.tabbar-scroll viewport { background-color: transparent; }
.tab {
    background-color: #ece9fb;
    border-radius: 13px 13px 0 0;
    padding: 5px 8px 5px 12px;
    margin-right: 5px;
    min-height: 32px;
}
.tab:hover { background-color: #e4dff9; }
.tab.active { background-color: #ffffff; }
.tab-title { color: #6c6689; font-size: 12px; }
.tab-title.active-title { color: #2d2749; font-weight: 700; }
.tab-close {
    background-color: transparent;
    background-image: none;
    border: none;
    border-radius: 10px;
    min-width: 22px;
    min-height: 22px;
    padding: 0;
    margin-left: 4px;
    color: #8f89a9;
    box-shadow: none;
}
.tab-close:hover { background-color: #ddd6f7; color: #3d356d; }
.tab-add {
    background-color: transparent;
    background-image: none;
    border: none;
    border-radius: 13px;
    min-width: 34px;
    min-height: 34px;
    padding: 0;
    color: #625c80;
    box-shadow: none;
}
.tab-add:hover { background-color: #e7e3fa; color: #4b3fc0; }
.content-paned { background-color: #ffffff; border-top: 1px solid #e8e4f6; }
.content-paned > separator { background-color: #ece9f7; min-width: 1px; }
.web-stack { background-color: #ffffff; }
.side-panel {
    background-color: #faf9ff;
    padding: 14px 14px 12px 14px;
}
.panel-title { font-size: 17px; font-weight: 700; color: #292343; }
.panel-sub { font-size: 12px; color: #8b85a6; }
.panel-section { font-size: 12px; font-weight: 600; color: #6c6689; }
.panel-close {
    background-color: transparent; background-image: none; border: none;
    border-radius: 14px; min-width: 28px; min-height: 28px; padding: 0;
    color: #817b9d; box-shadow: none;
}
.panel-close:hover { background-color: #ebe7fa; color: #3b3470; }
.style-btn {
    background-color: #eeebfb;
    background-image: none;
    border: 1px solid transparent;
    border-radius: 11px;
    padding: 6px 6px;
    min-height: 30px;
    color: #625c82;
    font-size: 12px;
    font-weight: 500;
    box-shadow: none;
}
.style-btn:hover { background-color: #e5e0fa; }
.style-btn.active {
    background-color: #6c5ce7;
    color: #ffffff;
    border-color: #6c5ce7;
    font-weight: 600;
}
.panel-entry {
    background-color: #ffffff;
    background-image: none;
    border: 1px solid #e2def2;
    border-radius: 12px;
    min-height: 36px;
    padding: 0 10px;
    color: #2f2a4a;
    font-size: 13px;
    box-shadow: none;
}
.panel-entry:focus { border-color: #8575f0; }
.pill-primary {
    background-color: #6c5ce7;
    background-image: none;
    border: none;
    border-radius: 14px;
    min-height: 38px;
    padding: 0 16px;
    color: #ffffff;
    font-size: 13px;
    font-weight: 600;
    box-shadow: none;
}
.pill-primary:hover { background-color: #5b4bd8; }
.pill-primary:disabled { background-color: #c9c3ef; color: #ffffff; }
.pill-ghost {
    background-color: #ffffff;
    background-image: none;
    border: 1px solid #e1dcf2;
    border-radius: 10px;
    padding: 4px 9px;
    min-height: 26px;
    color: #5d577b;
    font-size: 12px;
    box-shadow: none;
}
.pill-ghost:hover { background-color: #f0ecfc; color: #463c9e; }
.pill-ghost:disabled { color: #bdb8d1; }
.summary-card {
    background-color: #ffffff;
    border: 1px solid #e7e2f5;
    border-radius: 16px;
    padding: 10px 6px 8px 6px;
}
.summary-head { padding: 0 6px 6px 6px; }
.summary-badge {
    background-color: #efeafd; color: #5c4bd6; border-radius: 8px;
    padding: 2px 7px; font-size: 11px; font-weight: 600;
}
.summary-view { background-color: transparent; color: #342e50; }
.summary-view text { background-color: transparent; color: #342e50; font-size: 13.5px; }
.summary-view text selection { background-color: #d8d0ff; color: #241e40; }
.ai-spinner { color: #6c5ce7; }
.panel-status { font-size: 12px; color: #7d7799; }
.panel-meta { font-size: 11px; color: #9a94b0; }
.find-bar { background-color: #fbfaff; border-top: 1px solid #e8e4f6; padding: 7px 12px; }
.find-entry {
    background-color: #ffffff; background-image: none; border: 1px solid #e1dcf2;
    border-radius: 12px; min-height: 32px; padding: 0 10px; color: #2f2a4a; font-size: 13px;
    box-shadow: none;
}
.find-entry:focus { border-color: #8575f0; }
.find-label { font-size: 12px; color: #817b9d; }
.footer {
    background-color: #fbfaff;
    border-top: 1px solid #ece9f7;
    padding: 4px 14px;
    min-height: 22px;
}
.footer-label { font-size: 11px; color: #8f89a9; }
.footer-brand { font-size: 11px; color: #9b95b3; }
popover {
    background-color: #ffffff;
    border: 1px solid #e2def2;
    border-radius: 14px;
    padding: 6px;
}
popover modelbutton, .menu-item {
    border-radius: 9px;
    padding: 7px 12px;
    min-height: 30px;
    background-color: transparent;
    background-image: none;
    border: none;
    box-shadow: none;
    color: #352f52;
    font-size: 13px;
}
popover modelbutton:hover, .menu-item:hover { background-color: #f0ecfc; color: #4337a8; }
.menu-sep { background-color: #ece8f8; min-height: 1px; margin: 4px 6px; }
.dialog-root { background-color: #fbfaff; }
.dialog-title { font-size: 16px; font-weight: 700; color: #2c2647; }
.dialog-sub { font-size: 12px; color: #8d87a7; }
.list-card { background-color: #ffffff; border: 1px solid #e7e2f5; border-radius: 14px; }
.list-row { padding: 9px 12px; border-radius: 10px; }
.list-row:hover { background-color: #f2eefc; }
.list-title { font-size: 13px; font-weight: 600; color: #322c4e; }
.list-url { font-size: 11px; color: #8d87a7; }
.list-empty { color: #9690ae; font-size: 13px; padding: 40px; }
scrollbar slider { background-color: #d8d3ea; border-radius: 4px; min-width: 6px; min-height: 6px; }
scrollbar slider:hover { background-color: #b9b1dd; }
"""


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, type(default)) else default
    except Exception:
        return default


def save_json(path, obj):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except Exception:
        pass


def normalize_url(text):
    """把地址栏输入规范化为 URL；非 URL 输入走必应搜索。"""
    text = (text or "").strip()
    if not text:
        return None
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.\-]*:", text):
        return text
    path = os.path.expanduser(text)
    if os.path.exists(path):
        return "file://" + urllib.parse.quote(os.path.abspath(path), safe="/")
    if (re.match(r"^[^\s]+\.[a-zA-Z]{2,}(:\d+)?([/?#].*)?$", text)
            or text.startswith("localhost") or re.match(r"^\d{1,3}(\.\d{1,3}){3}", text)):
        return "https://" + text
    return "https://cn.bing.com/search?q=" + urllib.parse.quote_plus(text)


def short_domain(url):
    try:
        u = urllib.parse.urlparse(url)
        if u.scheme == "file":
            return "本地页面"
        return u.netloc or ""
    except Exception:
        return ""


def icon_button(icon_name, tooltip, css="nav-btn", size=16):
    b = Gtk.Button()
    im = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.MENU)
    try:
        im.set_pixel_size(size)
    except Exception:
        pass
    b.add(im)
    b.set_relief(Gtk.ReliefStyle.NONE)
    b.set_can_focus(False)
    b.set_tooltip_text(tooltip)
    ctx = b.get_style_context()
    for c in css.split():
        ctx.add_class(c)
    return b


def set_button_icon(button, icon_name):
    child = button.get_child()
    if isinstance(child, Gtk.Image):
        child.set_from_icon_name(icon_name, Gtk.IconSize.MENU)
        try:
            child.set_pixel_size(16)
        except Exception:
            pass


class Tab:
    _seq = 0

    def __init__(self, browser, url=None, background=False):
        Tab._seq += 1
        self.id = Tab._seq
        self.browser = browser
        self.title = "新标签页"
        self.url = url or HOME_PAGE
        self.loading = False
        self.progress = 0.0
        self.zoom = 1.0
        self.failed = False
        self.error_guard = False
        self.last_recorded = ""

        self.webview = WebKit2.WebView()
        self.webview.set_hexpand(True)
        self.webview.set_vexpand(True)
        try:
            s = self.webview.get_settings()
            s.set_enable_javascript(True)
            s.set_enable_smooth_scrolling(True)
            s.set_enable_page_cache(True)
            s.set_enable_developer_extras(False)
            s.set_javascript_can_open_windows_automatically(False)
            s.set_enable_webgl(False)
            s.set_user_agent(USER_AGENT)
            s.set_default_font_family("Noto Sans CJK SC")
            s.set_sans_serif_font_family("Noto Sans CJK SC")
            s.set_default_font_size(15)
        except Exception:
            pass

        # 标签页按钮
        self.tab_eb = Gtk.EventBox()
        self.tab_eb.set_visible_window(True)
        ctx = self.tab_eb.get_style_context()
        ctx.add_class("tab")
        inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        inner.set_valign(Gtk.Align.CENTER)
        self.label = Gtk.Label(label="新标签页")
        self.label.get_style_context().add_class("tab-title")
        self.label.set_ellipsize(Pango.EllipsizeMode.END)
        self.label.set_max_width_chars(18)
        self.label.set_width_chars(12)
        inner.pack_start(self.label, True, True, 0)
        close_btn = icon_button("window-close-symbolic", "关闭标签页", "tab-close", 12)
        close_btn.connect("clicked", self._on_close_clicked)
        inner.pack_start(close_btn, False, False, 0)
        self.tab_eb.add(inner)
        self.tab_eb.connect("button-press-event", self._on_tab_clicked)
        self.tab_eb.connect("enter-notify-event", lambda *a: False)

        self.webview.connect("load-changed", self._on_load_changed)
        self.webview.connect("load-failed", self._on_load_failed)
        self.webview.connect("notify::title", self._on_title)
        self.webview.connect("notify::uri", self._on_uri)
        self.webview.connect("notify::is-loading", self._on_loading)
        self.webview.connect("notify::estimated-load-progress", self._on_progress)
        self.webview.connect("decide-policy", self._on_decide_policy)
        self.webview.connect("mouse-target-changed", self._on_mouse_target)

    def _on_close_clicked(self, *_a):
        self.browser.close_tab(self)
        return True

    def _on_tab_clicked(self, _w, event):
        if event.button == 1:
            self.browser.switch_tab(self)
        elif event.button == 2:
            self.browser.close_tab(self)
            return True
        return False

    def _is_active(self):
        return self.browser.active_tab is self

    def _apply_title(self, raw_title):
        t = (raw_title or "").strip()
        self.title = t[:120] if t else (short_domain(self.url) or "新标签页")
        self.label.set_text(self.title)
        self.tab_eb.set_tooltip_text(self.title)
        if self._is_active():
            self.browser.update_window_title()

    def _on_title(self, *_a):
        self._apply_title(self.webview.get_title() or "")

    def _on_uri(self, *_a):
        u = self.webview.get_uri()
        if u and not u.startswith("about:"):
            self.url = u
            if self._is_active():
                self.browser.sync_address_from_tab()

    def _on_loading(self, *_a):
        self.loading = bool(self.webview.is_loading())
        if self._is_active():
            self.browser.update_nav_state()

    def _on_progress(self, *_a):
        try:
            self.progress = float(self.webview.get_estimated_load_progress())
        except Exception:
            self.progress = 0.0
        if self._is_active():
            self.browser.set_progress(self.progress if self.loading else 0.0)

    def _on_load_changed(self, _w, event):
        if event == WebKit2.LoadEvent.STARTED:
            self.loading = True
            if not self.error_guard:
                self.failed = False
            self.progress = 0.05
            if self._is_active():
                self.browser.update_nav_state()
                self.browser.set_progress(0.08)
                self.browser.set_status("正在加载…")
                if self.browser.ai_panel_visible:
                    self.browser.update_ai_context()
        elif event == WebKit2.LoadEvent.COMMITTED:
            self.url = self.webview.get_uri() or self.url
            if not (self.webview.get_title() or "").strip():
                self._apply_title("")
            if self._is_active():
                self.browser.sync_address_from_tab()
                self.browser.set_status("正在加载…")
        elif event == WebKit2.LoadEvent.FINISHED:
            self.loading = False
            self.url = self.webview.get_uri() or self.url
            self._apply_title(self.webview.get_title() or "")
            if self._is_active():
                self.browser.update_nav_state()
                self.browser.set_progress(0.0)
                self.browser.set_status("就绪 · " + (self.title or ""))
                self.browser.sync_address_from_tab()
                if self.browser.ai_panel_visible:
                    self.browser.update_ai_context()
            if not self.failed and not self.error_guard:
                self._record_history()

    def _record_history(self):
        u = self.url or ""
        if not (u.startswith("http://") or u.startswith("https://")):
            return
        if u == self.last_recorded:
            return
        self.last_recorded = u
        self.browser.add_history(self.title or short_domain(u), u)

    def _on_load_failed(self, _w, _event, failing_uri, error):
        if self.error_guard:
            return False
        try:
            code = error.code if hasattr(error, "code") else 0
        except Exception:
            code = 0
        if code == int(getattr(WebKit2.NetworkError, "CANCELLED", 1)):
            return False
        self.failed = True
        self.loading = False
        self.error_guard = True
        msg = ""
        try:
            msg = error.message or str(error)
        except Exception:
            msg = str(error)
        reason = "无法连接到该网站" if code == 2 else "页面加载失败"
        if failing_uri.startswith("file://"):
            reason = "无法打开本地页面"
        esc_uri = GLib.markup_escape_text(failing_uri or self.url or "")
        esc_msg = GLib.markup_escape_text(msg or "网络不可用或地址有误")
        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<style>
body {{ margin:0; background:#f7f6fd; color:#332d4f; font-family:"Noto Sans CJK SC",sans-serif; }}
.wrap {{ max-width:640px; margin:80px auto; padding:0 30px; }}
.card {{ background:#fff; border:1px solid #e6e1f5; border-radius:22px; padding:36px 40px; }}
.badge {{ width:64px; height:64px; border-radius:20px; background:#efeafd; color:#6c5ce7;
          font-size:30px; line-height:64px; text-align:center; margin-bottom:18px; }}
h1 {{ font-size:24px; margin:0 0 10px; }}
p {{ color:#777190; line-height:1.7; font-size:14px; }}
.uri {{ background:#f4f1fc; border-radius:12px; padding:10px 14px; color:#5a5280;
        font-family:monospace; font-size:12px; word-break:break-all; margin:16px 0; }}
.err {{ color:#9a94b0; font-size:12px; }}
.btn {{ display:inline-block; margin-top:22px; padding:11px 22px; border-radius:14px;
        background:#6c5ce7; color:#fff; text-decoration:none; font-weight:600; }}
</style></head><body><div class="wrap"><div class="card">
<div class="badge">!</div><h1>{reason}</h1>
<p>ploxOS 浏览器暂时无法访问这个页面。请检查网络连接，或确认网址是否正确。</p>
<div class="uri">{esc_uri}</div>
<p class="err">{esc_msg}</p>
<a class="btn" href="{esc_uri}">重新加载</a>
</div></div></body></html>"""
        self.webview.load_html(html, "about:blank")
        if self._is_active():
            self.browser.update_nav_state()
            self.browser.set_progress(0.0)
            self.browser.set_status("加载失败 · " + (failing_uri or ""))
        GLib.timeout_add(300, self._clear_error_guard)
        return True

    def _clear_error_guard(self):
        self.error_guard = False
        return False

    def _on_decide_policy(self, _w, decision, dtype):
        try:
            if dtype == WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION:
                action = decision.get_navigation_action()
                if action:
                    req = action.get_request()
                    uri = req.get_uri() if req else ""
                    if uri:
                        self.browser.open_tab(uri, switch=True)
                decision.ignore()
                return True
        except Exception:
            pass
        return False

    def _on_mouse_target(self, _w, hit, _mods):
        if not self._is_active():
            return
        try:
            if hit.context_is_link():
                self.browser.set_status(hit.get_link_uri() or "")
            elif hit.context_is_image():
                self.browser.set_status(hit.get_link_uri() or "图片")
            else:
                cur = self.browser.active_tab
                self.browser.set_status("就绪 · " + (cur.title if cur else ""))
        except Exception:
            pass


class PloxBrowser:
    def __init__(self, initial_url=None):
        GLib.set_prgname("plox-browser")
        GLib.set_application_name(APP_NAME)
        try:
            Gdk.set_program_class("plox-browser")
        except Exception:
            pass

        self.tabs = []
        self.active_tab = None
        self.bookmarks = load_json(BOOKMARKS_FILE, [])
        self.history = load_json(HISTORY_FILE, [])
        self.ai_panel_visible = False
        self.ai_busy = False
        self.ai_req_id = 0
        self.ai_mode = "bullets"
        self.ai_style_buttons = {}
        self.ai_job_id = ""
        self.ai_page_text = ""
        self.ai_started_at = 0.0
        self.ai_progress_stop = threading.Event()
        self._addr_lock = False

        self._apply_css()
        self._build_window()
        self.window.connect("destroy", self._on_destroy)
        self.window.connect("key-press-event", self._on_key_press)

        try:
            ctx = WebKit2.WebContext.get_default()
            ctx.connect("download-started", self._on_ctx_download)
        except Exception as e:
            sys.stderr.write("download handler unavailable: %s\n" % e)
        self.open_tab(initial_url or HOME_PAGE, switch=True, background=True)
        self.window.show_all()
        self.panel.hide()
        self.find_revealer.set_reveal_child(False)
        self.progress.hide()
        self.window.present()
        # 等窗口显示后再把焦点给地址栏（避免启动时白屏）
        GLib.timeout_add(150, self._focus_address)

    def _on_ctx_download(self, _ctx, download):
        self.handle_download(download)

    # ---------- UI ----------
    def _apply_css(self):
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        screen = Gdk.Screen.get_default()
        if screen:
            Gtk.StyleContext.add_provider_for_screen(
                screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def _build_window(self):
        self.window = Gtk.Window()
        self.window.set_title(APP_NAME)
        self.window.set_default_size(1360, 850)
        self.window.set_size_request(900, 600)
        self.window.set_position(Gtk.WindowPosition.CENTER)
        try:
            self.window.set_icon_name("web-browser")
        except Exception:
            pass

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.get_style_context().add_class("browser-root")
        self.window.add(root)

        # 顶部导航栏
        topbar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        topbar.get_style_context().add_class("topbar")
        root.pack_start(topbar, False, False, 0)

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        topbar.pack_start(row, False, False, 0)

        self.back_btn = icon_button("go-previous-symbolic", "后退 (Alt+←)")
        self.back_btn.connect("clicked", lambda *a: self.nav("back"))
        row.pack_start(self.back_btn, False, False, 0)
        self.forward_btn = icon_button("go-next-symbolic", "前进 (Alt+→)")
        self.forward_btn.connect("clicked", lambda *a: self.nav("forward"))
        row.pack_start(self.forward_btn, False, False, 0)
        self.reload_btn = icon_button("view-refresh-symbolic", "刷新 (Ctrl+R)")
        self.reload_btn.connect("clicked", lambda *a: self.nav("reload"))
        row.pack_start(self.reload_btn, False, False, 0)
        self.home_btn = icon_button("go-home-symbolic", "主页")
        self.home_btn.connect("clicked", lambda *a: self.nav("home"))
        row.pack_start(self.home_btn, False, False, 0)

        self.addr = Gtk.Entry()
        self.addr.get_style_context().add_class("url-entry")
        self.addr.set_placeholder_text("搜索或输入网址")
        self.addr.set_hexpand(True)
        try:
            self.addr.set_icon_from_icon_name(Gtk.EntryIconPosition.PRIMARY, "network-workgroup-symbolic")
            self.addr.set_icon_activatable(Gtk.EntryIconPosition.PRIMARY, False)
        except Exception:
            pass
        self.addr.connect("activate", self._on_address_enter)
        self.addr.connect("focus-in-event", self._on_addr_focus_in)
        self.addr.connect("button-press-event", self._on_addr_button_press)
        row.pack_start(self.addr, True, True, 0)

        self.bookmark_btn = icon_button("user-bookmarks-symbolic", "添加/取消书签", "nav-btn bookmark-btn")
        self.bookmark_btn.connect("clicked", self._toggle_bookmark)
        row.pack_start(self.bookmark_btn, False, False, 0)

        self.ai_btn = Gtk.Button(label="✦  AI 总结")
        self.ai_btn.get_style_context().add_class("ai-btn")
        self.ai_btn.set_relief(Gtk.ReliefStyle.NONE)
        self.ai_btn.set_can_focus(False)
        self.ai_btn.set_tooltip_text("用本地 AI 总结当前网页")
        self.ai_btn.connect("clicked", self.toggle_ai_panel)
        row.pack_start(self.ai_btn, False, False, 0)

        self.menu_btn = icon_button("open-menu-symbolic", "浏览器菜单")
        self.menu_btn.connect("clicked", self._show_menu)
        row.pack_start(self.menu_btn, False, False, 0)

        # 进度条
        self.progress = Gtk.ProgressBar()
        self.progress.get_style_context().add_class("progress")
        self.progress.set_size_request(-1, 3)
        self.progress.set_no_show_all(True)
        topbar.pack_start(self.progress, False, False, 0)

        # 标签栏
        tabarea = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        tabarea.get_style_context().add_class("tabbar-area")
        root.pack_start(tabarea, False, False, 0)
        self.tab_scroll = Gtk.ScrolledWindow()
        self.tab_scroll.get_style_context().add_class("tabbar-scroll")
        self.tab_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        self.tab_scroll.set_shadow_type(Gtk.ShadowType.NONE)
        self.tab_scroll.set_hexpand(True)
        self.tab_scroll.set_size_request(-1, 38)
        self.tab_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self.tab_scroll.add(self.tab_box)
        tabarea.pack_start(self.tab_scroll, True, True, 0)
        add_btn = icon_button("list-add-symbolic", "新建标签页 (Ctrl+T)", "tab-add")
        add_btn.connect("clicked", lambda *a: self.open_tab(HOME_PAGE, switch=True))
        tabarea.pack_start(add_btn, False, False, 0)

        # 内容区：WebView + AI 侧栏
        self.paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.paned.get_style_context().add_class("content-paned")
        root.pack_start(self.paned, True, True, 0)
        self.stack = Gtk.Stack()
        self.stack.get_style_context().add_class("web-stack")
        self.stack.set_transition_type(Gtk.StackTransitionType.NONE)
        self.stack.set_hexpand(True)
        self.stack.set_vexpand(True)
        self.paned.pack1(self.stack, True, False)

        self._build_ai_panel()

        # 页面内查找栏
        self.find_revealer = Gtk.Revealer()
        self.find_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_UP)
        self.find_revealer.set_transition_duration(160)
        findbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        findbar.get_style_context().add_class("find-bar")
        find_icon = Gtk.Image.new_from_icon_name("edit-find-symbolic", Gtk.IconSize.MENU)
        findbar.pack_start(find_icon, False, False, 0)
        self.find_entry = Gtk.Entry()
        self.find_entry.get_style_context().add_class("find-entry")
        self.find_entry.set_placeholder_text("在页面中查找…")
        self.find_entry.set_width_chars(24)
        self.find_entry.connect("changed", self._on_find_changed)
        self.find_entry.connect("activate", lambda *a: self._find_step(False))
        findbar.pack_start(self.find_entry, False, False, 0)
        prev_btn = Gtk.Button(label="↑")
        prev_btn.get_style_context().add_class("pill-ghost")
        prev_btn.set_tooltip_text("上一个")
        prev_btn.connect("clicked", lambda *a: self._find_step(True))
        findbar.pack_start(prev_btn, False, False, 0)
        next_btn = Gtk.Button(label="↓")
        next_btn.get_style_context().add_class("pill-ghost")
        next_btn.set_tooltip_text("下一个")
        next_btn.connect("clicked", lambda *a: self._find_step(False))
        findbar.pack_start(next_btn, False, False, 0)
        self.find_label = Gtk.Label(label="")
        self.find_label.get_style_context().add_class("find-label")
        findbar.pack_start(self.find_label, False, False, 0)
        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        findbar.pack_start(spacer, True, True, 0)
        close_find = Gtk.Button(label="关闭")
        close_find.get_style_context().add_class("pill-ghost")
        close_find.connect("clicked", self.close_find_bar)
        findbar.pack_start(close_find, False, False, 0)
        self.find_revealer.add(findbar)
        root.pack_start(self.find_revealer, False, False, 0)

        # 底部状态栏
        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        footer.get_style_context().add_class("footer")
        self.status_label = Gtk.Label(label="就绪")
        self.status_label.get_style_context().add_class("footer-label")
        self.status_label.set_ellipsize(Pango.EllipsizeMode.END)
        self.status_label.set_xalign(0)
        footer.pack_start(self.status_label, True, True, 0)
        self.zoom_label = Gtk.Label(label="100%")
        self.zoom_label.get_style_context().add_class("footer-brand")
        footer.pack_start(self.zoom_label, False, False, 0)
        brand = Gtk.Label(label=f"ploxOS Browser v{APP_VERSION} · 本地 AI")
        brand.get_style_context().add_class("footer-brand")
        footer.pack_start(brand, False, False, 0)
        root.pack_start(footer, False, False, 0)

        self._build_menu_popover()

    def _build_ai_panel(self):
        self.panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.panel.get_style_context().add_class("side-panel")
        self.panel.set_size_request(360, -1)

        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        title = Gtk.Label(label="✦  AI 网页总结")
        title.get_style_context().add_class("panel-title")
        title.set_xalign(0)
        head.pack_start(title, True, True, 0)
        close_btn = icon_button("window-close-symbolic", "收起 AI 侧栏", "panel-close", 13)
        close_btn.connect("clicked", lambda *a: self.hide_ai_panel())
        head.pack_start(close_btn, False, False, 0)
        self.panel.pack_start(head, False, False, 0)

        self.ai_context_label = Gtk.Label(label="当前页面：—")
        self.ai_context_label.get_style_context().add_class("panel-sub")
        self.ai_context_label.set_xalign(0)
        self.ai_context_label.set_ellipsize(Pango.EllipsizeMode.END)
        self.ai_context_label.set_max_width_chars(34)
        self.panel.pack_start(self.ai_context_label, False, False, 0)

        sec = Gtk.Label(label="选择总结方式")
        sec.get_style_context().add_class("panel-section")
        sec.set_xalign(0)
        self.panel.pack_start(sec, False, False, 0)
        style_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for mode, label in (("brief", "简明摘要"), ("bullets", "要点清单"), ("detailed", "详细总结")):
            b = Gtk.Button(label=label)
            b.get_style_context().add_class("style-btn")
            b.set_relief(Gtk.ReliefStyle.NONE)
            b.set_can_focus(False)
            b.set_hexpand(True)
            b.connect("clicked", self._on_ai_mode_clicked, mode)
            style_row.pack_start(b, True, True, 0)
            self.ai_style_buttons[mode] = b
        self.panel.pack_start(style_row, False, False, 0)
        self._update_ai_style_buttons()

        self.ai_question = Gtk.Entry()
        self.ai_question.get_style_context().add_class("panel-entry")
        self.ai_question.set_placeholder_text("或针对网页提问（可选）")
        try:
            self.ai_question.set_icon_from_icon_name(Gtk.EntryIconPosition.PRIMARY, "edit-find-symbolic")
            self.ai_question.set_icon_activatable(Gtk.EntryIconPosition.PRIMARY, False)
        except Exception:
            pass
        self.ai_question.connect("activate", lambda *a: self.start_ai_summary())
        self.panel.pack_start(self.ai_question, False, False, 0)

        self.ai_go_btn = Gtk.Button(label="✦  生成总结")
        self.ai_go_btn.get_style_context().add_class("pill-primary")
        self.ai_go_btn.set_relief(Gtk.ReliefStyle.NONE)
        self.ai_go_btn.connect("clicked", lambda *a: self.start_ai_summary())
        self.panel.pack_start(self.ai_go_btn, False, False, 0)

        status_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=7)
        self.ai_spinner = Gtk.Spinner()
        self.ai_spinner.get_style_context().add_class("ai-spinner")
        self.ai_spinner.set_no_show_all(True)
        status_row.pack_start(self.ai_spinner, False, False, 0)
        self.ai_status = Gtk.Label(label="")
        self.ai_status.get_style_context().add_class("panel-status")
        self.ai_status.set_xalign(0)
        self.ai_status.set_line_wrap(True)
        self.ai_status.set_max_width_chars(36)
        status_row.pack_start(self.ai_status, True, True, 0)
        self.panel.pack_start(status_row, False, False, 0)

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        card.get_style_context().add_class("summary-card")
        card.set_vexpand(True)
        chead = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        chead.get_style_context().add_class("summary-head")
        badge = Gtk.Label(label="本地 AI")
        badge.get_style_context().add_class("summary-badge")
        chead.pack_start(badge, False, False, 0)
        cap = Gtk.Label(label="总结结果")
        cap.get_style_context().add_class("panel-section")
        chead.pack_start(cap, False, False, 0)
        sp = Gtk.Box()
        sp.set_hexpand(True)
        chead.pack_start(sp, True, True, 0)
        self.copy_btn = Gtk.Button(label="复制")
        self.copy_btn.get_style_context().add_class("pill-ghost")
        self.copy_btn.set_relief(Gtk.ReliefStyle.NONE)
        self.copy_btn.set_sensitive(False)
        self.copy_btn.connect("clicked", self._copy_summary)
        chead.pack_start(self.copy_btn, False, False, 0)
        card.pack_start(chead, False, False, 0)

        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sw.set_shadow_type(Gtk.ShadowType.NONE)
        sw.set_vexpand(True)
        sw.set_size_request(-1, 260)
        self.summary_view = Gtk.TextView()
        self.summary_view.get_style_context().add_class("summary-view")
        self.summary_view.set_editable(False)
        self.summary_view.set_cursor_visible(False)
        self.summary_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.summary_view.set_left_margin(8)
        self.summary_view.set_right_margin(8)
        self.summary_view.set_top_margin(4)
        self.summary_view.set_bottom_margin(8)
        self.summary_view.set_pixels_above_lines(3)
        self.summary_view.set_pixels_below_lines(3)
        self.summary_view.connect("button-press-event", self._on_summary_click)
        sw.add(self.summary_view)
        card.pack_start(sw, True, True, 0)
        self.panel.pack_start(card, True, True, 0)

        meta = Gtk.Label(label="模型：PloxAI-0.8B-v13F5 · 本机离线运行")
        meta.get_style_context().add_class("panel-meta")
        meta.set_xalign(0)
        self.panel.pack_start(meta, False, False, 0)

        self._set_summary_text(
            "选择上方的总结方式，点击「生成总结」。\n\n"
            "本地 AI 会阅读当前网页正文，提炼关键信息；也可以在输入框里针对网页内容提问。\n\n"
            "图片、PDF 或需要登录的页面可能无法提取正文。")

        self.paned.pack2(self.panel, False, False)

    def _build_menu_popover(self):
        self.menu = Gtk.Popover.new(self.menu_btn)
        self.menu.set_relative_to(self.menu_btn)
        self.menu.set_position(Gtk.PositionType.BOTTOM)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        box.set_size_request(230, -1)

        def row(icon, text, cb):
            b = Gtk.Button()
            b.get_style_context().add_class("menu-item")
            b.set_relief(Gtk.ReliefStyle.NONE)
            b.set_can_focus(False)
            hb = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=9)
            im = Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.MENU)
            try:
                im.set_pixel_size(15)
            except Exception:
                pass
            hb.pack_start(im, False, False, 0)
            lb = Gtk.Label(label=text)
            lb.set_xalign(0)
            hb.pack_start(lb, True, True, 0)
            b.add(hb)
            b.connect("clicked", lambda *a: (self.menu.popdown(), cb()))
            box.pack_start(b, False, False, 0)
            return b

        row("list-add-symbolic", "新建标签页    Ctrl+T", lambda: self.open_tab(HOME_PAGE, switch=True))
        row("user-bookmarks-symbolic", "书签", self.show_bookmarks)
        row("document-open-recent-symbolic", "历史记录", self.show_history)
        row("edit-find-symbolic", "在页面中查找    Ctrl+F", self.open_find_bar)
        row("document-print-symbolic", "打印当前页面", self.print_page)
        sep = Gtk.Separator()
        sep.get_style_context().add_class("menu-sep")
        box.pack_start(sep, False, False, 0)
        row("zoom-in-symbolic", "放大    25%", lambda: self.zoom_step(0.1))
        row("zoom-out-symbolic", "缩小    25%", lambda: self.zoom_step(-0.1))
        row("view-restore-symbolic", "实际大小    100%", self.zoom_reset)
        sep2 = Gtk.Separator()
        sep2.get_style_context().add_class("menu-sep")
        box.pack_start(sep2, False, False, 0)
        row("emblem-system-symbolic", "轻量模式 · NetSurf", self.open_in_netsurf)
        row("dialog-information-symbolic", "关于 ploxOS 浏览器", self.show_about)
        box.show_all()
        self.menu.add(box)

    def _show_menu(self, *_a):
        try:
            if self.menu.get_visible():
                self.menu.popdown()
            else:
                self.menu.popup()
        except Exception:
            pass

    # ---------- 标签页 ----------
    def open_tab(self, url=None, switch=True, background=False):
        tab = Tab(self, url)
        self.tabs.append(tab)
        self.stack.add_named(tab.webview, f"tab-{tab.id}")
        self.tab_box.pack_start(tab.tab_eb, False, False, 0)
        tab.tab_eb.show_all()
        self.tabs_dirty = True
        if switch or self.active_tab is None:
            self.switch_tab(tab)
        if url:
            tab.webview.load_uri(url)
        return tab

    def switch_tab(self, tab):
        if tab not in self.tabs:
            return
        self.active_tab = tab
        self.stack.set_visible_child_name(f"tab-{tab.id}")
        for t in self.tabs:
            ctx = t.tab_eb.get_style_context()
            if t is tab:
                ctx.add_class("active")
                t.label.get_style_context().add_class("active-title")
            else:
                ctx.remove_class("active")
                t.label.get_style_context().remove_class("active-title")
        self.update_window_title()
        self.sync_address_from_tab()
        self.update_nav_state()
        self.zoom_label.set_text(f"{int(round(tab.zoom * 100))}%")
        self.set_progress(tab.progress if tab.loading else 0.0)
        if tab.loading:
            self.set_status("正在加载…")
        else:
            self.set_status("就绪 · " + (tab.title or ""))
        if self.ai_panel_visible:
            self.update_ai_context(reset=True)
        # 关闭查找栏以免控制器指向旧标签
        if self.find_revealer.get_reveal_child():
            self.close_find_bar()

    def close_tab(self, tab):
        if tab not in self.tabs:
            return
        idx = self.tabs.index(tab)
        self.tabs.remove(tab)
        self.stack.remove(tab.webview)
        self.tab_box.remove(tab.tab_eb)
        if self.active_tab is tab:
            if not self.tabs:
                self.window.close()
                return
            nxt = self.tabs[min(idx, len(self.tabs) - 1)]
            self.active_tab = None
            self.switch_tab(nxt)
        try:
            tab.webview.destroy()
        except Exception:
            pass

    def update_window_title(self):
        if self.active_tab:
            t = self.active_tab.title or "新标签页"
            self.window.set_title(f"{t} — {APP_NAME}")

    def nav(self, action):
        tab = self.active_tab
        if not tab:
            return
        w = tab.webview
        if action == "back" and w.can_go_back():
            w.go_back()
        elif action == "forward" and w.can_go_forward():
            w.go_forward()
        elif action == "reload":
            if tab.loading:
                w.stop_loading()
            else:
                if tab.failed or (w.get_uri() or "").startswith("about:blank"):
                    w.load_uri(tab.url or HOME_PAGE)
                else:
                    w.reload()
        elif action == "home":
            w.load_uri(HOME_PAGE)

    def update_nav_state(self):
        tab = self.active_tab
        if not tab:
            return
        w = tab.webview
        try:
            self.back_btn.set_sensitive(w.can_go_back())
            self.forward_btn.set_sensitive(w.can_go_forward())
        except Exception:
            pass
        if tab.loading:
            set_button_icon(self.reload_btn, "process-stop-symbolic")
            self.reload_btn.set_tooltip_text("停止加载")
        else:
            set_button_icon(self.reload_btn, "view-refresh-symbolic")
            self.reload_btn.set_tooltip_text("刷新 (Ctrl+R)")
        self.update_bookmark_button()

    def update_bookmark_button(self):
        tab = self.active_tab
        ctx = self.bookmark_btn.get_style_context()
        if tab and self.is_bookmarked(tab.url):
            ctx.add_class("on")
            self.bookmark_btn.set_tooltip_text("取消书签")
        else:
            ctx.remove_class("on")
            self.bookmark_btn.set_tooltip_text("添加书签")

    def sync_address_from_tab(self):
        tab = self.active_tab
        if not tab or self._addr_lock:
            return
        if self.addr.has_focus():
            return
        u = tab.webview.get_uri() or tab.url or ""
        if u.startswith("about:blank"):
            return
        try:
            icon = "security-high-symbolic" if u.startswith("https://") else "network-workgroup-symbolic"
            self.addr.set_icon_from_icon_name(Gtk.EntryIconPosition.PRIMARY, icon)
        except Exception:
            pass
        if u.startswith("file:///usr/share/ploxos/browser/home.html"):
            text = ""
        else:
            text = urllib.parse.unquote(u)
        if self.addr.get_text() != text:
            self.addr.set_text(text)
        self.update_bookmark_button()

    def _on_address_enter(self, entry):
        url = normalize_url(entry.get_text())
        if not url:
            return
        if not self.active_tab:
            self.open_tab(url)
            return
        self.active_tab.webview.load_uri(url)
        # 载入后把焦点还给网页，下次点击地址栏时可重新全选
        entry.select_region(0, 0)
        GLib.idle_add(self._focus_webview)

    def _focus_webview(self):
        tab = self.active_tab
        if tab:
            try:
                tab.webview.set_can_focus(True)
                self.window.set_focus(tab.webview)
            except Exception:
                pass
        return False

    def _on_addr_focus_in(self, *_a):
        self.addr.select_region(0, -1)
        return False

    def _on_addr_button_press(self, entry, event):
        # 与主流浏览器一致：单击地址栏任意位置立即全选，并消费该事件，
        # 避免随后的 button-release 或默认处理把选区折叠成光标。
        if event.button == 1 and event.type == Gdk.EventType.BUTTON_PRESS:
            entry.grab_focus()
            entry.select_region(0, -1)
            return True
        return False

    def _select_all_address(self):
        try:
            self.addr.select_region(0, -1)
        except Exception:
            pass
        return False

    def set_progress(self, value):
        if value and value > 0.01:
            self.progress.show()
            self.progress.set_fraction(max(0.02, min(1.0, value)))
        else:
            self.progress.hide()

    def set_status(self, text):
        text = (text or "").strip()
        if len(text) > 160:
            text = text[:157] + "…"
        self.status_label.set_text(text if text else "就绪")

    # ---------- 书签与历史 ----------
    def is_bookmarked(self, url):
        if not url:
            return False
        return any(b.get("url") == url for b in self.bookmarks if isinstance(b, dict))

    def _toggle_bookmark(self, *_a):
        tab = self.active_tab
        if not tab or not tab.url.startswith(("http://", "https://", "file://")):
            self.set_status("当前页面不能添加书签")
            return
        if self.is_bookmarked(tab.url):
            self.bookmarks = [b for b in self.bookmarks if not (isinstance(b, dict) and b.get("url") == tab.url)]
            self.set_status("已从书签中移除")
        else:
            self.bookmarks.insert(0, {"title": tab.title or short_domain(tab.url) or tab.url,
                                      "url": tab.url, "time": int(time.time())})
            self.bookmarks = self.bookmarks[:80]
            self.set_status("已添加书签到本地收藏")
        save_json(BOOKMARKS_FILE, self.bookmarks)
        self.update_bookmark_button()

    def add_history(self, title, url):
        try:
            self.history = [h for h in self.history if not (isinstance(h, dict) and h.get("url") == url)]
            self.history.insert(0, {"title": title or short_domain(url) or url, "url": url,
                                    "time": int(time.time())})
            self.history = self.history[:150]
            save_json(HISTORY_FILE, self.history)
        except Exception:
            pass

    def _show_list_dialog(self, title, sub, items, empty_text, clear_cb=None):
        dlg = Gtk.Dialog(title=title, transient_for=self.window, modal=False)
        dlg.set_default_size(600, 520)
        dlg.set_position(Gtk.WindowPosition.CENTER_ON_PARENT)
        area = dlg.get_content_area()
        area.get_style_context().add_class("dialog-root")
        area.set_border_width(16)
        area.set_spacing(10)
        hb = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        tl = Gtk.Label(label=title)
        tl.get_style_context().add_class("dialog-title")
        tl.set_xalign(0)
        hb.pack_start(tl, True, True, 0)
        if clear_cb:
            clr = Gtk.Button(label="清空记录")
            clr.get_style_context().add_class("pill-ghost")
            clr.connect("clicked", lambda *a: (clear_cb(), dlg.destroy()))
            hb.pack_start(clr, False, False, 0)
        area.pack_start(hb, False, False, 0)
        sl = Gtk.Label(label=sub)
        sl.get_style_context().add_class("dialog-sub")
        sl.set_xalign(0)
        area.pack_start(sl, False, False, 0)

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.get_style_context().add_class("list-card")
        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sw.set_shadow_type(Gtk.ShadowType.NONE)
        sw.set_vexpand(True)
        sw.set_size_request(-1, 380)
        lb = Gtk.ListBox()
        lb.set_selection_mode(Gtk.SelectionMode.NONE)
        lb.set_activate_on_single_click(True)

        if not items:
            el = Gtk.Label(label=empty_text)
            el.get_style_context().add_class("list-empty")
            lb.add(el)
        else:
            for it in items:
                u = it.get("url") or ""
                row = Gtk.ListBoxRow()
                row._plox_url = u
                hb2 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
                hb2.get_style_context().add_class("list-row")
                t = Gtk.Label(label=it.get("title") or u)
                t.get_style_context().add_class("list-title")
                t.set_xalign(0)
                t.set_ellipsize(Pango.EllipsizeMode.END)
                t.set_max_width_chars(52)
                hb2.pack_start(t, False, False, 0)
                ul = Gtk.Label(label=urllib.parse.unquote(u))
                ul.get_style_context().add_class("list-url")
                ul.set_xalign(0)
                ul.set_ellipsize(Pango.EllipsizeMode.END)
                ul.set_max_width_chars(64)
                hb2.pack_start(ul, False, False, 0)
                row.add(hb2)
                lb.add(row)

        def on_act(_lb, row):
            u = getattr(row, "_plox_url", None)
            if u:
                dlg.destroy()
                if self.active_tab:
                    self.active_tab.webview.load_uri(u)
                else:
                    self.open_tab(u)

        lb.connect("row-activated", on_act)
        sw.add(lb)
        card.pack_start(sw, True, True, 0)
        area.pack_start(card, True, True, 0)
        dlg.add_button("关闭", Gtk.ResponseType.CLOSE)
        dlg.connect("response", lambda *a: dlg.destroy())
        dlg.show_all()

    def show_bookmarks(self):
        self._show_list_dialog("书签", "点击条目即可打开 · 点击地址栏右侧书签按钮可添加或取消",
                               list(self.bookmarks), "还没有书签，点击地址栏右侧的书签图标收藏网页。")

    def show_history(self):
        def clear_hist():
            self.history = []
            save_json(HISTORY_FILE, self.history)
            self.set_status("历史记录已清空")
        self._show_list_dialog("历史记录", "仅保存在本机 · 点击可重新打开",
                               list(self.history), "暂无浏览历史。", clear_cb=clear_hist)

    # ---------- 查找 / 缩放 / 打印 / 下载 ----------
    def open_find_bar(self):
        self.find_revealer.set_reveal_child(True)
        self.find_entry.grab_focus()
        text = self.find_entry.get_text()
        if text:
            GLib.timeout_add(50, self._initial_find, text)

    def _initial_find(self, text):
        self._do_find(text)
        return False

    def close_find_bar(self, *_a):
        self.find_revealer.set_reveal_child(False)
        self.find_label.set_text("")
        if self.active_tab:
            try:
                self.active_tab.webview.get_find_controller().search("", WebKit2.FindOptions.NONE, 0)
            except Exception:
                pass
            self.active_tab.webview.grab_focus()

    def _on_find_changed(self, entry):
        self._do_find(entry.get_text())

    def _do_find(self, text):
        tab = self.active_tab
        if not tab:
            return
        try:
            fc = tab.webview.get_find_controller()
            if not getattr(self, "_find_connected", False):
                try:
                    fc.connect("found-text", lambda c, n: self.find_label.set_text(f"找到 {int(n)} 处匹配"))
                    fc.connect("failed-to-find-text", lambda c: self.find_label.set_text("未找到匹配"))
                    self._find_connected = True
                except Exception:
                    self._find_connected = True
            if not text:
                fc.search("", WebKit2.FindOptions.NONE, 0)
                self.find_label.set_text("")
                return
            fc.search(text, WebKit2.FindOptions.CASE_INSENSITIVE | WebKit2.FindOptions.WRAP_AROUND, 1000)
        except Exception as e:
            self.find_label.set_text("查找不可用")

    def _find_step(self, backwards):
        tab = self.active_tab
        text = self.find_entry.get_text()
        if not tab or not text:
            return
        try:
            fc = tab.webview.get_find_controller()
            if backwards:
                fc.search_previous()
            else:
                fc.search_next()
        except Exception:
            pass

    def zoom_step(self, delta):
        tab = self.active_tab
        if not tab:
            return
        z = max(0.5, min(2.5, round(tab.zoom + delta, 2)))
        tab.zoom = z
        try:
            tab.webview.set_zoom_level(z)
        except Exception:
            pass
        self.zoom_label.set_text(f"{int(round(z * 100))}%")
        self.set_status(f"页面缩放 {int(round(z * 100))}%")

    def zoom_reset(self):
        tab = self.active_tab
        if not tab:
            return
        tab.zoom = 1.0
        try:
            tab.webview.set_zoom_level(1.0)
        except Exception:
            pass
        self.zoom_label.set_text("100%")
        self.set_status("页面缩放已恢复为 100%")

    def print_page(self):
        tab = self.active_tab
        if not tab:
            return
        try:
            op = WebKit2.PrintOperation.new(tab.webview)
            op.connect("failed", lambda *a: self.set_status("打印失败或已取消"))
            op.connect("finished", lambda *a: self.set_status("打印任务已提交"))
            op.run_dialog(self.window)
        except Exception as e:
            self.set_status("打印功能不可用：" + str(e)[:60])

    def handle_download(self, download):
        try:
            dest_dir = os.path.expanduser("~/下载")
            if not os.path.isdir(dest_dir):
                alt = os.path.expanduser("~/Downloads")
                dest_dir = alt if os.path.isdir(alt) else dest_dir
            os.makedirs(dest_dir, exist_ok=True)
            req = download.get_request()
            uri = req.get_uri() if req else ""
            suggested = ""
            try:
                resp = download.get_response()
                if resp:
                    cd = resp.get_property("content-disposition") or ""
                    m = re.search(r'filename="?([^";]+)', cd)
                    if m:
                        suggested = urllib.parse.unquote(m.group(1))
            except Exception:
                pass
            if not suggested:
                suggested = urllib.parse.unquote(os.path.basename(urllib.parse.urlparse(uri).path)) or "download.bin"
            suggested = re.sub(r"[/\\\x00]", "_", suggested)[:120] or "download.bin"
            base, ext = os.path.splitext(suggested)
            path = os.path.join(dest_dir, suggested)
            n = 1
            while os.path.exists(path):
                path = os.path.join(dest_dir, f"{base} ({n}){ext}")
                n += 1
            download.set_destination("file://" + urllib.parse.quote(path, safe="/"))
            self.set_status(f"开始下载：{os.path.basename(path)}")

            def on_finished(dl):
                GLib.idle_add(lambda: self.set_status(f"下载完成：{os.path.basename(path)}"))

            def on_failed(dl, err):
                GLib.idle_add(lambda: self.set_status("下载失败"))

            try:
                download.connect("finished", on_finished)
                download.connect("failed", on_failed)
            except Exception:
                pass
        except Exception as e:
            self.set_status("无法保存下载文件：" + str(e)[:70])

    def open_in_netsurf(self):
        tab = self.active_tab
        url = tab.url if tab else HOME_PAGE
        if not os.path.isfile(NETSURF_BIN):
            self.set_status("NetSurf 轻量内核未安装")
            return
        try:
            subprocess.Popen([NETSURF_BIN, url], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.set_status("已用 NetSurf 轻量内核打开当前页面")
        except Exception as e:
            self.set_status("无法启动 NetSurf：" + str(e)[:60])

    def show_about(self):
        dlg = Gtk.AboutDialog(transient_for=self.window, modal=True)
        dlg.set_program_name("ploxOS 浏览器")
        dlg.set_version(APP_VERSION)
        dlg.set_comments("Vega · 圆角现代界面、多标签、书签历史、页面查找、缩放、下载与打印；\n接入本地 AI，可选择简明摘要、要点清单、详细总结或针对网页提问。\n\n内核：WebKitGTK 4.0；轻量模式：自编译 NetSurf 3.10。")
        dlg.set_logo_icon_name("web-browser")
        dlg.run()
        dlg.destroy()

    # ---------- AI 网页总结 ----------
    def toggle_ai_panel(self, *_a):
        if self.ai_panel_visible:
            self.hide_ai_panel()
        else:
            self.show_ai_panel()

    def show_ai_panel(self):
        self.ai_panel_visible = True
        self.panel.show_all()
        self.panel.set_visible(True)
        self.ai_btn.get_style_context().add_class("open")
        self.update_ai_context(reset=False)
        # 给侧栏约 360px，主页面保持足够宽度
        try:
            alloc = self.paned.get_allocated_width()
            if alloc > 1050:
                self.paned.set_position(alloc - 372)
        except Exception:
            pass

    def hide_ai_panel(self):
        self.ai_panel_visible = False
        self.panel.hide()
        self.ai_btn.get_style_context().remove_class("open")
        self.ai_req_id += 1
        try:
            self.ai_progress_stop.set()
        except Exception:
            pass
        self._set_ai_busy(False)

    def _on_ai_mode_clicked(self, _b, mode):
        self.ai_mode = mode
        self._update_ai_style_buttons()

    def _update_ai_style_buttons(self):
        for m, b in self.ai_style_buttons.items():
            ctx = b.get_style_context()
            if m == self.ai_mode:
                ctx.add_class("active")
            else:
                ctx.remove_class("active")

    def update_ai_context(self, reset=False):
        tab = self.active_tab
        if not tab:
            return
        if reset:
            self.ai_req_id += 1
            try:
                self.ai_progress_stop.set()
            except Exception:
                pass
            self._set_ai_busy(False)
            self._set_summary_text(
                "选择上方的总结方式，点击「生成总结」。\n\n"
                "本地 AI 会阅读当前网页正文，提炼关键信息；也可以在输入框里针对网页内容提问。\n\n"
                "图片、PDF 或需要登录的页面可能无法提取正文。")
            self.copy_btn.set_sensitive(False)
            self.ai_status.set_text("")
            self.ai_question.set_text("")
        t = tab.title or "新标签页"
        if len(t) > 24:
            t = t[:23] + "…"
        d = short_domain(tab.url)
        self.ai_context_label.set_text(f"当前页面：{t}" + (f" · {d}" if d else ""))
        self.ai_context_label.set_tooltip_text(tab.title or tab.url or "")

    def _set_summary_text(self, text):
        buf = self.summary_view.get_buffer()
        buf.set_text(text or "")
        self._summary_text = text or ""
        self.copy_btn.set_sensitive(bool((text or "").strip()) and not self.ai_busy)

    def _set_ai_busy(self, busy):
        self.ai_busy = busy
        self.ai_go_btn.set_sensitive(not busy)
        self.ai_go_btn.set_label("正在总结…" if busy else "✦  生成总结")
        if busy:
            self.ai_spinner.show()
            self.ai_spinner.start()
            self.copy_btn.set_sensitive(False)
        else:
            self.ai_spinner.stop()
            self.ai_spinner.hide()
            self.copy_btn.set_sensitive(bool(getattr(self, "_summary_text", "").strip()))

    def _copy_summary(self, *_a):
        text = getattr(self, "_summary_text", "")
        if not text:
            return
        cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        cb.set_text(text, -1)
        cb.store()
        self.set_status("已复制总结到剪贴板")
        self.ai_status.set_text("已复制到剪贴板")

    def _on_summary_click(self, _w, event):
        # 右键复制选中的文本
        if event.button == 3 and event.type == Gdk.EventType.BUTTON_PRESS:
            buf = self.summary_view.get_buffer()
            if buf.get_selection_bounds():
                s, e = buf.get_selection_bounds()
                txt = buf.get_text(s, e, False)
                cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
                cb.set_text(txt, -1)
                cb.store()
                self.set_status("已复制选中文本")
                return True
        return False

    def start_ai_summary(self):
        if self.ai_busy:
            return
        tab = self.active_tab
        if not tab:
            return
        question = self.ai_question.get_text().strip()
        if not self.ai_panel_visible:
            self.show_ai_panel()
        self.ai_req_id += 1
        req_id = self.ai_req_id
        self.ai_job_id = "ai-%d-%d" % (int(time.time() * 1000), req_id)
        self.ai_started_at = time.time()
        self.ai_page_text = ""
        try:
            self.ai_progress_stop.set()
        except Exception:
            pass
        self.ai_progress_stop = threading.Event()
        self._set_ai_busy(True)
        self.ai_status.set_text("正在提取当前网页正文…")
        self._set_summary_text("正在阅读网页…\n\nAI 网页总结已启动，正在提取正文；生成期间会实时显示模型进度。")
        tab_title = tab.title or ""
        tab_url = tab.url or tab.webview.get_uri() or ""

        js = r"""
        (function () {
          try {
            var main = document.querySelector('article') || document.querySelector('main') || document.querySelector('[role="main"]');
            var text = '';
            if (main && main.innerText && main.innerText.length > 260) {
              text = main.innerText;
            } else if (document.body) {
              text = document.body.innerText || '';
            }
            text = String(text || '').replace(/\u00a0/g, ' ').replace(/\n[ \t]*\n+/g, '\n\n');
            return text.slice(0, 16000);
          } catch (e) { return ''; }
        })();
        """
        try:
            tab.webview.run_javascript(js, None, self._on_text_extracted,
                                       {"req_id": req_id, "title": tab_title, "url": tab_url,
                                        "question": question, "mode": self.ai_mode})
        except Exception:
            self._launch_ai_request(req_id, tab_title, tab_url, "", question, self.ai_mode)

    def _on_text_extracted(self, webview, result, data):
        req_id = data.get("req_id")
        if req_id != self.ai_req_id or not self.ai_busy:
            return
        text = ""
        try:
            res = webview.run_javascript_finish(result)
            if res:
                jsval = res.get_js_value()
                if jsval:
                    try:
                        if jsval.is_string():
                            text = jsval.to_string() or ""
                    except Exception:
                        text = jsval.to_string() or ""
        except Exception:
            text = ""
        text = (text or "").strip()
        if req_id != self.ai_req_id:
            return
        if len(text) >= 24:
            self.ai_status.set_text("网页正文已提取，正在调用本地 AI…")
        else:
            self.ai_status.set_text("未能从页面提取正文，正在由本地服务尝试获取…")
        self._launch_ai_request(req_id, data.get("title", ""), data.get("url", ""),
                                text, data.get("question", ""), data.get("mode", "bullets"))

    def _launch_ai_request(self, req_id, title, url, text, question, mode):
        if not getattr(self, "ai_job_id", ""):
            self.ai_job_id = "ai-%d-%d" % (int(time.time() * 1000), req_id)
        if not self.ai_started_at:
            self.ai_started_at = time.time()
        self.ai_page_text = text or ""
        payload = {"url": url, "title": title, "text": text,
                   "question": question, "mode": mode, "job_id": self.ai_job_id}
        threading.Thread(target=self._ai_worker, args=(req_id, payload), daemon=True).start()
        threading.Thread(target=self._ai_progress_worker, args=(req_id, self.ai_job_id),
                         daemon=True).start()

    def _ai_progress_worker(self, req_id, job_id):
        stop_ev = self.ai_progress_stop
        while not stop_ev.is_set():
            if req_id != self.ai_req_id or not self.ai_busy:
                break
            try:
                url = API_BASE + "/api/browser/ai/progress?job_id=" + urllib.parse.quote(job_id)
                with urllib.request.urlopen(url, timeout=2.5) as r:
                    p = json.loads(r.read().decode("utf-8"))
            except Exception:
                p = None
            if p and req_id == self.ai_req_id and self.ai_busy:
                # 每秒刷新一次：即使阶段/字数未变，也要更新已等待秒数，
                # 避免模型加载或首字等待期间界面看起来卡死。
                GLib.idle_add(self._on_ai_progress, req_id, p)
            if stop_ev.wait(1.0):
                break

    def _on_ai_progress(self, req_id, p):
        if req_id != self.ai_req_id or not self.ai_busy or not self.ai_panel_visible:
            return False
        phase = p.get("phase") or ""
        elapsed = int(time.time() - self.ai_started_at) if self.ai_started_at else int(p.get("elapsed") or 0)
        partial = (p.get("partial") or "").strip()
        chars = int(p.get("chars") or 0)
        if phase == "preparing":
            msg = p.get("message") or "正在读取网页正文…"
            self.ai_status.set_text(f"{msg}（{elapsed} 秒）")
        elif phase == "loading_model":
            self.ai_status.set_text(f"正在加载本地 AI 模型…（已等待 {elapsed} 秒）")
            self._set_summary_text("正在准备本地 AI 模型…\n\n首次调用需要加载 0.5B 模型（约 400MB），"
                                   f"已等待 {elapsed} 秒。加载完成后会自动开始总结。")
        elif phase == "generating":
            if chars > 0 or partial:
                self.ai_status.set_text(f"本地 AI 正在生成总结… 已生成 {chars} 字 · {elapsed} 秒")
                self._set_summary_text(partial + "\n\n▍正在生成…")
            else:
                self.ai_status.set_text(f"本地 AI 正在阅读网页并准备首字… {elapsed} 秒")
                self._set_summary_text("本地 AI 正在阅读网页并生成总结…\n\n"
                                       f"已等待 {elapsed} 秒。当前设备使用 CPU 推理时，"
                                       "长网页的首次响应可能需要数分钟，请保持页面打开。\n\n"
                                       "提示：生成结束后会自动显示结果；如超时会提供本地快速摘要。")
        else:
            msg = p.get("message") or ""
            if msg and elapsed:
                self.ai_status.set_text(f"{msg}（{elapsed} 秒）")
        return False

    @staticmethod
    def _quick_extractive_summary(text):
        raw = re.sub(r"\s+", " ", str(text or "")).strip()
        if len(raw) < 24:
            return ""
        chunks = [c.strip() for c in re.split(r"(?<=[。！？!?；;])|\n+", raw) if c.strip()]
        picked = []
        total = 0
        for c in chunks:
            if len(c) < 8:
                continue
            if len(c) > 90:
                c = c[:90].rstrip() + "…"
            if c in picked:
                continue
            picked.append(c)
            total += len(c)
            if len(picked) >= 3 or total >= 220:
                break
        if not picked:
            picked = [raw[:180] + ("…" if len(raw) > 180 else "")]
        return "\n".join("• " + c for c in picked)

    def _ai_worker(self, req_id, payload):
        result = None
        try:
            req = urllib.request.Request(
                API_BASE + "/api/browser/ai",
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST")
            with urllib.request.urlopen(req, timeout=1920) as r:
                result = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            msg = f"本地服务返回 HTTP {e.code}"
            try:
                body = json.loads(e.read().decode("utf-8", "replace"))
                msg = body.get("error") or msg
            except Exception:
                pass
            result = {"ok": False, "error": msg}
        except Exception as e:
            result = {"ok": False, "error": "无法连接本地 AI 服务：" + str(e)[:120]}
        GLib.idle_add(self._on_ai_result, req_id, result)

    def _on_ai_result(self, req_id, result):
        if req_id != self.ai_req_id:
            return False
        try:
            self.ai_progress_stop.set()
        except Exception:
            pass
        self._set_ai_busy(False)
        if not self.ai_panel_visible:
            return False
        if result and result.get("ok"):
            reply = (result.get("reply") or "").strip()
            self._set_summary_text(reply)
            self.copy_btn.set_sensitive(True)
            elapsed = result.get("elapsed")
            extra = f" · 生成用时 {elapsed:g} 秒" if isinstance(elapsed, (int, float)) else ""
            self.ai_status.set_text("总结完成 · 已读取约 %s 字正文%s" % (result.get("chars", 0), extra))
            model = result.get("model") or "PloxAI-0.8B-v13F5 · 本地离线"
            self.set_status("AI 网页总结已生成 · " + model)
        else:
            err = (result or {}).get("error") or "生成失败，请稍后重试"
            quick = self._quick_extractive_summary(getattr(self, "ai_page_text", ""))
            if quick:
                self._set_summary_text("快速摘要（浏览器本地提取）\n\n" + quick +
                                       "\n\n提示：本地 AI 本次未完成（" + err +
                                       "），已自动退回本地提取要点；可稍后重试模型总结。")
                self.copy_btn.set_sensitive(True)
                self.ai_status.set_text("本地 AI 未完成，已生成快速摘要")
                self.set_status("本地 AI 未完成，已生成快速摘要")
            else:
                self._set_summary_text("未能生成总结\n\n" + err +
                                       "\n\n请确认网络可访问、页面有文字内容，或检查本地 AI 服务状态后重试。")
                self.copy_btn.set_sensitive(False)
                self.ai_status.set_text("生成失败")
                self.set_status("AI 总结失败：" + err)
        return False

    # ---------- 快捷键 ----------
    def _focus_address(self):
        try:
            self.addr.grab_focus()
            self.addr.select_region(0, -1)
        except Exception:
            pass
        return False

    def _on_key_press(self, _w, event):
        state = event.state & Gtk.accelerator_get_default_mod_mask()
        ctrl = bool(state & Gdk.ModifierType.CONTROL_MASK)
        alt = bool(state & Gdk.ModifierType.MOD1_MASK)
        key = event.keyval
        if ctrl and key in (Gdk.KEY_l, Gdk.KEY_L):
            self.addr.grab_focus()
            self.addr.select_region(0, -1)
            return True
        if ctrl and key in (Gdk.KEY_t, Gdk.KEY_T):
            self.open_tab(HOME_PAGE, switch=True)
            return True
        if ctrl and key in (Gdk.KEY_w, Gdk.KEY_W):
            if self.active_tab:
                self.close_tab(self.active_tab)
            return True
        if ctrl and key in (Gdk.KEY_r, Gdk.KEY_R):
            self.nav("reload")
            return True
        if ctrl and key in (Gdk.KEY_f, Gdk.KEY_F):
            self.open_find_bar()
            return True
        if ctrl and key in (Gdk.KEY_equal, Gdk.KEY_plus, Gdk.KEY_KP_Add):
            self.zoom_step(0.1)
            return True
        if ctrl and key in (Gdk.KEY_minus, Gdk.KEY_underscore, Gdk.KEY_KP_Subtract):
            self.zoom_step(-0.1)
            return True
        if ctrl and key in (Gdk.KEY_0, Gdk.KEY_KP_0):
            self.zoom_reset()
            return True
        if alt and key in (Gdk.KEY_Left,):
            self.nav("back")
            return True
        if alt and key in (Gdk.KEY_Right,):
            self.nav("forward")
            return True
        if key == Gdk.KEY_Escape:
            if self.find_revealer.get_reveal_child():
                self.close_find_bar()
                return True
            if self.ai_panel_visible:
                self.hide_ai_panel()
                return True
        return False

    def _on_destroy(self, *_a):
        self.ai_req_id += 1
        Gtk.main_quit()


def main():
    url = None
    if len(sys.argv) > 1:
        arg = " ".join(sys.argv[1:]).strip()
        if arg:
            url = normalize_url(arg)
    try:
        app = PloxBrowser(url)
        Gtk.main()
    except Exception as e:
        sys.stderr.write("plox-browser error: %s\n" % e)
        raise


if __name__ == "__main__":
    main()