#!/usr/bin/env python3
"""ploxOS 工程语言 PloxIR v2（自然语言 → 机器可执行计划 → 统一五阶段流程）。

设计目标：
- 所有自然语言电脑任务先翻译为受限的工程语言（JSON IR），再进入统一的
  1) 语言→工程语言  2) 判定步骤  3) 选取命令并分步执行  4) 分步检查/收尾  5) 总结；
- 运行时对 IR 做严格校验、默认值补全和确定性展开；
- 规则编译器覆盖日常/自动化/复合任务，模型输出作为未知任务的补充，二者共用同一协议；
- PloxIR v2 兼容 v1 校验（v1 输入会被规范化为 v2 输出）。

IR 格式：
{"ir":"plox.ir.v2","tasks":[{"title":"...","op":"files.organize_desktop","args":{...}}]}
"""
from __future__ import annotations
import json
import os
import re

IR_VERSION = "plox.ir.v2"

# 每个 op 的参数定义：name -> (type, default)；path 类字段自动规范为绝对路径
OPS = {
    "files.organize_desktop": {
        "title": "整理桌面文件并清理临时文件",
        "args": {
            "root": ("path", "/home/user/Desktop"),
            "report_path": ("path", "/home/user/Desktop/整理结果.txt"),
            "cleanup_temp": ("bool", True),
        },
    },
    "wallpaper.create_set": {
        "title": "生成柔和代码背景图并预览",
        "args": {
            "dir": ("path", "/home/user/Desktop/壁纸"),
            "count": ("int", 3),
            "query": ("str", "柔和代码背景"),
        },
    },
    "browser.tidy_tabs": {
        "title": "清理浏览器标签页并保存有用链接清单",
        "args": {
            "duplicates": ("bool", True),
            "unused_days": ("int", 7),
            "links_out": ("path", "/home/user/Desktop/浏览器链接清单.txt"),
        },
    },
    "browser.search_summary": {
        "title": "搜索 B 站并保存前几个视频标题与简介摘要",
        "args": {
            "query": ("str", ""),
            "path": ("path", "/home/user/Desktop/b站摘要.txt"),
            "count": ("int", 3),
            "service": ("str", "bilibili"),
        },
    },
    "editor.write_status": {
        "title": "记录当前时间与剩余内存并保存",
        "args": {"path": ("path", "/home/user/Desktop/status.txt")},
    },
    "files.rename_sequence": {
        "title": "按修改时间把图片连续重命名",
        "args": {
            "path": ("path", "/home/user/Pictures"),
            "ext": ("str", ".png"),
            "prefix": ("str", "img_"),
            "start": ("int", 1),
            "digits": ("int", 3),
            "order": ("str", "mtime_asc"),
        },
    },
    "music.shuffle_volume": {
        "title": "音乐随机播放并调整音量",
        "args": {"volume": ("int", 35)},
    },
    "terminal.system_report": {
        "title": "生成系统状态报告并在完成后通知",
        "args": {
            "path": ("path", "/home/user/Desktop/system-report.txt"),
            "notify": ("bool", True),
        },
    },
    "editor.create_card_html": {
        "title": "新建卡片样式 HTML 并用浏览器预览",
        "args": {"path": ("path", "/home/user/Desktop/card.html")},
    },
    "files.find_large": {
        "title": "查找大文件并输出清单",
        "args": {
            "path": ("str", ""),
            "paths": ("list", []),
            "min_mb": ("float", 10.0),
            "out": ("path", "/home/user/Desktop/large-files.txt"),
        },
    },
    "screenshot.capture": {
        "title": "截取当前屏幕并保存到截图文件夹",
        "args": {
            "dir": ("path", "/home/user/Desktop/screenshot"),
            "prefix": ("str", "Screenshot"),
        },
    },
    "settings.set_theme": {
        "title": "切换系统主题",
        "args": {"theme": ("str", "dark")},
    },
    "settings.set_pref": {
        "title": "修改单个系统设置项",
        "args": {"key": ("str", ""), "value": ("any", "")},
    },
    "settings.set_prefs": {
        "title": "批量修改系统设置项",
        "args": {"prefs": ("dict", {})},
    },
    "calc.evaluate": {
        "title": "在计算器中计算表达式",
        "args": {"expression": ("str", "")},
    },
    "editor.write_text": {
        "title": "在文本编辑器中写入文章并保存",
        "args": {"path": ("path", "/home/user/Desktop/article.txt"), "text": ("str", ""), "min_chars": ("int", 0),
                 "keywords": ("any", [])},
    },
    "files.mkdir": {
        "title": "新建文件夹",
        "args": {"path": ("path", "/home/user/Desktop/新建文件夹")},
    },
    "files.write_text": {
        "title": "新建文本文件并写入内容",
        "args": {"path": ("path", "/home/user/Desktop/新建文本.txt"), "content": ("str", "")},
    },
    "files.rename": {
        "title": "重命名单个文件",
        "args": {"path": ("path", "/home/user/Desktop/未命名.txt"), "name": ("str", "")},
    },
    "files.delete": {
        "title": "删除指定文件或文件夹",
        "args": {"path": ("path", "")},
    },
    "music.set_volume": {
        "title": "设置音乐播放器音量",
        "args": {"volume": ("int", 35)},
    },
    "music.control": {
        "title": "控制音乐播放（暂停/继续/上一首/下一首）",
        "args": {"action": ("str", "pause")},
    },
    "app.call": {
        "title": "调用内置应用语义动作",
        "args": {
            "app": ("str", ""),
            "command": ("str", ""),
            "args": ("dict", {}),
        },
    },
    "app.open": {
        "title": "打开内置应用",
        "args": {"app": ("str", "")},
    },
    "notify": {
        "title": "发送系统通知",
        "args": {
            "title": ("str", "ploxOS 通知"),
            "text": ("str", ""),
            "tone": ("str", "ok"),
        },
    },
    "adaptive.run": {
        "title": "自适应执行未命中模板的任务",
        "args": {"goal": ("str", "")},
    },
}

APP_ALIASES = {
    "设置": "settings", "设置中心": "settings", "系统设置": "settings",
    "计算器": "calc", "浏览器": "browser", "轻量浏览器": "browser",
    "文件": "files", "文件管理": "files", "文件管理器": "files", "资源管理器": "files",
    "文本编辑": "editor", "文本编辑器": "editor", "编辑器": "editor", "记事本": "editor",
    "终端": "terminal", "命令终端": "terminal",
    "音乐": "music", "音乐播放器": "music", "视频": "video", "视频播放器": "video",
    "截图": "screenshot", "截图工具": "screenshot",
    "图片": "image", "图片查看器": "image",
    "应用市场": "market", "应用中心": "apps",
    "关于": "about", "磁盘管理": "devices", "磁盘": "devices",
    "打印": "printer", "打印机": "printer", "开发者": "devtools", "系统保护": "guard",
    "默认应用": "defaults", "网络": "net", "网络连接": "net", "兼容层": "compat",
    "保密箱": "vault", "文件互传": "transfer", "演示文稿": "ppt", "ppt": "ppt",
    "ai 提问": "assistant", "ai提问": "assistant", "ai 助手": "assistant",
}

_OP_ALIASES = {
    "files.organize": "files.organize_desktop",
    "organize_desktop": "files.organize_desktop",
    "files.organize_files": "files.organize_desktop",
    "wallpaper.create": "wallpaper.create_set",
    "wallpaper.create_set": "wallpaper.create_set",
    "wallpaper.generate": "wallpaper.create_set",
    "browser.tidy": "browser.tidy_tabs",
    "browser.clean_tabs": "browser.tidy_tabs",
    "browser.tidy_tabs": "browser.tidy_tabs",
    "browser.bilibili_summary": "browser.search_summary",
    "browser.search_summary": "browser.search_summary",
    "editor.status": "editor.write_status",
    "editor.write_status": "editor.write_status",
    "files.rename_png": "files.rename_sequence",
    "files.rename_sequence": "files.rename_sequence",
    "music.shuffle": "music.shuffle_volume",
    "music.shuffle_volume": "music.shuffle_volume",
    "terminal.report": "terminal.system_report",
    "terminal.system_report": "terminal.system_report",
    "editor.card_html": "editor.create_card_html",
    "editor.create_card_html": "editor.create_card_html",
    "files.large_files": "files.find_large",
    "files.find_large": "files.find_large",
    "screenshot.take": "screenshot.capture",
    "screenshot.capture": "screenshot.capture",
    "settings.theme": "settings.set_theme",
    "settings.set_theme": "settings.set_theme",
    "settings.pref": "settings.set_pref",
    "settings.set_pref": "settings.set_pref",
    "settings.prefs": "settings.set_prefs",
    "settings.set_prefs": "settings.set_prefs",
    "calc.calculate": "calc.evaluate",
    "calc.eval": "calc.evaluate",
    "calc.evaluate": "calc.evaluate",
    "editor.write": "editor.write_text",
    "editor.write_text": "editor.write_text",
    "files.mkdir": "files.mkdir",
    "files.new_folder": "files.mkdir",
    "files.create_folder": "files.mkdir",
    "files.write_text": "files.write_text",
    "files.write": "files.write_text",
    "files.rename": "files.rename",
    "files.move": "files.rename",
    "files.delete": "files.delete",
    "files.remove": "files.delete",
    "music.set_volume": "music.set_volume",
    "music.volume": "music.set_volume",
    "music.control": "music.control",
    "music.pause": "music.control",
    "music.play": "music.control",
    "app_call": "app.call",
    "tool.call": "app.call",
    "app_open": "app.open",
    "app.open": "app.open",
    "adaptive": "adaptive.run",
    "adaptive.run": "adaptive.run",
}

