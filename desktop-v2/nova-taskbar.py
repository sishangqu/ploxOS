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
                     border-radius: 8px; padding: 1px 7px; font-size: 13px; min-height: 26px; }
        .panic-btn:hover { background: #ffe0db; }
        .tb-win { background: transparent; border: none; padding: 0; box-shadow: none; min-width: 0; min-height: 0; }
        .tb-badge { background: #3b6bff; color: #ffffff; border-radius: 8px; font-size: 9px; font-weight: 700; padding: 0 4px; min-width: 14px; min-height: 14px; }
        .wpop { background-color: #f6f9ff; border: 1px solid #d7e3f5; border-radius: 12px; padding: 10px; }
        .wpop-title { color: #1f2c40; font-size: 13px; font-weight: 700; }
        .wpop-sub { color: #7c8ca5; font-size: 11px; }
        .wpop-btn { background: #e8f0fd; color: #1f4f8f; border: 1px solid #cfe0f7; border-radius: 7px; padding: 2px 8px; font-size: 11px; min-height: 22px; }
        .wpop-btn:hover { background: #d7e7fc; }
        .wpop-btn.danger { background: #fff0ee; color: #b3261e; border-color: #f3c7c1; }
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

        # 输入法 / 虚拟键盘 / 重启所有应用：任务栏原生按钮不依赖 Web 后端。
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

        self.panic = Gtk.Button(label="↻")
        self.panic.get_style_context().add_class("panic-btn")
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
        GLib.timeout_add(500, self.fetch_weather)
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
        sig = tuple((w.get("id"), w.get("name"), bool(w.get("min")), bool(w.get("focused")), w.get("title")) for w in wins)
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
