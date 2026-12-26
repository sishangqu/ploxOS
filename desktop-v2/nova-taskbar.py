#!/usr/bin/python3
"""ploxOS 任务栏（Windows 11 风格）：整条贴底、图标居中、右侧托盘显示天气与时间。

设计约束：
- 不依赖合成器：整条栏用不透明深色，绝不用半透明（无合成器时 alpha 会变黑边）。
- 占满屏幕宽度，高度 52px，贴底；Openbox 的 <margins> 把工作区让出 52px，
  所以最大化窗口不会压到任务栏（不重叠）。
- 类型提示 DOCK + keep_above，保证盖在应用窗口之上；不接受焦点、不进任务栏。
"""
import cairo
import json
import math
import os
import subprocess
import threading
import time
import urllib.request

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

API = "http://127.0.0.1:8765"
BAR_H = 52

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


def icon_editor(cr, s):
    """文本编辑：文档与三行文本。"""
    cr.set_line_width(s * 0.085)
    cr.set_line_cap(1)
    cr.rectangle(s * 0.22, s * 0.12, s * 0.56, s * 0.76)
    cr.stroke()
    for yy, x2 in ((0.36, 0.68), (0.52, 0.68), (0.68, 0.54)):
        cr.move_to(s * 0.32, s * yy)
        cr.line_to(s * x2, s * yy)
        cr.stroke()


def icon_code(cr, s):
    """开发者：尖括号代码符号。"""
    cr.set_line_width(s * 0.11)
    cr.set_line_cap(1)
    cr.move_to(s * 0.37, s * 0.26)
    cr.line_to(s * 0.13, s * 0.50)
    cr.line_to(s * 0.37, s * 0.74)
    cr.stroke()
    cr.move_to(s * 0.63, s * 0.26)
    cr.line_to(s * 0.87, s * 0.50)
    cr.line_to(s * 0.63, s * 0.74)
    cr.stroke()
    cr.move_to(s * 0.57, s * 0.18)
    cr.line_to(s * 0.43, s * 0.82)
    cr.stroke()


def icon_wine(cr, s):
    """Wine 高脚杯：杯身 + 杯柱 + 底座。"""
    cr.set_line_width(s * 0.095)
    cr.set_line_cap(1)
    # 杯身（U 形）
    cr.new_sub_path()
    cr.move_to(s * 0.26, s * 0.12)
    cr.line_to(s * 0.74, s * 0.12)
    cr.curve_to(s * 0.74, s * 0.40, s * 0.62, s * 0.55, s * 0.50, s * 0.55)
    cr.curve_to(s * 0.38, s * 0.55, s * 0.26, s * 0.40, s * 0.26, s * 0.12)
    cr.close_path()
    cr.stroke()
    # 杯柱与底座
    cr.move_to(s * 0.50, s * 0.55)
    cr.line_to(s * 0.50, s * 0.84)
    cr.stroke()
    cr.new_sub_path()
    cr.move_to(s * 0.30, s * 0.86)
    cr.line_to(s * 0.70, s * 0.86)
    cr.stroke()


def icon_spark(cr, s):
    """AI 助手：四角星。"""
    import math
    cr.new_path()
    c = s / 2
    r = s * 0.44
    cr.new_sub_path()
    for i in range(8):
        a = i * math.pi / 4 - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.34
        x, y = c + math.cos(a) * rr, c + math.sin(a) * rr
        if i == 0:
            cr.move_to(x, y)
        else:
            cr.line_to(x, y)
    cr.close_path()
    cr.fill()


def icon_lock(cr, s):
    """保密箱：挂锁。"""
    cr.new_path()
    cr.set_line_width(s * 0.09)
    cr.arc(s * 0.5, s * 0.42, s * 0.19, 3.1416, 6.2832)
    cr.stroke()
    rrect(cr, s * 0.20, s * 0.42, s * 0.60, s * 0.44, s * 0.08)
    cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.96)
    cr.arc(s * 0.5, s * 0.60, s * 0.055, 0, 6.2832)
    cr.fill()
    cr.rectangle(s * 0.463, s * 0.60, s * 0.074, s * 0.14)
    cr.fill()


def icon_transfer(cr, s):
    """文件互传：双向箭头。"""
    cr.new_path()
    cr.set_line_width(s * 0.09)
    cr.set_line_cap(1)
    cr.move_to(s * 0.14, s * 0.38)
    cr.line_to(s * 0.82, s * 0.38)
    cr.stroke()
    cr.move_to(s * 0.64, s * 0.20)
    cr.line_to(s * 0.84, s * 0.38)
    cr.line_to(s * 0.64, s * 0.56)
    cr.stroke()
    cr.move_to(s * 0.86, s * 0.68)
    cr.line_to(s * 0.18, s * 0.68)
    cr.stroke()
    cr.move_to(s * 0.36, s * 0.50)
    cr.line_to(s * 0.16, s * 0.68)
    cr.line_to(s * 0.36, s * 0.86)
    cr.stroke()


def icon_calc(cr, s):
    """计算器：屏幕 + 按键。"""
    cr.new_path()
    cr.set_line_width(s * 0.075)
    rrect(cr, s * 0.19, s * 0.10, s * 0.62, s * 0.80, s * 0.10)
    cr.stroke()
    cr.move_to(s * 0.19, s * 0.34)
    cr.line_to(s * 0.81, s * 0.34)
    cr.stroke()
    for dx in (0.36, 0.50, 0.64):
        for dy in (0.48, 0.62, 0.76):
            cr.arc(s * dx, s * dy, s * 0.035, 0, 6.2832)
            cr.fill()


def icon_image(cr, s):
    """图片：相框 + 山与太阳。"""
    cr.new_path()
    cr.set_line_width(s * 0.075)
    rrect(cr, s * 0.13, s * 0.17, s * 0.74, s * 0.66, s * 0.11)
    cr.stroke()
    cr.arc(s * 0.35, s * 0.36, s * 0.075, 0, 6.2832)
    cr.fill()
    cr.move_to(s * 0.20, s * 0.72)
    cr.line_to(s * 0.43, s * 0.51)
    cr.line_to(s * 0.60, s * 0.65)
    cr.line_to(s * 0.72, s * 0.53)
    cr.line_to(s * 0.82, s * 0.63)
    cr.stroke()


def icon_doc(cr, s):
    """文档：页面 + 标题线。"""
    cr.new_path()
    cr.set_line_width(s * 0.075)
    rrect(cr, s * 0.22, s * 0.10, s * 0.56, s * 0.80, s * 0.08)
    cr.stroke()
    cr.set_line_cap(1)
    for yy, x2 in ((0.34, 0.66), (0.50, 0.66), (0.66, 0.52)):
        cr.move_to(s * 0.34, s * yy)
        cr.line_to(s * x2, s * yy)
        cr.stroke()


def icon_sheet(cr, s):
    """表格：网格。"""
    cr.new_path()
    cr.set_line_width(s * 0.075)
    rrect(cr, s * 0.14, s * 0.17, s * 0.72, s * 0.66, s * 0.08)
    cr.stroke()
    cr.move_to(s * 0.14, s * 0.40)
    cr.line_to(s * 0.86, s * 0.40)
    cr.stroke()
    cr.move_to(s * 0.14, s * 0.60)
    cr.line_to(s * 0.86, s * 0.60)
    cr.stroke()
    cr.move_to(s * 0.40, s * 0.17)
    cr.line_to(s * 0.40, s * 0.83)
    cr.stroke()
    cr.move_to(s * 0.62, s * 0.17)
    cr.line_to(s * 0.62, s * 0.83)
    cr.stroke()


def icon_pdf(cr, s):
    """PDF：页面 + 三角形标记。"""
    cr.new_path()
    cr.set_line_width(s * 0.075)
    rrect(cr, s * 0.22, s * 0.10, s * 0.56, s * 0.80, s * 0.08)
    cr.stroke()
    cr.move_to(s * 0.35, s * 0.30)
    cr.line_to(s * 0.65, s * 0.30)
    cr.stroke()
    cr.move_to(s * 0.35, s * 0.44)
    cr.line_to(s * 0.56, s * 0.44)
    cr.stroke()
    cr.move_to(s * 0.38, s * 0.72)
    cr.line_to(s * 0.62, s * 0.72)
    cr.line_to(s * 0.50, s * 0.54)
    cr.close_path()
    cr.fill()


def icon_mail(cr, s):
    """邮件：信封。"""
    cr.new_path()
    cr.set_line_width(s * 0.075)
    rrect(cr, s * 0.12, s * 0.24, s * 0.76, s * 0.54, s * 0.09)
    cr.stroke()
    cr.move_to(s * 0.16, s * 0.29)
    cr.line_to(s * 0.50, s * 0.54)
    cr.line_to(s * 0.84, s * 0.29)
    cr.stroke()


def icon_disk(cr, s):
    """磁盘：硬盘盒 + 指示灯。"""
    cr.new_path()
    cr.set_line_width(s * 0.075)
    rrect(cr, s * 0.12, s * 0.24, s * 0.76, s * 0.52, s * 0.11)
    cr.stroke()
    cr.move_to(s * 0.16, s * 0.57)
    cr.line_to(s * 0.84, s * 0.57)
    cr.stroke()
    cr.arc(s * 0.70, s * 0.68, s * 0.045, 0, 6.2832)
    cr.fill()
    cr.arc(s * 0.30, s * 0.68, s * 0.045, 0, 6.2832)
    cr.fill()


def icon_music(cr, s):
    """音乐：八分音符。"""
    cr.new_path()
    cr.set_line_width(s * 0.09)
    cr.set_line_cap(1)
    cr.move_to(s * 0.58, s * 0.18)
    cr.line_to(s * 0.58, s * 0.66)
    cr.stroke()
    cr.move_to(s * 0.58, s * 0.18)
    cr.curve_to(s * 0.78, s * 0.24, s * 0.82, s * 0.36, s * 0.74, s * 0.48)
    cr.stroke()
    cr.arc(s * 0.42, s * 0.72, s * 0.17, 0, 6.2832)
    cr.fill()


def icon_video(cr, s):
    """视频：屏幕 + 播放三角。"""
    cr.new_path()
    cr.set_line_width(s * 0.075)
    rrect(cr, s * 0.10, s * 0.22, s * 0.80, s * 0.56, s * 0.11)
    cr.stroke()
    cr.move_to(s * 0.43, s * 0.36)
    cr.line_to(s * 0.43, s * 0.64)
    cr.line_to(s * 0.67, s * 0.50)
    cr.close_path()
    cr.fill()


def icon_info(cr, s):
    """信息：圆圈 i。"""
    cr.new_path()
    cr.set_line_width(s * 0.08)
    cr.arc(s * 0.5, s * 0.5, s * 0.36, 0, 6.2832)
    cr.stroke()
    cr.arc(s * 0.5, s * 0.32, s * 0.055, 0, 6.2832)
    cr.fill()
    cr.rectangle(s * 0.455, s * 0.43, s * 0.09, s * 0.30)
    cr.fill()


def icon_printer(cr, s):
    """打印：纸盒 + 上纸与出纸。"""
    cr.new_path()
    cr.set_line_width(s * 0.075)
    cr.rectangle(s * 0.28, s * 0.12, s * 0.44, s * 0.24)
    cr.stroke()
    rrect(cr, s * 0.12, s * 0.34, s * 0.76, s * 0.34, s * 0.08)
    cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.96)
    cr.rectangle(s * 0.28, s * 0.62, s * 0.44, s * 0.22)
    cr.fill()


HOLE = [0.5, 0.5, 0.5]

ICONS = {"desk": icon_desk, "nova": icon_nova, "market": icon_store, "files": icon_files,
         "terminal": icon_terminal, "browser": icon_browser, "settings": icon_settings,
         "editor": icon_editor, "code": icon_code, "wine": icon_wine,
         "assistant": icon_spark, "vault": icon_lock, "transfer": icon_transfer,
         "calc": icon_calc, "image": icon_image, "doc": icon_doc, "sheet": icon_sheet,
         "pdf": icon_pdf, "mail": icon_mail, "disk": icon_disk, "music": icon_music,
         "video": icon_video, "info": icon_info, "printer": icon_printer}


COLORS = {
    "nova": ("#c0a8ff", "#7c5cff"),
    "market": ("#ffd08a", "#ff8a3d"),
    "files": ("#7fb2ff", "#3b6bff"),
    "terminal": ("#4a5568", "#1d2433"),
    "browser": ("#ffb36b", "#ff7a3d"),
    "settings": ("#a9b8cc", "#6b7a94"),
    "desk": ("#dfe8f7", "#c3d3ec"),
    "editor": ("#ffd27a", "#f59e0b"),
    "code": ("#5b6cff", "#2b3a8f"),
    "wine": ("#ff9a8a", "#b81d4b"),
    "assistant": ("#c3a2ff", "#6c4cff"),
    "vault": ("#9fb0ff", "#4b47e0"),
    "transfer": ("#6ee7cf", "#16a08f"),
    "calc": ("#7fe6cf", "#12c2a0"),
    "image": ("#9be7c4", "#12a76f"),
    "doc": ("#8fc3ff", "#2f6df6"),
    "sheet": ("#8ce0b0", "#12a05c"),
    "pdf": ("#ffa4a0", "#e0392f"),
    "mail": ("#8fd7ff", "#2f7cf6"),
    "disk": ("#9ee7c8", "#2aa77a"),
    "music": ("#ff9ec4", "#e0356f"),
    "video": ("#9ad7ff", "#3b6bff"),
    "info": ("#9bd8ff", "#3d9bff"),
    "printer": ("#b9c6d8", "#66758f"),
}


# v4.43：Web 窗口带 app_id；原生窗口按 class / 旧 name 映射；兼容旧状态只带中文 name 的情况。
APP_KIND = {
    "assistant": "assistant", "files": "files", "vault": "vault", "transfer": "transfer",
    "apps": "nova", "market": "market", "terminal": "terminal", "browser": "browser",
    "settings": "settings", "calc": "calc", "editor": "editor", "image": "image",
    "ppt": "doc", "writer": "doc", "sheetapp": "sheet", "pdf": "pdf", "mailapp": "mail",
    "devices": "disk", "music": "music", "video": "video", "install": "disk",
    "about": "info", "printer": "printer", "devtools": "code",
}
APP_PINNED = {"apps": "apps", "market": "market", "files": "files", "terminal": "terminal",
              "browser": "browser", "settings": "settings"}