IR_SYSTEM_PROMPT = """你是 ploxOS 的工程语言编译器（PloxIR v2）。把用户自然语言翻译成机器可执行的 JSON 计划，不直接调用工具，不解释。
只输出一个 JSON 对象：{"ir":"plox.ir.v2","tasks":[{"title":"短标题","op":"操作名","args":{...}}]}

可用 op（未指定参数可省略，运行时补默认值）：
1. files.organize_desktop {"root":"/home/user/Desktop","report_path":"/home/user/Desktop/整理结果.txt","cleanup_temp":true} 整理目录并清理临时文件。
2. wallpaper.create_set {"dir":"/home/user/Desktop/壁纸","count":3,"query":"柔和代码背景"} 生成柔和背景图并预览。
3. browser.tidy_tabs {"duplicates":true,"unused_days":7,"links_out":"/home/user/Desktop/浏览器链接清单.txt"} 清理浏览器标签页并保存链接清单。
4. browser.search_summary {"query":"关键词","path":"/home/user/Desktop/b站摘要.txt","count":3} 浏览器搜索 B 站并保存前几个视频标题简介。
5. editor.write_status {"path":"/home/user/Desktop/status.txt"} 记事本记录当前时间与剩余内存并保存。
6. files.rename_sequence {"path":"/home/user/Pictures","ext":".png","prefix":"img_","start":1,"digits":3,"order":"mtime_asc"} PNG 按修改时间连续重命名。
7. music.shuffle_volume {"volume":35} 音乐随机播放并设置音量。
8. terminal.system_report {"path":"/home/user/Desktop/system-report.txt","notify":true} 生成磁盘/CPU/内存报告，可通知。
9. editor.create_card_html {"path":"/home/user/Desktop/card.html"} 生成卡片 HTML 并用浏览器预览。
10. files.find_large {"min_mb":10,"out":"/home/user/Desktop/large-files.txt"} 查找大文件输出清单。
11. screenshot.capture {"dir":"/home/user/Desktop/screenshot"} 截图保存。
12. settings.set_theme {"theme":"dark|light|system"} 切换主题。
13. settings.set_pref {"key":"fontScale|dateFmt|animWin|wallDim","value":1.15} 修改设置项。
14. settings.set_prefs {"prefs":{"fontScale":1.15,"dateFmt":"iso","animWin":false}} 批量改设置。
15. calc.evaluate {"expression":"128*64"} 计算表达式。
16. editor.write_text {"path":"/home/user/Desktop/a.txt","text":"正文","min_chars":300} 写文章并保存。
17. files.mkdir {"path":"/home/user/Desktop/项目资料"} 新建文件夹。
18. files.write_text {"path":"/home/user/Desktop/周报.txt","content":"正文"} 新建文本文件并写入内容。
19. files.rename {"path":"/home/user/Desktop/旧名.txt","name":"新名.txt"} 同一目录内重命名单个文件。
20. files.delete {"path":"/home/user/Desktop/临时.log"} 删除指定文件或文件夹。
21. music.set_volume {"volume":45} 仅调整音乐音量。
22. music.control {"action":"pause|play|toggle|next|prev"} 控制音乐播放。
23. app.call {"app":"应用id","command":"动作名","args":{...}} 调用其它内置应用动作。
24. notify {"title":"标题","text":"内容","tone":"ok"} 发送系统通知。

规则：一句自然语言包含多个需求时按出现顺序拆成多个 task；路径用 / 开头的绝对路径；只输出 JSON，不要 Markdown，不要解释。
示例：用户“打开设置切到深色模式，计算 25 乘以 4”。输出：{"ir":"plox.ir.v2","tasks":[{"title":"切换深色主题","op":"settings.set_theme","args":{"theme":"dark"}},{"title":"计算 25*4","op":"calc.evaluate","args":{"expression":"25*4"}}]}
"""

DYNAMIC_PLACEHOLDERS = ("$BILIBILI_SUMMARY", "$STATUS_TEXT", "$ARTICLE_TEXT")


def _as_bool(v, default):
    if v is None:
        return default
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        return v.strip().lower() in ("1", "true", "yes", "on", "是")
    return bool(v)


def _as_int(v, default, lo, hi):
    try:
        n = int(float(v))
    except Exception:
        n = int(default)
    return max(lo, min(hi, n))


def _as_float(v, default, lo, hi):
    try:
        n = float(v)
    except Exception:
        n = float(default)
    return max(lo, min(hi, n))


def _abs_path(v, default):
    s = str(v or "").strip()
    if not s or not s.startswith("/"):
        s = default
    return os.path.normpath(s)


def _norm_app(v):
    s = str(v or "").strip()
    if not s:
        return ""
    return APP_ALIASES.get(s.lower(), APP_ALIASES.get(s, s.lower()))


def _coerce_pref(key, value):
    key = str(key or "").strip()
    if key == "fontScale":
        return round(_as_float(value, 1.0, 0.75, 1.5), 2)
    if key == "dateFmt":
        s = str(value or "iso").strip().lower()
        table = {"yyyy-mm-dd": "iso", "iso": "iso", "cn": "cn", "中文": "cn",
                 "ymd": "ymd", "年月日": "ymd", "mdy": "mdy", "美式": "mdy"}
        return table.get(s, s if s in ("iso", "cn", "ymd", "mdy") else "iso")
    if key in ("animWin", "themeAuto", "lockDark", "reducedMotion"):
        return _as_bool(value, False)
    if key == "wallDim":
        return _as_int(value, 0, 0, 90)
    if isinstance(value, str):
        if re.fullmatch(r"-?\d+", value.strip()):
            return int(value.strip())
        if re.fullmatch(r"-?\d+\.\d+", value.strip()):
            return float(value.strip())
        if value.strip().lower() in ("true", "false"):
            return value.strip().lower() == "true"
    return value


def normalize_task(task):
    """校验并补全单个 IR task；返回 (normalized_task, error)。"""
    if not isinstance(task, dict):
        return None, "task 必须是对象"
    raw_op = str(task.get("op") or task.get("action") or task.get("intent") or "").strip()
    op = _OP_ALIASES.get(raw_op, raw_op)
    if op not in OPS:
        return None, "未知 op：%s（可用：%s）" % (raw_op, ", ".join(OPS))
    spec = OPS[op]
    raw_args = task.get("args") if isinstance(task.get("args"), dict) else {}
    out = {}
    for key, (typ, default) in spec["args"].items():
        v = raw_args.get(key, default)
        if typ == "bool":
            out[key] = _as_bool(v, default)
        elif typ == "int":
            if op == "wallpaper.create_set" and key == "count":
                out[key] = _as_int(v, default, 1, 8)
            elif op == "browser.tidy_tabs" and key == "unused_days":
                out[key] = _as_int(v, default, 1, 3650)
            elif op == "browser.search_summary" and key == "count":
                out[key] = _as_int(v, default, 1, 10)
            elif op == "files.rename_sequence" and key in ("start", "digits"):
                out[key] = _as_int(v, default, 0, 9999) if key == "start" else _as_int(v, default, 1, 6)
            elif op == "music.shuffle_volume" and key == "volume":
                out[key] = _as_int(v, default, 0, 100)
            elif op == "music.set_volume" and key == "volume":
                out[key] = _as_int(v, default, 0, 100)
            elif op == "editor.write_text" and key == "min_chars":
                out[key] = _as_int(v, default, 0, 20000)
            else:
                out[key] = _as_int(v, default, 0, 10 ** 6)
        elif typ == "float":
            if op == "files.find_large" and key == "min_mb":
                out[key] = round(_as_float(v, default, 0.0, 1024 * 1024.0), 3)
            else:
                out[key] = _as_float(v, default, -10 ** 9, 10 ** 9)
        elif typ == "path":
            default_s = default if isinstance(default, str) else ""
            if op == "browser.search_summary":
                default_s = "/home/user/Desktop/b站摘要.txt"
            out[key] = _abs_path(v, default_s)
        elif typ == "dict":
            out[key] = dict(v) if isinstance(v, dict) else {}
        elif typ == "list":
            if isinstance(v, list):
                out[key] = [str(x) for x in v if str(x).startswith("/")]
            elif isinstance(v, str) and v.startswith("/"):
                out[key] = [v]
            else:
                out[key] = []
        elif typ == "any":
            out[key] = v
        else:
            s = str(v if v is not None else default).strip()
            if op in ("editor.write_text", "files.write_text") and key in ("text", "content"):
                out[key] = str(v if v is not None else default)
            else:
                if key == "ext" and s and not s.startswith("."):
                    s = "." + s
                if key == "prefix":
                    s = re.sub(r"[^A-Za-z0-9_\-]", "", s)[:32]
                if key == "order":
                    s = s if s in ("mtime_asc", "mtime", "mtime_desc", "name") else "mtime_asc"
                out[key] = s[:500]

    if op == "browser.search_summary":
        out["query"] = str(out.get("query") or "").strip()[:120]
        if not out["query"]:
            return None, "browser.search_summary 需要 query"
        out["service"] = "bilibili"
    elif op == "files.rename_sequence":
        if not out.get("prefix"):
            out["prefix"] = "img_"
        if not out.get("ext"):
            out["ext"] = ".png"
    elif op == "settings.set_theme":
        t = (out.get("theme") or "").strip().lower()
        if t not in ("dark", "light", "system", "toggle"):
            return None, "settings.set_theme 需要 theme=dark|light|system"
        out["theme"] = t
    elif op == "settings.set_pref":
        out["key"] = str(out.get("key") or "").strip()
        if not out["key"]:
            return None, "settings.set_pref 需要 key"
        out["value"] = _coerce_pref(out["key"], out.get("value"))
    elif op == "settings.set_prefs":
        prefs = out.get("prefs") or {}
        out["prefs"] = {str(k): _coerce_pref(k, v) for k, v in prefs.items() if str(k).strip()}
        if not out["prefs"]:
            return None, "settings.set_prefs 需要非空 prefs 对象"
    elif op == "calc.evaluate":
        expr = normalize_math_text(str(out.get("expression") or ""))
        if not expr:
            return None, "calc.evaluate 需要 expression"
        out["expression"] = expr
    elif op == "editor.write_text":
        out["text"] = str(out.get("text") or "")
        kws = out.get("keywords")
        if isinstance(kws, str):
            kws = [kws]
        out["keywords"] = [str(x).strip()[:40] for x in (kws or []) if str(x).strip()][:8] if isinstance(kws, list) else []
    elif op in ("files.mkdir", "files.write_text", "files.rename", "files.delete"):
        p = os.path.normpath(str(out.get("path") or ""))
        protected = {"/", "/home", "/home/user", "/home/nova", "/tmp", "/home/user/Desktop",
                     "/home/user/Downloads", "/home/user/Documents", "/home/user/Pictures",
                     "/home/user/Music", "/home/user/Videos"}
        if not str(out.get("path") or "").startswith("/") or p in protected:
            return None, "%s 需要具体的绝对路径" % op
        out["path"] = p
        if op == "files.write_text":
            out["content"] = str(raw_args.get("content") if raw_args.get("content") is not None else "")[:20000]
        elif op == "files.rename":
            name = str(out.get("name") or "").strip()
            if not name or "/" in name or "\\" in name or name in (".", "..") or ".." in name:
                return None, "files.rename 需要合法的新文件名 name（不含路径分隔符）"
            if name == os.path.basename(p):
                return None, "files.rename 新旧文件名相同"
            out["name"] = name[:180]
    elif op == "music.control":
        act = str(out.get("action") or "").strip().lower()
        alias = {"continue": "play", "resume": "play", "pause": "pause", "play": "play", "toggle": "toggle",
                 "next": "next", "prev": "prev", "previous": "prev"}
        act = alias.get(act, "")
        if not act:
            return None, "music.control 需要 action=pause|play|toggle|next|prev"
        out["action"] = act
    elif op == "app.call":
        if not out.get("app") or not out.get("command"):
            return None, "app.call 需要 app 和 command"
        out["app"] = _norm_app(out["app"])
        out["command"] = str(out["command"]).strip().lower()
    elif op == "app.open":
        out["app"] = _norm_app(out.get("app"))
        if not out["app"]:
            return None, "app.open 需要 app"
    elif op == "adaptive.run":
        out["goal"] = str(out.get("goal") or task.get("title") or "").strip()[:1000]
    elif op == "notify":
        out["tone"] = out["tone"] if out["tone"] in ("info", "ok", "warn") else "ok"
        if not out.get("text"):
            return None, "notify 需要 text"
    elif op == "files.find_large":
        if out.get("path") and not str(out.get("path")).startswith("/"):
            out["path"] = ""
        out["path"] = str(out.get("path") or "").strip()
    elif op == "editor.create_card_html":
        p = out.get("path") or ""
        if not re.search(r"\.html?$", p, re.I):
            out["path"] = "/home/user/Desktop/card.html"

    title = str(task.get("title") or spec["title"]).strip()[:120] or spec["title"]
    return {"title": title, "op": op, "args": out}, None


