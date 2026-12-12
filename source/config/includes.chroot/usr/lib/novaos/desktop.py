#!/usr/bin/env python3
"""ploxOS v1 desktop shell. Standard-library Python + Tk, no web mockup."""

import datetime as dt
import math
import os
import pty
import re
import select
import shutil
import signal
import socket
import subprocess
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

VERSION = "1.0"
CODENAME = "Aurora"
HOME = Path.home()

THEMES = {
    "dark": {
        "bg": "#080e19", "panel": "#101a2a", "panel2": "#152136",
        "elevated": "#1a2941", "border": "#253650", "text": "#f3f6ff",
        "muted": "#8998b2", "accent": "#8b93ff", "accent2": "#43d6d2",
        "green": "#55dfa5", "red": "#ff7285", "terminal": "#070c14",
        "select": "#263b5b", "entry": "#0c1523", "shadow": "#060b13",
    },
    "light": {
        "bg": "#edf2fa", "panel": "#ffffff", "panel2": "#f5f7fc",
        "elevated": "#e9eef9", "border": "#d7dfeb", "text": "#17243a",
        "muted": "#69778d", "accent": "#626de8", "accent2": "#139f9e",
        "green": "#149b68", "red": "#d94b62", "terminal": "#101722",
        "select": "#dfe5ff", "entry": "#f6f8fc", "shadow": "#dce3ef",
    },
}

APPS = [
    ("▤", "文件", "浏览与管理文件", "files", "系统"),
    (">_", "终端", "ploxOS Shell · Bash", "terminal", "系统"),
    ("✎", "文本编辑", "创建与编辑纯文本", "editor", "效率"),
    ("＋", "计算器", "快速计算", "calculator", "效率"),
    ("◉", "Firefox", "安全浏览互联网", "firefox", "互联网"),
    ("⌁", "网络连接", "管理有线与无线网络", "network", "设置"),
    ("⚙", "系统设置", "外观、网络与电源", "settings", "设置"),
    ("i", "关于 ploxOS", "版本与硬件信息", "about", "系统"),
]


def run_text(args, timeout=5):
    try:
        return subprocess.check_output(args, stderr=subprocess.STDOUT,
                                       text=True, timeout=timeout).strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def format_bytes(value):
    value = float(value)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024