NAME_APP = {
    "AI 助手": "assistant", "文件": "files", "保密箱": "vault", "文件互传": "transfer",
    "应用中心": "apps", "应用市场": "market", "终端": "terminal", "浏览器": "browser",
    "设置": "settings", "计算器": "calc", "文本编辑": "editor", "图片": "image",
    "演示文稿": "ppt", "文档": "writer", "表格": "sheetapp", "PDF": "pdf",
    "邮件": "mailapp", "磁盘管理": "devices", "音乐": "music", "视频": "video",
    "安装": "install", "关于": "about", "打印": "printer", "开发者": "devtools",
}
ICON_KIND = {
    "spark": "assistant", "folder": "files", "lock": "vault", "transfer": "transfer",
    "apps": "nova", "store": "market", "terminal": "terminal", "globe": "browser",
    "gear": "settings", "calc": "calc", "edit": "editor", "image": "image",
    "doc": "doc", "sheet": "sheet", "pdf": "pdf", "mail": "mail", "disk": "disk",
    "music": "music", "video": "video", "info": "info", "printer": "printer",
    "code": "code", "wine": "wine",
}
CLS_KIND = {
    "g-apps": "nova", "g-files": "files", "g-term": "terminal", "g-browser": "browser",
    "g-settings": "settings", "g-market": "market", "g-wine": "wine", "g-ai": "assistant",
    "g-vault": "vault", "g-transfer": "transfer", "g-calc": "calc", "g-image": "image",
    "g-doc": "doc", "g-sheet": "sheet", "g-pdf": "pdf", "g-mail": "mail",
    "g-install": "disk", "g-music": "music", "g-video": "video", "g-about": "info",
}
NATIVE_APP = {
    "files": "files", "terminal": "terminal", "browser": "browser", "plox-browser": "browser",
    "settings": "settings", "market": "market", "apps": "apps", "editor": "editor",
    "devtools": "devtools", "printer": "printer", "firefox": "browser", "firefox-esr": "browser",
    "chromium": "browser", "chrome": "browser", "netsurf": "browser", "gimp": "gimp",
    "gimp-2.10": "gimp", "mousepad": "editor", "gedit": "editor", "code": "code",
}


def classify_window(w):
    """返回 (图标 kind, 固定栏去重 key)。固定栏已有的应用不再在右侧重复画图标。"""
    app_id = str(w.get("app_id") or "").strip().lower()
    raw = str(w.get("name") or "").strip()
    low_raw = raw.lower()
    title = str(w.get("title") or "").strip()
    icon_name = str(w.get("icon") or "").strip()
    cls = str(w.get("cls") or "").strip()
    low = (low_raw + " " + title + " " + str(w.get("class") or "")).lower()

    if app_id.startswith("wine") or low_raw.startswith("wine-") or cls == "g-wine" or \
            any(k in low for k in ("wine", "weixin", "wechat", "7zfm", "7zg", "explorer", "cmd.exe")):
        return "wine", ""

    if app_id in APP_KIND:
        return APP_KIND[app_id], APP_PINNED.get(app_id, "")

    # 兼容旧前端未上报 app_id 的情况：中文应用名优先。
    if raw in NAME_APP:
        aid = NAME_APP[raw]
        return APP_KIND.get(aid, "nova"), APP_PINNED.get(aid, "")

    # 原生 X11 窗口（firefox / plox-browser / pcmanfm 等）。
    if low_raw in NATIVE_APP:
        aid = NATIVE_APP[low_raw]
        kind = APP_KIND.get(aid, "nova")
        if aid == "gimp":
            kind = "image"
        if aid == "firefox":
            return "browser", "browser"
        return kind, APP_PINNED.get(aid, "")

    if cls in CLS_KIND:
        kind = CLS_KIND[cls]
        if kind == "browser" and ("browser" in raw.lower() or "浏览器" in raw):
            return kind, "browser"
        return kind, ""

    if icon_name in ICON_KIND:
        return ICON_KIND[icon_name], ""

    if any(k in low_raw for k in ("firefox", "chromium", "chrome", "netsurf")) or "browser" in low_raw:
        return "browser", "browser"
    if any(k in low_raw for k in ("pcmanfm", "nautilus", "thunar")):
        return "files", "files"
    return "nova", ""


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


DOCK_W = 48
DOCK_H = 52
DOCK_BASE = 46  # 图标底边基线：聚焦/运行时图标向上“跳出来”
WS_TOTAL = 5
WS_NAMES = ["桌面 1", "桌面 2", "桌面 3", "桌面 4", "AI 工作台"]


class DockButton(Gtk.Button):
    """任务栏图标按钮：用 cairo 自绘运行/聚焦高亮与向上弹起效果。

    v4.43：聚焦图标从 40px 放大到 46px，并向上顶到栏顶；同时加蓝色描边、
    渐变高亮底板和加粗下划线。运行中图标也略微上浮并显示浅蓝底板与短指示条。
    所有按钮固定 48×52 的点击区，状态切换不会推动相邻图标。
    """

    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.set_relief(Gtk.ReliefStyle.NONE)
        self.set_focus_on_click(False)
        self.set_size_request(DOCK_W, DOCK_H)
        self.get_style_context().add_class("tb-btn")
        self.overlay = Gtk.Overlay()
        self.area = Gtk.DrawingArea()
        self.area.set_size_request(DOCK_W, DOCK_H)
        self.area.connect("draw", self.on_draw)
        self.overlay.add(self.area)
        self.add(self.overlay)
        self.connect("state-flags-changed", lambda *_: self.area.queue_draw())

    def refresh(self):
        self.area.queue_draw()

    def add_badge(self, text):
        badge = Gtk.Label(label=str(text))
        badge.get_style_context().add_class("tb-badge")
        badge.set_halign(Gtk.Align.END)
        badge.set_valign(Gtk.Align.START)
        badge.set_margin_top(3)
        badge.set_margin_end(2)
        badge.set_no_show_all(False)
        self.overlay.add_overlay(badge)
        self.overlay.set_overlay_pass_through(badge, True)

    def on_draw(self, w, cr):
        ctx = self.get_style_context()
        focused = ctx.has_class("pin-focused") or ctx.has_class("focused")
        running = ctx.has_class("pin-running") or ctx.has_class("running")
        hover = bool(self.get_state_flags() & Gtk.StateFlags.PRELIGHT)
        draw_dock_icon(cr, w.get_allocated_width(), w.get_allocated_height(),
                       self.kind, focused, running, hover)
        return False


def draw_icon_at(cr, ox, oy, s, kind):
    """在 (ox, oy) 处绘制边长 s 的应用图标。"""
    if kind not in COLORS or kind not in ICONS:
        kind = "nova"
    c1, c2 = COLORS[kind]
    if kind == "desk":
        g = s * 0.72
        cr.save()
        cr.set_source_rgb(0.30, 0.36, 0.47)
        cr.set_line_width(max(1.6, s * 0.055))
        cr.translate(ox + (s - g) / 2, oy + (s - g) / 2)
        ICONS[kind](cr, g)
        cr.restore()
        return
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


def draw_icon(w, cr, kind):
    """兼容旧接口：在 widget 中央绘制图标。"""
    alloc = w.get_allocation()
    s = min(alloc.width, alloc.height)
    ox = (alloc.width - s) / 2
    oy = (alloc.height - s) / 2
    draw_icon_at(cr, ox, oy, s, kind)
    return False


def draw_dock_icon(cr, width, height, kind, focused=False, running=False, hover=False):
    """绘制任务栏按钮：聚焦图标放大上浮并高亮，运行中图标轻浮 + 指示条。"""
    w = max(1, width)
    if focused:
        # 高亮底板（蓝白渐变），随后图标会向上顶到栏顶
        grad = cairo.LinearGradient(0, 0, 0, DOCK_BASE + 1)
        grad.add_color_stop_rgb(0, 0.94, 0.97, 1.0)
        grad.add_color_stop_rgb(1, 0.75, 0.86, 1.0)
        cr.set_source(grad)
        rrect(cr, 0.8, 0.8, w - 1.6, DOCK_BASE + 0.7, 14)
        cr.fill()
    elif running:
        cr.set_source_rgb(0.86, 0.91, 0.99)
        rrect(cr, 1.5, 2.2, w - 3.0, DOCK_BASE - 1.2, 13)
        cr.fill()
    elif hover:
        cr.set_source_rgb(0.90, 0.94, 0.99)
        rrect(cr, 2.0, 2.5, w - 4.0, DOCK_BASE - 1.5, 13)
        cr.fill()

    if focused:
        s = 46
        ox = (w - s) / 2
        oy = 0
    elif running:
        s = 43
        ox = (w - s) / 2
        oy = DOCK_BASE - s
    else:
        s = 40
        ox = (w - s) / 2
        oy = DOCK_BASE - s

    draw_icon_at(cr, ox, oy, s, kind)

    # 状态描边 / 下划线画在图标之后，确保清晰不被图标遮挡
    if focused:
        cr.set_source_rgb(0.29, 0.50, 0.98)
        cr.set_line_width(1.8)
        rrect(cr, 0.9, 0.9, w - 1.8, DOCK_BASE + 0.5, 14)
        cr.stroke()
        # 加粗下划线（底部居中）
        cr.set_source_rgb(0.15, 0.39, 0.92)
        rrect(cr, w / 2 - 13, DOCK_BASE + 2.0, 26, 3.4, 1.7)
        cr.fill()
    elif running:
        cr.set_source_rgb(0.40, 0.62, 0.98)
        rrect(cr, w / 2 - 6.5, DOCK_BASE + 2.2, 13, 2.8, 1.4)
        cr.fill()


class WorkspaceButton(Gtk.Button):
    """v4.46：任务栏左下角唯一的「任务视图」按钮（Win11 风格双窗口图标，无数字徽标）。"""
    W = 46
    H = 44

    def __init__(self, on_click):
        super().__init__()
        self._on_click = on_click
        self._hover = False
        self._active = False
        self.set_relief(Gtk.ReliefStyle.NONE)
        self.set_focus_on_click(False)
        self.set_size_request(self.W, self.H)
        self.set_halign(Gtk.Align.START)
        self.set_valign(Gtk.Align.CENTER)
        self.set_margin_start(8)
        self.get_style_context().add_class("ws-btn")
        self.area = Gtk.DrawingArea()
        self.area.set_size_request(self.W, self.H)
        self.area.connect("draw", self._on_draw)
        self.add(self.area)
        self.connect("clicked", self._on_clicked)
        self.connect("enter-notify-event", self._on_enter)
        self.connect("leave-notify-event", self._on_leave)

    def _on_clicked(self, *_a):
        if self._on_click:
            self._on_click()

    def set_active(self, active):
        if self._active != bool(active):
            self._active = bool(active)
            self.area.queue_draw()

    def update_state(self, info=None):
        # v4.46：图标保持简洁，不再显示当前桌面编号徽标
        return False

    def _on_enter(self, *_a):
        self._hover = True
        self.area.queue_draw()
        return False

    def _on_leave(self, *_a):
        self._hover = False
        self.area.queue_draw()
        return False

    def _on_draw(self, w, cr):
        W, H = w.get_allocated_width(), w.get_allocated_height()
        # Win11 风格：悬停出现浅色圆角底
        if self._hover or self._active:
            rrect(cr, 1, 2, W - 2, H - 4, 9)
            if self._active:
                cr.set_source_rgba(0.38, 0.64, 0.98, 0.24)
            else:
                cr.set_source_rgba(1, 1, 1, 0.16)
            cr.fill()
        cx = W / 2.0
        cy = H / 2.0
        # 后方窗口（描边）
        rrect(cr, cx - 13, cy - 11, 19, 15, 3.8)
        cr.set_source_rgba(0.40, 0.52, 0.72, 0.95)
        cr.set_line_width(1.7)
        cr.stroke()
        # 前方窗口（蓝紫渐变填充，Win11 任务视图观感）
        grad = cairo.LinearGradient(cx - 5, cy - 6, cx + 13, cy + 9)
        grad.add_color_stop_rgb(0, 0.25, 0.53, 1.0)
        grad.add_color_stop_rgb(1, 0.44, 0.74, 1.0)
        cr.set_source(grad)
        rrect(cr, cx - 5, cy - 6, 19, 15, 3.8)
        cr.fill()
        # 前窗内的小标题条与列表线
        cr.set_source_rgba(1, 1, 1, 0.90)
        rrect(cr, cx - 1.6, cy - 2.4, 13.0, 2.3, 1.1)
        cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.58)
        rrect(cr, cx - 1.6, cy + 1.8, 8.4, 2.2, 1.1)
        cr.fill()
        return False