def validate_ir(obj):
    """严格校验并规范化 IR；返回 (normalized_ir, error)。"""
    if isinstance(obj, str):
        obj = parse_ir_text(obj)
    if not isinstance(obj, dict):
        return None, "IR 必须是 JSON 对象"
    ver = str(obj.get("ir") or obj.get("version") or obj.get("lang") or "").strip().lower()
    if ver and ver not in ("plox.ir.v2", "plox_ir_v2", "plox-ir-v2", "plox.ir.v1", "plox_ir_v1", "plox-ir-v1"):
        return None, "不支持的 IR 版本：" + ver
    raw_tasks = obj.get("tasks") if isinstance(obj.get("tasks"), list) else obj.get("plan")
    if not isinstance(raw_tasks, list) or not raw_tasks:
        return None, "IR 需要非空 tasks 数组"
    tasks = []
    for i, t in enumerate(raw_tasks[:30]):
        nt, err = normalize_task(t)
        if err:
            return None, "tasks[%d]: %s" % (i, err)
        tasks.append(nt)
    return {"ir": IR_VERSION, "tasks": tasks}, None


def parse_ir_text(text):
    """从模型输出中提取第一个 JSON 对象（容忍 Markdown 代码块/少量前后缀）。"""
    s = str(text or "").strip()
    if "</think>" in s:
        s = s.split("</think>")[-1].strip()
    if not s:
        return None
    try:
        return json.loads(s, strict=False)
    except Exception:
        pass
    if "```" in s:
        for part in s.split("```"):
            p = part.strip()
            if p.lower().startswith("json"):
                p = p[4:].strip()
            if p.startswith("{") and p.endswith("}"):
                try:
                    return json.loads(p, strict=False)
                except Exception:
                    pass
    dec = json.JSONDecoder(strict=False)
    a = s.find("{")
    while a >= 0:
        try:
            obj, _end = dec.raw_decode(s[a:])
            if isinstance(obj, dict):
                return obj
        except Exception:
            for extra in ("}", "}}"):
                try:
                    obj = json.loads(s[a:].rstrip().rstrip(".") + extra, strict=False)
                    if isinstance(obj, dict):
                        return obj
                except Exception:
                    pass
        a = s.find("{", a + 1)
    return None