class NovaDesktop:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("ploxOS Desktop")
        self.root.minsize(900, 600)
        self.theme_name = "dark"
        self.c = THEMES[self.theme_name]
        self.page = "home"
        self.current_dir = HOME
        self.terminal_proc = None
        self.terminal_fd = None
        self.terminal_output = None
        self.cpu_previous = None
        self.metric_vars = {}
        self.network_rows = []
        self.nav_buttons = {}
        self.editor_path = None
        self._configure_root()
        self.build_ui()
        self.root.after(100, lambda: self.navigate("home"))
        self.root.after(250, self.update_clock)
        self.root.after(700, self.update_metrics)
        self.root.after(1300, lambda: self.toast("欢迎使用 ploxOS", "Live 桌面已就绪，所有更改仅保留在本次会话中。"))
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.bind("<Control-Key-1>", lambda e: self.navigate("home"))
        self.root.bind("<Control-Key-2>", lambda e: self.navigate("apps"))
        self.root.bind("<Control-Key-3>", lambda e: self.navigate("files"))
        self.root.bind("<Control-Key-4>", lambda e: self.navigate("terminal"))
        self.root.bind("<F1>", lambda e: self.navigate("about"))

    def _configure_root(self):
        self.root.configure(bg=self.c["bg"])
        self.root.geometry(f"{self.root.winfo_screenwidth()}x{self.root.winfo_screenheight()}+0+0")
        self.root.after(80, lambda: self.root.attributes("-fullscreen", True))
        self.root.option_add("*Font", ("Noto Sans CJK SC", 10))
        self.root.option_add("*TCombobox*Listbox.background", self.c["panel2"])
        self.style = ttk.Style(self.root)
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass
        self.apply_ttk_theme()

    def apply_ttk_theme(self):
        c = self.c
        self.style.configure("Treeview", background=c["panel"], fieldbackground=c["panel"],
                             foreground=c["text"], rowheight=32, borderwidth=0,
                             font=("Noto Sans CJK SC", 10))
        self.style.configure("Treeview.Heading", background=c["panel2"], foreground=c["muted"],
                             relief="flat", borderwidth=0, font=("Noto Sans CJK SC", 9, "bold"))
        self.style.map("Treeview", background=[("selected", c["select"])],
                       foreground=[("selected", c["text"])])
        self.style.configure("TCombobox", fieldbackground=c["entry"], background=c["entry"],
                             foreground=c["text"], bordercolor=c["border"], arrowcolor=c["muted"])

    def build_ui(self):
        for child in self.root.winfo_children():
            child.destroy()
        self.root.configure(bg=self.c["bg"])
        self.nav_buttons = {}
        self.topbar = tk.Frame(self.root, bg=self.c["panel"], height=58)
        self.topbar.pack(side="top", fill="x")
        self.topbar.pack_propagate(False)
        brand = tk.Frame(self.topbar, bg=self.c["panel"])
        brand.pack(side="left", padx=20)
        logo = tk.Canvas(brand, width=30, height=30, bg=self.c["panel"], highlightthickness=0)
        logo.pack(side="left", padx=(0, 10))
        logo.create_oval(2, 2, 28, 28, fill=self.c["accent"], outline="")
        logo.create_oval(9, 9, 21, 21, fill=self.c["panel"], outline="")
        logo.create_oval(13, 13, 24, 24, fill=self.c["accent2"], outline="")
        tk.Label(brand, text="NOVA", bg=self.c["panel"], fg=self.c["text"],
                 font=("DejaVu Sans", 13, "bold")).pack(side="left")
        tk.Label(brand, text="OS", bg=self.c["panel"], fg=self.c["accent2"],
                 font=("DejaVu Sans", 13, "bold")).pack(side="left", padx=(2, 0))
        self.clock_var = tk.StringVar(value="--:--")
        self.date_var = tk.StringVar(value="")
        right = tk.Frame(self.topbar, bg=self.c["panel"])
        right.pack(side="right", padx=22)
        tk.Label(right, textvariable=self.clock_var, bg=self.c["panel"], fg=self.c["text"],
                 font=("DejaVu Sans", 12, "bold")).pack(side="right")
        self.top_network = tk.Label(right, text="●  正在连接", bg=self.c["panel"], fg=self.c["muted"],
                                    font=("Noto Sans CJK SC", 9))
        self.top_network.pack(side="right", padx=24)

        self.body = tk.Frame(self.root, bg=self.c["bg"])
        self.body.pack(fill="both", expand=True)
        self.sidebar = tk.Frame(self.body, bg=self.c["panel"], width=78)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar, text="WORKSPACE", bg=self.c["panel"], fg=self.c["muted"],
                 font=("DejaVu Sans", 7, "bold")).pack(pady=(20, 10))
        for page, icon, label in [("home", "⌂", "首页"), ("apps", "▦", "应用"),
                                   ("files", "▤", "文件"), ("terminal", ">_", "终端"),
                                   ("settings", "⚙", "设置")]:
            btn = tk.Button(self.sidebar, text=f"{icon}\n{label}", relief="flat", bd=0,
                            bg=self.c["panel"], fg=self.c["muted"], activebackground=self.c["elevated"],
                            activeforeground=self.c["text"], cursor="hand2", pady=8,
                            font=("Noto Sans CJK SC", 10), command=lambda p=page: self.navigate(p))
            btn.pack(fill="x", padx=8, pady=4)
            self.nav_buttons[page] = btn
        tk.Label(self.sidebar, text="v1", bg=self.c["panel"], fg=self.c["muted"],
                 font=("DejaVu Sans", 9)).pack(side="bottom", pady=18)
        self.content = tk.Frame(self.body, bg=self.c["bg"])
        self.content.pack(side="left", fill="both", expand=True, padx=24, pady=18)
        self.statusbar = tk.Frame(self.root, bg=self.c["panel"], height=26)
        self.statusbar.pack(side="bottom", fill="x")
        self.statusbar.pack_propagate(False)
        tk.Label(self.statusbar, text="●  LIVE SESSION", bg=self.c["panel"], fg=self.c["green"],
                 font=("DejaVu Sans", 8, "bold")).pack(side="left", padx=18)
        tk.Label(self.statusbar, text="ploxOS v1 Aurora   ·   x86_64   ·   Linux",
                 bg=self.c["panel"], fg=self.c["muted"], font=("DejaVu Sans", 8)).pack(side="right", padx=18)

    def navigate(self, page):
        self.page = page
        for name, button in self.nav_buttons.items():
            active = name == page or (page in ("editor", "calculator", "network", "about") and name == "apps")
            button.configure(bg=self.c["elevated"] if active else self.c["panel"],
                             fg=self.c["accent2"] if active else self.c["muted"])
        for child in self.content.winfo_children():
            child.destroy()
        builders = {
            "home": self.page_home, "apps": self.page_apps, "files": self.page_files,
            "terminal": self.page_terminal, "settings": self.page_settings,
            "editor": self.page_editor, "calculator": self.page_calculator,
            "network": self.page_network, "about": self.page_about,
        }
        builders.get(page, self.page_home)()

    def title_block(self, eyebrow, title, subtitle=""):
        frame = tk.Frame(self.content, bg=self.c["bg"])
        frame.pack(fill="x", pady=(0, 14))
        tk.Label(frame, text=eyebrow.upper(), bg=self.c["bg"], fg=self.c["accent2"],
                 font=("DejaVu Sans", 8, "bold")).pack(anchor="w")
        tk.Label(frame, text=title, bg=self.c["bg"], fg=self.c["text"],
                 font=("Noto Sans CJK SC", 24, "bold")).pack(anchor="w", pady=(1, 0))
        if subtitle:
            tk.Label(frame, text=subtitle, bg=self.c["bg"], fg=self.c["muted"],
                     font=("Noto Sans CJK SC", 10)).pack(anchor="w")
        return frame

    def button(self, parent, text, command, primary=False, small=False):
        return tk.Button(parent, text=text, command=command, relief="flat", bd=0,
                         bg=self.c["accent"] if primary else self.c["elevated"],
                         fg="#ffffff" if primary and self.theme_name == "dark" else (self.c["text"] if not primary else "#ffffff"),
                         activebackground=self.c["accent2"], activeforeground=self.c["bg"],
                         cursor="hand2", padx=14 if small else 18, pady=6 if small else 9,
                         font=("Noto Sans CJK SC", 9, "bold" if primary else "normal"))

    def card(self, parent, **pack):
        frame = tk.Frame(parent, bg=self.c["panel"], highlightbackground=self.c["border"],
                         highlightthickness=1, bd=0)
        if pack:
            frame.pack(**pack)
        return frame

    def page_home(self):
        hour = dt.datetime.now().hour
        greeting = "早上好" if hour < 11 else ("下午好" if hour < 18 else "晚上好")
        self.title_block("YOUR NOVA WORKSPACE", f"{greeting}，Nova", "今天想做点什么？你的系统已经准备就绪。")
        hero = tk.Canvas(self.content, height=148, bg=self.c["bg"], highlightthickness=0)
        hero.pack(fill="x", pady=(0, 14))

        def draw_hero(event=None):
            hero.delete("all")
            w = max(hero.winfo_width(), 700)
            h = 148
            start, end = (55, 57, 128), (23, 142, 153)
            for y in range(h):
                t = y / max(h - 1, 1)
                rgb = tuple(int(start[i] * (1 - t) + end[i] * t) for i in range(3))
                hero.create_line(0, y, w, y, fill="#%02x%02x%02x" % rgb)
            for x, y, r, color in [(w - 60, 10, 105, "#557da4"), (w - 185, 128, 72, "#8b93ff"),
                                    (w - 12, 135, 62, "#43d6d2")]:
                hero.create_oval(x-r, y-r, x+r, y+r, fill=color, outline="")
            hero.create_text(26, 24, anchor="nw", text="PLOXOS  /  AURORA", fill="#d8ffff",
                             font=("DejaVu Sans", 8, "bold"))
            hero.create_text(26, 50, anchor="nw", text="简洁之外，潜能无限。", fill="white",
                             font=("Noto Sans CJK SC", 23, "bold"))
            hero.create_text(27, 100, anchor="nw", text="一个真实启动、自由探索的 64 位 Linux 桌面。",
                             fill="#e0f4ff", font=("Noto Sans CJK SC", 10))
            hero.create_rectangle(w - 176, 88, w - 28, 128, fill="#12253d",
                                  outline="#8b93ff", tags="hero_action")
            hero.create_text(w - 102, 108, text="打开应用  →", fill="white",
                             font=("Noto Sans CJK SC", 9, "bold"), tags="hero_action")
            hero.tag_bind("hero_action", "<Button-1>", lambda e: self.navigate("apps"))
        hero.bind("<Configure>", draw_hero)

        stats = tk.Frame(self.content, bg=self.c["bg"])
        stats.pack(fill="x", pady=(0, 14))
        for i in range(3):
            stats.columnconfigure(i, weight=1, uniform="stats")
        for i, (key, title, icon) in enumerate([("cpu", "处理器", "CPU"), ("memory", "内存", "RAM"),
                                               ("disk", "系统存储", "SSD")]):
            card = self.card(stats)
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0 if i == 2 else 6))
            head = tk.Frame(card, bg=self.c["panel"])
            head.pack(fill="x", padx=16, pady=(10, 0))
            tk.Label(head, text=icon, bg=self.c["elevated"], fg=self.c["accent2"], padx=8, pady=4,
                     font=("DejaVu Sans", 8, "bold")).pack(side="left")
            tk.Label(head, text=title, bg=self.c["panel"], fg=self.c["muted"]).pack(side="left", padx=10)
            self.metric_vars[key] = tk.StringVar(value="—")
            tk.Label(card, textvariable=self.metric_vars[key], bg=self.c["panel"], fg=self.c["text"],
                     font=("DejaVu Sans", 18, "bold")).pack(anchor="w", padx=16, pady=(4, 0))
            self.metric_vars[key + "_detail"] = tk.StringVar(value="正在读取…")
            tk.Label(card, textvariable=self.metric_vars[key + "_detail"], bg=self.c["panel"],
                     fg=self.c["muted"], font=("Noto Sans CJK SC", 8)).pack(anchor="w", padx=16, pady=(0, 11))

        lower = tk.Frame(self.content, bg=self.c["bg"])
        lower.pack(fill="both", expand=True)
        lower.columnconfigure(0, weight=3)
        lower.columnconfigure(1, weight=2)
        quick = self.card(lower)
        quick.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        tk.Label(quick, text="快速开始", bg=self.c["panel"], fg=self.c["text"],
                 font=("Noto Sans CJK SC", 12, "bold")).pack(anchor="w", padx=18, pady=(14, 6))
        row = tk.Frame(quick, bg=self.c["panel"])
        row.pack(fill="x", padx=12, pady=(0, 12))
        for icon, label, action in [("▤", "我的文件", "files"), (">_", "打开终端", "terminal"),
                                    ("◉", "浏览网页", "firefox"), ("⚙", "个性化", "settings")]:
            b = tk.Button(row, text=f"{icon}\n{label}", bg=self.c["panel2"], fg=self.c["text"],
                          activebackground=self.c["select"], activeforeground=self.c["text"],
                          relief="flat", bd=0, cursor="hand2", padx=14, pady=10,
                          command=lambda a=action: self.launch(a))
            b.pack(side="left", fill="x", expand=True, padx=5)
        session = self.card(lower)
        session.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        tk.Label(session, text="会话状态", bg=self.c["panel"], fg=self.c["text"],
                 font=("Noto Sans CJK SC", 12, "bold")).pack(anchor="w", padx=18, pady=(14, 8))
        self.metric_vars["uptime"] = tk.StringVar(value="运行时间  —")
        self.metric_vars["kernel"] = tk.StringVar(value=f"内核  {os.uname().release}")
        for var, color in [("uptime", self.c["text"]), ("kernel", self.c["muted"])]:
            tk.Label(session, textvariable=self.metric_vars[var], bg=self.c["panel"], fg=color,
                     anchor="w").pack(fill="x", padx=18, pady=3)
        tk.Label(session, text="●  Live 模式 · 内部磁盘未挂载为可写系统",
                 bg=self.c["panel"], fg=self.c["green"], font=("Noto Sans CJK SC", 8)).pack(anchor="w", padx=18, pady=(5, 12))

    def page_apps(self):
        self.title_block("APP LIBRARY", "应用中心", "搜索并启动应用。快捷键 Ctrl+2 随时回到这里。")
        search_frame = self.card(self.content, fill="x", pady=(0, 14))
        tk.Label(search_frame, text="⌕", bg=self.c["panel"], fg=self.c["accent2"],
                 font=("DejaVu Sans", 17)).pack(side="left", padx=(14, 6), pady=10)
        search_var = tk.StringVar()
        entry = tk.Entry(search_frame, textvariable=search_var, bg=self.c["panel"], fg=self.c["text"],
                         insertbackground=self.c["text"], relief="flat", bd=0,
                         font=("Noto Sans CJK SC", 11))
        entry.pack(side="left", fill="x", expand=True, pady=12, padx=(0, 14))
        entry.focus_set()
        grid = tk.Frame(self.content, bg=self.c["bg"])
        grid.pack(fill="both", expand=True)

        def render(*_):
            for child in grid.winfo_children():
                child.destroy()
            query = search_var.get().lower().strip()
            apps = [a for a in APPS if query in (a[1] + a[2] + a[4]).lower()]
            for col in range(4):
                grid.columnconfigure(col, weight=1, uniform="appgrid")
            for i, (icon, name, desc, action, category) in enumerate(apps):
                card = self.card(grid)
                card.grid(row=i // 4, column=i % 4, sticky="nsew", padx=6, pady=6)
                inner = tk.Frame(card, bg=self.c["panel"])
                inner.pack(fill="both", expand=True, padx=16, pady=14)
                tk.Label(inner, text=icon, bg=self.c["elevated"], fg=self.c["accent2"], width=4, height=2,
                         font=("Noto Sans CJK SC", 15, "bold")).pack(anchor="w")
                tk.Label(inner, text=name, bg=self.c["panel"], fg=self.c["text"],
                         font=("Noto Sans CJK SC", 12, "bold")).pack(anchor="w", pady=(10, 2))
                tk.Label(inner, text=desc, bg=self.c["panel"], fg=self.c["muted"],
                         font=("Noto Sans CJK SC", 8)).pack(anchor="w")
                tk.Label(inner, text=f"{category}   →", bg=self.c["panel"], fg=self.c["accent"],
                         font=("Noto Sans CJK SC", 8, "bold")).pack(anchor="w", pady=(9, 0))
                for widget in (card, inner) + tuple(inner.winfo_children()):
                    widget.bind("<Button-1>", lambda e, a=action: self.launch(a))
                    widget.configure(cursor="hand2")
            if not apps:
                tk.Label(grid, text="没有匹配的应用", bg=self.c["bg"], fg=self.c["muted"],
                         font=("Noto Sans CJK SC", 14)).pack(expand=True)
        search_var.trace_add("write", render)
        render()

    def page_files(self):
        self.title_block("FILE MANAGER", "文件", "管理 Live 会话和已连接存储设备中的文件。")
        toolbar = tk.Frame(self.content, bg=self.c["bg"])
        toolbar.pack(fill="x", pady=(0, 10))
        self.button(toolbar, "← 上级", self.files_up, small=True).pack(side="left", padx=(0, 6))
        self.button(toolbar, "⌂ 主目录", lambda: self.files_go(HOME), small=True).pack(side="left", padx=6)
        self.button(toolbar, "＋ 新建文件夹", self.files_mkdir, small=True).pack(side="left", padx=6)
        self.button(toolbar, "刷新", self.files_refresh, small=True).pack(side="left", padx=6)
        self.button(toolbar, "删除", self.files_delete, small=True).pack(side="right", padx=6)
        path_bar = self.card(self.content, fill="x", pady=(0, 10))
        self.file_path_var = tk.StringVar(value=str(self.current_dir))
        path_entry = tk.Entry(path_bar, textvariable=self.file_path_var, bg=self.c["panel"], fg=self.c["text"],
                              insertbackground=self.c["text"], relief="flat", bd=8)
        path_entry.pack(fill="x", padx=8, pady=4)
        path_entry.bind("<Return>", lambda e: self.files_go(Path(self.file_path_var.get()).expanduser()))
        tree_frame = self.card(self.content, fill="both", expand=True)
        columns = ("size", "modified", "kind")
        self.file_tree = ttk.Treeview(tree_frame, columns=columns, show="tree headings", selectmode="browse")
        self.file_tree.heading("#0", text="  名称")
        self.file_tree.heading("size", text="大小")
        self.file_tree.heading("modified", text="修改时间")
        self.file_tree.heading("kind", text="类型")
        self.file_tree.column("#0", width=390, minwidth=180)
        self.file_tree.column("size", width=100, anchor="e")
        self.file_tree.column("modified", width=150, anchor="center")
        self.file_tree.column("kind", width=100, anchor="center")
        scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.file_tree.yview)
        self.file_tree.configure(yscrollcommand=scroll.set)
        self.file_tree.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=6)
        scroll.pack(side="right", fill="y", pady=6)
        self.file_tree.bind("<Double-1>", self.files_open_selected)
        self.files_refresh()

    def files_go(self, path):
        try:
            path = path.resolve()
            if not path.is_dir():
                raise NotADirectoryError(str(path))
            self.current_dir = path
            self.files_refresh()
        except OSError as exc:
            self.toast("无法打开目录", str(exc), error=True)

    def files_up(self):
        self.files_go(self.current_dir.parent)

    def files_refresh(self):
        if not hasattr(self, "file_tree") or not self.file_tree.winfo_exists():
            return
        self.file_path_var.set(str(self.current_dir))
        self.file_tree.delete(*self.file_tree.get_children())
        try:
            entries = sorted(self.current_dir.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
            for path in entries:
                try:
                    stat = path.stat()
                    is_dir = path.is_dir()
                    size = "—" if is_dir else format_bytes(stat.st_size)
                    modified = dt.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
                    kind = "文件夹" if is_dir else (path.suffix[1:].upper() + " 文件" if path.suffix else "文件")
                    icon = "▸  " if is_dir else "·  "
                    self.file_tree.insert("", "end", iid=str(path), text=icon + path.name,
                                          values=(size, modified, kind))
                except OSError:
                    continue
        except OSError as exc:
            self.toast("读取目录失败", str(exc), error=True)

    def files_selected_path(self):
        selection = self.file_tree.selection()
        return Path(selection[0]) if selection else None

    def files_open_selected(self, _event=None):
        path = self.files_selected_path()
        if not path:
            return
        if path.is_dir():
            self.files_go(path)
        else:
            self.navigate("editor")
            self.editor_open_path(path)

    def files_mkdir(self):
        name = simpledialog.askstring("新建文件夹", "文件夹名称：", parent=self.root)
        if not name:
            return
        try:
            (self.current_dir / name).mkdir()
            self.files_refresh()
        except OSError as exc:
            self.toast("创建失败", str(exc), error=True)

    def files_delete(self):
        path = self.files_selected_path()
        if not path:
            self.toast("未选择项目", "请先在列表中选择一个文件或文件夹。")
            return
        if not messagebox.askyesno("确认删除", f"确定永久删除？\n\n{path}", parent=self.root):
            return
        try:
            shutil.rmtree(path) if path.is_dir() else path.unlink()
            self.files_refresh()
        except OSError as exc:
            self.toast("删除失败", str(exc), error=True)

    def page_terminal(self):
        self.title_block("NOVA SHELL", "终端", "真实 Bash 会话 · 输入 help 查看 Bash 帮助，exit 结束 shell。")
        toolbar = tk.Frame(self.content, bg=self.c["bg"])
        toolbar.pack(fill="x", pady=(0, 8))
        self.button(toolbar, "清屏", self.terminal_clear, small=True).pack(side="left")
        self.button(toolbar, "Ctrl+C", lambda: self.terminal_write("\x03"), small=True).pack(side="left", padx=6)
        self.button(toolbar, "系统信息", lambda: self.terminal_command("uname -a && cat /etc/novaos-release"), small=True).pack(side="left", padx=6)
        terminal_card = self.card(self.content, fill="both", expand=True)
        self.terminal_output = tk.Text(terminal_card, bg=self.c["terminal"], fg="#d9e8f6",
                                       insertbackground=self.c["accent2"], relief="flat", bd=0,
                                       font=("DejaVu Sans Mono", 10), wrap="word", state="disabled",
                                       padx=14, pady=12, spacing1=2, spacing3=2)
        self.terminal_output.pack(fill="both", expand=True)
        self.terminal_output.tag_configure("input", foreground=self.c["accent2"])
        input_bar = tk.Frame(self.content, bg=self.c["panel"], height=42)
        input_bar.pack(fill="x", pady=(8, 0))
        tk.Label(input_bar, text="nova@aurora", bg=self.c["panel"], fg=self.c["accent2"],
                 font=("DejaVu Sans Mono", 10, "bold")).pack(side="left", padx=(14, 8))
        self.terminal_input = tk.Entry(input_bar, bg=self.c["panel"], fg=self.c["text"],
                                       insertbackground=self.c["text"], relief="flat", bd=6,
                                       font=("DejaVu Sans Mono", 10))
        self.terminal_input.pack(side="left", fill="x", expand=True, padx=(0, 12), pady=4)
        self.terminal_input.bind("<Return>", self.terminal_submit)
        self.terminal_input.focus_set()
        if self.terminal_proc is None or self.terminal_proc.poll() is not None:
            self.start_terminal()
        self.poll_terminal()

    def start_terminal(self):
        import fcntl
        import termios

        master, slave = pty.openpty()
        env = os.environ.copy()
        env.update({"TERM": "xterm-256color", "PS1": r"\[\e[38;5;117m\]nova@aurora\[\e[0m\]:\[\e[38;5;189m\]\w\[\e[0m\]$ "})

        def configure_child_terminal():
            os.setsid()
            fcntl.ioctl(0, termios.TIOCSCTTY, 0)

        self.terminal_proc = subprocess.Popen(["/bin/bash", "--noprofile", "--norc", "-i"],
                                              stdin=slave, stdout=slave, stderr=slave,
                                              preexec_fn=configure_child_terminal, env=env)
        os.close(slave)
        self.terminal_fd = master
        self.terminal_write("stty -echo\n")

    def terminal_write(self, text):
        if self.terminal_fd is not None:
            try:
                os.write(self.terminal_fd, text.encode())
            except OSError:
                pass

    def terminal_command(self, command):
        self.terminal_write(command + "\n")

    def terminal_submit(self, _event=None):
        command = self.terminal_input.get()
        self.terminal_input.delete(0, "end")
        self.terminal_write(command + "\n")
        return "break"

    def terminal_clear(self):
        if self.terminal_output and self.terminal_output.winfo_exists():
            self.terminal_output.configure(state="normal")
            self.terminal_output.delete("1.0", "end")
            self.terminal_output.configure(state="disabled")
        self.terminal_write("clear\n")

    def poll_terminal(self):
        if self.page != "terminal" or not self.terminal_output or not self.terminal_output.winfo_exists():
            return
        if self.terminal_fd is not None:
            chunks = []
            try:
                while select.select([self.terminal_fd], [], [], 0)[0]:
                    data = os.read(self.terminal_fd, 65536)
                    if not data:
                        break
                    chunks.append(data)
                    if sum(map(len, chunks)) > 262144:
                        break
            except (BlockingIOError, OSError):
                pass
            if chunks:
                text = b"".join(chunks).decode("utf-8", errors="replace")
                text = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", text).replace("\r\n", "\n").replace("\r", "\n")
                self.terminal_output.configure(state="normal")
                self.terminal_output.insert("end", text)
                self.terminal_output.see("end")
                self.terminal_output.configure(state="disabled")
        self.root.after(60, self.poll_terminal)

    def page_editor(self):
        self.title_block("PLAIN TEXT EDITOR", "文本编辑", "轻量、专注，并支持直接打开文件管理器中的文本文件。")
        toolbar = tk.Frame(self.content, bg=self.c["bg"])
        toolbar.pack(fill="x", pady=(0, 10))
        self.button(toolbar, "＋ 新建", self.editor_new, small=True).pack(side="left")
        self.button(toolbar, "打开", self.editor_open_dialog, small=True).pack(side="left", padx=6)
        self.button(toolbar, "保存", self.editor_save, primary=True, small=True).pack(side="left", padx=6)
        self.button(toolbar, "另存为", self.editor_save_as, small=True).pack(side="left", padx=6)
        self.editor_status = tk.StringVar(value="未命名")
        tk.Label(toolbar, textvariable=self.editor_status, bg=self.c["bg"], fg=self.c["muted"]).pack(side="right")
        card = self.card(self.content, fill="both", expand=True)
        self.editor_text = tk.Text(card, bg=self.c["panel"], fg=self.c["text"], insertbackground=self.c["accent2"],
                                   selectbackground=self.c["select"], relief="flat", bd=0, undo=True,
                                   wrap="word", padx=18, pady=16, font=("Noto Sans CJK SC", 11))
        self.editor_text.pack(fill="both", expand=True)
        self.editor_text.focus_set()

    def editor_new(self):
        self.editor_text.delete("1.0", "end")
        self.editor_path = None
        self.editor_status.set("未命名")

    def editor_open_dialog(self):
        name = filedialog.askopenfilename(parent=self.root, initialdir=str(HOME))
        if name:
            self.editor_open_path(Path(name))

    def editor_open_path(self, path):
        try:
            if not hasattr(self, "editor_text") or not self.editor_text.winfo_exists():
                self.navigate("editor")
            text = path.read_text(encoding="utf-8")
            self.editor_text.delete("1.0", "end")
            self.editor_text.insert("1.0", text)
            self.editor_path = path
            self.editor_status.set(str(path))
        except (OSError, UnicodeError) as exc:
            self.toast("无法打开文件", str(exc), error=True)

    def editor_save(self):
        if not self.editor_path:
            self.editor_save_as()
            return
        try:
            self.editor_path.write_text(self.editor_text.get("1.0", "end-1c"), encoding="utf-8")
            self.editor_status.set(f"已保存 · {self.editor_path}")
            self.toast("保存成功", str(self.editor_path))
        except OSError as exc:
            self.toast("保存失败", str(exc), error=True)

    def editor_save_as(self):
        name = filedialog.asksaveasfilename(parent=self.root, initialdir=str(HOME), defaultextension=".txt")
        if name:
            self.editor_path = Path(name)
            self.editor_save()

    def page_calculator(self):
        self.title_block("CALCULATOR", "计算器", "支持括号、小数与四则运算。")
        card = self.card(self.content)
        card.pack(expand=True)
        display_var = tk.StringVar(value="0")
        display = tk.Label(card, textvariable=display_var, bg=self.c["panel"], fg=self.c["text"],
                           anchor="e", width=22, pady=20, font=("DejaVu Sans", 27, "bold"))
        display.pack(fill="x", padx=18)
        grid = tk.Frame(card, bg=self.c["panel"])
        grid.pack(padx=14, pady=(0, 14))
        keys = [["C", "(", ")", "÷"], ["7", "8", "9", "×"], ["4", "5", "6", "−"],
                ["1", "2", "3", "+"], ["0", ".", "⌫", "="]]

        def press(key):
            value = display_var.get()
            if key == "C":
                display_var.set("0")
            elif key == "⌫":
                display_var.set(value[:-1] or "0")
            elif key == "=":
                expression = value.replace("÷", "/").replace("×", "*").replace("−", "-")
                if not re.fullmatch(r"[0-9+\-*/(). ]+", expression):
                    display_var.set("表达式无效")
                    return
                try:
                    result = eval(expression, {"__builtins__": {}}, {})
                    display_var.set(str(round(result, 10)) if isinstance(result, float) else str(result))
                except (ArithmeticError, SyntaxError, ValueError):
                    display_var.set("表达式无效")
            else:
                display_var.set(key if value in ("0", "表达式无效") else value + key)

        for row, keys_row in enumerate(keys):
            for col, key in enumerate(keys_row):
                b = tk.Button(grid, text=key, width=6, height=2, relief="flat", bd=0,
                              bg=self.c["accent"] if key == "=" else self.c["panel2"],
                              fg="#ffffff" if key == "=" else self.c["text"],
                              activebackground=self.c["select"], activeforeground=self.c["text"],
                              font=("DejaVu Sans", 13, "bold" if key in ("=", "C") else "normal"),
                              command=lambda k=key: press(k))
                b.grid(row=row, column=col, padx=4, pady=4)

    def page_settings(self):
        self.title_block("PREFERENCES", "设置", "个性化桌面并查看当前会话。")
        grid = tk.Frame(self.content, bg=self.c["bg"])
        grid.pack(fill="both", expand=True)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        appearance = self.card(grid)
        appearance.grid(row=0, column=0, sticky="nsew", padx=(0, 7), pady=(0, 14))
        tk.Label(appearance, text="外观", bg=self.c["panel"], fg=self.c["text"],
                 font=("Noto Sans CJK SC", 13, "bold")).pack(anchor="w", padx=20, pady=(18, 4))
        tk.Label(appearance, text="选择深色或浅色界面。切换后立即重建桌面。",
                 bg=self.c["panel"], fg=self.c["muted"]).pack(anchor="w", padx=20)
        row = tk.Frame(appearance, bg=self.c["panel"])
        row.pack(anchor="w", padx=20, pady=18)
        self.button(row, "深色 Aurora", lambda: self.set_theme("dark"), primary=self.theme_name == "dark").pack(side="left", padx=(0, 8))
        self.button(row, "浅色 Daylight", lambda: self.set_theme("light"), primary=self.theme_name == "light").pack(side="left")
        network = self.card(grid)
        network.grid(row=0, column=1, sticky="nsew", padx=(7, 0), pady=(0, 14))
        tk.Label(network, text="网络", bg=self.c["panel"], fg=self.c["text"],
                 font=("Noto Sans CJK SC", 13, "bold")).pack(anchor="w", padx=20, pady=(18, 4))
        self.settings_network = tk.StringVar(value=self.network_summary())
        tk.Label(network, textvariable=self.settings_network, bg=self.c["panel"], fg=self.c["muted"],
                 justify="left", anchor="w").pack(fill="x", padx=20)
        self.button(network, "管理网络连接", lambda: self.navigate("network"), small=True).pack(anchor="w", padx=20, pady=18)
        session = self.card(grid)
        session.grid(row=1, column=0, sticky="nsew", padx=(0, 7))
        tk.Label(session, text="系统", bg=self.c["panel"], fg=self.c["text"],
                 font=("Noto Sans CJK SC", 13, "bold")).pack(anchor="w", padx=20, pady=(18, 6))
        tk.Label(session, text=f"ploxOS {VERSION} ({CODENAME})\n架构：{os.uname().machine}\n内核：{os.uname().release}",
                 bg=self.c["panel"], fg=self.c["muted"], justify="left").pack(anchor="w", padx=20)
        self.button(session, "关于本机", lambda: self.navigate("about"), small=True).pack(anchor="w", padx=20, pady=16)
        power = self.card(grid)
        power.grid(row=1, column=1, sticky="nsew", padx=(7, 0))
        tk.Label(power, text="电源", bg=self.c["panel"], fg=self.c["text"],
                 font=("Noto Sans CJK SC", 13, "bold")).pack(anchor="w", padx=20, pady=(18, 6))
        tk.Label(power, text="Live 会话中的文件不会自动保存到 ISO。", bg=self.c["panel"], fg=self.c["muted"]).pack(anchor="w", padx=20)
        row = tk.Frame(power, bg=self.c["panel"])
        row.pack(anchor="w", padx=20, pady=16)
        self.button(row, "重新启动", lambda: self.power("reboot"), small=True).pack(side="left", padx=(0, 8))
        self.button(row, "关机", lambda: self.power("poweroff"), small=True).pack(side="left")

    def page_network(self):
        self.title_block("CONNECTIVITY", "网络连接", "扫描并连接 Wi-Fi；有线网络通常会自动连接。")
        top = self.card(self.content, fill="x", pady=(0, 12))
        self.network_status_var = tk.StringVar(value=self.network_summary())
        tk.Label(top, textvariable=self.network_status_var, bg=self.c["panel"], fg=self.c["text"],
                 anchor="w", justify="left").pack(side="left", fill="x", expand=True, padx=16, pady=14)
        self.button(top, "扫描 Wi-Fi", self.refresh_networks, primary=True, small=True).pack(side="right", padx=14)
        body = tk.Frame(self.content, bg=self.c["bg"])
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        list_card = self.card(body)
        list_card.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        self.network_list = tk.Listbox(list_card, bg=self.c["panel"], fg=self.c["text"],
                                       selectbackground=self.c["select"], selectforeground=self.c["text"],
                                       relief="flat", bd=0, highlightthickness=0, activestyle="none",
                                       font=("Noto Sans CJK SC", 10))
        self.network_list.pack(fill="both", expand=True, padx=12, pady=12)
        connect = self.card(body)
        connect.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        tk.Label(connect, text="连接到 Wi-Fi", bg=self.c["panel"], fg=self.c["text"],
                 font=("Noto Sans CJK SC", 13, "bold")).pack(anchor="w", padx=18, pady=(18, 10))
        tk.Label(connect, text="网络名称 (SSID)", bg=self.c["panel"], fg=self.c["muted"]).pack(anchor="w", padx=18)
        self.ssid_var = tk.StringVar()
        tk.Entry(connect, textvariable=self.ssid_var, bg=self.c["entry"], fg=self.c["text"],
                 insertbackground=self.c["text"], relief="flat", bd=8).pack(fill="x", padx=18, pady=(4, 10))
        tk.Label(connect, text="密码（开放网络可留空）", bg=self.c["panel"], fg=self.c["muted"]).pack(anchor="w", padx=18)
        self.wifi_password = tk.Entry(connect, show="•", bg=self.c["entry"], fg=self.c["text"],
                                      insertbackground=self.c["text"], relief="flat", bd=8)
        self.wifi_password.pack(fill="x", padx=18, pady=(4, 12))
        self.button(connect, "连接", self.connect_wifi, primary=True).pack(anchor="w", padx=18)
        self.button(connect, "高级连接编辑器", lambda: self.external(["nm-connection-editor"]), small=True).pack(anchor="w", padx=18, pady=12)
        self.network_list.bind("<<ListboxSelect>>", self.network_selected)
        self.refresh_networks()

    def network_summary(self):
        output = run_text(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device", "status"])
        lines = []
        for line in output.splitlines():
            parts = line.split(":")
            if len(parts) >= 4 and parts[0] != "lo":
                state = "已连接" if parts[2] == "connected" else parts[2]
                lines.append(f"{parts[0]} · {parts[1]} · {state}" + (f" · {parts[3]}" if parts[3] else ""))
        return "\n".join(lines) if lines else "NetworkManager 正在初始化…"

    def refresh_networks(self):
        if hasattr(self, "network_status_var"):
            self.network_status_var.set("正在扫描附近网络…")
        def worker():
            output = run_text(["nmcli", "-t", "-f", "SSID,SIGNAL,SECURITY", "device", "wifi", "list"], timeout=15)
            rows = []
            for line in output.splitlines():
                parts = line.split(":")
                if len(parts) >= 3 and parts[0]:
                    rows.append((parts[0], parts[1], parts[2]))
            def done():
                self.network_rows = rows
                if hasattr(self, "network_list") and self.network_list.winfo_exists():
                    self.network_list.delete(0, "end")
                    for ssid, signal_value, security in rows:
                        self.network_list.insert("end", f"  {ssid:<30}  {signal_value:>3}%   {security or '开放'}")
                if hasattr(self, "network_status_var"):
                    self.network_status_var.set(self.network_summary() + f"\n发现 {len(rows)} 个 Wi-Fi 网络")
            self.root.after(0, done)
        threading.Thread(target=worker, daemon=True).start()

    def network_selected(self, _event=None):
        selection = self.network_list.curselection()
        if selection and selection[0] < len(self.network_rows):
            self.ssid_var.set(self.network_rows[selection[0]][0])

    def connect_wifi(self):
        ssid = self.ssid_var.get().strip()
        if not ssid:
            self.toast("缺少网络名称", "请选择一个网络或输入 SSID。", error=True)
            return
        password = self.wifi_password.get()
        self.toast("正在连接", f"正在连接 {ssid}…")
        def worker():
            cmd = ["nmcli", "device", "wifi", "connect", ssid]
            if password:
                cmd += ["password", password]
            output = run_text(cmd, timeout=35)
            self.root.after(0, lambda: (self.toast("网络连接", output or "连接命令已完成"),
                                        self.network_status_var.set(self.network_summary())))
        threading.Thread(target=worker, daemon=True).start()

    def page_about(self):
        self.title_block("ABOUT THIS SYSTEM", "关于 ploxOS", "真实 Linux 系统，现代桌面体验。")
        hero = self.card(self.content, fill="x", pady=(0, 12))
        tk.Label(hero, text="N", bg=self.c["accent"], fg="white", width=3, height=2,
                 font=("DejaVu Sans", 24, "bold")).pack(side="left", padx=22, pady=20)
        tk.Label(hero, text=f"ploxOS {VERSION}\n{CODENAME} · Live Desktop · x86_64",
                 bg=self.c["panel"], fg=self.c["text"], justify="left",
                 font=("Noto Sans CJK SC", 13, "bold")).pack(side="left", pady=18)
        info = self.card(self.content, fill="both", expand=True)
        mem = self.memory_info()
        rows = [("设备名", socket.gethostname()), ("内核", os.uname().release),
                ("系统架构", os.uname().machine), ("处理器线程", str(os.cpu_count())),
                ("物理内存", format_bytes(mem[0])), ("Python", os.sys.version.split()[0]),
                ("桌面", "ploxOS Shell / Openbox / X11"), ("基础系统", "Debian GNU/Linux 12 (Bookworm)"),
                ("当前用户", os.environ.get("USER", "nova")), ("运行模式", "Live · ISO Hybrid · BIOS / UEFI")]
        for i, (name, value) in enumerate(rows):
            row = tk.Frame(info, bg=self.c["panel"])
            row.pack(fill="x", padx=18, pady=5)
            tk.Label(row, text=name, bg=self.c["panel"], fg=self.c["muted"], width=18, anchor="w").pack(side="left")
            tk.Label(row, text=value, bg=self.c["panel"], fg=self.c["text"], anchor="w").pack(side="left")

    def set_theme(self, name):
        if name == self.theme_name:
            return
        self.theme_name = name
        self.c = THEMES[name]
        self.apply_ttk_theme()
        self.build_ui()
        self.navigate("settings")

    def launch(self, action):
        if action in ("files", "terminal", "editor", "calculator", "network", "settings", "about"):
            self.navigate(action)
        elif action == "firefox":
            self.external(["firefox-esr"])
        elif action == "home":
            self.navigate("home")

    def external(self, command):
        try:
            subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
            self.toast("应用已启动", command[0])
        except OSError as exc:
            self.toast("无法启动应用", str(exc), error=True)

    def power(self, action):
        label = "重新启动" if action == "reboot" else "关闭电脑"
        if messagebox.askyesno(label, f"确定要{label}吗？\n未保存的 Live 会话数据将丢失。", parent=self.root):
            subprocess.Popen(["sudo", "-n", "systemctl", action])

    def update_clock(self):
        now = dt.datetime.now()
        self.clock_var.set(now.strftime("%H:%M"))
        self.date_var.set(now.strftime("%Y-%m-%d"))
        if int(now.strftime("%S")) % 15 == 0:
            summary = self.network_summary()
            connected = "已连接" in summary
            self.top_network.configure(text="●  网络已连接" if connected else "○  等待网络",
                                       fg=self.c["green"] if connected else self.c["muted"])
        self.root.after(1000, self.update_clock)

    def memory_info(self):
        values = {}
        try:
            for line in Path("/proc/meminfo").read_text().splitlines():
                key, value = line.split(":", 1)
                values[key] = int(value.strip().split()[0]) * 1024
        except (OSError, ValueError):
            return 0, 0, 0
        total = values.get("MemTotal", 0)
        available = values.get("MemAvailable", 0)
        return total, total - available, available

    def cpu_info(self):
        try:
            fields = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:]))
            idle = fields[3] + fields[4]
            total = sum(fields)
            if self.cpu_previous:
                old_idle, old_total = self.cpu_previous
                delta_total, delta_idle = total - old_total, idle - old_idle
                usage = 0 if delta_total <= 0 else 100 * (1 - delta_idle / delta_total)
            else:
                usage = 0
            self.cpu_previous = (idle, total)
            return max(0, min(100, usage))
        except (OSError, ValueError):
            return 0

    def update_metrics(self):
        cpu = self.cpu_info()
        mem_total, mem_used, _ = self.memory_info()
        mem_pct = 100 * mem_used / mem_total if mem_total else 0
        try:
            disk = shutil.disk_usage("/")
            disk_pct = 100 * disk.used / disk.total
            disk_detail = f"{format_bytes(disk.free)} 可用 / {format_bytes(disk.total)}"
        except OSError:
            disk_pct, disk_detail = 0, "不可用"
        try:
            uptime_s = float(Path("/proc/uptime").read_text().split()[0])
            hours, minutes = int(uptime_s // 3600), int((uptime_s % 3600) // 60)
            uptime = f"运行时间  {hours} 小时 {minutes} 分钟"
        except OSError:
            uptime = "运行时间  —"
        values = {"cpu": f"{cpu:.0f}%", "cpu_detail": f"{os.cpu_count()} 个逻辑处理器",
                  "memory": f"{mem_pct:.0f}%", "memory_detail": f"{format_bytes(mem_used)} / {format_bytes(mem_total)}",
                  "disk": f"{disk_pct:.0f}%", "disk_detail": disk_detail, "uptime": uptime,
                  "kernel": f"内核  {os.uname().release}"}
        for key, value in values.items():
            if key in self.metric_vars:
                self.metric_vars[key].set(value)
        self.root.after(2000, self.update_metrics)

    def toast(self, title, message, error=False):
        toast = tk.Toplevel(self.root)
        toast.overrideredirect(True)
        toast.attributes("-topmost", True)
        toast.configure(bg=self.c["panel"], highlightbackground=self.c["red"] if error else self.c["accent2"],
                        highlightthickness=1)
        width, height = 360, 88
        x = self.root.winfo_screenwidth() - width - 22
        y = 72
        toast.geometry(f"{width}x{height}+{x}+{y}")
        tk.Label(toast, text="!" if error else "●", bg=self.c["panel"],
                 fg=self.c["red"] if error else self.c["accent2"], font=("DejaVu Sans", 14, "bold")).pack(side="left", padx=(16, 4))
        body = tk.Frame(toast, bg=self.c["panel"])
        body.pack(side="left", fill="both", expand=True, pady=12)
        tk.Label(body, text=title, bg=self.c["panel"], fg=self.c["text"], anchor="w",
                 font=("Noto Sans CJK SC", 10, "bold")).pack(fill="x")
        tk.Label(body, text=message, bg=self.c["panel"], fg=self.c["muted"], anchor="w",
                 wraplength=300, justify="left", font=("Noto Sans CJK SC", 8)).pack(fill="x", pady=(3, 0))
        toast.after(3800, toast.destroy)

    def close(self):
        if self.terminal_proc and self.terminal_proc.poll() is None:
            try:
                os.killpg(self.terminal_proc.pid, signal.SIGHUP)
            except OSError:
                pass
        if self.terminal_fd is not None:
            try:
                os.close(self.terminal_fd)
            except OSError:
                pass
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    NovaDesktop().run()