class WorkspacePanel(Gtk.Window):
    """v4.46：Win11 风格全屏「任务视图」。

    - 背景：打开瞬间抓取当前桌面截图，缩小再放大做柔焦模糊 + 压暗（acrylic 质感）
    - 中部：当前桌面的窗口缩略图卡片（从截图按真实窗口 rect 裁剪）
    - 底部：一排工作桌面缩略图 + 「新建桌面」卡片（最多 12 个）
    - 窗口卡片可拖拽到底部目标桌面；也可点击选中后再点目标桌面
    - 桌面卡片 悬停 ⋯ / 右键：重命名、前移、后移、删除
    """
    MAX = 12
    PALETTES = [
        ((0.16, 0.38, 0.78), (0.09, 0.18, 0.42)),
        ((0.10, 0.48, 0.48), (0.06, 0.20, 0.28)),
        ((0.42, 0.28, 0.72), (0.16, 0.10, 0.34)),
        ((0.72, 0.36, 0.22), (0.30, 0.13, 0.12)),
        ((0.16, 0.52, 0.34), (0.06, 0.22, 0.17)),
        ((0.64, 0.26, 0.50), (0.25, 0.10, 0.24)),
        ((0.26, 0.42, 0.62), (0.10, 0.16, 0.28)),
        ((0.54, 0.40, 0.16), (0.23, 0.17, 0.08)),
    ]

    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.set_type_hint(Gdk.WindowTypeHint.DIALOG)
        self.set_accept_focus(True)
        self.set_default_size(1920, 1080)
        self.area = Gtk.DrawingArea()
        self.area.set_can_focus(True)
        self.area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK |
                             Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.area.connect("draw", self.on_draw)
        self.area.connect("button-press-event", self.on_press)
        self.area.connect("button-release-event", self.on_release)
        self.area.connect("motion-notify-event", self.on_motion)
        self.area.connect("leave-notify-event", self.on_leave)
        self.add(self.area)
        self.connect("key-press-event", self.on_key)
        self.connect("delete-event", lambda *a: (self.hide_panel(), True)[1])

        self._names = ["桌面 1", "桌面 2", "桌面 3", "桌面 4", "AI 工作台"]
        self._kinds = ["normal", "normal", "normal", "normal", "ai"]
        self._ai_index = 4
        self._current = 0
        self._wins = []
        self._sw = 1920
        self._sh = 1080

        self._open = False
        self._closing = False
        self._p = 0.0
        self._anim_id = 0

        self._shot = None
        self._blur = None
        self._bg_surface = None

        self._hover_win = None
        self._hover_desk = -1
        self._hover_more = -1
        self._hover_new = False
        self._hover_close = False

        self._sel_win = None
        self._menu = None
        self._menu_rects = []
        self._menu_hover = None
        self._drag = None
        self._drag_target = -1
        self._press_win = None
        self._pending_removed = set()

        self._win_rects = []
        self._desk_rects = []
        self._more_rects = []
        self._new_rect = None
        self._close_rect = (0, 0, 0, 0)
        self._strip_rect = (0, 0, 0, 0)

        self._toast = ""
        self._toast_err = False
        self._toast_id = 0
        self._prompting = False

        self._last_ws = None
        self._last_wins = None

    # ---------------- 外部接口 ----------------
    def __call__(self, *a):
        self._on_toggle(*a)

    def update_state(self, info, wins=None):
        """info: /api/workspaces 或 ws 信息；wins: /api/wm/state 的 wins（当前桌面窗口）"""
        changed = False
        if isinstance(info, dict):
            names = info.get("names")
            if isinstance(names, list):
                nm = [str(x).strip()[:20] for x in names[:self.MAX] if str(x).strip()] or ["桌面 1"]
                if nm != self._names:
                    self._names = nm
                    changed = True
            try:
                kinds = info.get("kinds")
                if isinstance(kinds, list) and len(kinds) == len(self._names):
                    nk = ["ai" if str(x).strip().lower() == "ai" else "normal" for x in kinds]
                    if nk != self._kinds:
                        self._kinds = nk
                        changed = True
            except Exception:
                pass
            try:
                ai_idx = info.get("ai_index")
                if ai_idx is not None:
                    ai_idx = int(ai_idx)
                    if ai_idx != self._ai_index:
                        self._ai_index = ai_idx
                        changed = True
            except Exception:
                pass
            if not isinstance(getattr(self, "_kinds", None), list) or len(self._kinds) != len(self._names):
                self._kinds = [("ai" if i == len(self._names) - 1 else "normal") for i in range(len(self._names))]
                self._ai_index = len(self._names) - 1
            try:
                cur = int(info.get("current", self._current))
            except Exception:
                cur = self._current
            cur = max(0, min(len(self._names) - 1, cur))
            if cur != self._current:
                self._current = cur
                changed = True
            self._last_ws = (list(self._names), self._current, list(self._kinds), self._ai_index)

        if wins is not None:
            ids = {str(w.get("id")) for w in wins if isinstance(w, dict)}
            # 仍在上报里的视为未生效；一旦从上报里消失就解除隐藏
            self._pending_removed &= ids
            show = []
            for w in wins:
                if not isinstance(w, dict):
                    continue
                if str(w.get("id")) in self._pending_removed:
                    continue
                show.append(w)
            self._wins = show
            if self._sel_win and self._sel_win not in {str(w.get("id")) for w in show}:
                self._sel_win = None
            self._last_wins = show
            changed = True

        if changed and self._open and not self._closing:
            self.area.queue_draw()

    def _is_ai_ws(self, idx):
        try:
            i = int(idx)
            if 0 <= i < len(self._kinds):
                return self._kinds[i] == "ai"
            return i == self._ai_index
        except Exception:
            return False

    def _set_toast(self, text, err=False):
        self._toast = str(text or "")
        self._toast_err = bool(err)
        if self._toast_id:
            GLib.source_remove(self._toast_id)
            self._toast_id = 0
        if self._toast:
            self._toast_id = GLib.timeout_add(2400, self._toast_tick)
        if self._open:
            self.area.queue_draw()

    def _toast_tick(self):
        self._toast_id = 0
        self._toast = ""
        if self._open:
            self.area.queue_draw()
        return False

    def open_panel(self):
        if self._open and not self._closing:
            return
        if self._anim_id:
            GLib.source_remove(self._anim_id)
            self._anim_id = 0
        try:
            disp = self.get_display()
            mon = disp.get_primary_monitor() or disp.get_monitor(0)
            geo = mon.get_geometry()
            self._sw, self._sh = int(geo.width), int(geo.height)
        except Exception:
            self._sw, self._sh = 1920, 1080
        self._capture_bg()
        self._open = True
        self._closing = False
        self._p = 0.0
        self._sel_win = None
        self._menu = None
        self._menu_rects = []
        self._drag = None
        self._drag_target = -1
        self._press_win = None
        self._hover_win = None
        self._hover_desk = -1
        self._hover_more = -1
        self._hover_new = False
        self._hover_close = False
        self._pending_removed.clear()
        self.set_default_size(self._sw, self._sh)
        self.show_all()
        self.resize(self._sw, self._sh)
        self.move(0, 0)
        self.present()
        self.area.grab_focus()
        self._anim_id = GLib.timeout_add(16, self._open_step)

    def close_panel(self):
        if not self._open or self._closing:
            return
        if self._anim_id:
            GLib.source_remove(self._anim_id)
            self._anim_id = 0
        self._closing = True
        self._menu = None
        self._drag = None
        self._press_win = None
        self._anim_id = GLib.timeout_add(16, self._close_step)

    def hide_panel(self):
        if self._anim_id:
            GLib.source_remove(self._anim_id)
            self._anim_id = 0
        self._open = False
        self._closing = False
        self._menu = None
        self._drag = None
        self._press_win = None
        self._sel_win = None
        self.hide()

    def _open_step(self):
        self._p = min(1.0, self._p + 0.13)
        self.area.queue_draw()
        if self._p >= 1.0:
            self._anim_id = 0
            return False
        return True

    def _close_step(self):
        self._p = max(0.0, self._p - 0.17)
        self.area.queue_draw()
        if self._p <= 0.0:
            self._anim_id = 0
            self.hide_panel()
            return False
        return True

    def _capture_bg(self):
        self._shot = None
        self._blur = None
        self._bg_surface = None
        try:
            root = Gdk.get_default_root_window()
            if root is None:
                return
            pb = Gdk.pixbuf_get_from_window(root, 0, 0, self._sw, self._sh)
            if pb is None:
                return
            self._shot = pb
            sw = max(1, self._sw // 14)
            sh = max(1, self._sh // 14)
            small = pb.scale_simple(sw, sh, GdkPixbuf.InterpType.BILINEAR)
            if small is not None:
                blur = small.scale_simple(self._sw, self._sh, GdkPixbuf.InterpType.BILINEAR)
                if blur is not None:
                    self._blur = blur
                    self._bg_surface = Gdk.cairo_surface_create_from_pixbuf(blur, 0, None)
        except Exception:
            self._bg_surface = None

    # ---------------- 调用后端 ----------------
    def _api_post(self, path, payload, cb=None):
        def worker():
            ok, data = post(path, payload)
            def done():
                if cb:
                    try:
                        cb(data if isinstance(data, dict) else {"ok": False, "error": "服务无响应"})
                    except Exception:
                        import traceback
                        traceback.print_exc()
                return False
            GLib.idle_add(done)
        threading.Thread(target=worker, daemon=True).start()

    def _apply_state(self, info):
        if not isinstance(info, dict):
            return
        names = info.get("names")
        if isinstance(names, list):
            nm = [str(x).strip()[:20] for x in names[:self.MAX] if str(x).strip()]
            if nm:
                self._names = nm
        try:
            self._current = max(0, min(len(self._names) - 1, int(info.get("current", self._current))))
        except Exception:
            pass
        if self._sel_win and self._current == getattr(self, "_moved_from", -1):
            pass
        self._last_ws = (list(self._names), self._current)
        if self._open:
            self.area.queue_draw()

    def _on_toggle(self, *_a):
        if self._open and not self._closing:
            self.close_panel()
        else:
            self.open_panel()

    # ---------------- 操作 ----------------
    def switch_to(self, idx):
        if not (0 <= idx < len(self._names)):
            return
        cur = self._current
        self.close_panel()
        if idx != cur:
            post("/api/workspaces/switch", {"to": idx})

    def _move_window(self, wid, target, src_win=None):
        wid = str(wid)
        if not (0 <= target < len(self._names)):
            return
        if target == self._current:
            self._set_toast("窗口已在当前桌面「%s」" % self._names[target], True)
            return
        if self._is_ai_ws(target):
            self._set_toast("AI 工作台为 AI 专用，不能手动放入用户窗口", True)
            return
        orig = None
        for w in self._wins:
            if str(w.get("id")) == wid:
                orig = w
                break
        self._pending_removed.add(wid)
        self._wins = [w for w in self._wins if str(w.get("id")) != wid]
        self._sel_win = None
        self._set_toast("已移动到「%s」" % self._names[target])
        self.area.queue_draw()

        def done(data):
            if not data.get("ok"):
                self._pending_removed.discard(wid)
                if orig is not None and not any(str(w.get("id")) == wid for w in self._wins):
                    self._wins.append(orig)
                self._set_toast(data.get("error") or "移动失败", True)
                return
            # 注意：不在这里解除 _pending_removed —— 后端命令要等 wm.js 下一次轮询
            # （最多约 400ms）才生效，期间 /api/wm/state 仍会短暂上报旧窗口；
            # 等它从上报中消失时 update_state 会自动清除。
            self._apply_state(data)

        self._api_post("/api/workspaces/move_window", {"id": wid, "ws": target}, done)

    def _activate_window(self, wid):
        wid = str(wid)
        self.close_panel()
        post("/api/wm/cmd", {"cmd": "focus", "id": wid})

    # 新建
    def request_add(self):
        if len(self._names) >= self.MAX:
            self._set_toast("最多只能创建 12 个桌面（含 AI 工作台）", True)
            return
        self._api_post("/api/workspaces/add", {"name": ""}, self._on_add_result)

    def _on_add_result(self, data):
        if not data.get("ok"):
            self._set_toast(data.get("error") or "新建失败", True)
            return
        self._apply_state(data)
        names = data.get("names") or self._names
        try:
            cur = int(data.get("current", self._current))
        except Exception:
            cur = self._current
        name = names[cur] if 0 <= cur < len(names) else "新桌面"
        self._set_toast("已新建并切换到「%s」" % name)
        self.close_panel()

    # 排序
    def request_reorder(self, frm, to):
        n = len(self._names)
        if not (0 <= frm < n and 0 <= to < n) or frm == to:
            return
        if self._is_ai_ws(frm) or self._is_ai_ws(to):
            self._set_toast("AI 工作台固定在最右侧，不能参与排序", True)
            return

        def done(data):
            if not data.get("ok"):
                self._set_toast(data.get("error") or "排序失败", True)
                return
            self._apply_state(data)
            self._set_toast("顺序已更新")

        self._api_post("/api/workspaces/reorder", {"from": frm, "to": to}, done)

    # 删除
    def prompt_delete(self, idx):
        if self._prompting:
            return
        n = len(self._names)
        if n <= 1:
            self._set_toast("至少保留一个桌面", True)
            return
        if not (0 <= idx < n):
            return
        if self._is_ai_ws(idx):
            self._set_toast("AI 工作台是系统保留桌面，不能删除", True)
            return
        name = self._names[idx]
        self._prompting = True
        dlg = Gtk.MessageDialog(transient_for=self, modal=True,
                                message_type=Gtk.MessageType.QUESTION,
                                buttons=Gtk.ButtonsType.NONE,
                                text="删除桌面「%s」？" % name)
        dlg.format_secondary_text("该桌面上的窗口会自动合并到相邻桌面，此操作不可撤销。")
        dlg.add_button("取消", Gtk.ResponseType.CANCEL)
        dlg.add_button("删除", Gtk.ResponseType.OK)
        try:
            dlg.set_default_response(Gtk.ResponseType.CANCEL)
        except Exception:
            pass

        def on_resp(d, resp):
            d.destroy()
            self._prompting = False
            if resp != Gtk.ResponseType.OK:
                return

            def done(data):
                if not data.get("ok"):
                    self._set_toast(data.get("error") or "删除失败", True)
                    return
                self._apply_state(data)
                self._set_toast("已删除桌面「%s」" % name)

            self._api_post("/api/workspaces/delete", {"index": idx}, done)

        dlg.connect("response", on_resp)
        dlg.show_all()
        dlg.present()

    # 重命名
    def prompt_rename(self, idx):
        if self._prompting or not (0 <= idx < len(self._names)):
            return
        old = self._names[idx]

        def done(val):
            val = (val or "").strip()[:20]
            if not val or val == old:
                return
            if val in self._names:
                self._set_toast("已存在同名桌面", True)
                return

            def res(data):
                if not data.get("ok"):
                    self._set_toast(data.get("error") or "重命名失败", True)
                    return
                self._apply_state(data)
                self._set_toast("已重命名为「%s」" % val)

            self._api_post("/api/workspaces/rename", {"index": idx, "name": val}, res)

        if self._menu:
            # 先关菜单，避免对话框被全屏面板压在下面
            self._menu = None
            self.area.queue_draw()
        self._text_dialog("重命名桌面", "输入新的桌面名称（最多 20 个字符）", old, "保存", done)

    def _text_dialog(self, title, hint, initial, ok_label, on_ok):
        if self._prompting:
            return
        self._prompting = True
        dlg = Gtk.Dialog(title=title, transient_for=self, modal=True)
        dlg.set_default_size(440, -1)
        dlg.set_position(Gtk.WindowPosition.CENTER_ON_PARENT)
        area = dlg.get_content_area()
        area.set_border_width(20)
        area.set_spacing(10)
        lbl = Gtk.Label(label=hint, xalign=0)
        try:
            lbl.set_line_wrap(True)
        except Exception:
            pass
        entry = Gtk.Entry()
        entry.set_text(initial or "")
        entry.set_activates_default(True)
        entry.set_width_chars(28)
        area.add(lbl)
        area.add(entry)
        dlg.add_button("取消", Gtk.ResponseType.CANCEL)
        dlg.add_button(ok_label, Gtk.ResponseType.OK)
        try:
            dlg.set_default_response(Gtk.ResponseType.OK)
        except Exception:
            pass

        def on_resp(d, resp):
            val = entry.get_text()
            d.destroy()
            self._prompting = False
            if resp == Gtk.ResponseType.OK:
                on_ok(val)

        dlg.connect("response", on_resp)
        dlg.show_all()
        entry.grab_focus()
        entry.select_region(0, -1)
        dlg.present()

    # ---------------- 菜单 ----------------
    def _open_menu(self, idx, ax=None, ay=None):
        n = len(self._names)
        ai_idx = self._ai_index if 0 <= self._ai_index < n else n
        if self._is_ai_ws(idx):
            items = [("rename", "重命名")]
        else:
            items = [("rename", "重命名"), ("left", "向左移动"), ("right", "向右移动"), ("delete", "删除桌面")]
            if idx <= 0:
                items = [it for it in items if it[0] != "left"]
            if idx >= ai_idx - 1:
                items = [it for it in items if it[0] != "right"]
            if n <= 1:
                items = [it for it in items if it[0] != "delete"]
        mw = 178
        ih = 36
        sepH = 7
        # 分隔线：delete 前
        mh = 8 + len(items) * ih + (sepH if any(k == "delete" for k, _ in items) else 0)
        mx = 0
        my = 0
        for (i, x, y, w, ch, dh) in self._desk_rects:
            if i == idx:
                mx = int(x + w - mw)
                my = int(y - 10 - mh)
                break
        mx = max(12, min(self._sw - mw - 12, mx))
        if my < 90:
            my = 90
        rects = []
        cy = my + 6
        for k, label in items:
            if k == "delete":
                cy += sepH
            rects.append((k, mx + 6, cy, mw - 12, ih - 2))
            cy += ih
        self._menu = {"idx": idx, "x": mx, "y": my, "w": mw, "h": mh, "items": items}
        self._menu_rects = rects
        self._menu_hover = None
        if self._open:
            self.area.queue_draw()

    def _menu_item_at(self, x, y):
        if not self._menu:
            return None
        for k, rx, ry, rw, rh in self._menu_rects:
            if rx <= x <= rx + rw and ry <= y <= ry + rh:
                return k
        return None

    # ---------------- 几何命中 ----------------
    def _in_r(self, x, y, r):
        if not r:
            return False
        return r[0] <= x <= r[0] + r[2] and r[1] <= y <= r[1] + r[3]

    def _desk_at(self, x, y):
        for (i, dx, dy, dw, ch, dh) in self._desk_rects:
            if dx <= x <= dx + dw and dy <= y <= dy + ch:
                return i
        return -1

    def _win_hit(self, x, y):
        for r in self._win_rects:
            if r["x"] <= x <= r["x"] + r["w"] and r["y"] <= y <= r["y"] + r["h"]:
                return r["win"]
        return None

    def _compute_layout(self):
        sw, sh = self._sw, self._sh
        n = max(1, len(self._names))
        gap = 14
        avail = min(sw - 120, 1760)
        dw = int((avail - gap * n) / (n + 1))
        dw = max(86, min(226, dw))
        dh = int(round(dw * 0.56))
        label_h = 32
        ch = dh + label_h
        total_w = (n + 1) * dw + gap * n
        sx = int((sw - total_w) / 2)
        strip_bottom = sh - 36
        sy = strip_bottom - ch

        self._desk_rects = []
        self._more_rects = []
        for i in range(n):
            x = sx + i * (dw + gap)
            self._desk_rects.append((i, x, sy, dw, ch, dh))
            self._more_rects.append((x + dw - 36, sy + 8, 28, 28))
        nx = sx + n * (dw + gap)
        self._new_rect = (nx, sy, dw, ch, dh)
        self._strip_rect = (sx, sy, total_w, ch)

        self._close_rect = (sw - 76, 34, 42, 42)

        area_x = 72
        area_w = sw - 144
        area_y = 136
        area_bottom = sy - 46
        area_h = max(180, area_bottom - area_y)
        self._grid_rect = (area_x, area_y, area_w, area_h)

        wins = list(self._wins)
        self._win_rects = []
        nw = len(wins)
        if nw:
            cols = 1 if nw == 1 else (2 if nw <= 4 else 3)
            rows = (nw + cols - 1) // cols
            hgap = 26
            vgap = 22
            max_w = 980 if cols == 1 else (650 if cols == 2 else 450)
            cw = min(max_w, (area_w - hgap * (cols - 1)) / cols)
            title_h = 42.0
            th = cw * 0.55
            chh = th + title_h
            total_h = rows * chh + (rows - 1) * vgap
            if total_h > area_h:
                avail_h = area_h - (rows - 1) * vgap
                chh = max(100.0, avail_h / rows)
                title_h = min(42.0, max(26.0, chh * 0.17))
                th = max(48.0, chh - title_h)
                cw = min(cw, th / 0.55)
                chh = th + title_h
                total_h = rows * chh + (rows - 1) * vgap
            start_y = area_y + max(0.0, (area_h - total_h) / 2)
            for r in range(rows):
                row_items = wins[r * cols:(r + 1) * cols]
                rw = len(row_items) * cw + (len(row_items) - 1) * hgap
                rx = (sw - rw) / 2.0
                for c, wd in enumerate(row_items):
                    x = rx + c * (cw + hgap)
                    y = start_y + r * (chh + vgap)
                    self._win_rects.append({"win": wd, "x": x, "y": y, "w": cw, "h": chh, "title_h": title_h})

    # ---------------- 事件 ----------------
    def on_key(self, _w, ev):
        if not self._open:
            return False
        if ev.keyval == Gdk.KEY_Escape:
            if self._menu:
                self._menu = None
                self.area.queue_draw()
            elif self._sel_win:
                self._sel_win = None
                self.area.queue_draw()
            else:
                self.close_panel()
            return True
        return False

    def on_leave(self, *_a):
        if not self._drag:
            changed = any([self._hover_win is not None, self._hover_desk >= 0, self._hover_more >= 0,
                           self._hover_new, self._hover_close])
            self._hover_win = None
            self._hover_desk = -1
            self._hover_more = -1
            self._hover_new = False
            self._hover_close = False
            if changed:
                self.area.queue_draw()
        return False

    def on_motion(self, _w, ev):
        if not self._open or self._closing or self._p < 0.9:
            return False
        x, y = ev.x, ev.y
        if self._menu is not None:
            mh = self._menu_item_at(x, y)
            if mh != self._menu_hover:
                self._menu_hover = mh
                self.area.queue_draw()
        if self._press_win and not self._drag:
            if abs(x - self._press_win["x"]) + abs(y - self._press_win["y"]) > 7:
                self._drag = {"id": self._press_win["id"], "x0": self._press_win["x"], "y0": self._press_win["y"],
                              "x": x, "y": y, "moved": True}
                self._press_win = None
        if self._drag:
            self._drag["x"] = x
            self._drag["y"] = y
            self._drag_target = self._desk_at(x, y)
            self.area.queue_draw()
            return False

        hw = None
        for r in self._win_rects:
            if r["x"] <= x <= r["x"] + r["w"] and r["y"] <= y <= r["y"] + r["h"]:
                hw = str(r["win"].get("id"))
                break
        hd = self._desk_at(x, y)
        hm = -1
        for i, mr in enumerate(self._more_rects):
            if self._in_r(x, y, mr):
                hm = i
                break
        hn = bool(self._new_rect and self._in_r(x, y, self._new_rect[:4]))
        hc = self._in_r(x, y, self._close_rect)
        if (hw != self._hover_win or hd != self._hover_desk or hm != self._hover_more or
                hn != self._hover_new or hc != self._hover_close):
            self._hover_win = hw
            self._hover_desk = hd
            self._hover_more = hm
            self._hover_new = hn
            self._hover_close = hc
            self.area.queue_draw()
        return False

    def on_press(self, _w, ev):
        if not self._open or self._closing or self._p < 0.9:
            return True
        self._compute_layout()
        x, y = ev.x, ev.y

        if self._menu is not None:
            idx = self._menu["idx"]
            act = self._menu_item_at(x, y) if ev.button == 1 else None
            self._menu = None
            self._menu_rects = []
            self._menu_hover = None
            self.area.queue_draw()
            if act == "rename":
                self.prompt_rename(idx)
            elif act == "left":
                self.request_reorder(idx, idx - 1)
            elif act == "right":
                self.request_reorder(idx, idx + 1)
            elif act == "delete":
                self.prompt_delete(idx)
            return True

        if ev.button == 3:
            di = self._desk_at(x, y)
            if di >= 0:
                self._open_menu(di, x, y)
            return True
        if ev.button != 1:
            return False

        if self._in_r(x, y, self._close_rect):
            self.close_panel()
            return True

        for i, mr in enumerate(self._more_rects):
            if self._in_r(x, y, mr):
                self._open_menu(i, x, y)
                return True

        di = self._desk_at(x, y)
        if di >= 0:
            self._desk_clicked(di)
            return True

        if self._new_rect and self._in_r(x, y, self._new_rect[:4]):
            self.request_add()
            return True

        wdata = self._win_hit(x, y)
        if wdata is not None:
            wid = str(wdata.get("id"))
            if self._sel_win == wid:
                # 再次点击已选中的窗口：直接聚焦并打开
                self._activate_window(wid)
            else:
                self._press_win = {"id": wid, "x": x, "y": y}
            return True

        # 点空白：有选中先取消选中，否则关闭
        if self._sel_win:
            self._sel_win = None
            self.area.queue_draw()
        else:
            self.close_panel()
        return True

    def on_release(self, _w, ev):
        if not self._open or self._closing:
            return False
        x, y = ev.x, ev.y
        if self._drag:
            d = self._drag
            self._drag = None
            target = self._desk_at(x, y)
            self._drag_target = -1
            if d.get("moved") and target >= 0:
                self._move_window(d["id"], target)
            self.area.queue_draw()
            return True
        p = self._press_win
        self._press_win = None
        if p:
            wid = p["id"]
            if self._sel_win == wid:
                self._activate_window(wid)
            else:
                self._sel_win = wid
                self.area.queue_draw()
            return True
        return False

    def _desk_clicked(self, di):
        if self._sel_win:
            if di == self._current:
                self._set_toast("窗口已在当前桌面「%s」" % self._names[di], True)
                return
            self._move_window(self._sel_win, di)
        else:
            self.switch_to(di)

    # ---------------- 绘制工具 ----------------
    def _text(self, cr, text, x, y, size, rgba=(1, 1, 1, 1), bold=False, max_w=0, align="left",
              family="Noto Sans CJK SC"):
        cr.select_font_face(family, cairo.FONT_SLANT_NORMAL,
                            cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(size)
        s = str(text or "")
        if max_w > 0:
            while s and cr.text_extents(s).width > max_w:
                s = s[:-1]
            if s and s != str(text) and len(s) > 1:
                s = s[:-1] + "…"
        ext = cr.text_extents(s)
        if align == "center":
            x -= ext.width / 2.0
        elif align == "right":
            x -= ext.width
        cr.set_source_rgba(*rgba)
        cr.move_to(x, y)
        cr.show_text(s)
        return ext.width

    def _ellipsize(self, cr, text, size, max_w, bold=False):
        cr.select_font_face("Noto Sans CJK SC", cairo.FONT_SLANT_NORMAL,
                            cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(size)
        s = str(text or "")
        if cr.text_extents(s).width <= max_w:
            return s
        while s and cr.text_extents(s + "…").width > max_w:
            s = s[:-1]
        return (s + "…") if s else ""

    def _draw_check(self, cr, cx, cy, r=10):
        cr.set_source_rgba(0.37, 0.80, 1.0, 1)
        cr.arc(cx, cy, r, 0, 6.2832)
        cr.fill()
        cr.set_source_rgba(0.04, 0.10, 0.16, 1)
        cr.set_line_width(2.0)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.move_to(cx - 4.6, cy + 0.3)
        cr.line_to(cx - 1.2, cy + 3.8)
        cr.line_to(cx + 5.0, cy - 3.4)
        cr.stroke()

    # ---------------- 绘制入口 ----------------
    def on_draw(self, w, cr):
        sw, sh = w.get_allocated_width(), w.get_allocated_height()
        if sw <= 0 or sh <= 0:
            return False
        # 1) 背景：模糊的桌面截图 + 压暗 + 轻微蓝灰染色（Win11 acrylic）
        if self._bg_surface is not None:
            cr.save()
            cr.set_source_surface(self._bg_surface, 0, 0)
            cr.paint()
            cr.restore()
        else:
            g = cairo.LinearGradient(0, 0, sw, sh)
            g.add_color_stop_rgb(0, 0.11, 0.15, 0.22)
            g.add_color_stop_rgb(1, 0.05, 0.07, 0.10)
            cr.set_source(g)
            cr.paint()

        cr.set_source_rgba(0.055, 0.075, 0.105, 0.60)
        cr.paint()
        g = cairo.LinearGradient(0, sh * 0.52, 0, sh)
        g.add_color_stop_rgba(0, 0.02, 0.03, 0.05, 0.0)
        g.add_color_stop_rgba(1, 0.02, 0.03, 0.05, 0.64)
        cr.set_source(g)
        cr.paint()
        # 顶部微光
        rg = cairo.RadialGradient(sw * 0.5, -sh * 0.12, 20, sw * 0.5, -sh * 0.12, sh * 0.55)
        rg.add_color_stop_rgba(0, 0.55, 0.72, 1.0, 0.13)
        rg.add_color_stop_rgba(1, 0.55, 0.72, 1.0, 0.0)
        cr.set_source(rg)
        cr.paint()

        self._compute_layout()

        # 2) 打开/关闭动画
        p = self._p
        ease = 1.0 - (1.0 - p) ** 2
        dy = 18.0 * (1.0 - ease)
        alpha = max(0.0, min(1.0, p * 1.25))
        cr.save()
        if alpha < 0.999:
            cr.push_group()
            cr.translate(0, dy)
            self._draw_content(cr, sw, sh)
            cr.pop_group_to_source()
            cr.paint_with_alpha(alpha)
        else:
            cr.translate(0, dy)
            self._draw_content(cr, sw, sh)
        cr.restore()
        return False

    def _draw_content(self, cr, sw, sh):
        self._draw_header(cr, sw, sh)
        self._draw_windows(cr, sw, sh)
        self._draw_strip(cr, sw, sh)
        self._draw_toast(cr, sw, sh)
        if self._menu:
            self._draw_menu(cr, sw, sh)
        if self._drag and self._drag.get("moved"):
            self._draw_drag_ghost(cr)

    def _draw_header(self, cr, sw, sh):
        # 左上角：任务视图小图标 + 标题
        cx0, cy0 = 56, 44
        rrect(cr, cx0, cy0 + 2, 18, 14, 4)
        cr.set_source_rgba(0.82, 0.88, 0.98, 0.85)
        cr.set_line_width(1.6)
        cr.stroke()
        cr.set_source_rgba(0.35, 0.65, 1.0, 1)
        rrect(cr, cx0 + 6, cy0 + 7, 18, 14, 4)
        cr.fill()
        self._text(cr, "任务视图", 96, 59, 25, (1, 1, 1, 0.96), bold=True)

        cur_name = self._names[self._current] if self._names else "桌面 1"
        sub = "当前桌面：%s · %d 个窗口" % (cur_name, len(self._wins))
        self._text(cr, sub, 98, 84, 12.5, (1, 1, 1, 0.58))

        # 右上角提示
        sel = None
        if self._sel_win:
            for wd in self._wins:
                if str(wd.get("id")) == self._sel_win:
                    sel = wd
                    break
        if sel is not None:
            title = str(sel.get("title") or sel.get("name") or "窗口")
            hint = "已选中「%s」· 点击底部目标桌面放置 · 再次点击窗口打开 · Esc 取消" % title
            self._text(cr, hint, sw - 92, 58, 12.5, (0.62, 0.86, 1.0, 0.96), align="right", max_w=sw - 440)
        else:
            hint = "拖动窗口到底部桌面放置 · 或点击窗口选中后点目标桌面 · 右键桌面管理"
            self._text(cr, hint, sw - 92, 58, 12.5, (1, 1, 1, 0.62), align="right", max_w=sw - 440)

        # 关闭按钮
        x, y, w, h = self._close_rect
        if self._hover_close:
            cr.set_source_rgba(1, 1, 1, 0.22)
        else:
            cr.set_source_rgba(1, 1, 1, 0.10)
        cr.arc(x + w / 2.0, y + h / 2.0, w / 2.0, 0, 6.2832)
        cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.92)
        cr.set_line_width(1.9)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cx, cy = x + w / 2.0, y + h / 2.0
        cr.move_to(cx - 6.2, cy - 6.2)
        cr.line_to(cx + 6.2, cy + 6.2)
        cr.move_to(cx + 6.2, cy - 6.2)
        cr.line_to(cx - 6.2, cy + 6.2)
        cr.stroke()

    def _draw_windows(self, cr, sw, sh):
        if not self._win_rects:
            # 空状态
            gx, gy, gw, gh = self._grid_rect
            cx = sw / 2.0
            cy = gy + gh * 0.42
            # 叠放的窗口插画
            cr.save()
            cr.set_line_width(2.0)
            rrect(cr, cx - 96, cy - 62, 112, 80, 12)
            cr.set_source_rgba(1, 1, 1, 0.18)
            cr.stroke()
            rrect(cr, cx - 46, cy - 36, 142, 102, 14)
            cr.set_source_rgba(1, 1, 1, 0.07)
            cr.fill_preserve()
            cr.set_source_rgba(1, 1, 1, 0.32)
            cr.stroke()
            # 加号
            cr.set_source_rgba(0.62, 0.86, 1.0, 0.85)
            cr.set_line_width(3.2)
            cr.move_to(cx + 25, cy + 15)
            cr.line_to(cx + 25, cy + 43)
            cr.move_to(cx + 11, cy + 29)
            cr.line_to(cx + 39, cy + 29)
            cr.stroke()
            cr.restore()
            self._text(cr, "当前桌面还没有打开的窗口", cx, cy + 138, 20, (1, 1, 1, 0.86), bold=True, align="center")
            self._text(cr, "打开应用后，可在这里把窗口拖到底部的其他桌面", cx, cy + 172, 13,
                       (1, 1, 1, 0.50), align="center")
            return

        for r in self._win_rects:
            wd = r["win"]
            wid = str(wd.get("id"))
            x, y, w, h = r["x"], r["y"], r["w"], r["h"]
            title_h = r["title_h"]
            th = max(1.0, h - title_h)
            hover = self._hover_win == wid
            sel = self._sel_win == wid
            dragging = bool(self._drag and self._drag.get("moved") and self._drag.get("id") == wid)
            if dragging:
                # 原位只留淡淡占位框
                rrect(cr, x, y, w, h, 14)
                cr.set_source_rgba(1, 1, 1, 0.04)
                cr.fill_preserve()
                cr.set_source_rgba(1, 1, 1, 0.18)
                cr.set_dash([5, 5])
                cr.set_line_width(1.4)
                cr.stroke()
                cr.set_dash([])
                continue

            lift = -4.0 if (hover or sel) and not dragging else 0.0
            y += lift
            rad = 14.0

            # 阴影
            cr.save()
            for off, al in ((14, 0.18), (9, 0.16), (4, 0.12)):
                rrect(cr, x, y + off, w, h, rad + 2)
                cr.set_source_rgba(0, 0, 0, al)
                cr.fill()
            cr.restore()

            # 卡片底 & 裁剪
            cr.save()
            rrect(cr, x, y, w, h, rad)
            cr.clip()

            cr.set_source_rgba(0.145, 0.16, 0.19, 0.97)
            cr.paint()

            # 缩略图
            win_rect = wd.get("rect") or {}
            is_min = bool(wd.get("min"))
            try:
                rx, ry, rw, rh = (float(win_rect.get(k, 0)) for k in ("x", "y", "w", "h"))
            except Exception:
                rx = ry = rw = rh = 0.0
            drawn = False
            if self._shot is not None and not is_min and rw > 24 and rh > 24 and rx + rw > 0 and ry + rh > 0:
                try:
                    cr.save()
                    cr.rectangle(x, y, w, th)
                    cr.clip()
                    # 浅色底避免透明窗口露出
                    cr.set_source_rgba(0.09, 0.10, 0.13, 1)
                    cr.paint()
                    # 先裁出窗口区域 Pixbuf，再 cover 缩放绘制（避免直接偏移整张截图导致错位）
                    sw0, sh0 = self._shot.get_width(), self._shot.get_height()
                    x0 = max(0, min(sw0 - 1, int(round(rx))))
                    y0 = max(0, min(sh0 - 1, int(round(ry))))
                    x1 = max(x0 + 1, min(sw0, int(round(rx + rw))))
                    y1 = max(y0 + 1, min(sh0, int(round(ry + rh))))
                    sub = self._shot.new_subpixbuf(x0, y0, x1 - x0, y1 - y0)
                    s = max(w / sub.get_width(), th / sub.get_height())
                    dx = x + (w - sub.get_width() * s) / 2.0
                    dy2 = y + (th - sub.get_height() * s) / 2.0
                    cr.translate(dx, dy2)
                    cr.scale(s, s)
                    Gdk.cairo_set_source_pixbuf(cr, sub, 0, 0)
                    cr.paint()
                    cr.restore()
                    drawn = True
                except Exception:
                    drawn = False
            if not drawn:
                kind, _pk = classify_window(wd)
                c1, c2 = COLORS.get(kind, COLORS.get("nova", ("#4f7cff", "#2b3fa8")))
                a, b = hexrgb(c1), hexrgb(c2)
                g = cairo.LinearGradient(x, y, x + w, y + th)
                g.add_color_stop_rgb(0, a[0] * 0.42 + 0.03, a[1] * 0.42 + 0.04, a[2] * 0.42 + 0.06)
                g.add_color_stop_rgb(1, b[0] * 0.34 + 0.02, b[1] * 0.34 + 0.03, b[2] * 0.34 + 0.05)
                cr.set_source(g)
                cr.rectangle(x, y, w, th)
                cr.fill()
                # 柔光斑
                rg = cairo.RadialGradient(x + w * 0.28, y + th * 0.25, 4, x + w * 0.28, y + th * 0.25, max(w, th) * 0.6)
                rg.add_color_stop_rgba(0, a[0], a[1], a[2], 0.35)
                rg.add_color_stop_rgba(1, a[0], a[1], a[2], 0.0)
                cr.set_source(rg)
                cr.paint()
                icon_s = max(44, min(92, int(min(w, th) * 0.36)))
                draw_icon_at(cr, x + (w - icon_s) / 2.0, y + (th - icon_s) / 2.0, icon_s, kind)
                if is_min:
                    # 最小化小标签
                    pw, ph = 62, 22
                    px, py = x + 12, y + 12
                    rrect(cr, px, py, pw, ph, 11)
                    cr.set_source_rgba(0.05, 0.06, 0.08, 0.68)
                    cr.fill()
                    self._text(cr, "已最小化", px + pw / 2.0, py + 15.2, 10.5, (1, 1, 1, 0.82), align="center")

            # 标题条
            sy = y + h - title_h
            cr.set_source_rgba(0.125, 0.138, 0.165, 0.98)
            cr.rectangle(x, sy, w, title_h)
            cr.fill()
            cr.set_source_rgba(1, 1, 1, 0.09)
            cr.rectangle(x, sy, w, 1)
            cr.fill()

            kind, _pk = classify_window(wd)
            isz = max(16.0, min(22.0, title_h - 16.0))
            draw_icon_at(cr, x + 12, sy + (title_h - isz) / 2.0, isz, kind)
            title = str(wd.get("title") or wd.get("name") or "窗口")
            tsize = max(11.0, min(13.8, title_h * 0.34 + 3.0))
            right_pad = 28 if sel else 12
            t = self._ellipsize(cr, title, tsize, w - 12 - isz - 8 - right_pad, bold=True)
            self._text(cr, t, x + 12 + isz + 8, sy + title_h / 2.0 + tsize * 0.36, tsize,
                       (0.97, 0.98, 1.0, 0.97), bold=True)
            if sel:
                self._draw_check(cr, x + w - 21, y + 21, 10.5)
            cr.restore()

            # 边框
            rrect(cr, x + 0.75, y + 0.75, w - 1.5, h - 1.5, rad)
            if sel:
                cr.set_source_rgba(0.38, 0.80, 1.0, 1.0)
                cr.set_line_width(2.4)
            elif hover:
                cr.set_source_rgba(1, 1, 1, 0.52)
                cr.set_line_width(1.6)
            else:
                cr.set_source_rgba(1, 1, 1, 0.14)
                cr.set_line_width(1.2)
            cr.stroke()

    def _draw_strip(self, cr, sw, sh):
        n = len(self._names)
        # 小标签
        if self._strip_rect:
            sx, sy, stw, sch = self._strip_rect
            self._text(cr, "桌面", sx + 4, sy - 12, 11.5, (1, 1, 1, 0.46))
            # 桌面数量
            self._text(cr, "%d / 12" % n, sx + stw, sy - 12, 11.5, (1, 1, 1, 0.38), align="right")

        drag_active = bool(self._drag and self._drag.get("moved"))

        for (i, x, y, w, ch, dh) in self._desk_rects:
            cur = (i == self._current)
            hover = (self._hover_desk == i) or (self._hover_more == i)
            drop_tgt = drag_active and self._drag_target == i and i != self._current
            lift = -4.0 if (hover or drop_tgt) and not cur else 0.0
            yy = y + lift
            rad = 12.0

            # 卡片阴影
            if hover or drop_tgt or cur:
                for off, al in ((10, 0.20), (5, 0.16)):
                    rrect(cr, x, yy + off, w, dh, rad)
                    cr.set_source_rgba(0, 0, 0, al)
                    cr.fill()

            # 预览背景
            cr.save()
            rrect(cr, x, yy, w, dh, rad)
            cr.clip()
            is_ai = self._is_ai_ws(i)
            pal = ((0.30, 0.30, 0.82), (0.52, 0.32, 0.86)) if is_ai else self.PALETTES[i % len(self.PALETTES)]
            g = cairo.LinearGradient(x, yy, x + w, yy + dh)
            g.add_color_stop_rgb(0, *pal[0])
            g.add_color_stop_rgb(1, *pal[1])
            cr.set_source(g)
            cr.paint()
            # 光斑让预览更像壁纸
            rg = cairo.RadialGradient(x + w * 0.72, yy + dh * 0.22, 4, x + w * 0.72, yy + dh * 0.22, w * 0.7)
            rg.add_color_stop_rgba(0, 1, 1, 1, 0.26)
            rg.add_color_stop_rgba(1, 1, 1, 1, 0.0)
            cr.set_source(rg)
            cr.paint()
            rg2 = cairo.RadialGradient(x + w * 0.2, yy + dh * 0.8, 2, x + w * 0.2, yy + dh * 0.8, w * 0.55)
            rg2.add_color_stop_rgba(0, 0, 0, 0, 0.28)
            rg2.add_color_stop_rgba(1, 0, 0, 0, 0)
            cr.set_source(rg2)
            cr.paint()
            # 迷你顶栏与任务栏线条
            r = max(1.0, dh * 0.018)
            cr.set_source_rgba(1, 1, 1, 0.22)
            cr.rectangle(x, yy + dh * 0.07, w, max(1.0, dh * 0.022))
            cr.fill()
            cr.set_source_rgba(0.05, 0.06, 0.08, 0.34)
            cr.rectangle(x, yy + dh * 0.90, w, dh * 0.10)
            cr.fill()
            # 迷你窗口占位：统一画两块柔和的窗口卡片（真实缩略图由上方主视图展示）
            for k in range(2):
                pw = w * (0.40 - k * 0.08)
                ph = dh * (0.36 - k * 0.05)
                px = x + w * (0.16 + k * 0.22)
                py = yy + dh * (0.28 + k * 0.14)
                rrect(cr, px, py, pw, ph, max(2.0, pw * 0.09))
                cr.set_source_rgba(1, 1, 1, (0.24 if cur else 0.16) if k == 0 else (0.16 if cur else 0.10))
                cr.fill()
                rrect(cr, px, py, pw, min(ph * 0.24, 4.0), 1.5)
                cr.set_source_rgba(0.55, 0.80, 1.0, 0.36 if cur else 0.20)
                cr.fill()
            # 当前桌面加一层轻微亮罩
            if cur:
                cr.set_source_rgba(0.45, 0.75, 1.0, 0.10)
                cr.paint()
            cr.restore()

            # AI 工作台标记
            if is_ai:
                rrect(cr, x + 10, yy + 10, 32, 18, 9)
                cr.set_source_rgba(0.16, 0.12, 0.50, 0.78)
                cr.fill()
                self._text(cr, "AI", x + 26, yy + 23.3, 10.5, (1, 1, 1, 0.96), bold=True, align="center")

            # 预览边框
            rrect(cr, x + 0.75, yy + 0.75, w - 1.5, dh - 1.5, rad)
            if drop_tgt:
                cr.set_source_rgba(0.50, 0.86, 1.0, 1.0)
                cr.set_line_width(2.8)
            elif cur:
                cr.set_source_rgba(0.38, 0.78, 1.0, 1.0)
                cr.set_line_width(2.2)
            elif hover:
                cr.set_source_rgba(1, 1, 1, 0.58)
                cr.set_line_width(1.5)
            else:
                cr.set_source_rgba(1, 1, 1, 0.17)
                cr.set_line_width(1.2)
            cr.stroke()

            # 当前桌面：右上角小圆点勾
            if cur:
                self._draw_check(cr, x + w - 20, yy + 20, 10.5)

            # 悬停/激活时显示 ⋯ 按钮
            if hover or self._menu and self._menu.get("idx") == i:
                mx, my, mw2, mh2 = self._more_rects[i]
                # 保持与卡片一起上浮
                my = my + lift
                cr.set_source_rgba(0.04, 0.05, 0.07, 0.66)
                cr.arc(mx + mw2 / 2.0, my + mh2 / 2.0, 13.0, 0, 6.2832)
                cr.fill()
                cr.set_source_rgba(1, 1, 1, 0.92)
                for dx in (-5, 0, 5):
                    cr.arc(mx + mw2 / 2.0 + dx, my + mh2 / 2.0, 1.5, 0, 6.2832)
                    cr.fill()

            # 标签
            label = self._names[i] if i < n else ("桌面 %d" % (i + 1))
            lw = self._ellipsize(cr, label, 12.5, w - 26, bold=cur)
            if cur:
                # 标签前小蓝点
                cr.set_source_rgba(0.42, 0.80, 1.0, 1.0)
                cr.arc(x + 14, yy + dh + 19, 3.2, 0, 6.2832)
                cr.fill()
                self._text(cr, lw, x + 23, yy + dh + 23.2, 12.5, (1, 1, 1, 1.0), bold=True, max_w=w - 32)
            else:
                self._text(cr, lw, x + w / 2.0, yy + dh + 23.2, 12.5,
                           (1, 1, 1, 0.78 if hover else 0.62), align="center", max_w=w - 14)

        # 新建桌面卡片
        if self._new_rect:
            nx, ny, nw, nh, ndh = self._new_rect
            hover = self._hover_new
            lift = -4.0 if hover else 0.0
            yy = ny + lift
            if hover:
                for off, al in ((10, 0.18), (5, 0.14)):
                    rrect(cr, nx, yy + off, nw, ndh, 12)
                    cr.set_source_rgba(0, 0, 0, al)
                    cr.fill()
            rrect(cr, nx, yy, nw, ndh, 12)
            cr.set_source_rgba(1, 1, 1, 0.12 if hover else 0.055)
            cr.fill_preserve()
            cr.set_source_rgba(1, 1, 1, 0.62 if hover else 0.34)
            cr.set_line_width(1.6 if hover else 1.3)
            cr.set_dash([6, 5])
            cr.stroke()
            cr.set_dash([])
            # 加号圆
            ccx, ccy = nx + nw / 2.0, yy + ndh / 2.0
            cr.set_source_rgba(1, 1, 1, 0.16 if hover else 0.10)
            cr.arc(ccx, ccy, min(22, ndh * 0.22), 0, 6.2832)
            cr.fill()
            cr.set_source_rgba(0.86, 0.93, 1.0, 0.95 if hover else 0.78)
            cr.set_line_width(2.4)
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            r = min(9, ndh * 0.09)
            cr.move_to(ccx - r, ccy)
            cr.line_to(ccx + r, ccy)
            cr.move_to(ccx, ccy - r)
            cr.line_to(ccx, ccy + r)
            cr.stroke()
            self._text(cr, "新建桌面", nx + nw / 2.0, yy + ndh + 23.2, 12.5,
                       (1, 1, 1, 0.92 if hover else 0.66), align="center", max_w=nw - 12)

        # 拖拽时目标桌面提示条
        if drag_active and self._drag_target >= 0:
            i = self._drag_target
            if 0 <= i < len(self._desk_rects):
                di, dx, dy, dw, ch, dh = self._desk_rects[i]
                if i == self._current:
                    label = "当前桌面"
                else:
                    label = "松手放到「%s」" % self._names[i]
                lw = 168
                lx = dx + dw / 2.0 - lw / 2.0
                lx = max(12, min(sw - lw - 12, lx))
                ly = dy - 42
                rrect(cr, lx, ly, lw, 30, 15)
                cr.set_source_rgba(0.08, 0.10, 0.14, 0.92)
                cr.fill_preserve()
                cr.set_source_rgba(0.42, 0.80, 1.0, 0.8)
                cr.set_line_width(1.2)
                cr.stroke()
                self._text(cr, label, lx + lw / 2.0, ly + 20, 12.5, (0.82, 0.93, 1.0, 0.96),
                           align="center", max_w=lw - 16)

    def _draw_toast(self, cr, sw, sh):
        if not self._toast:
            return
        size = 13.0
        cr.select_font_face("Noto Sans CJK SC", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(size)
        tw = cr.text_extents(self._toast).width
        pw = min(sw - 80, max(160, tw + 56))
        ph = 40
        px = (sw - pw) / 2.0
        py = self._sh - 290 if self._sh > 700 else 70
        # 底部防止超出
        if self._new_rect:
            py = self._new_rect[1] - 62
        for off, al in ((8, 0.25), (3, 0.18)):
            rrect(cr, px, py + off, pw, ph, 20)
            cr.set_source_rgba(0, 0, 0, al)
            cr.fill()
        rrect(cr, px, py, pw, ph, 20)
        cr.set_source_rgba(0.11, 0.125, 0.15, 0.97)
        cr.fill_preserve()
        if self._toast_err:
            cr.set_source_rgba(1.0, 0.52, 0.52, 0.85)
        else:
            cr.set_source_rgba(0.42, 0.80, 1.0, 0.72)
        cr.set_line_width(1.2)
        cr.stroke()
        # 小圆点
        cr.set_source_rgba(1.0, 0.50, 0.50, 1) if self._toast_err else cr.set_source_rgba(0.42, 0.80, 1.0, 1)
        cr.arc(px + 22, py + ph / 2.0, 3.2, 0, 6.2832)
        cr.fill()
        self._text(cr, self._toast, px + 34, py + 25.5, size, (1, 1, 1, 0.96), bold=True, max_w=pw - 46)

    def _draw_menu(self, cr, sw, sh):
        m = self._menu
        mx, my, mw, mh = m["x"], m["y"], m["w"], m["h"]
        for off, al in ((12, 0.26), (5, 0.20)):
            rrect(cr, mx, my + off, mw, mh, 10)
            cr.set_source_rgba(0, 0, 0, al)
            cr.fill()
        rrect(cr, mx, my, mw, mh, 10)
        cr.set_source_rgba(0.19, 0.205, 0.24, 0.985)
        cr.fill_preserve()
        cr.set_source_rgba(1, 1, 1, 0.14)
        cr.set_line_width(1.0)
        cr.stroke()

        hover_item = self._menu_hover
        labels = dict(m["items"])
        for k, rx, ry, rw, rh in self._menu_rects:
            if k == hover_item:
                rrect(cr, rx, ry, rw, rh, 6)
                cr.set_source_rgba(1, 1, 1, 0.09)
                cr.fill()
            label = labels.get(k, k)
            col = (1.0, 0.55, 0.58, 0.98) if k == "delete" else (0.96, 0.97, 1.0, 0.94)
            self._text(cr, label, rx + 12, ry + rh / 2.0 + 4.4, 12.8, col)

    def _draw_drag_ghost(self, cr):
        d = self._drag
        x, y = d["x"], d["y"]
        wd = None
        for w in self._wins:
            if str(w.get("id")) == d["id"]:
                wd = w
                break
        if wd is None:
            return
        gw, gh = 190, 118
        gx, gy = x - gw / 2.0, y - gh / 2.0
        for off, al in ((12, 0.26), (5, 0.20)):
            rrect(cr, gx, gy + off, gw, gh, 12)
            cr.set_source_rgba(0, 0, 0, al)
            cr.fill()
        rrect(cr, gx, gy, gw, gh, 12)
        cr.set_source_rgba(0.16, 0.18, 0.22, 0.94)
        cr.fill_preserve()
        cr.set_source_rgba(0.45, 0.80, 1.0, 0.92)
        cr.set_line_width(1.8)
        cr.stroke()
        kind, _pk = classify_window(wd)
        draw_icon_at(cr, gx + 14, gy + 14, 28, kind)
        title = str(wd.get("title") or wd.get("name") or "窗口")
        t = self._ellipsize(cr, title, 12.5, gw - 56, bold=True)
        self._text(cr, t, gx + 50, gy + 33, 12.5, (1, 1, 1, 0.95), bold=True)
        self._text(cr, "拖到底部桌面放置", gx + 14, gy + gh - 18, 11.5, (0.72, 0.86, 1.0, 0.85))

class ClockPanel(Gtk.Window):
    """v4.47：点击任务栏右下角时间弹出的时钟 + 系统通知聚合面板。"""
    W = 396
    H = 588

    def __init__(self, on_cleared=None):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.set_type_hint(Gdk.WindowTypeHint.DIALOG)
        self.set_accept_focus(True)
        self.set_focus_on_map(True)
        self.set_default_size(self.W, self.H)
        self.set_size_request(self.W, self.H)
        self.get_style_context().add_class("clock-pop")
        self.on_cleared = on_cleared
        self._items = []
        self._weather = ""

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9)
        outer.set_margin_start(20)
        outer.set_margin_end(20)
        outer.set_margin_top(16)
        outer.set_margin_bottom(14)

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        cap = Gtk.Label(label="时钟")
        cap.get_style_context().add_class("cp-cap")
        cap.set_halign(Gtk.Align.START)
        top.pack_start(cap, True, True, 0)
        self.close_btn = Gtk.Button(label="×")
        self.close_btn.get_style_context().add_class("cp-close")
        self.close_btn.set_relief(Gtk.ReliefStyle.NONE)
        self.close_btn.set_focus_on_click(False)
        self.close_btn.set_tooltip_text("关闭")
        self.close_btn.connect("clicked", lambda *_: self.hide())
        top.pack_end(self.close_btn, False, False, 0)
        outer.pack_start(top, False, False, 0)

        clkrow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=3)
        self.time_lbl = Gtk.Label(label="--:--")
        self.time_lbl.get_style_context().add_class("cp-time")
        self.time_lbl.set_halign(Gtk.Align.START)
        clkrow.pack_start(self.time_lbl, False, False, 0)
        self.sec_lbl = Gtk.Label(label=":--")
        self.sec_lbl.get_style_context().add_class("cp-sec")
        self.sec_lbl.set_valign(Gtk.Align.END)
        self.sec_lbl.set_margin_bottom(8)
        clkrow.pack_start(self.sec_lbl, False, False, 0)
        outer.pack_start(clkrow, False, False, 0)

        self.date_lbl = Gtk.Label(label="")
        self.date_lbl.get_style_context().add_class("cp-date")
        self.date_lbl.set_halign(Gtk.Align.START)
        outer.pack_start(self.date_lbl, False, False, 0)

        self.wx_lbl = Gtk.Label(label="")
        self.wx_lbl.get_style_context().add_class("cp-date")
        self.wx_lbl.set_halign(Gtk.Align.START)
        outer.pack_start(self.wx_lbl, False, False, 0)

        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep.get_style_context().add_class("cp-sep")
        outer.pack_start(sep, False, False, 3)

        nh = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        nt = Gtk.Label(label="通知")
        nt.get_style_context().add_class("cp-notif-title")
        nt.set_halign(Gtk.Align.START)
        nh.pack_start(nt, False, False, 0)
        self.count_lbl = Gtk.Label(label="0 条")
        self.count_lbl.get_style_context().add_class("cp-count")
        self.count_lbl.set_halign(Gtk.Align.START)
        nh.pack_start(self.count_lbl, False, False, 0)
        self.clear_btn = Gtk.Button(label="全部清除")
        self.clear_btn.get_style_context().add_class("cp-clear")
        self.clear_btn.set_relief(Gtk.ReliefStyle.NONE)
        self.clear_btn.set_focus_on_click(False)
        self.clear_btn.connect("clicked", self._clear_all)
        nh.pack_end(self.clear_btn, False, False, 0)
        outer.pack_start(nh, False, False, 0)

        sc = Gtk.ScrolledWindow()
        sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sc.set_shadow_type(Gtk.ShadowType.NONE)
        sc.set_min_content_height(self.H - 248)
        self.list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.list_box.set_margin_top(2)
        self.list_box.set_margin_bottom(4)
        self.list_box.set_margin_start(1)
        self.list_box.set_margin_end(7)
        sc.add(self.list_box)
        outer.pack_start(sc, True, True, 0)

        foot = Gtk.Label(label="应用通知已聚合到系统通知 · 点击任务栏时间打开")
        foot.get_style_context().add_class("cp-foot")
        outer.pack_start(foot, False, False, 0)

        self.add(outer)
        self.connect("key-press-event", self._on_key)
        self.connect("delete-event", lambda *a: (self.hide(), True)[1])
        self.connect("show", lambda *_: self.update_clock())
        self.connect("size-allocate", self._on_alloc)
        self.update_clock()

    def _on_alloc(self, _w, alloc):
        # 无合成器环境下用窗口形状裁出圆角，避免四角出现黑色三角
        try:
            w, h = int(alloc.width), int(alloc.height)
            r = 18
            if w > 2 * r and h > 2 * r:
                surf = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
                cr = cairo.Context(surf)
                cr.new_sub_path()
                cr.arc(w - r, r, r, -math.pi / 2, 0)
                cr.arc(w - r, h - r, r, 0, math.pi / 2)
                cr.arc(r, h - r, r, math.pi / 2, math.pi)
                cr.arc(r, r, r, math.pi, 3 * math.pi / 2)
                cr.close_path()
                cr.set_source_rgba(1, 1, 1, 1)
                cr.fill()
                region = Gdk.cairo_region_create_from_surface(surf)
                self.shape_combine_region(region)
        except Exception:
            pass

    def _on_key(self, _w, ev):
        try:
            if ev.keyval == Gdk.KEY_Escape:
                self.hide()
                return True
        except Exception:
            pass
        return False

    def update_clock(self):
        try:
            now = time.localtime()
            self.time_lbl.set_text(time.strftime("%H:%M", now))
            self.sec_lbl.set_text(time.strftime(":%S", now))
            wd = "一二三四五六日"[int(time.strftime("%w", now)) - 1]
            self.date_lbl.set_text(time.strftime("%Y年%m月%d日", now) + "  星期" + wd)
            self.wx_lbl.set_text(("扬州 · " + self._weather) if self._weather else "")
        except Exception:
            pass

    def set_weather(self, text):
        self._weather = str(text or "").replace("—", "").strip()
        self.wx_lbl.set_text(("扬州 · " + self._weather) if self._weather else "")

    def set_items(self, items):
        self._items = list(items or [])
        for ch in list(self.list_box.get_children()):
            self.list_box.remove(ch)
        self.count_lbl.set_text("%d 条" % len(self._items))
        self.clear_btn.set_sensitive(bool(self._items))
        if not self._items:
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            box.set_valign(Gtk.Align.CENTER)
            box.set_halign(Gtk.Align.CENTER)
            box.set_margin_top(84)
            ico = Gtk.Label(label="i")
            ico.get_style_context().add_class("cp-empty-ico")
            box.pack_start(ico, False, False, 0)
            t = Gtk.Label(label="暂无系统通知")
            t.get_style_context().add_class("cp-empty-title")
            box.pack_start(t, False, False, 0)
            sub = Gtk.Label(label="应用安装、文件操作与系统提示会聚合显示在这里")
            sub.get_style_context().add_class("cp-empty-sub")
            sub.set_line_wrap(True)
            sub.set_max_width_chars(28)
            sub.set_justify(Gtk.Justification.CENTER)
            box.pack_start(sub, False, False, 0)
            self.list_box.pack_start(box, False, False, 0)
            self.list_box.show_all()
            return
        for it in self._items[:40]:
            if not isinstance(it, dict):
                continue
            row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            row.get_style_context().add_class("cp-item")
            top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            tone = it.get("tone") if it.get("tone") in ("ok", "warn", "info") else "info"
            dot = Gtk.Label(label="●")
            dot.get_style_context().add_class("cp-dot")
            dot.get_style_context().add_class("tone-" + tone)
            top.pack_start(dot, False, False, 0)
            app = str(it.get("app") or it.get("title") or "系统通知")
            al = Gtk.Label(label=app)
            al.get_style_context().add_class("cp-app")
            al.set_halign(Gtk.Align.START)
            al.set_max_width_chars(20)
            top.pack_start(al, True, True, 0)
            try:
                ts = float(it.get("ts") or 0)
                tm_txt = time.strftime("%H:%M", time.localtime(ts)) if ts > 0 else ""
            except Exception:
                tm_txt = ""
            tl = Gtk.Label(label=tm_txt)
            tl.get_style_context().add_class("cp-nitem-time")
            top.pack_end(tl, False, False, 0)
            row.pack_start(top, False, False, 0)
            sub = Gtk.Label(label=str(it.get("sub") or ""))
            sub.get_style_context().add_class("cp-sub")
            sub.set_line_wrap(True)
            sub.set_max_width_chars(34)
            sub.set_xalign(0.0)
            row.pack_start(sub, False, False, 0)
            self.list_box.pack_start(row, False, False, 0)
        self.list_box.show_all()

    def _clear_all(self, *_a):
        self.clear_btn.set_sensitive(False)
        def worker():
            try:
                req = urllib.request.Request(
                    API + "/api/extras/notifications",
                    data=json.dumps({"action": "clear"}).encode(),
                    headers={"Content-Type": "application/json"}, method="POST")
                urllib.request.urlopen(req, timeout=2).read()
            except Exception:
                pass
            GLib.idle_add(self._after_clear)
        threading.Thread(target=worker, daemon=True).start()

    def _after_clear(self):
        self.set_items([])
        if callable(self.on_cleared):
            try:
                self.on_cleared()
            except Exception:
                pass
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
        .tb-btn { background: transparent; border: none; border-radius: 0;
                  padding: 0; min-width: 0; min-height: 0; box-shadow: none; }
        .tb-btn:hover { background: transparent; }
        .tb-btn:active { background: transparent; }
        .tray { color: #4a5a74; font-size: 12px; }
        .clock { color: #1f2c40; font-size: 13px; }
        .sub { color: #7c8ca5; font-size: 11px; }
        .ime-btn { background: #e8f0fd; color: #1f4f8f; border: 1px solid #cfe0f7;
                   border-radius: 8px; padding: 1px 7px; font-size: 13px; min-height: 26px; }
        .ime-btn:hover { background: #d7e7fc; }
        .panic-btn { background: #fff0ee; color: #b3261e; border: 1px solid #f3c7c1;
                     border-radius: 8px; padding: 1px 9px; font-size: 12px; font-weight: 600; min-height: 26px; }
        .panic-btn:hover { background: #ffe0db; }
        .panic-btn:active { background: #ffd3cc; }
        .clock-btn { background: transparent; border: none; border-radius: 9px;
                     padding: 2px 9px; min-height: 0; min-width: 0; box-shadow: none; }
        .clock-btn:hover { background: #e4eefc; }
        .clock-btn:active { background: #d5e4fa; }
        .clock-pop { background-color: #f8fbff; border: 1px solid #d3e0f2; border-radius: 18px; }
        .clock-pop scrolledwindow, .clock-pop viewport { background-color: transparent; border: none; }
        .cp-cap { color: #7b8aa3; font-size: 12px; font-weight: 700; }
        .cp-close { background: transparent; border: none; color: #6b7c95; font-size: 17px;
                    padding: 0 7px; min-height: 24px; min-width: 24px; border-radius: 8px; box-shadow: none; }
        .cp-close:hover { background: #e5eefc; color: #1f2c40; }
        .cp-time { color: #162033; font-size: 56px; font-weight: 300; }
        .cp-sec { color: #7c8ca5; font-size: 18px; }
        .cp-date { color: #5b6b84; font-size: 13px; }
        .cp-sep { background-color: #e1e9f5; min-height: 1px; }
        .cp-notif-title { color: #24324a; font-size: 14px; font-weight: 700; }
        .cp-count { color: #8a99b0; font-size: 12px; }
        .cp-clear { background: transparent; border: none; color: #3b6bff; font-size: 12px;
                    padding: 2px 7px; min-height: 22px; border-radius: 7px; box-shadow: none; }
        .cp-clear:hover { background: #e6eefc; }
        .cp-clear:disabled { color: #b8c3d4; }
        .cp-item { background-color: #ffffff; border: 1px solid #e4ecf8; border-radius: 12px;
                   padding: 10px 12px; }
        .cp-dot { font-size: 9px; color: #4f7fe0; }
        .cp-dot.tone-ok { color: #2e9e6b; }
        .cp-dot.tone-warn { color: #d9534f; }
        .cp-dot.tone-info { color: #4f7fe0; }
        .cp-app { color: #24324a; font-size: 12px; font-weight: 700; }
        .cp-nitem-time { color: #8a99b0; font-size: 11px; }
        .cp-sub { color: #33435c; font-size: 13px; }
        .cp-empty-ico { min-width: 46px; min-height: 46px; border-radius: 23px;
                        background-color: #e8f0fd; color: #4f7fe0; font-size: 22px; font-weight: 700; }
        .cp-empty-title { color: #445673; font-size: 14px; font-weight: 700; }
        .cp-empty-sub { color: #8a99b0; font-size: 12px; }
        .cp-foot { color: #98a6bb; font-size: 10px; }
        .tb-win { background: transparent; border: none; padding: 0; box-shadow: none; min-width: 0; min-height: 0; }
        .tb-badge { background: #3b6bff; color: #ffffff; border-radius: 8px; font-size: 9px; font-weight: 700; padding: 0 4px; min-width: 14px; min-height: 14px; }
        .wpop { background-color: #f6f9ff; border: 1px solid #d7e3f5; border-radius: 12px; padding: 10px; }
        .wpop-title { color: #1f2c40; font-size: 13px; font-weight: 700; }
        .wpop-sub { color: #7c8ca5; font-size: 11px; }
        .wpop-btn { background: #e8f0fd; color: #1f4f8f; border: 1px solid #cfe0f7; border-radius: 7px; padding: 2px 8px; font-size: 11px; min-height: 22px; }
        .wpop-btn:hover { background: #d7e7fc; }
        .wpop-btn.danger { background: #fff0ee; color: #b3261e; border-color: #f3c7c1; }
        .ws-btn { background: transparent; border: none; border-radius: 0; padding: 0;
                  min-width: 0; min-height: 0; box-shadow: none; }
        .ws-btn:hover, .ws-btn:active { background: transparent; }
        """)
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(), css,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        # 底部整条底色
        self.w = 1920
        self.bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.bar.get_style_context().add_class("tbbar")

        # 居中的图标区
        center = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        center.set_halign(Gtk.Align.CENTER)
        center.set_valign(Gtk.Align.CENTER)
        self.pager = DockButton("desk")
        self.pager.connect("clicked", lambda *_: post("/api/desk/switch", {"delta": 1}))
        center.pack_start(self.pager, False, False, 0)

        self.pinned_btns = {}
        self._pinned_tips = {}
        for item in ITEMS:
            kind, tip, action, target = item[0], item[1], item[-2], item[-1]
            btn = DockButton(kind)
            btn.connect("clicked", self.on_click, action, target)
            center.pack_start(btn, False, False, 0)
            self.pinned_btns[target] = btn
            self._pinned_tips[target] = tip

        # v4.28：运行中的窗口按程序分组显示在任务栏；悬停显示实时缩略预览
        self.center = center
        self.sep = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        self.sep.set_size_request(1, 24)
        self.sep.set_margin_start(4)
        self.sep.set_margin_end(4)
        self.sep.set_no_show_all(True)
        center.pack_start(self.sep, False, False, 0)
        self.win_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        center.pack_start(self.win_box, False, False, 0)
        self._wins = []
        self._wins_sig = None
        self._wins_popup = None
        self._wins_pop_sig = None
        self._pop_hide_id = 0
        self._wins_fetch_busy = False
        self._wins_cache = {"wins": [], "viewport": {}, "wm": {}}

        # 右侧托盘：天气 + 时间日期
        tray = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        tray.set_halign(Gtk.Align.END)
        tray.set_valign(Gtk.Align.CENTER)
        tray.set_margin_end(16)

        # 输入法 / 虚拟键盘：任务栏原生按钮不依赖 Web 后端。
        self.ime = Gtk.Button(label="中")
        self.ime.get_style_context().add_class("ime-btn")
        self.ime.set_focus_on_click(False)
        self.ime.connect("clicked", lambda *_: self.toggle_ime())
        tray.pack_start(self.ime, False, False, 0)

        self.kbd = Gtk.Button(label="⌨")
        self.kbd.get_style_context().add_class("ime-btn")
        self.kbd.set_focus_on_click(False)
        self.kbd.connect("clicked", lambda *_: self.open_keyboard())
        tray.pack_start(self.kbd, False, False, 0)

        self.wx = Gtk.Label(label="--°")
        self.wx.get_style_context().add_class("tray")
        tray.pack_start(self.wx, False, False, 0)

        # v4.47：恢复“应用重启”按钮（红色 ↻），一键重启全部应用
        self.panic = Gtk.Button(label="↻ 应用")
        self.panic.get_style_context().add_class("panic-btn")
        self.panic.set_focus_on_click(False)
        self.panic.set_tooltip_text("重启所有应用")
        self.panic.connect("clicked", lambda *_: self.panic_all())
        tray.pack_start(self.panic, False, False, 0)

        # v4.47：右下角时间改为可点击按钮，弹出时钟 + 系统通知聚合面板
        self.clock_btn = Gtk.Button()
        self.clock_btn.get_style_context().add_class("clock-btn")
        self.clock_btn.set_relief(Gtk.ReliefStyle.NONE)
        self.clock_btn.set_focus_on_click(False)
        self.clock_btn.set_tooltip_text("时钟与系统通知")
        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.clock = Gtk.Label(label="")
        self.clock.get_style_context().add_class("clock")
        self.clock.set_halign(Gtk.Align.END)
        self.date = Gtk.Label(label="")
        self.date.get_style_context().add_class("sub")
        self.date.set_halign(Gtk.Align.END)
        right.pack_start(self.clock, False, False, 0)
        right.pack_start(self.date, False, False, 0)
        self.clock_btn.add(right)
        self.clock_btn.connect("clicked", lambda *_: self.toggle_clock_panel())
        tray.pack_start(self.clock_btn, False, False, 0)

        overlay = Gtk.Overlay()
        overlay.add(center)
        overlay.add_overlay(tray)
        # v4.45：左下角只保留一个工作桌面按钮；点击拉出 3×4 工作桌面版面
        self.ws_panel = WorkspacePanel()
        self.ws_button = WorkspaceButton(self.ws_panel)
        overlay.add_overlay(self.ws_button)
        self.bar.pack_start(overlay, True, True, 0)
        self.add(self.bar)

        self.connect("destroy", Gtk.main_quit)
        self.gate_hidden = False
        self._shown = False
        self._reveal_t0 = time.time()
        self._slide_step = 0
        self._last_clock = (None, None)
        self._clock_txt = ""
        self._unread = 0
        self._notif_items = []
        self._notif_sig = None
        self._notif_busy = False
        self._weather_txt = ""
        self.clock_panel = None
        # v4.24：先不显示任务栏，等 Web 桌面首帧就绪（/tmp/ploxos-shell-ready）后再滑入；
        # 开机显示顺序固定为：壁纸/桌面内容 → 顶栏与灵动岛 → 底部任务栏。
        self.tick()
        GLib.timeout_add(150, self.wait_shell_ready)
        GLib.timeout_add(500, self.fetch_weather)
        GLib.timeout_add(300, self.poll_notifs)
        GLib.timeout_add_seconds(5, self.tick)
        GLib.timeout_add_seconds(600, self.fetch_weather)
        GLib.timeout_add_seconds(2, self.guard)
        GLib.timeout_add_seconds(1, self.watch_gate)
        GLib.timeout_add(700, self.tick_wins)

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
        if (clock_txt, date_txt) != self._last_clock:
            self._last_clock = (clock_txt, date_txt)
            self._clock_txt = clock_txt
            self._refresh_clock_markup()
            self.date.set_text(date_txt)
        if self.clock_panel is not None and self.clock_panel.get_visible():
            self.clock_panel.update_clock()
        return True

    # ---------- v4.47：系统通知轮询 + 时钟/通知面板 ----------
    def _refresh_clock_markup(self):
        txt = self._clock_txt or ""
        if not txt:
            return
        try:
            if self._unread > 0:
                self.clock.set_markup('<span foreground="#e5484d">●</span> ' + txt)
            else:
                self.clock.set_text(txt)
        except Exception:
            pass

    def poll_notifs(self):
        if self._notif_busy:
            return True
        self._notif_busy = True
        def worker():
            data = None
            try:
                with urllib.request.urlopen(API + "/api/extras/notifications?limit=40", timeout=1.5) as r:
                    data = json.loads(r.read().decode())
            except Exception:
                data = None
            GLib.idle_add(self._apply_notif_poll, data)
        threading.Thread(target=worker, daemon=True).start()
        return True

    def _apply_notif_poll(self, data):
        self._notif_busy = False
        if not isinstance(data, dict) or not data.get("ok"):
            return False
        items = data.get("items") or []
        try:
            unread = int(data.get("unread") or 0)
        except Exception:
            unread = 0
        try:
            sig = json.dumps({"u": unread, "items": items}, ensure_ascii=False, sort_keys=True)
        except Exception:
            sig = str(items) + "|" + str(unread)
        if sig == self._notif_sig:
            return False
        self._notif_sig = sig
        self._notif_items = items
        if unread != self._unread:
            self._unread = unread
            self._refresh_clock_markup()
        if self.clock_panel is not None and self.clock_panel.get_visible():
            self.clock_panel.set_items(items)
        return False

    def _on_notifs_cleared(self):
        self._notif_items = []
        self._unread = 0
        self._notif_sig = None
        self._refresh_clock_markup()
        if self.clock_panel is not None:
            self.clock_panel.set_items([])

    def _place_clock_panel(self):
        if self.clock_panel is None or not self.clock_panel.get_visible():
            return False
        try:
            w, h = self.screen_size()
            x = max(8, w - ClockPanel.W - 16)
            y = max(8, h - BAR_H - ClockPanel.H - 10)
            self.clock_panel.move(x, y)
        except Exception:
            pass
        return False

    def toggle_clock_panel(self):
        if self.clock_panel is not None and self.clock_panel.get_visible():
            self.clock_panel.hide()
            return
        if self.clock_panel is None:
            self.clock_panel = ClockPanel(on_cleared=self._on_notifs_cleared)
        try:
            self.clock_panel.set_weather(self._weather_txt)
            self.clock_panel.set_items(self._notif_items)
            self.clock_panel.update_clock()
            self.clock_panel.show_all()
            self.clock_panel.present()
            self._place_clock_panel()
            GLib.timeout_add(70, self._place_clock_panel)
        except Exception:
            pass
        # 打开即视为已读；并立刻刷新一次列表（清空/标记已读走后台，避免卡 UI）
        if self._unread > 0:
            self._unread = 0
            self._refresh_clock_markup()
        post("/api/extras/notifications", {"action": "read"})
        GLib.timeout_add(120, self.poll_notifs)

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
            GLib.idle_add(self.apply_weather_text, text or "—")
        threading.Thread(target=worker, daemon=True).start()
        return True

    def apply_weather_text(self, text):
        self._weather_txt = "" if (not text or text == "—") else str(text)
        self.wx.set_text(text or "—")
        if self.clock_panel is not None:
            self.clock_panel.set_weather(self._weather_txt)
        return False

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

    # ---------- v4.28：窗口分组按钮 + 悬停缩略预览 ----------
    def tick_wins(self):
        if not self._wins_fetch_busy:
            self._wins_fetch_busy = True

            def worker():
                data = None
                try:
                    with urllib.request.urlopen(API + "/api/wm/state", timeout=1.5) as r:
                        data = json.loads(r.read().decode())
                except Exception:
                    data = None
                self._wins_fetch_busy = False
                GLib.idle_add(self.apply_wins_state, data)

            threading.Thread(target=worker, daemon=True).start()
        return True

    def apply_wins_state(self, data):
        if not isinstance(data, dict) or not data.get("ok"):
            return False
        wins = data.get("wins") or []
        self._wins_cache = {
            "wins": wins,
            "viewport": data.get("viewport") or {},
            "wm": data.get("wm") or {},
        }
        ws = data.get("workspace") or {}
        if ws:
            try:
                self.ws_button.update_state(ws)
                self.ws_panel.update_state(ws, wins)
            except Exception:
                pass
        sig = tuple((w.get("id"), w.get("name"), bool(w.get("min")), bool(w.get("focused")), w.get("title"), w.get("mode")) for w in wins)
        if sig != self._wins_sig:
            self._wins_sig = sig
            self._wins = wins
            old_popup = self._wins_popup
            self._wins_popup = None
            if old_popup:
                try:
                    old_popup[0].destroy()
                except Exception:
                    pass
            self.rebuild_win_buttons(wins)
        return False

    def rebuild_win_buttons(self, wins):
        for ch in self.win_box.get_children():
            ch.destroy()
        # v4.43：固定栏应用只在原按钮上显示运行/聚焦状态；其余窗口按 app_id/程序分组显示各自图标。
        groups = []
        index = {}
        pin_state = {k: {"count": 0, "focused": False} for k in self.pinned_btns}
        for w in wins:
            kind, pin = classify_window(w)
            if pin and pin in pin_state:
                pin_state[pin]["count"] += 1
                if w.get("focused") and not w.get("min"):
                    pin_state[pin]["focused"] = True
                continue
            key = str(w.get("app_id") or w.get("name") or w.get("id") or "app")
            if key not in index:
                index[key] = len(groups)
                groups.append({"app": w.get("name") or key, "kind": kind, "wins": []})
            elif groups[index[key]]["kind"] == "nova" and kind != "nova":
                groups[index[key]]["kind"] = kind
            groups[index[key]]["wins"].append(w)
        try:
            self.sep.set_visible(bool(groups))
        except Exception:
            pass
        for pkey, pbtn in self.pinned_btns.items():
            try:
                pctx = pbtn.get_style_context()
                pctx.remove_class("pin-running")
                pctx.remove_class("pin-focused")
                st = pin_state.get(pkey) or {}
                if st.get("count"):
                    if st.get("focused"):
                        pctx.add_class("pin-focused")
                    else:
                        pctx.add_class("pin-running")
                pbtn.refresh()
            except Exception:
                pass
        for group in groups:
            app = group["app"]
            kind = group.get("kind") or "nova"
            btn = DockButton(kind)
            ctx = btn.get_style_context()
            ctx.add_class("tb-win")
            focused = any(bool(w.get("focused")) and not w.get("min") for w in group["wins"])
            if focused:
                ctx.add_class("focused")
            else:
                ctx.add_class("running")
            if len(group["wins"]) > 1:
                btn.add_badge(len(group["wins"]))
            btn.connect("clicked", self.on_taskwin_click, group)
            btn.connect("enter-notify-event", self.on_taskwin_enter, group, btn)
            btn.connect("leave-notify-event", self.on_taskwin_leave, btn)
            btn.show_all()
            btn.refresh()
            self.win_box.pack_start(btn, False, False, 0)

    def on_taskwin_click(self, _btn, group):
        self.hide_win_popup()
        wins = group.get("wins") or []
        if not wins:
            return
        target = next((w for w in wins if w.get("focused") and not w.get("min")), None)
        if target is None:
            target = next((w for w in wins if not w.get("min")), wins[0])
            post("/api/wm/cmd", {"cmd": "focus", "id": target.get("id", "")})
        else:
            post("/api/wm/cmd", {"cmd": "min", "id": target.get("id", "")})

    def on_taskwin_enter(self, _btn, _ev, group, btn):
        self.cancel_pop_hide()
        self.show_win_popup(btn, group)
        return False

    def on_taskwin_leave(self, _btn, _ev, _btn2):
        self.schedule_pop_hide()
        return False

    def cancel_pop_hide(self):
        if self._pop_hide_id:
            try:
                GLib.source_remove(self._pop_hide_id)
            except Exception:
                pass
            self._pop_hide_id = 0

    def schedule_pop_hide(self):
        self.cancel_pop_hide()

        def hide():
            self._pop_hide_id = 0
            self.hide_win_popup()
            return False

        self._pop_hide_id = GLib.timeout_add(280, hide)

    def hide_win_popup(self):
        if self._wins_popup:
            try:
                self._wins_popup[0].destroy()
            except Exception:
                pass
            self._wins_popup = None
            self._wins_pop_sig = None

    def _capture_win_thumb(self, win):
        try:
            import gi
            gi.require_version("GdkPixbuf", "2.0")
            from gi.repository import GdkPixbuf
            rect = win.get("rect") or {}
            vp = self._wins_cache.get("viewport") or {}
            sw, sh = self.screen_size()
            vw = float(vp.get("w") or sw) or sw
            vh = float(vp.get("h") or sh) or sh
            sx, sy = sw / vw, sh / vh
            x = max(0, int(float(rect.get("x") or 0) * sx))
            y = max(0, int(float(rect.get("y") or 0) * sy))
            w = max(80, int(float(rect.get("w") or 320) * sx))
            h = max(50, int(float(rect.get("h") or 200) * sy))
            x = min(x, max(0, sw - 20))
            y = min(y, max(0, sh - 20))
            w = min(w, sw - x)
            h = min(h, sh - y)
            pb = Gdk.pixbuf_get_from_window(Gdk.get_default_root_window(), x, y, w, h)
            if pb is None:
                return None
            th = max(40, int(240 * h / max(1, w)))
            return pb.scale_simple(240, th, GdkPixbuf.InterpType.BILINEAR)
        except Exception:
            return None

    def _build_pop_content(self, box, group, refresh_only=False):
        for ch in box.get_children():
            ch.destroy()
        for w in group.get("wins") or []:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            row.set_margin_bottom(6)
            btn_img = Gtk.Button()
            btn_img.set_relief(Gtk.ReliefStyle.NONE)
            btn_img.set_focus_on_click(False)
            btn_img.get_style_context().add_class("wpop-btn")
            pb = self._capture_win_thumb(w)
            if pb is not None:
                img = Gtk.Image.new_from_pixbuf(pb)
                btn_img.add(img)
            else:
                ph = Gtk.Label(label=(w.get("title") or w.get("name") or "窗口")[:20])
                ph.set_size_request(240, 70)
                btn_img.add(ph)
            btn_img.connect("clicked", lambda *_: (self.hide_win_popup(), post("/api/wm/cmd", {"cmd": "focus", "id": w.get("id", "")})))
            row.pack_start(btn_img, False, False, 0)
            meta = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            ttl = Gtk.Label(label=(w.get("title") or w.get("name") or "应用")[:28])
            ttl.get_style_context().add_class("wpop-title")
            ttl.set_halign(Gtk.Align.START)
            ttl.set_line_wrap(True)
            ttl.set_max_width_chars(16)
            st = Gtk.Label(label=("已最小化" if w.get("min") else ("当前焦点" if w.get("focused") else "运行中")) +
                                 (" · 置顶" if w.get("topmost") else ""))
            st.get_style_context().add_class("wpop-sub")
            st.set_halign(Gtk.Align.START)
            meta.pack_start(ttl, False, False, 0)
            meta.pack_start(st, False, False, 0)
            acts = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            b_focus = Gtk.Button(label="切换")
            b_min = Gtk.Button(label=("恢复" if w.get("min") else "最小化"))
            b_close = Gtk.Button(label="关闭")
            for b in (b_focus, b_min, b_close):
                b.set_relief(Gtk.ReliefStyle.NONE)
                b.set_focus_on_click(False)
                b.get_style_context().add_class("wpop-btn")
            b_close.get_style_context().add_class("danger")
            b_focus.connect("clicked", lambda *_a, wid=w.get("id", ""): (self.hide_win_popup(), post("/api/wm/cmd", {"cmd": "focus", "id": wid})))
            b_min.connect("clicked", lambda *_a, wid=w.get("id", ""), ismin=bool(w.get("min")): (self.hide_win_popup(), post("/api/wm/cmd", {"cmd": ("focus" if ismin else "min"), "id": wid})))
            b_close.connect("clicked", lambda *_a, wid=w.get("id", ""): (self.hide_win_popup(), post("/api/wm/cmd", {"cmd": "close", "id": wid})))
            acts.pack_start(b_focus, False, False, 0)
            acts.pack_start(b_min, False, False, 0)
            acts.pack_start(b_close, False, False, 0)
            meta.pack_start(acts, False, False, 0)
            row.pack_start(meta, True, True, 0)
            box.pack_start(row, False, False, 0)
        box.show_all()

    def show_win_popup(self, btn, group):
        if self._wins_popup and self._wins_popup[1] is btn:
            self._wins_pop_sig = self._wins_sig
            return
        self.hide_win_popup()
        pop = Gtk.Window(type=Gtk.WindowType.POPUP)
        pop.set_decorated(False)
        pop.set_resizable(False)
        pop.set_skip_taskbar_hint(True)
        pop.set_skip_pager_hint(True)
        pop.set_accept_focus(False)
        pop.set_focus_on_map(False)
        pop.set_keep_above(True)
        pop.connect("destroy", lambda *_: setattr(self, "_wins_popup", None))
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        outer.get_style_context().add_class("wpop")
        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        title = Gtk.Label(label="%s · %d 个窗口" % ((group.get("wins") or [{}])[0].get("name") or "应用", len(group.get("wins") or [])))
        title.get_style_context().add_class("wpop-title")
        title.set_halign(Gtk.Align.START)
        head.pack_start(title, True, True, 0)
        outer.pack_start(head, False, False, 0)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        outer.pack_start(content, False, False, 0)
        pop.add(outer)
        self._build_pop_content(content, group)
        pop.show_all()
        # 位置：按钮上方、水平居中，限制在屏幕内
        try:
            sw, sh = self.screen_size()
            bw, bh = btn.get_size()
            alloc = btn.get_allocation()
            x_btn = alloc.x
            try:
                win = btn.get_window()
                origin = win.get_origin()
                if len(origin) == 3:
                    _ok, rx, ry = origin
                else:
                    rx, ry = origin
                x_btn = rx
            except Exception:
                pass
            pw, ph = pop.get_size()
            px = max(8, min(sw - pw - 8, x_btn + bw // 2 - pw // 2))
            py = max(8, sh - BAR_H - ph - 8)
            pop.move(px, py)
        except Exception:
            pass
        pop.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        pop.connect("enter-notify-event", lambda *_: (self.cancel_pop_hide(), False)[1])
        pop.connect("leave-notify-event", lambda *_: (self.schedule_pop_hide(), False)[1])
        self._wins_popup = (pop, btn, self._build_pop_content, content, group)
        self._wins_pop_sig = self._wins_sig

    def on_click(self, _btn, action, target):
        if action == "panel":
            post("/api/panel", {"id": target})
        else:
            post("/api/launch", {"app": target})


if __name__ == "__main__":
    Taskbar()
    Gtk.main()