_CN_NUM = {"一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def _extract_path(goal, *keywords, ext_re=None):
    """从目标中提取形如 /xxx/yyy 的路径；可选按关键词邻近筛选。"""
    paths = [m.group(0).rstrip("。，,;；") for m in re.finditer(r"/[^\s，。；;、）)」”\"']+", goal)]
    if not paths:
        return ""
    if ext_re:
        cand = [p for p in paths if re.search(ext_re, p, re.I)]
        if cand:
            return cand[-1]
    for kw in keywords:
        for m in re.finditer(kw, goal):
            tail = goal[m.end():m.end() + 80]
            pm = re.match(r"[^/]{0,10}(/[^\s，。；;、）)」”\"']+)", tail)
            if pm:
                return pm.group(1).rstrip("。，,;；")
    return ""


def _pick_path_near(goal, inc_re, exc_re="", window=30):
    """按路径前后的语境挑选属于当前子任务的绝对路径。"""
    for m in re.finditer(r"/[^\s，。；;、）)」”\"']+", goal):
        p = m.group(0).rstrip("。，,;；")
        before = goal[max(0, m.start() - window):m.start()]
        after = goal[m.end():m.end() + 14]
        ctx = before + " " + after
        if exc_re and re.search(exc_re, ctx, re.I):
            continue
        if re.search(inc_re, ctx, re.I):
            return p
    return ""


def _find_output_file(goal, exts=r"txt|md|json"):
    """从“保存到/保存为/写到/桌面 xxx.ext”句式提取目标文件路径。"""
    desk = r"(?:桌面(?:上|里)?的?\s*)?"
    pats = [
        r"(/[^\s，。；;、）)」”\"']+\.(?:%s))" % exts,
        r"(?:保存(?:到|至|为|成)?|输出(?:到|至|为|成)?|写入(?:到|至|为|成)?|写到|存到|放到|生成)\s*" + desk +
        r"(?:一个|个)?\s*(?:名为|叫做|名叫|叫)?\s*[“\"']?([^\s，。；;、”\"']+?\.(?:%s))" % exts,
        r"(?:新建|创建)(?:一个|个)?\s*(?:名为|叫做|名叫|叫)?\s*(?:文件\s*)?\s*" + desk +
        r"[“\"']?([^\s，。；;、”\"']+?\.(?:%s))" % exts,
        r"(?:文件名为|文件名叫做|文件名叫|文件名是|命名为)\s*[“\"']?([^\s，。；;、”\"']+?\.(?:%s))" % exts,
        r"桌面(?:上|里)?的?\s*[“\"']?([^\s，。；;、”\"']+?\.(?:%s))" % exts,
    ]
    for pat in pats:
        m = re.search(pat, goal, re.I)
        if m:
            fn = m.group(1).strip().strip("“”\"'")
            if fn.startswith("/"):
                return os.path.normpath(fn.rstrip("。，,;；"))
            return "/home/user/Desktop/" + fn
    return ""


def normalize_math_text(s):
    s = str(s or "")
    s = s.replace("＋", "+").replace("－", "-").replace("−", "-").replace("（", "(").replace("）", ")")
    for a, b in (("乘以", "*"), ("除以", "/"), ("加上", "+"), ("减去", "-"), ("×", "*"), ("÷", "/")):
        s = s.replace(a, b)
    s = re.sub(r"(?<=\d)\s*[xX]\s*(?=\d)", "*", s)
    s = re.sub(r"(?<=\d)\s*加\s*(?=\d)", "+", s)
    s = re.sub(r"(?<=\d)\s*减\s*(?=\d)", "-", s)
    s = re.sub(r"\s+", "", s)
    return s.strip()


def extract_calc_expr(goal):
    """从自然语言中提取四则运算表达式（支持“乘以/除以/加/减/×/÷”）。返回 (expr, pos)。"""
    g = str(goal or "")
    pos = 0
    for kw in ("计算", "算一下", "算一算", "算出", "运算", "等于多少", "结果"):
        m = re.search(kw, g)
        if m:
            pos = m.start()
            break
    candidates = []
    m = re.search(r"(?:计算|算一下|算一算|算出|运算)\s*[:：]?\s*([0-9０-９+\-*/().×÷\s＋－（）乘以除以加上减去加减]{2,60})", g)
    if m:
        candidates.append(m.group(1))
    m2 = re.search(r"(\d+(?:\.\d+)?\s*(?:乘以|除以|加上|加上|减去|×|\*|[xX]|÷|\+|-)\s*\d+(?:\.\d+)?(?:\s*(?:乘以|除以|加上|减去|×|\*|[xX]|÷|\+|-|加|减)\s*\d+(?:\.\d+)?)*)", g)
    if m2:
        candidates.append(m2.group(1))
        if not pos and m2.start() is not None:
            pos = m2.start()
    if not candidates:
        # 纯括号/符号表达式，如 "(12+8)*3/4"
        m3 = re.search(r"((?:\(?\d+(?:\.\d+)?\)?\s*[+\-*/×÷]\s*)+\(?\d+(?:\.\d+)?\)?)", g)
        if m3:
            candidates.append(m3.group(1))
    for raw in candidates:
        expr = normalize_math_text(raw)
        expr = re.sub(r"(?:等于多少|结果|是多少|的表达式|并得到结果?).*$", "", expr)
        expr = expr.rstrip(",.;；。")
        if not re.fullmatch(r"[0-9+\-*/().]+", expr):
            continue
        if not re.search(r"\d", expr) or not re.search(r"[+\-*/]", expr):
            continue
        if len(re.findall(r"\d+(?:\.\d+)?", expr)) < 2:
            continue
        # 去掉括号不配对的外层噪声
        while expr and expr.count("(") > expr.count(")") and expr.endswith("("):
            expr = expr[:-1]
        if expr.count("(") != expr.count(")"):
            continue
        return expr, pos
    return "", pos


def _match_pct(v, lo=50, hi=200):
    try:
        pct = float(v)
    except Exception:
        return None
    if pct <= 2.0:  # 已是 1.15 这样的比例
        val = round(pct, 2)
    else:
        val = round(pct / 100.0, 2)
    if val < 0.5 or val > 2.0:
        return None
    return max(0.75, min(1.5, val))


_SETTING_PAGES = (
    ("默认应用", "defaults"), ("默认桌面", "defaultdesktop"), ("移动网络", "mobile"),
    ("辅助功能", "accessibility"), ("无障碍", "accessibility"), ("日期时间", "datetime"),
    ("外观", "appearance"), ("显示", "display"), ("wlan", "wlan"), ("wi-fi", "wlan"),
    ("wifi", "wlan"), ("网络", "wlan"), ("蓝牙", "bluetooth"), ("声音", "sound"), ("音量", "sound"),
    ("通知", "notify"), ("电池", "battery"), ("存储", "storage"), ("安全", "security"),
    ("隐私", "privacy"), ("应用", "apps"), ("日期", "datetime"), ("时间", "datetime"),
    ("更新", "update"), ("语言", "language"), ("系统", "system"), ("关于", "about"),
    ("账户", "account"), ("账号", "account"), ("更多", "more"), ("桌面", "defaultdesktop"),
)


_DIR_KEYWORDS = (
    ("下载", "/home/user/Downloads"),
    ("文档", "/home/user/Documents"),
    ("图片", "/home/user/Pictures"),
    ("音乐", "/home/user/Music"),
    ("视频", "/home/user/Videos"),
    ("桌面", "/home/user/Desktop"),
    ("desktop", "/home/user/Desktop"),
)


def _abs_paths_in(goal):
    return [m.group(0).rstrip("。，,;；") for m in re.finditer(r"/[^\s，。；;、）)」”\"']+", str(goal or ""))]


def _dir_from_context(text, default="/home/user/Desktop"):
    t = str(text or "")
    low = t.lower()
    for kw, pth in _DIR_KEYWORDS:
        if kw in low:
            return pth
    return default


def _clean_target_name(raw):
    s = str(raw or "").strip().strip("“”\"'`「」《》")
    s = re.sub(r"^[\s:：]+", "", s)
    s = re.sub(r"(?:的)?(?:文件夹|目录|文件)$", "", s).strip()
    return s.strip("“”\"'`「」《》 ")


def _resolve_named_path(goal, name, default_dir="/home/user/Desktop"):
    """把句子中的文件名/文件夹名解析为绝对路径（优先绝对路径，其次就近目录词，再查已存在文件）。"""
    g = str(goal or "")
    name = str(name or "").strip()
    if not name:
        return ""
    for cand in _abs_paths_in(g):
        c = cand.rstrip("/")
        if os.path.basename(c) == name or c.endswith("/" + name):
            return os.path.normpath(c)
    idx = g.find(name)
    ctx = g[max(0, idx - 18):idx + len(name) + 8] if idx >= 0 else g
    hint = _dir_from_context(ctx, default="")
    if hint:
        return os.path.normpath(os.path.join(hint, name))
    for d in ("/home/user/Desktop", "/home/user/Downloads", "/home/user/Documents",
              "/home/user/Pictures", "/home/user/Music", "/home/user/Videos"):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return os.path.normpath(p)
    return os.path.normpath(os.path.join(default_dir, name))


def _resolve_mkdir_path(goal, name, hint_ctx=""):
    g = str(goal or "")
    for cand in _abs_paths_in(g):
        c = cand.rstrip("/")
        if not re.search(r"\.[A-Za-z0-9]{1,8}$", c) and (os.path.basename(c) == name or c.endswith("/" + name)):
            return os.path.normpath(c)
    for cand in _abs_paths_in(g):
        c = cand.rstrip("/")
        if not re.search(r"\.[A-Za-z0-9]{1,8}$", c):
            return os.path.normpath(os.path.join(c, name))
    # 长段落里可能同时出现“文档/下载/桌面”等词：优先用当前分句上下文，避免抓错目录。
    ctx = hint_ctx or g
    return os.path.normpath(os.path.join(_dir_from_context(ctx), name))


def _extract_write_content(goal):
    g = str(goal or "")
    m = re.search(r"(?:写上|写入|写着|写有|内容(?:是|为)?|填写|填入)\s*[:：]?\s*[“\"《]([^”\"》]{1,4000})[”\"》]", g)
    if m:
        return m.group(1).strip()
    m = re.search(r"(?:写上|写入|写着|内容(?:是|为)|填写|填入)\s*[:：]?\s*([^。\n]{1,1000})\s*$", g)
    if m:
        return m.group(1).strip().strip("“”\"'")
    return None


def _extract_delete_targets(goal):
    g = str(goal or "")
    out = []
    stop = {"桌面", "下载", "文档", "图片", "音乐", "视频", "文件", "文件夹", "目录", "这个", "那个", "该",
            "一个", "整个", "全部", "空", "临时", "垃圾", "所有", "里面", "这里", "那里"}
    prefix = r"(?:(?:桌面|下载(?:文件夹|目录)?|文档(?:文件夹|目录)?|图片(?:文件夹|目录)?|音乐(?:文件夹|目录)?|视频(?:文件夹|目录)?)\s*(?:上|里)?\s*的?\s*)?"
    file_re = re.compile(prefix + r"[“\"']?([^\s，。；;、“”\"'/:]+\.[A-Za-z0-9]{1,8})[”\"']?")
    folder_re = re.compile(prefix + r"[“\"']?([^\s，。；;、“”\"'/]{1,40}?)[”\"']?\s*的?\s*(?:文件夹|目录)")
    delete_ctx = re.compile(r"删除|删掉|移除|清理掉|清掉|扔进回收站")
    seen = set()

    def _add(name, kind):
        if not name or name in stop or name in (".", "..") or name.startswith(("把", "将", "删除", "删掉")):
            return
        if kind == "folder" and (len(name) > 24 or re.search(r"保存|放到|放进|新建|创建|找|挑选|预览|整理|删除|清理|背景|壁纸", name)):
            return
        p = _resolve_named_path(g, name)
        if not p or p in seen:
            return
        seen.add(p)
        out.append((p, kind))

    # 只在包含“删除/删掉/移除”动词的同一分句里识别目标，避免跨越到“保存到…文件夹”等其它子任务
    for clause in re.split(r"[，,。；;]", g):
        if not clause or not delete_ctx.search(clause):
            continue
        for m in file_re.finditer(clause):
            _add(m.group(1).strip(), "file")
        for m in folder_re.finditer(clause):
            _add(_clean_target_name(m.group(1).strip()), "folder")
    return out


def _positive_random(text):
    """是否包含非否定的“随机/shuffle”意图（忽略“不要/别/无需…随机”）。"""
    t = str(text or "")
    for m in re.finditer(r"随机|shuffle", t, re.I):
        before = t[max(0, m.start() - 10):m.start()]
        if re.search(r"(?:不要|别|不用|无需|不必|禁止|取消|关闭|关掉|不)[^，。；]{0,6}$", before):
            continue
        return True
    return False


def _article_topic_hint(goal):
    g = str(goal or "")
    for pat in (
        r"主题(?:是|为|叫做|叫)\s*[：:]?\s*[“\"《]?([^，。；;、\s”\"》]{1,20})",
        r"题目(?:是|为|叫做|叫)\s*[：:]?\s*[“\"《]?([^，。；;、\s”\"》]{1,20})",
        r"关于\s*[“\"《]?([^，。；;、\s”\"》的]{1,12})",
        r"以\s*[“\"《]?([^，。；;、\s”\"》的]{1,12})[”\"》]?\s*为题",
    ):
        m = re.search(pat, g)
        if m:
            return m.group(1).strip("“”\"'《》")
    return ""


def nl_to_ir_rules(goal):
    """确定性规则编译器：把常见自然语言任务翻译为 PloxIR v2；未命中返回 None。"""
    g = str(goal or "").strip()
    if not g:
        return None
    found = []

    def add(pos, title, op, args):
        found.append((int(pos), {"title": title, "op": op, "args": args}))

    # ---- 0) 仅打开浏览器访问 B 站（不含搜索/保存摘要等复合意图） ----
    mb = re.search(r"b\s*站|bilibili|哔哩|哔哩哔哩", g, re.I)
    if (mb and re.search(r"打开|启动|访问|进入|open", g, re.I)
            and not re.search(r"搜索|搜一下|搜一搜|检索|摘要|保存|清单|标签|视频", g, re.I)):
        add(mb.start(), "打开浏览器访问 B 站", "app.call",
            {"app": "browser", "command": "search", "args": {"query": "b站"}})

    # ---- 0.1) B 站搜索 + 前 N 个视频标题/简介摘要（优先于“整理桌面”判断，避免误触发整理桌面） ----
    if re.search(r"b\s*站|bilibili|哔哩|哔哩哔哩", g, re.I) and re.search(r"搜索|搜一下|搜一搜|检索", g):
        m = re.search(r"b\s*站|bilibili|哔哩|哔哩哔哩", g, re.I)
        pos = m.start() if m else 0
        # 长段落可能包含多个子任务（如 B 站摘要 + 写文章）：只在 B 站子句附近取关键词/输出文件，避免拿走后面的文章路径。
        seg = g[pos:pos + 340]
        q = ""
        mq = re.search(r"[“\"《]([^”\"》]{1,60})[”\"》]", seg)
        if mq:
            q = mq.group(1).strip()
        if not q:
            mq = re.search(r"搜索[：:\s]*([^，。；;\n]{2,60})", seg)
            if mq:
                q = mq.group(1)
                q = re.split(r"\s*(?:把|并|然后|再|后|，|。)", q)[0].strip()
        if q:
            save_path = _find_output_file(seg, r"txt|md|json") or "/home/user/Desktop/b站摘要.txt"
            cnt = 3
            mc = re.search(r"前\s*(\d+)\s*个", seg)
            if mc:
                cnt = max(1, min(10, int(mc.group(1))))
            add(pos, "搜索 B 站并保存视频摘要", "browser.search_summary",
                {"query": q, "path": save_path, "count": cnt})

    # ---- 1) 整理桌面/目录文件 + 清理临时文件 + 整理结果 ----
    tidy_verb = bool(re.search(
        r"(?:整理|收拾|归类|分类)(?:一下|下)?(?:我)?(?:桌面上|桌面的|桌面里|桌面|下载(?:文件夹|目录)?|文档(?:文件夹|目录)?)?"
        r"[^，。；]{0,10}(?:文件|文件夹|目录)"
        r"|按用途(?:整理|分类|归类)|整理(?:一下)?桌面", g))
    tidy_cleanup = bool(re.search(r"临时文件.{0,10}(?:清理|删除|清掉)|清理(?:一下)?(?:桌面上的)?临时文件", g))
    tidy_messy = bool(re.search(
        r"(?:桌面|下载(?:文件夹|目录)?|文档(?:文件夹|目录)?)[^，。；]{0,12}(?:比较乱|很乱|太乱|乱|需要整理)", g))
    tidy_specific = bool(re.search(r"具体处理|几件事|先新建|(?:再|然后)(?:把|新建|创建)|重命名|改名|删掉|写入", g))
    tidy_hit = bool(tidy_verb or tidy_cleanup or (tidy_messy and not tidy_specific))
    if tidy_hit and re.search(r"整理成文本|整理为文本|整理成一段文字", g) and not re.search(r"临时文件|桌面.{0,4}比较乱", g):
        tidy_hit = False
    if tidy_hit:
        m = re.search(r"整理|收拾|归类|分类", g)
        pos = m.start() if m else 0
        root = "/home/user/Desktop"
        if re.search(r"下载(文件夹|目录|里)?", g) and not re.search(r"桌面", g):
            root = "/home/user/Downloads"
        elif re.search(r"文档(文件夹|目录)?", g) and not re.search(r"桌面|desktop", g, re.I):
            root = "/home/user/Documents"
        cue = re.search(r"整理|收拾|归类|分类|清理", g)
        seg = g[cue.start():] if cue else g
        explicit = _find_output_file(seg, r"txt|md|json") or _pick_path_near(
            g, r"整理结果|整理报告|结果|报告|归档|保存|写入|输出", r"链接|清单|壁纸|背景")
        if explicit and not re.search(r"\.(txt|md|json)$", explicit, re.I):
            explicit = ""
        report_path = explicit or (root + "/整理结果.txt")
        cleanup = bool(re.search(r"临时|清理|清掉|不重要", g))
        add(pos, "整理桌面文件并清理临时文件" if root.endswith("/Desktop") else "整理目录文件并清理临时文件",
            "files.organize_desktop", {"root": root, "report_path": report_path, "cleanup_temp": cleanup})

    # ---- 2) 写代码用柔和背景图/壁纸，保存到文件夹并预览 ----
    wall_hit = bool(re.search(r"背景图|背景图片|壁纸图|background|wallpaper", g, re.I)) or bool(
        re.search(r"壁纸", g) and re.search(r"找|挑|选|生成|准备|保存到|预览", g))
    if wall_hit:
        m = re.search(r"壁纸|背景图|背景图片|background|wallpaper", g, re.I)
        pos = m.start() if m else 0
        d = "/home/user/Desktop/壁纸"
        dp = ""
        best_dp = -1
        for pm in re.finditer(r"/[^\s，。；;、）)」”\"']+", g):
            cand = pm.group(0).rstrip("。，,;；")
            if re.search(r"\.(txt|md|json|png|jpe?g|webp)$", cand, re.I):
                continue
            before = g[max(0, pm.start() - 22):pm.start()]
            after = g[pm.end():pm.end() + 10]
            ctx = before + " " + after
            if re.search(r"链接|清单", ctx):
                continue
            score = 0
            if re.search(r"文件夹|目录", after):
                score += 5
            if re.search(r"(保存到|存到|放到|放进|保存至|放入)\s*$", before):
                score += 5
            if re.search(r"壁纸|背景|wallpaper", before, re.I):
                score += 2
            if score > best_dp:
                best_dp = score
                dp = cand
        if dp:
            d = dp
        if not dp:
            mn = re.search(
                r"(?:保存到|存到|放到|放进|保存至|放入)\s*(?:(?:桌面上的?|桌面的?|一个|专门的?|某个)\s*)?"
                r"(?:名为|叫做|名叫|叫)?\s*[“\"']?([\u4e00-\u9fffA-Za-z0-9_\-]{1,20}?)[”\"']?\s*(?:文件夹|目录)", g)
            if mn:
                name = mn.group(1).strip()
                if name not in ("桌面", "专门", "的", "一个", "文件夹", "目录", "它", "某个"):
                    d = "/home/user/Desktop/" + name
        cnt = 3
        mc = re.search(r"([一二两三四五六七八九十]|\d+)\s*(?:张|幅|款)", g)
        if not mc:
            mc = re.search(r"(?:找|挑|选|要|来|生成|准备)\s*([一二两三四五六七八九十]|\d+)\s*个", g)
        if mc:
            raw = mc.group(1)
            try:
                cnt = int(raw) if raw.isdigit() else _CN_NUM.get(raw, 3)
            except Exception:
                cnt = 3
            cnt = max(1, min(8, cnt))
        q = "柔和代码背景"
        if re.search(r"代码|编程|开发者|coding|programming", g, re.I):
            q = "柔和代码背景"
        add(pos, "找代码背景图并保存预览", "wallpaper.create_set", {"dir": d, "count": cnt, "query": q})

    # ---- 3) 浏览器标签页清理 + 有用链接清单 ----
    tabs_hit = bool(re.search(r"标签页|标签|tab", g, re.I)) or (
        bool(re.search(r"浏览器", g, re.I)) and bool(re.search(r"重复|很久没用|久未使用|关掉|汇总.*链接|链接.*清单", g)))
    if tabs_hit and re.search(r"浏览器|标签页|标签|tab", g, re.I):
        m = re.search(r"标签页|标签|tab|浏览器", g, re.I)
        pos = m.start() if m else 0
        days = 7
        md = re.search(r"(\d+)\s*(?:天|日)", g)
        if not md:
            md = re.search(r"(\d+)\s*个月", g)
        if md:
            n = int(md.group(1))
            if "个月" in md.group(0):
                n *= 30
            days = max(1, min(3650, n))
        else:
            md = re.search(r"很久没用|久未使用|长期没用|好几个月", g)
            if md:
                days = 30 if re.search(r"好几个|长期", md.group(0)) else 7
        links = _find_output_file(g, r"txt|md|json") or _pick_path_near(g, r"链接|清单|书签|links?", r"整理结果|壁纸|背景") or "/home/user/Desktop/浏览器链接清单.txt"
        if links and not re.search(r"\.(txt|md|json)$", links, re.I):
            links = "/home/user/Desktop/浏览器链接清单.txt"
        add(pos, "清理浏览器标签页并保存有用链接清单", "browser.tidy_tabs",
            {"duplicates": True, "unused_days": days, "links_out": links})

    # ---- 4) 记事本记录当前时间 + 剩余内存，保存 status.txt ----
    status_cue = re.search(r"当前(?:的)?(?:时间|日期|系统时间)|剩余(?:可用)?内存|可用内存", g)
    status_hit = bool(re.search(r"status\.txt", g, re.I)) or (
        bool(status_cue) and bool(re.search(r"记事本|文本|编辑器|新建文件|\.txt", g, re.I)))
    if status_hit:
        m = re.search(r"status\.txt", g, re.I) or status_cue
        pos = m.start() if m else 0
        path = ""
        si = re.search(r"status\.txt", g, re.I)
        if si:
            path = _find_output_file(g[max(0, si.start() - 36):], r"txt") or ""
            if path and not path.lower().endswith("status.txt"):
                ap = re.search(r"(/[^\s，。；;、）)]*status\.txt)", g, re.I)
                path = os.path.normpath(ap.group(1).rstrip("。，,;；")) if ap else ""
            if not path:
                path = "/home/user/Desktop/status.txt"
        if not path:
            path = _find_output_file(g[pos:], r"txt") or "/home/user/Desktop/status.txt"
        add(pos, "记录当前时间与剩余内存并保存", "editor.write_status", {"path": path})

    # ---- 5) 图片文件夹 PNG 按修改时间连续重命名 ----
    if re.search(r"png", g, re.I) and (
            (re.search(r"重命名|改名", g) and re.search(r"img_|连续编号|编号|修改时间|按修改", g, re.I))
            or (re.search(r"修改时间|mtime|按时间", g, re.I)
                and re.search(r"连续编号|重新编号|连续命名|重新排|重排|排一下|排序|img_", g, re.I))
            or (re.search(r"图片", g) and re.search(r"连续编号|重新编号|连续命名", g))):
        m = re.search(r"png|重命名|改名", g, re.I)
        pos = m.start() if m else 0
        path = _pick_path_near(g, r"图片|png|重命名|修改时间", r"输出|清单|结果") or ""
        if not path:
            if re.search(r"图片", g):
                path = "/home/user/Pictures"
            elif re.search(r"下载", g):
                path = "/home/user/Downloads"
            elif re.search(r"桌面", g):
                path = "/home/user/Desktop"
            else:
                path = "/home/user/Pictures"
        prefix = "img_"
        mp = re.search(r"(?:命名为|重命名为|改成|前缀(?:为|是)?)\s*[“\"']?([A-Za-z][A-Za-z0-9_\-]*)", g)
        if mp:
            tok = mp.group(1)
            mpre = re.match(r"^([A-Za-z_\-]+?)(\d+)$", tok)
            if mpre:
                prefix = mpre.group(1)
            else:
                prefix = tok
            if not prefix.endswith("_"):
                prefix += "_"
        digits = 3
        md = re.search(r"img_(\d+)", g, re.I)
        if md:
            digits = max(1, min(6, len(md.group(1))))
        order = "mtime_desc" if re.search(r"按修改时间(?:倒序|降序)|最新.*前", g) else "mtime_asc"
        add(pos, "PNG 按修改时间连续重命名", "files.rename_sequence",
            {"path": path, "ext": ".png", "prefix": prefix, "start": 1, "digits": digits, "order": order})

    # ---- 6) 音乐随机播放 + 音量 ----
    if re.search(r"音乐|播放器", g) and _positive_random(g):
        m = re.search(r"音乐|播放器", g)
        pos = m.start() if m else 0
        vol = 35
        mv = re.search(r"(?:音量|volume)[^0-9]{0,12}(\d{1,3})\s*%?", g, re.I)
        if not mv:
            mv = re.search(r"(\d{1,3})\s*%", g)
        if mv:
            try:
                vol = max(0, min(100, int(mv.group(1))))
            except Exception:
                vol = 35
        add(pos, "音乐随机播放并调整音量", "music.shuffle_volume", {"volume": vol})

    # ---- 7) 系统状态报告（磁盘/CPU/内存）+ 保存 + 通知 ----
    report_hit = bool(
        (re.search(r"磁盘|disk", g, re.I) and re.search(r"cpu|内存|memory|状态报告|系统报告|system-report", g, re.I))
        or re.search(r"system-report\.txt", g, re.I))
    if report_hit:
        m = re.search(r"磁盘|system-report|cpu|内存", g, re.I)
        pos = m.start() if m else 0
        save_path = _find_output_file(g, r"txt") or "/home/user/Desktop/system-report.txt"
        wants_notify = bool(re.search(r"通知|notify|完成后.*(?:告诉|通知)|完成后告诉我", g, re.I))
        add(pos, "生成系统状态报告" + ("并通知" if wants_notify else ""), "terminal.system_report",
            {"path": save_path, "notify": wants_notify})

    # ---- 8) 卡片样式 HTML + 浏览器预览 ----
    if (re.search(r"\.html?\b|html", g, re.I) and re.search(r"卡片|card|页面", g, re.I)
            and re.search(r"预览|浏览器|browser|打开|open|新建|保存", g, re.I)):
        m = re.search(r"html|卡片|card", g, re.I)
        pos = m.start() if m else 0
        path = _find_output_file(g, r"html?") or "/home/user/Desktop/card.html"
        add(pos, "新建卡片 HTML 并预览", "editor.create_card_html", {"path": path})

    # ---- 9) 查找大于 N MB 的大文件并输出清单 ----
    if re.search(r"(?:大于|超过|>)\s*\d+(?:\.\d+)?\s*(?:mb|m\b)", g, re.I) and re.search(r"文件|清单|列出|找出|遍历", g):
        m = re.search(r"大于|超过|>|遍历", g)
        pos = m.start() if m else 0
        min_mb = 10.0
        mm = re.search(r"(\d+(?:\.\d+)?)\s*(?:mb|m\b)", g, re.I)
        if mm:
            min_mb = max(0.0, float(mm.group(1)))
        out_path = _find_output_file(g, r"txt|md|json") or "/home/user/Desktop/large-files.txt"
        args = {"min_mb": min_mb, "out": out_path}
        # 显式目录或“桌面文档文件夹”：与 RAG 默认（桌面 + 文档）保持一致
        if re.search(r"下载|documents|downloads", g, re.I) or re.search(r"/(?:[^\s，。；;、）)]+)", g):
            dd = re.search(r"(/[^\s，。；;、）)]+)", g)
            if dd:
                args["paths"] = [dd.group(1).rstrip("。，,;；")]
        add(pos, "查找大文件并输出清单", "files.find_large", args)

    # ---- 10) 截图工具截取当前屏幕并保存到 screenshot 文件夹 ----
    shot_hit = bool(
        (re.search(r"截图|截屏|抓屏|screenshot", g, re.I) and re.search(r"截取|截屏|截图|屏幕|screen|capture", g, re.I))
        or re.search(r"截取当前屏幕", g))
    if shot_hit and not re.search(r"图片查看器|壁纸", g, re.I):
        m = re.search(r"截图|截屏|抓屏|screenshot", g, re.I)
        pos = m.start() if m else 0
        dirp = "/home/user/Desktop/screenshot"
        pm = re.search(r"(/[^\s，。；;、）)]+)", g)
        if pm:
            cand = pm.group(1).rstrip("。，,;；")
            if not re.search(r"\.(?:png|jpg|jpeg)$", cand, re.I):
                dirp = cand
        else:
            md = re.search(
                r"(?:保存到|保存至|存到|存入|放到|放进|放入|输出到|输出至|移至|移到|保存|放|存|移)\s*"
                r"(?:(?:桌面(?:上|里)?的?|一个|个)\s*)?(?:名叫|叫做|名为|叫)?\s*"
                r"[“\"']?([^\s，。；;、”\"']+?)[”\"']?\s*的?\s*(?:文件夹|目录|里)", g)
            if md:
                name = md.group(1).strip("“”\"'/")
                if name and name.lower() not in ("桌面", "screenshot", "当前", "默认") and not name.startswith(("截", "图片", "照片")):
                    dirp = "/home/user/Desktop/" + name
                elif name.lower() == "screenshot":
                    dirp = "/home/user/Desktop/screenshot"
        add(pos, "截取当前屏幕并保存", "screenshot.capture", {"dir": dirp, "prefix": "Screenshot"})

    # ---- 10.5) 文件管理器进入指定目录 ----
    if (not any(t["op"] == "files.rename_sequence" for _, t in found)
            and re.search(r"文件管理器|资源管理器|文件管理", g)
            and re.search(r"打开|进入|跳到|切到|前往|导航", g)
            and re.search(r"进入|跳到|切到|前往|导航|打开.{0,10}(?:下载|文档|图片|音乐|视频|桌面).{0,4}(?:文件夹|目录)", g)):
        target = ""
        dd = re.search(r"(/[^\s，。；;、）)]+)", g)
        if dd:
            target = dd.group(1).rstrip("。，,;；")
        else:
            table = [("下载", "/home/user/Downloads"), ("文档", "/home/user/Documents"),
                     ("桌面", "/home/user/Desktop"), ("图片", "/home/user/Pictures"),
                     ("音乐", "/home/user/Music"), ("视频", "/home/user/Videos"),
                     ("主目录", "/home/user"), ("home", "/home/user")]
            for kw, pth in table:
                if kw in g:
                    target = pth
                    break
        if target and re.search(r"文件管理器|资源管理器|文件管理|文件夹|目录", g):
            mm = re.search(r"打开|进入|跳到|切到|前往|导航|浏览", g)
            add(mm.start() if mm else 0, "文件管理器进入 " + os.path.basename(target.rstrip("/")),
                "app.call", {"app": "files", "command": "navigate", "args": {"path": target}})

    # ---- 11) 系统设置：主题 / 批量设置项 / 打开设置页 ----
    theme_m = None
    mt = re.search(
        r"(?:切换到|切换为|切回到|切回|切成|切到|换回到|换回|换成|改回到|改回|改成|改为|调成|调到|设置为|设置成|变回|变成)\s*(?:到|成|为)?\s*(深色|暗色|夜间|浅色|亮色)",
        g)
    if mt:
        theme_m = mt
    else:
        for m in re.finditer(r"深色|暗色|夜间|浅色|亮色", g):
            if re.search(r"主题|模式|外观|界面|切换|改为|调成|设置", g):
                theme_m = m
                break
    if theme_m:
        color = theme_m.group(1) if mt else theme_m.group(0)
        theme = "dark" if re.search(r"深色|暗色|夜间", color) else "light"
        add(theme_m.start(), "切换%s主题" % ("深色" if theme == "dark" else "浅色"),
            "settings.set_theme", {"theme": theme})

    prefs = {}
    ppos = len(g) + 1
    ms = re.search(r"(?:缩放|字体(?:大小)?|界面缩放)[^0-9%]{0,16}(\d{2,3})\s*%", g)
    if not ms:
        ms = re.search(r"(?:缩放|界面缩放)[^0-9]{0,10}(1\.\d+|\d{2,3})\s*%?", g)
    if ms:
        val = _match_pct(ms.group(1))
        if val is not None:
            prefs["fontScale"] = val
            ppos = min(ppos, ms.start())
    md = re.search(r"(?:日期(?:格式|显示)?|时间格式)[^，。；]{0,16}?(iso|ISO|年-月-日|年月日|yyyy-mm-dd|中文|美式|月/日/年|日/月/年)", g)
    if md:
        raw = md.group(1).lower()
        table = {"iso": "iso", "年-月-日": "ymd", "年月日": "ymd", "yyyy-mm-dd": "iso",
                 "中文": "cn", "美式": "mdy", "月/日/年": "mdy", "日/月/年": "cn"}
        prefs["dateFmt"] = table.get(raw, "iso")
        ppos = min(ppos, md.start())
    m = re.search(r"(?:关闭|禁用|关掉|取消|停用)[^，。；]{0,8}(?:窗口)?动画|(?:窗口)?动画[^，。；]{0,6}(?:关闭|禁用|关掉|取消)", g)
    if m:
        prefs["animWin"] = False
        ppos = min(ppos, m.start())
    else:
        m = re.search(r"(?:开启|打开|启用)[^，。；]{0,8}(?:窗口)?动画", g)
        if m:
            prefs["animWin"] = True
            ppos = min(ppos, m.start())
    mw = re.search(r"(?:壁纸|背景)[^，。；]{0,10}(?:暗化|变暗|调暗|遮罩|亮度)[^0-9]{0,8}(\d{1,2})\s*%?", g)
    if mw:
        prefs["wallDim"] = max(0, min(90, int(mw.group(1))))
        ppos = min(ppos, mw.start())
    if prefs:
        add(ppos, "调整系统设置", "settings.set_prefs", {"prefs": prefs})

    # 打开设置页：打开/进入 <设置页> 页
    page_id = ""
    mpage = None
    for kw, pid in _SETTING_PAGES:
        pats = [
            r"(?:打开|进入|跳到|切到|切换到)\s*(?:设置\s*)?(?:里的|中的|的)?\s*" + re.escape(kw) + r"\s*(?:设置)?\s*(?:页|页面|界面)",
            r"设置(?:中心)?\s*(?:里的|中的|的)?\s*" + re.escape(kw) + r"\s*(?:设置)?\s*(?:页|页面|界面)",
        ]
        for pat in pats:
            mm = re.search(pat, g, re.I)
            if mm:
                mpage = mm
                page_id = pid
                break
        if mpage:
            break
    if mpage:
        add(mpage.start(), "打开设置页", "app.call",
            {"app": "settings", "command": "open_page", "args": {"page": page_id}})
    if re.search(r"设置", g) and re.search(r"(?:列出|查看|有哪些).{0,6}(?:设置)?(?:页面|页)", g) and not mpage:
        mm = re.search(r"列出|查看|有哪些", g)
        add(mm.start() if mm else 0, "列出设置页面", "app.call",
            {"app": "settings", "command": "list_pages", "args": {}})

    # ---- 12) 计算器表达式 ----
    expr, epos = extract_calc_expr(g)
    if expr:
        add(epos, "计算 %s" % expr, "calc.evaluate", {"expression": expr})

    # ---- 13) 写文章/文档并保存（未命中其它专用编辑器任务时） ----
    write_like = bool(re.search(r"(?:新建|创建)(?:一个|个)?\s*(?:名为|叫做|叫)?\s*(?:文件\s*)?(?:桌面\s*)?[“\"']?[^\s，。；;、”\"']+?\.(?:txt|md|json|csv|log)", g, re.I))
    if (write_like and not re.search(r"文章|短文|长文|作文|html|卡片", g, re.I)):
        wp = _find_output_file(g, r"txt|md|json|csv|log")
        wc = _extract_write_content(g)
        if wp:
            base = os.path.basename(wp)
            w_idx = g.find(base)
            wm = None
            if w_idx >= 0:
                wm = re.search(r"新建|创建|写入|写上|内容", g[max(0, w_idx - 30):w_idx + len(base) + 12])
            wpos = (max(0, w_idx - 30) + wm.start()) if (wm and w_idx >= 0) else (
                wm.start() if wm else len(g) if w_idx < 0 else w_idx)
            add(wpos, "新建文本文件并写入内容", "files.write_text",
                {"path": wp, "content": wc if wc is not None else ""})
    article_specific = re.search(
        r"(?:写|撰写|创作|生成)(?:一篇|一段|一份|个)?[^，。；]{0,20}(?:文章|短文|长文|作文|自我介绍|个人介绍)", g)
    article_generic = bool(
        re.search(r"(?:写|撰写|生成|新建|创建)[^，。；]{0,22}(?:文章|短文|长文|文档|文本|笔记|作文)", g)
        and not re.search(r"b站|bilibili|视频|标签页|摘要清单|写清楚", g, re.I))
    if ((article_specific or article_generic)
            and not any(t["op"] in ("editor.write_status", "editor.create_card_html", "terminal.system_report") for _, t in found)
            and not (write_like and _extract_write_content(g) is not None)
            and not any(t["op"] == "files.write_text" for _, t in found)):
        am = article_specific or re.search(r"写|撰写|生成|新建|创建", g)
        start = am.start() if am else 0
        seg = g[start:]
        path = _find_output_file(seg, r"txt|md") or _find_output_file(g, r"txt|md") or ""
        if not path and "自我介绍" in g:
            # 常见口语任务“在文本编辑器里写一段自我介绍”：默认保存到桌面，避免小模型自行猜错路径
            path = "/home/user/Desktop/自我介绍.txt"
        if path:
            min_chars = 0
            mc = re.search(r"(?:不少于|至少|不低于|达到)\s*(\d{2,5})\s*字", g)
            if not mc:
                mc = re.search(r"(\d{2,5})\s*字", g)
            if mc:
                min_chars = max(0, int(mc.group(1)))
            topic = _article_topic_hint(g)
            keywords = [topic] if topic else []
            if "自我介绍" in g and "自我介绍" not in keywords:
                keywords.append("自我介绍")
            add(start, "写入文章并保存",
                "editor.write_text", {"path": path, "text": "$ARTICLE_TEXT", "min_chars": min_chars,
                                       "keywords": keywords})

    # ---- 13.1) 新建文件夹 ----
    mk_name = ""
    mk_pos = 0
    mk_hint = ""
    for pat in (
        r"(?:新建|创建|建)(?:一个|个)?\s*(?:名为|叫做|叫)?\s*[“\"']?([^\s，。；;、“”\"']{1,40}?)[”\"']?\s*的?\s*(?:文件夹|目录)",
        r"(?:新建|创建|建)(?:一个|个)?\s*(?:文件夹|目录)\s*(?:名为|叫做|叫|名字叫)?\s*[“\"']?([^\s，。；;、“”\"']{1,40})",
        r"(?:名为|叫做|叫)\s*[“\"']?([^\s，。；;、“”\"']{1,40}?)[”\"']?\s*的?\s*(?:文件夹|目录)",
    ):
        mm = re.search(pat, g)
        if mm:
            nm = _clean_target_name(mm.group(1))
            pre = g[max(0, mm.start() - 22):mm.end() + 8]
            if (re.search(r"放到|放进|放入|保存到|保存至|存到|输出到|移至|移到|截图|截屏|screen", pre, re.I)
                    and not re.search(r"新建|创建|建一个|建个", pre)):
                continue
            if nm and nm not in ("一个", "个", "新", "空", "文件夹", "目录", "桌面", "文件"):
                mk_name = nm
                mk_pos = mm.start()
                mk_hint = g[max(0, mm.start() - 26):mm.end() + 10]
                break
    if mk_name:
        add(mk_pos, "新建文件夹 " + mk_name, "files.mkdir",
            {"path": _resolve_mkdir_path(g, mk_name, mk_hint)})

    # ---- 13.2) 重命名单个文件 ----
    mr = re.search(
        r"(?:把|将)?\s*(?:(?:桌面|下载(?:文件夹|目录)?|文档(?:文件夹|目录)?|图片(?:文件夹|目录)?|音乐(?:文件夹|目录)?|视频(?:文件夹|目录)?)\s*(?:上|里)?\s*的?\s*)?"
        r"[“\"']?([^\s，。；;、“”\"'/]*?\.(?:txt|md|json|csv|log|html?|xml|ya?ml|ini|conf|sh|py|js|ts|css|java|c|cpp|go|rs|png|jpe?g|webp|gif|pdf|docx?|xlsx?|pptx?|zip|tar|gz|7z|mp3|wav|mp4|mkv))[”\"']?\s*"
        r"(?:重命名为|重命名成|重命名|改名为|改名成|改名|更名为|更名|改为)\s*[“\"']?([^\s，。；;、“”\"'/]+)[”\"']?", g, re.I)
    if mr:
        old_name = mr.group(1).strip().strip("“”\"'")
        new_name = mr.group(2).strip().strip("“”\"'")
        if "." in new_name:
            mnew = re.match(r"(.+?\.[A-Za-z0-9]{1,8})", new_name)
            if mnew:
                new_name = mnew.group(1)
        elif "." in old_name:
            new_name += os.path.splitext(old_name)[1]
        if old_name and new_name and old_name != new_name:
            old_path = _resolve_named_path(g, old_name)
            if old_path:
                add(mr.start(), "把 %s 重命名为 %s" % (old_name, new_name), "files.rename",
                    {"path": old_path, "name": new_name})

    # ---- 13.3) 删除指定文件/文件夹（仅明确目标；不抢“整理并清理临时文件”的通用规则） ----
    if re.search(r"删除|删掉|移除|清理掉|清掉", g):
        dpos = re.search(r"删除|删掉|移除|清理掉|清掉", g).start()
        for dp, kind in _extract_delete_targets(g):
            add(dpos, "删除%s %s" % ("文件夹" if kind == "folder" else "文件", os.path.basename(dp)),
                "files.delete", {"path": dp})

    # ---- 13.4) 音乐音量与播放控制（非随机播放场景） ----
    if re.search(r"音乐|播放器|music", g, re.I):
        has_shuffle = any(t["op"] == "music.shuffle_volume" for _, t in found)
        mpos_m = re.search(r"音乐|播放器|music", g, re.I).start()
        if not has_shuffle:
            mv = re.search(r"(?:音量|volume)[^0-9]{0,12}(\d{1,3})\s*%?", g, re.I)
            if not mv:
                mv = re.search(r"(\d{1,3})\s*%", g)
            if mv:
                try:
                    vol = max(0, min(100, int(mv.group(1))))
                    add(mv.start(), "调整音乐音量到 %d%%" % vol, "music.set_volume", {"volume": vol})
                except Exception:
                    pass
            ctrl_rules = (
                ("pause", r"暂停(?:播放|音乐)?"),
                ("play", r"(?:继续|恢复)播放|播放(?!器)|放一点|放点|放一首|来一点"),
                ("next", r"下一首|切歌"),
                ("prev", r"上一首"),
            )
            for act, pat in ctrl_rules:
                mc = re.search(pat, g)
                if mc:
                    add(mc.start(), "音乐控制：" + act, "music.control", {"action": act})
                    break

    # 去重（相同 op + 相同关键参数）并按出现位置排序
    dedup = []
    seen = set()
    for pos, t in sorted(found, key=lambda x: x[0]):
        key = (t["op"], json.dumps(t["args"], ensure_ascii=False, sort_keys=True))
        if key in seen:
            continue
        seen.add(key)
        dedup.append(t)

    if not dedup:
        # 仅打开某个内置应用的简单任务
        m = re.search(r"(?:打开|启动|运行)\s*(?:一下)?\s*([\u4e00-\u9fffA-Za-z ]{1,12})", g)
        if m:
            raw = m.group(1).strip()
            app = _norm_app(raw)
            if app in ("about", "apps", "assistant", "browser", "calc", "compat", "defaults", "devices",
                       "devtools", "editor", "files", "guard", "image", "install", "market", "music", "net",
                       "ppt", "printer", "screenshot", "settings", "terminal", "transfer", "vault", "video"):
                return {"ir": IR_VERSION, "tasks": [{"title": "打开 " + app, "op": "app.open", "args": {"app": app}}]}
        return None
    return {"ir": IR_VERSION, "tasks": dedup}


def reconcile_ir(model_ir, rule_ir):
    """用规则编译器识别出的已知意图校对模型 IR：补齐遗漏 op、去掉重复/无关 op，保留模型给出的合法参数。"""
    if not rule_ir or not isinstance(rule_ir.get("tasks"), list) or not rule_ir["tasks"]:
        return model_ir, False, []
    m_tasks = list((model_ir or {}).get("tasks") or [])
    used = set()
    out = []
    added = []
    changed = False
    for rt in rule_ir["tasks"]:
        op = rt.get("op")
        match_idx = None
        for i, mt in enumerate(m_tasks):
            if i in used:
                continue
            if mt.get("op") == op:
                match_idx = i
                break
        if match_idx is not None:
            used.add(match_idx)
            out.append(m_tasks[match_idx])
        else:
            out.append(rt)
            added.append(op)
            changed = True
    rule_ops = {rt.get("op") for rt in rule_ir["tasks"]}
    for i, mt in enumerate(m_tasks):
        if i not in used and mt.get("op") in ("app.call", "notify") and mt.get("op") not in rule_ops:
            out.append(mt)
            used.add(i)
            changed = True
    if len(m_tasks) != len(used) or len(out) != len(m_tasks):
        changed = True
    return {"ir": IR_VERSION, "tasks": out}, changed, added


def compile_task_actions(task):
    """把规范化 IR task 确定性展开为底层语义动作列表 [(tool, args), ...]。"""
    op = task.get("op")
    a = task.get("args") or {}
    if op == "files.organize_desktop":
        return [
            ("open_app", {"app_id": "files"}),
            ("app_action", {"app": "files", "command": "organize", "args": {
                "root": a.get("root"), "report_path": a.get("report_path"),
                "cleanup_temp": a.get("cleanup_temp", True)}}),
        ]
    if op == "wallpaper.create_set":
        d = a.get("dir") or "/home/user/Desktop/壁纸"
        preview = os.path.join(d, "preview.png")
        return [
            ("open_app", {"app_id": "image"}),
            ("app_action", {"app": "image", "command": "create_wallpapers", "args": {
                "dir": d, "count": a.get("count", 3), "query": a.get("query", "柔和代码背景")}}),
            ("app_action", {"app": "image", "command": "open_path", "args": {"path": preview}}),
        ]
    if op == "browser.tidy_tabs":
        links = a.get("links_out") or "/home/user/Desktop/浏览器链接清单.txt"
        return [
            ("open_app", {"app_id": "browser"}),
            ("app_action", {"app": "browser", "command": "close_tabs", "args": {
                "duplicates": a.get("duplicates", True), "unused_days": a.get("unused_days", 7)}}),
            ("app_action", {"app": "browser", "command": "save_links", "args": {"path": links}}),
        ]
    if op == "browser.search_summary":
        path = a.get("path") or "/home/user/Desktop/b站摘要.txt"
        return [
            ("open_app", {"app_id": "browser"}),
            ("app_action", {"app": "browser", "command": "search", "args": {"query": a.get("query")}}),
            ("open_app", {"app_id": "editor"}),
            ("app_action", {"app": "editor", "command": "save_as",
                            "args": {"path": path, "text": "$BILIBILI_SUMMARY:%d" % int(a.get("count", 3))}}),
        ]
    if op == "editor.write_status":
        path = a.get("path") or "/home/user/Desktop/status.txt"
        return [
            ("open_app", {"app_id": "editor"}),
            ("app_action", {"app": "editor", "command": "save_as",
                            "args": {"path": path, "text": "$STATUS_TEXT"}}),
        ]
    if op == "files.rename_sequence":
        path = a.get("path") or "/home/user/Pictures"
        return [
            ("open_app", {"app_id": "files"}),
            ("app_action", {"app": "files", "command": "navigate", "args": {"path": path}}),
            ("app_action", {"app": "files", "command": "rename_sequence", "args": {
                "path": path, "ext": a.get("ext", ".png"), "prefix": a.get("prefix", "img_"),
                "start": a.get("start", 1), "digits": a.get("digits", 3),
                "order": a.get("order", "mtime_asc")}}),
        ]
    if op == "music.shuffle_volume":
        vol = a.get("volume", 35)
        return [
            ("open_app", {"app_id": "music"}),
            ("app_action", {"app": "music", "command": "shuffle", "args": {}}),
            ("app_action", {"app": "music", "command": "set_volume", "args": {"value": vol}}),
        ]
    if op == "terminal.system_report":
        path = a.get("path") or "/home/user/Desktop/system-report.txt"
        acts = [
            ("open_app", {"app_id": "terminal"}),
            ("app_action", {"app": "terminal", "command": "system_report", "args": {"path": path}}),
        ]
        if a.get("notify", True):
            acts.append(("notify", {
                "title": "系统状态报告已完成",
                "text": "磁盘、CPU、内存状态报告已保存到桌面 " + os.path.basename(path),
                "tone": "ok"}))
        return acts
    if op == "editor.create_card_html":
        path = a.get("path") or "/home/user/Desktop/card.html"
        return [
            ("open_app", {"app_id": "editor"}),
            ("app_action", {"app": "editor", "command": "create_card_html", "args": {"path": path}}),
            ("open_app", {"app_id": "browser"}),
            ("app_action", {"app": "browser", "command": "open_path", "args": {"path": path}}),
        ]
    if op == "files.find_large":
        out_path = a.get("out") or "/home/user/Desktop/large-files.txt"
        fargs = {"min_mb": a.get("min_mb", 10.0), "out": out_path}
        if a.get("paths"):
            fargs["paths"] = a.get("paths")
        elif a.get("path"):
            fargs["path"] = a.get("path")
        return [
            ("open_app", {"app_id": "files"}),
            ("app_action", {"app": "files", "command": "find_large", "args": fargs}),
        ]
    if op == "screenshot.capture":
        d = a.get("dir") or "/home/user/Desktop/screenshot"
        return [
            ("open_app", {"app_id": "screenshot"}),
            ("app_action", {"app": "screenshot", "command": "capture",
                            "args": {"dir": d, "prefix": a.get("prefix", "Screenshot")}}),
        ]
    if op == "settings.set_theme":
        return [
            ("open_app", {"app_id": "settings"}),
            ("app_action", {"app": "settings", "command": "set_theme",
                            "args": {"theme": a.get("theme", "dark")}}),
        ]
    if op == "settings.set_pref":
        return [
            ("open_app", {"app_id": "settings"}),
            ("app_action", {"app": "settings", "command": "set_pref",
                            "args": {"key": a.get("key"), "value": a.get("value")}}),
        ]
    if op == "settings.set_prefs":
        return [
            ("open_app", {"app_id": "settings"}),
            ("app_action", {"app": "settings", "command": "set_prefs",
                            "args": {"prefs": a.get("prefs") or {}}}),
        ]
    if op == "calc.evaluate":
        return [
            ("open_app", {"app_id": "calc"}),
            ("app_action", {"app": "calc", "command": "set_expression",
                            "args": {"expression": a.get("expression")}}),
        ]
    if op == "editor.write_text":
        path = a.get("path") or "/home/user/Desktop/article.txt"
        return [
            ("open_app", {"app_id": "editor"}),
            ("app_action", {"app": "editor", "command": "open_path", "args": {"path": path}}),
            ("app_action", {"app": "editor", "command": "set_text",
                            "args": {"text": a.get("text") or "$ARTICLE_TEXT",
                                     "min_chars": a.get("min_chars", 0)}}),
            ("app_action", {"app": "editor", "command": "save", "args": {}}),
        ]
    if op == "files.mkdir":
        return [
            ("open_app", {"app_id": "files"}),
            ("app_action", {"app": "files", "command": "mkdir", "args": {"path": a.get("path")}}),
        ]
    if op == "files.write_text":
        return [
            ("open_app", {"app_id": "files"}),
            ("app_action", {"app": "files", "command": "write_file", "args": {
                "path": a.get("path"), "content": a.get("content") or ""}}),
        ]
    if op == "files.rename":
        return [
            ("open_app", {"app_id": "files"}),
            ("app_action", {"app": "files", "command": "rename", "args": {
                "path": a.get("path"), "name": a.get("name")}}),
        ]
    if op == "files.delete":
        return [
            ("open_app", {"app_id": "files"}),
            ("app_action", {"app": "files", "command": "delete", "args": {"path": a.get("path")}}),
        ]
    if op == "music.set_volume":
        return [
            ("open_app", {"app_id": "music"}),
            ("app_action", {"app": "music", "command": "set_volume", "args": {"value": a.get("volume", 35)}}),
        ]
    if op == "music.control":
        act = a.get("action", "pause")
        cmd = {"pause": "pause", "play": "resume", "toggle": "toggle",
               "next": "next", "prev": "prev"}.get(act, "pause")
        return [
            ("open_app", {"app_id": "music"}),
            ("app_action", {"app": "music", "command": cmd, "args": {}}),
        ]
    if op == "app.call":
        return [
            ("open_app", {"app_id": a.get("app")}),
            ("app_action", {"app": a.get("app"), "command": a.get("command"), "args": a.get("args") or {}}),
        ]
    if op == "app.open":
        return [("open_app", {"app_id": a.get("app")})]
    if op == "notify":
        return [("notify", {"title": a.get("title"), "text": a.get("text"), "tone": a.get("tone", "ok")})]
    if op == "adaptive.run":
        return [("adaptive", {"goal": a.get("goal") or ""})]
    return []


def ir_preview_text(ir):
    """短文本形式的 IR，用于日志/报告。"""
    try:
        return json.dumps(ir, ensure_ascii=False, separators=(",", ":"))
    except Exception:
        return str(ir)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="ploxOS 工程语言 PloxIR v2 规则编译器/校验器")
    ap.add_argument("goal", nargs="?", default="", help="自然语言目标；输出规则编译的 IR")
    ap.add_argument("--check", help="校验一个 JSON 文件或字符串")
    args = ap.parse_args(argv)
    if args.check:
        text = open(args.check, encoding="utf-8").read() if os.path.isfile(args.check) else args.check
        ir, err = validate_ir(parse_ir_text(text))
        print(json.dumps({"ok": not err, "error": err, "ir": ir}, ensure_ascii=False, indent=2))
        return 0 if not err else 1
    if not args.goal:
        print(json.dumps({"ops": list(OPS), "version": IR_VERSION}, ensure_ascii=False, indent=2))
        return 0
    ir = nl_to_ir_rules(args.goal)
    print(json.dumps(ir, ensure_ascii=False, indent=2) if ir else "null")
    return 0 if ir else 1


if __name__ == "__main__":
    raise SystemExit(main())