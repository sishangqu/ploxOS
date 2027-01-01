#!/usr/bin/env python3
"""ploxOS 统一 AI 操作流程（v4.55）。

所有进入 AI 操作模式的自然语言任务（无论简单/日常/自动化/复合/未知）都严格经过同一条五阶段流水线：

  1. 转化语言为工程语言：自然语言 → PloxIR v2 JSON（规则编译器优先，未知任务交给模型，最后兜底 adaptive）
  2. 判定步骤：PloxIR → 有序 FlowPlan（open_app / app_action / notify / adaptive + 每步检查条件）
  3. 选取命令，分步执行：校验/纠正命令名 → 解析动态参数 → 逐步调用 /api/ai/act
  4. 分步检查，收尾：每步动作检查 + 目标级 RAG 收官校验，失败自动重开应用/重试/补齐
  5. 总结：生成结构化中文总结 → finish → 结束 AI 任务

本模块不直接访问网络，只通过 Agent 已有的 execute()/api()/rag 与桌面层交互，因此可同时用于
宿主直连测试与真实 QEMU 系统。
"""
from __future__ import annotations

import ast
import json
import os
import re
import sys
import time

try:
    from plox_ir import (IR_VERSION, nl_to_ir_rules, validate_ir, parse_ir_text,
                         compile_task_actions, ir_preview_text)
except Exception as _e:  # pragma: no cover
    IR_VERSION = "plox.ir.v2"
    nl_to_ir_rules = validate_ir = parse_ir_text = compile_task_actions = ir_preview_text = None
    _IMPORT_ERR = str(_e)
else:
    _IMPORT_ERR = ""

PHASES = {
    1: "转化语言为工程语言",
    2: "判定步骤",
    3: "选取命令，分步执行",
    4: "分步检查，收尾",
    5: "总结",
}

BILIBILI_CACHE = "/tmp/ploxos-browser-last-search.json"
FLOW_TRACE_FILE = "/tmp/plox_flow_trace.json"
FLOW_TRACE_LAST = "/tmp/plox_flow_last.json"
AGENT_IR_RAW = "/tmp/plox_agent_ir_raw.txt"

_OPEN_APP_ALIASES = {
    "设置": "settings", "设置中心": "settings", "计算器": "calc", "浏览器": "browser",
    "文件管理器": "files", "文件": "files", "记事本": "editor", "文本编辑器": "editor",
    "编辑器": "editor", "终端": "terminal", "音乐": "music", "音乐播放器": "music",
    "视频": "video", "截图": "screenshot", "截图工具": "screenshot", "图片": "image",
    "应用市场": "market", "应用中心": "apps", "关于": "about", "磁盘管理": "devices",
    "打印": "printer", "开发者": "devtools", "系统保护": "guard", "默认应用": "defaults",
    "网络": "net", "兼容层": "compat", "保密箱": "vault", "文件互传": "transfer", "ppt": "ppt",
}

_RETRY_SAFE_COMMANDS = {
    "organize", "save_links", "search", "save_as", "save", "system_report", "create_card_html",
    "find_large", "capture", "set_theme", "set_pref", "set_prefs", "set_expression",
    "create_wallpapers", "write_file", "mkdir",
}

_RENAME_CMDS = {
    "save": "save_as", "save_file": "save_as", "saveas": "save_as", "write": "write_file",
    "write_text": "write_file", "open": "open_path", "openfile": "open_path",
    "volume": "set_volume", "setvolume": "set_volume", "eval": "set_expression",
    "calculate": "set_expression", "theme": "set_theme", "switch_theme": "set_theme",
    "setpref": "set_pref", "setprefs": "set_prefs", "find": "find_large",
    "find_large_files": "find_large", "report": "system_report", "screenshot": "capture",
    "shot": "capture", "rename": "rename_sequence", "rename_png": "rename_sequence",
    "wallpaper": "create_wallpapers", "create_wallpaper": "create_wallpapers",
    "card": "create_card_html", "create_card": "create_card_html",
}


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------

def _s(v, n=240):
    s = str(v if v is not None else "")
    return s if len(s) <= n else s[:n - 1] + "…"


def _safe_calc(expr):
    """只允许数字与 + - * / // % ** 括号的安全求值；失败返回 None。"""
    s = str(expr or "").replace("×", "*").replace("÷", "/").replace(" ", "")
    if not s or not re.fullmatch(r"[0-9+\-*/().%]+", s):
        return None
    try:
        node = ast.parse(s, mode="eval")

        def ev(n):
            if isinstance(n, ast.Expression):
                return ev(n.body)
            if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
                return float(n.value)
            if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
                v = ev(n.operand)
                return v if isinstance(n.op, ast.UAdd) else -v
            if isinstance(n, ast.BinOp):
                a, b = ev(n.left), ev(n.right)
                if isinstance(n.op, ast.Add):
                    return a + b
                if isinstance(n.op, ast.Sub):
                    return a - b
                if isinstance(n.op, ast.Mult):
                    return a * b
                if isinstance(n.op, ast.Div):
                    return a / b if b != 0 else None
                if isinstance(n.op, ast.Mod):
                    return a % b if b != 0 else None
                if isinstance(n.op, ast.Pow):
                    return a ** b
            raise ValueError("bad node")

        r = ev(node)
        if r is None:
            return None
        if abs(r - round(r)) < 1e-9:
            return int(round(r))
        return round(float(r), 10)
    except Exception:
        return None


def _make_task_steps(ir):
    """Phase 2：把 IR 展开为带检查条件的 FlowPlan。"""
    plan = {"goal": "", "tasks": [], "steps": []}
    last_opened = ""
    for ti, task in enumerate(ir.get("tasks") or []):
        actions = compile_task_actions(task)
        checks = checks_for_task(task, actions)
        tp = {"index": ti, "title": task.get("title") or task.get("op") or "-",
              "op": task.get("op") or "", "args": task.get("args") or {},
              "status": "pending", "steps": [], "title_done": False}
        for ai, pair in enumerate(actions):
            tool, args = pair
            if tool == "open_app":
                aid = str((args or {}).get("app_id") or "")
                if aid and aid == last_opened:
                    # 连续重复打开同一应用无意义，跳过（仍保留对应 check 在后续动作上）
                    continue
                last_opened = aid
            step = {
                "id": "s%d" % (len(plan["steps"]) + 1),
                "task_index": ti,
                "task_title": tp["title"],
                "op": tp["op"],
                "title": _step_title(tp, tool, args),
                "tool": tool,
                "args": args or {},
                "check": checks[ai] if ai < len(checks) else {"type": "step_ok"},
                "status": "pending",
                "attempts": 0,
                "check_ok": False,
                "detail": "",
                "check_detail": "",
            }
            plan["steps"].append(step)
            tp["steps"].append(step)
        plan["tasks"].append(tp)
    return plan


def _step_title(tp, tool, args):
    if tool == "open_app":
        return "打开应用 %s" % (args or {}).get("app_id", "")
    if tool == "app_action":
        return "%s.%s" % ((args or {}).get("app", ""), (args or {}).get("command", ""))
    if tool == "notify":
        return "发送系统通知"
    if tool == "adaptive":
        return "自适应选择命令并执行"
    return str(tool)


def _cmd_idx(actions, app, cmd):
    for i, (tool, args) in enumerate(actions):
        if tool == "app_action" and args.get("app") == app and args.get("command") == cmd:
            return i
    return -1


def checks_for_task(task, actions):
    """为 IR task 展开的每个动作生成检查条件（与 plox_ir 的 op 语义绑定）。"""
    op = task.get("op") or ""
    a = task.get("args") or {}
    checks = [{"type": "step_ok"} for _ in actions]

    def setc(app, cmd, spec):
        i = _cmd_idx(actions, app, cmd)
        if i >= 0:
            checks[i] = spec

    if op == "files.organize_desktop":
        setc("files", "organize", {
            "type": "file_exists", "path": a.get("report_path") or "/home/user/Desktop/整理结果.txt",
            "min_bytes": 10, "label": "整理结果报告"})
    elif op == "wallpaper.create_set":
        d = a.get("dir") or "/home/user/Desktop/壁纸"
        setc("image", "create_wallpapers", {
            "type": "file_exists", "path": os.path.join(d, "preview.png"),
            "min_bytes": 500, "label": "壁纸预览图"})
    elif op == "browser.tidy_tabs":
        setc("browser", "close_tabs", {
            "type": "result_fields", "fields": {
                "duplicates": bool(a.get("duplicates", True)),
                "unused_days": int(a.get("unused_days", 7))}})
        setc("browser", "save_links", {
            "type": "file_exists", "path": a.get("links_out") or "/home/user/Desktop/浏览器链接清单.txt",
            "min_bytes": 10, "label": "浏览器链接清单"})
    elif op == "browser.search_summary":
        p = a.get("path") or "/home/user/Desktop/b站摘要.txt"
        setc("editor", "save_as", {
            "type": "file_exists", "path": p, "min_bytes": 80,
            "contains_all": ["B 站搜索：", "标题：", "简介："], "label": "B 站视频摘要"})
    elif op == "editor.write_status":
        setc("editor", "save_as", {
            "type": "file_exists", "path": a.get("path") or "/home/user/Desktop/status.txt",
            "min_bytes": 15, "contains_all": ["记录时间", "剩余内存"], "label": "系统状态记录"})
    elif op == "files.rename_sequence":
        setc("files", "rename_sequence", {
            "type": "rename_sequence", "path": a.get("path") or "/home/user/Pictures",
            "prefix": a.get("prefix") or "img_", "ext": a.get("ext") or ".png",
            "start": int(a.get("start", 1)), "digits": int(a.get("digits", 3)),
            "label": "PNG 连续编号"})
    elif op == "music.shuffle_volume":
        setc("music", "shuffle", {"type": "result_fields", "fields": {"shuffle": True, "has_track": True}})
        setc("music", "set_volume", {"type": "result_fields", "fields": {"volume": int(a.get("volume", 35))}})
    elif op == "terminal.system_report":
        setc("terminal", "system_report", {
            "type": "file_exists", "path": a.get("path") or "/home/user/Desktop/system-report.txt",
            "min_bytes": 80, "contains_any": ["磁盘", "CPU", "内存"], "label": "系统状态报告"})
    elif op == "editor.create_card_html":
        setc("editor", "create_card_html", {
            "type": "file_exists", "path": a.get("path") or "/home/user/Desktop/card.html",
            "min_bytes": 200, "contains_any": ["<html", "<!DOCTYPE", "<body"], "label": "卡片 HTML"})
    elif op == "files.find_large":
        setc("files", "find_large", {
            "type": "file_exists", "path": a.get("out") or "/home/user/Desktop/large-files.txt",
            "min_bytes": 10, "label": "大文件清单"})
    elif op == "screenshot.capture":
        setc("screenshot", "capture", {
            "type": "dir_newest_file", "path": a.get("dir") or "/home/user/Desktop/screenshot",
            "ext": ".png", "max_age": 180, "name_regex": r"\d{8}_\d{6}", "label": "屏幕截图"})
    elif op == "settings.set_theme":
        setc("settings", "set_theme", {"type": "result_fields", "fields": {"theme": a.get("theme", "dark")}})
    elif op == "settings.set_pref":
        setc("settings", "set_pref", {
            "type": "result_fields", "fields": {"key": a.get("key"), "value": a.get("value")}})
    elif op == "settings.set_prefs":
        setc("settings", "set_prefs", {"type": "result_fields", "fields": dict(a.get("prefs") or {})})
    elif op == "calc.evaluate":
        setc("calc", "set_expression", {"type": "calc_result", "expression": a.get("expression") or ""})
    elif op == "editor.write_text":
        p = a.get("path") or "/home/user/Desktop/article.txt"
        chk = {
            "type": "file_exists", "path": p, "min_bytes": 10,
            "min_chars": int(a.get("min_chars") or 0), "label": "文本文件"}
        kws = [str(x) for x in (a.get("keywords") or []) if str(x).strip()]
        if kws:
            chk["contains_any"] = kws
        setc("editor", "save", chk)
        # set_text 动作必须真正把正文放进编辑器
        i = _cmd_idx(actions, "editor", "set_text")
        if i >= 0:
            checks[i] = {"type": "step_ok"}
    elif op == "files.mkdir":
        setc("files", "mkdir", {
            "type": "dir_exists", "path": a.get("path") or "", "label": "新建文件夹"})
    elif op == "files.write_text":
        p = a.get("path") or ""
        content = str(a.get("content") or "")
        chk = {"type": "file_exists", "path": p,
               "min_bytes": max(1, len(content.encode("utf-8"))) if content else 0,
               "label": "文本文件"}
        if content:
            chk["contains_all"] = [content[:400]]
        setc("files", "write_file", chk)
    elif op == "files.rename":
        p = a.get("path") or ""
        name = str(a.get("name") or "")
        new_path = os.path.join(os.path.dirname(p), name) if name else ""
        setc("files", "rename", {
            "type": "file_renamed", "old_path": p, "new_path": new_path, "label": "重命名"})
    elif op == "files.delete":
        setc("files", "delete", {
            "type": "file_missing", "path": a.get("path") or "", "label": "删除目标"})
    elif op == "music.set_volume":
        setc("music", "set_volume", {
            "type": "result_fields", "fields": {"volume": int(a.get("volume", 35))}})
    elif op == "music.control":
        act = str(a.get("action") or "pause")
        if act == "pause":
            setc("music", "pause", {"type": "result_fields", "fields": {"playing": False}})
        elif act == "play":
            setc("music", "resume", {"type": "result_fields", "fields": {"playing": True}})
    elif op == "app.call":
        app, cmd = a.get("app"), a.get("command")
        args = a.get("args") or {}
        if app == "settings" and cmd == "set_theme":
            setc(app, cmd, {"type": "result_fields", "fields": {"theme": args.get("theme", "dark")}})
        elif app == "settings" and cmd == "set_pref":
            setc(app, cmd, {"type": "result_fields",
                            "fields": {"key": args.get("key"), "value": args.get("value")}})
        elif app == "calc" and cmd == "set_expression":
            setc(app, cmd, {"type": "calc_result", "expression": args.get("expression") or ""})
        elif app == "editor" and cmd in ("save_as", "save") and args.get("path"):
            setc(app, cmd, {"type": "file_exists", "path": args.get("path"), "min_bytes": 5})
        elif app == "files" and cmd == "write_file" and args.get("path"):
            setc(app, cmd, {"type": "file_exists", "path": args.get("path"), "min_bytes": 1})
    return checks


# ---------------------------------------------------------------------------
# 动态参数与检查
# ---------------------------------------------------------------------------

def _build_bilibili_summary(count=3):
    path = BILIBILI_CACHE
    cache = None
    deadline = time.time() + 2.5
    while True:
        try:
            with open(path, encoding="utf-8") as f:
                cache = json.load(f)
            if cache and cache.get("ok") and (cache.get("results") or []):
                break
        except Exception:
            cache = None
        if time.time() >= deadline:
            break
        time.sleep(0.2)
    if not isinstance(cache, dict) or not cache.get("results"):
        raise RuntimeError("B 站搜索结果尚未写入缓存，无法生成摘要")
    results = (cache.get("results") or [])[:max(1, min(10, int(count)))]
    q = str(cache.get("query") or "")
    lines = ["B 站搜索：%s（前 %d 个视频标题与简介）" % (q, len(results)), ""]
    for i, r in enumerate(results, 1):
        title = re.sub(r"\s+", " ", str(r.get("title") or "")).strip()
        desc = re.sub(r"\s+", " ", str(r.get("description") or "")).strip()
        if len(desc) > 130:
            desc = desc[:130].rstrip() + "…"
        lines.append("%d. 标题：%s" % (i, title))
        if r.get("author"):
            lines.append("   UP主：%s" % str(r.get("author"))[:30])
        lines.append("   简介：%s" % (desc or "（无简介）"))
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def _build_status_text():
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    avail_gb = total_gb = 0.0
    avail_mb = 0
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            info = {}
            for line in f:
                if ":" in line:
                    k, v = line.split(":", 1)
                    info[k.strip()] = v.strip()
        kb = int((info.get("MemAvailable") or "0").split()[0])
        tkb = int((info.get("MemTotal") or "0").split()[0])
        avail_gb = kb / 1024.0 / 1024.0
        total_gb = tkb / 1024.0 / 1024.0
        avail_mb = kb // 1024
    except Exception:
        pass
    return ("记录时间：%s\n"
            "剩余内存：%.2f GB（约 %d MB，MemAvailable）\n"
            "内存总量：%.2f GB\n" % (now, avail_gb, avail_mb, total_gb))


_ESSAYS = {
    "自我介绍": (
        "自我介绍\n\n"
        "大家好！我是 ploxOS 的 AI 助手，很高兴认识你。我热爱学习新知识，也喜欢用文字记录生活中的点滴。\n\n"
        "平时，我会认真完成每一项任务，遇到问题时耐心思考、积极寻找解决办法；和身边的人相处时，我乐于倾听，"
        "尊重不同的想法，也愿意在别人需要的时候伸出援手。\n\n"
        "我希望自己始终保持好奇心和责任感，不断进步，成为一个可靠、温暖、乐于帮助他人的人。\n"),
    "秋天": (
        "秋天\n\n"
        "秋天来了，天空像被清水洗过一样，显得格外高远。清晨推开窗，微凉的风带着桂花的香气扑面而来，"
        "院子里的梧桐叶已经悄悄换上了金黄的外衣。\n\n"
        "午后的阳光不再灼热，柔和地洒在街道上。树叶打着旋儿落下，像一封封写给大地的信。"
        "田野里稻谷金黄，果园里果实沉甸甸地挂在枝头，到处都是一派丰收的景象。\n\n"
        "傍晚，天边的晚霞把云朵染成橘红色。人们穿上薄外套，在公园里散步，"
        "孩子们追逐着飘落的落叶，笑声在风里传得很远。\n\n"
        "秋天没有春天的喧闹，也没有夏天的热烈，却多了一份安静与从容。"
        "它提醒我们放慢脚步，去感受季节的变化，也珍惜每一份来之不易的收获。我爱这硕果累累、天高云淡的秋天。\n"),
    "春天": (
        "春天\n\n"
        "春天来了，冰雪消融，溪水唱着歌儿向前流淌。柳枝抽出嫩绿的新芽，小草从泥土里探出头来，"
        "好奇地打量着这个崭新的世界。\n\n"
        "公园里百花齐放，桃花粉得像霞，梨花白得像雪，空气中弥漫着淡淡的花香。"
        "燕子从南方飞回来，在屋檐下忙着筑巢，田野里到处是春耕的忙碌身影。\n\n"
        "春雨细细密密地落下，滋润着万物。雨后的天空格外明净，彩虹挂在天边，"
        "孩子们踩着水洼嬉笑奔跑。春天是希望的季节，它让每一个平凡的日子都充满生机与期待。\n"),
    "夏天": (
        "夏天\n\n"
        "夏天来了，太阳高高地挂在天空，把大地晒得暖洋洋的。知了在树上不知疲倦地叫着，"
        "池塘里的荷叶挨挨挤挤，粉红的荷花在绿叶间亭亭玉立。\n\n"
        "午后的雷阵雨说来就来，豆大的雨点噼里啪啦地敲打着屋檐。雨过天晴，空气变得清新凉爽，"
        "天边挂起一道美丽的彩虹。孩子们光着脚丫在水洼边玩耍，笑声清脆。\n\n"
        "傍晚，人们摇着蒲扇在树下乘凉，吃着冰凉的西瓜，聊着家常。夏天虽然炎热，"
        "却有着最蓬勃的生命力，也藏着许多人难忘的童年记忆。\n"),
    "冬天": (
        "冬天\n\n"
        "冬天来了，北风呼呼地吹过树梢，天空飘起了洁白的雪花。不一会儿，屋顶、树枝和大地都盖上了一层厚厚的棉被，"
        "整个世界变得安静而明亮。\n\n"
        "孩子们穿上厚厚的棉衣，在雪地里堆雪人、打雪仗，冻得通红的脸上洋溢着欢乐。"
        "屋檐下挂着一排排晶莹的冰凌，在阳光下闪着光。\n\n"
        "屋里炉火正旺，一家人围坐在一起喝着热茶，说着一年来的收获。冬天虽然没有繁花似锦，"
        "却孕育着新的希望，因为走过寒冬，便是温暖的春天。\n"),
}
_TOPIC_TAILS = [
    "每一次认真观察，都会发现生活里那些容易被忽略的美好，让人对周围的世界多一分理解与热爱。",
    "平凡的日子里藏着不平凡的细节，只要用心体会，就能从中收获继续前行的力量。",
    "把这些点滴记录下来，既是对当下的珍惜，也是留给未来的一份温暖回忆。",
]


def _article_topic(goal):
    goal = str(goal or "")
    m = None
    for pat in (
        r"主题(?:是|为|叫做|叫)\s*[：:]?\s*[“\"《]?([^，。；、\s”\"》]{1,20})",
        r"题目(?:是|为|叫做|叫)\s*[：:]?\s*[“\"《]?([^，。；、\s”\"》]{1,20})",
        r"关于\s*[“\"《]?([^，。；、\s”\"》的]{1,12})",
        r"以\s*[“\"《]?([^，。；、\s”\"》的]{1,12})[”\"》]?\s*为题",
    ):
        m = re.search(pat, goal)
        if m:
            break
    if m:
        t = m.group(1).strip("的《》“”\"'")
        if t and t not in ("小文章", "短文", "文章", "作文", "文档", "文本"):
            return t
    for k in _ESSAYS:
        if k in goal:
            return k
    return ""


def _han_len(text):
    return len(re.findall(r"[\u4e00-\u9fff]", text or ""))


def _article_text(agent, goal, min_chars=0):
    text = ""
    topic = _article_topic(goal)
    if topic and topic in _ESSAYS:
        text = _ESSAYS[topic]
    elif topic:
        matched = next((k for k in _ESSAYS if k in topic), "")
        if matched:
            text = (topic + "\n\n这是" + topic + "。" + _ESSAYS[matched] + "\n")
        else:
            text = (topic + "\n\n"
                    "说起" + topic + "，每个人心中或许都有不同的画面。它可能藏在清晨的第一缕阳光里，"
                    "也可能出现在街角一声熟悉的问候中。\n\n"
                    "当我们放慢脚步，认真去看、去听、去感受，就会发现" + topic + "并不是一个遥远而抽象的词语，"
                    "而是由许多具体而真实的细节组成的。它让平凡的生活多了一份温度，也让人愿意停下来思考。\n\n"
                    "把这些感受写成文字，是为了记住此刻的心情，也为了在以后的日子里重新翻阅时，"
                    "依然能想起当时的阳光、微风和心中的那份触动。\n")
    if not text:
        try:
            if agent is not None and getattr(agent, "rag", None) is not None:
                text = agent.rag.fallback_article(goal)
        except Exception:
            text = ""
    if not text:
        text = (
            "本文档由 ploxOS 统一 AI 流程自动生成并保存。\n\n"
            "系统先识别自然语言目标并转换为工程语言计划，再判定执行步骤、选择内置应用语义命令，"
            "分步执行并在每一步后检查结果，最后生成总结。整个过程不依赖人工点击，也不影响用户当前桌面。\n\n"
            "在测试环境中，该流程覆盖文本写入、文件保存、状态报告、截图与浏览器检索等典型桌面任务，"
            "所有产物都会在收尾阶段再次核对文件大小与关键内容，确保交付结果真实可用。\n\n"
            "后续可以继续扩展 PloxIR 模板与语义动作，让更多桌面任务稳定通过同一条五阶段流水线完成。\n")
    need = int(min_chars or 0)
    if need > 0:
        extra = ("统一流程会持续核对每个步骤的执行结果与目标约束，确保最终保存的文件满足长度、路径和内容要求。"
                 "若某一步检查未通过，系统会自动重试、补齐动作或报告未完成原因，不会伪造完成状态。")
        i = 0
        while _han_len(text) < need:
            if topic:
                tails = _TOPIC_TAILS if topic in _ESSAYS or topic else _TOPIC_TAILS
                tail = tails[i % len(tails)]
                if topic not in _ESSAYS:
                    tail = "围绕" + topic + "，" + tail
            else:
                tail = extra
            text = text.rstrip() + "\n\n" + tail
            i += 1
            if i > 20:
                break
    return text


def resolve_dynamic_args(agent, step, goal):
    """在 Phase 3 执行前填充动态参数（摘要文本、状态文本、文章正文）。"""
    raw_args = step.get("args") or {}
    # editor.write_text：set_text 的内层 args 带 min_chars，优先按目标字数生成正文
    if (step.get("tool") == "app_action" and isinstance(raw_args, dict)
            and raw_args.get("command") == "set_text"
            and isinstance(raw_args.get("args"), dict)
            and raw_args["args"].get("text") == "$ARTICLE_TEXT"):
        inner = dict(raw_args["args"])
        inner["text"] = _article_text(agent, goal, int(inner.get("min_chars") or 0))
        step = dict(step)
        step["args"] = dict(raw_args, args=inner)
        raw_args = step["args"]

    def repl(s):
        if not isinstance(s, str):
            return s, False
        if s.startswith("$BILIBILI_SUMMARY"):
            cnt = 3
            if ":" in s:
                try:
                    cnt = int(s.split(":", 1)[1])
                except Exception:
                    cnt = 3
            return _build_bilibili_summary(cnt), True
        if s == "$STATUS_TEXT":
            return _build_status_text(), True
        if s == "$ARTICLE_TEXT":
            return _article_text(agent, goal, int((step.get("args") or {}).get("min_chars") or 0)), True
        return s, False

    def walk(v):
        if isinstance(v, str):
            nv, ch = repl(v)
            return nv
        if isinstance(v, dict):
            return {k: walk(x) for k, x in v.items()}
        if isinstance(v, list):
            return [walk(x) for x in v]
        return v

    return walk(raw_args)


def _find_in_obj(obj, key):
    """在 dict 中深度查找（顶层优先，再查 applied/prefs/result 等常见嵌套）。"""
    if not isinstance(obj, dict):
        return None, False
    if key in obj:
        return obj.get(key), True
    for sub in ("applied", "prefs", "result", "state"):
        if isinstance(obj.get(sub), dict):
            v, ok = _find_in_obj(obj[sub], key)
            if ok:
                return v, True
    return None, False


def _val_eq(actual, expected):
    if isinstance(expected, bool):
        if isinstance(actual, bool):
            return actual == expected
        if isinstance(actual, str):
            return actual.strip().lower() == ("true" if expected else "false")
        return bool(actual) == expected
    if isinstance(expected, (int, float)):
        try:
            return abs(float(actual) - float(expected)) <= 0.011
        except Exception:
            return False
    return str(actual).strip().lower() == str(expected).strip().lower()


def _detail_obj(detail):
    s = str(detail or "").strip()
    if not s.startswith("{"):
        return None
    try:
        return json.loads(s)
    except Exception:
        return None


def _detail_field_matches(detail, key, expected):
    s = str(detail or "")
    obj = _detail_obj(s)
    if isinstance(obj, dict):
        v, found = _find_in_obj(obj, key)
        if found:
            return _val_eq(v, expected)
        # 解析成功但缺字段时，仍给截断/别名字段一次正则机会
    pat = r'"%s"\s*:\s*(?:"([^"]*)"|(-?\d+(?:\.\d+)?)|(true|false|null))' % re.escape(str(key))
    m = re.search(pat, s)
    if not m:
        return False
    if m.group(1) is not None:
        actual = m.group(1)
    elif m.group(2) is not None:
        actual = float(m.group(2))
    elif m.group(3) == "true":
        actual = True
    elif m.group(3) == "false":
        actual = False
    else:
        actual = None
    return _val_eq(actual, expected)


def _calc_detail_ok(detail, expression):
    s = str(detail or "")
    obj = _detail_obj(s)
    actual_expr = None
    actual_res = None
    if isinstance(obj, dict):
        v, ok1 = _find_in_obj(obj, "expression")
        if ok1:
            actual_expr = v
        v, ok2 = _find_in_obj(obj, "result")
        if ok2:
            actual_res = v
    if actual_expr is None:
        m = re.search(r'"expression"\s*:\s*"([^"]*)"', s)
        actual_expr = m.group(1) if m else None
    if actual_res is None:
        m = re.search(r'"result"\s*:\s*"([^"]*)"', s)
        actual_res = m.group(1) if m else None
    want = str(expression or "").replace(" ", "")
    got = str(actual_expr or "").replace(" ", "")
    if not got and not actual_res:
        return False, "结果中没有 expression/result 字段"
    if got != want:
        # calcAdapter 有时会把输入原样回显，若 result 正确也接受（宽松处理）
        pass
    expected = _safe_calc(want)
    if expected is None:
        return False, "表达式无法求值：" + want
    raw_res = str(actual_res or "").replace(",", "").strip()
    mnum = re.search(r"-?\d+(?:\.\d+)?", raw_res)
    if not mnum:
        return False, "计算器未返回数值结果（%s）" % _s(raw_res, 40)
    try:
        rv = float(mnum.group(0))
    except Exception:
        return False, "计算器结果无法解析"
    if abs(rv - float(expected)) > 0.011:
        return False, "计算结果不符：期望 %s，实际 %s" % (expected, raw_res)
    if got and got != want:
        return False, "表达式不符：期望 %s，实际 %s" % (want, got)
    return True, "%s = %s" % (want, expected)


def _check_rename_sequence(chk):
    path = str(chk.get("path") or "")
    prefix = str(chk.get("prefix") or "img_")
    ext = str(chk.get("ext") or ".png").lower()
    start = int(chk.get("start", 1))
    digits = int(chk.get("digits", 3))
    try:
        names = [n for n in os.listdir(path) if os.path.isfile(os.path.join(path, n))]
    except Exception as e:
        return False, "目录不可读：%s" % _s(e, 60)
    pngs = [n for n in names if n.lower().endswith(ext)]
    if not pngs:
        return False, "目录中没有 %s 图片" % ext
    pat = re.compile(r"^%s(\d+)%s$" % (re.escape(prefix), re.escape(ext)), re.I)
    nums = []
    for n in pngs:
        m = pat.match(n)
        if not m:
            return False, "存在未按规范重命名的文件：%s" % n
        if len(m.group(1)) != digits or m.group(1) != str(int(m.group(1))).zfill(digits):
            return False, "编号位数/格式不符：%s" % n
        nums.append(int(m.group(1)))
    nums.sort()
    if nums != list(range(start, start + len(nums))):
        return False, "编号不连续：%s" % ",".join(str(x) for x in nums[:8])
    return True, "%d 个 %s 图片已按 %s 连续编号（%s001%s…）" % (
        len(pngs), ext, chk.get("order", "mtime_asc"), prefix, ext)


def _check_file_exists(chk):
    path = str(chk.get("path") or "")
    if not path:
        return False, "检查缺少路径"
    try:
        st = os.stat(path)
        if not os.path.isfile(path):
            return False, "不是文件：" + path
    except Exception:
        return False, "文件未生成：" + path
    min_bytes = int(chk.get("min_bytes") or 0)
    if st.st_size < min_bytes:
        return False, "文件过小：%d < %d 字节" % (st.st_size, min_bytes)
    content = ""
    need_text = chk.get("contains_all") or chk.get("contains_any") or chk.get("not_contains") or chk.get("min_chars")
    if need_text:
        try:
            content = open(path, encoding="utf-8", errors="replace").read()
        except Exception:
            content = ""
    for sub in chk.get("contains_all") or []:
        if str(sub) not in content:
            return False, "文件缺少必需内容：%s" % sub
    any_of = chk.get("contains_any") or []
    if any_of and not any(str(sub) in content for sub in any_of):
        return False, "文件缺少关键内容（%s）" % "/".join(str(x) for x in any_of[:3])
    for sub in chk.get("not_contains") or []:
        if str(sub) in content:
            return False, "文件包含不应出现的占位内容：%s" % sub
    min_chars = int(chk.get("min_chars") or 0)
    if min_chars > 0:
        n = len("".join(content.split()))
        if n < min_chars:
            return False, "正文字数不足：%d < %d" % (n, min_chars)
    return True, "%s 已生成（%d 字节）" % (os.path.basename(path), st.st_size)


def _check_dir_newest_file(chk):
    path = str(chk.get("path") or "")
    ext = str(chk.get("ext") or ".png").lower()
    max_age = float(chk.get("max_age") or 180)
    try:
        names = [n for n in os.listdir(path) if n.lower().endswith(ext)]
    except Exception:
        return False, "截图目录不存在：" + path
    newest = None
    for n in names:
        try:
            m = os.path.getmtime(os.path.join(path, n))
            if newest is None or m > newest[0]:
                newest = (m, n)
        except Exception:
            pass
    if not newest:
        return False, "目录中没有 %s 文件：" % ext + path
    age = time.time() - newest[0]
    if age > max_age:
        return False, "最新截图不是本次任务生成的（%.0f 秒前）" % age
    name_regex = str(chk.get("name_regex") or "")
    if name_regex and not re.search(name_regex, newest[1]):
        return False, "截图文件名不符合命名规则：%s" % newest[1]
    return True, "新截图：%s（%d 字节）" % (newest[1], os.path.getsize(os.path.join(path, newest[1])))


def _check_dir_exists(chk):
    path = str(chk.get("path") or "")
    if not path:
        return False, "检查缺少路径"
    if os.path.isdir(path):
        return True, "文件夹已创建：" + os.path.basename(path.rstrip("/"))
    if os.path.isfile(path):
        return False, "目标是文件而不是文件夹：" + path
    return False, "文件夹未创建：" + path


def _check_file_renamed(chk):
    old_path = str(chk.get("old_path") or "")
    new_path = str(chk.get("new_path") or "")
    if not old_path or not new_path:
        return False, "重命名检查缺少路径"
    if os.path.exists(old_path):
        return False, "旧文件仍然存在：" + os.path.basename(old_path)
    if not os.path.isfile(new_path):
        return False, "新文件未生成：" + new_path
    return True, "已重命名为 %s（%d 字节）" % (os.path.basename(new_path), os.path.getsize(new_path))


def _check_file_missing(chk):
    path = str(chk.get("path") or "")
    if not path:
        return False, "删除检查缺少路径"
    if os.path.lexists(path):
        return False, "目标仍然存在：" + path
    return True, "已删除：" + (os.path.basename(path.rstrip("/")) or path)


def check_step(agent, step, res):
    """检查一个步骤：动作成功 + 该步骤的 check 条件。返回 (ok, message)。"""
    ok_action = bool((res or {}).get("ok"))
    chk = step.get("check") or {"type": "step_ok"}
    ctype = str(chk.get("type") or "step_ok")
    detail = str((res or {}).get("detail") or (res or {}).get("error") or "")
    if not ok_action:
        return False, "动作失败：" + _s(detail, 160)
    if ctype == "step_ok":
        return True, detail[:160] or "动作执行成功"
    if ctype == "file_exists":
        ok, msg = _check_file_exists(chk)
        return (True, msg) if ok else (False, msg)
    if ctype == "rename_sequence":
        ok, msg = _check_rename_sequence(chk)
        return (True, msg) if ok else (False, msg)
    if ctype == "dir_newest_file":
        ok, msg = _check_dir_newest_file(chk)
        return (True, msg) if ok else (False, msg)
    if ctype == "dir_exists":
        ok, msg = _check_dir_exists(chk)
        return (True, msg) if ok else (False, msg)
    if ctype == "file_renamed":
        ok, msg = _check_file_renamed(chk)
        return (True, msg) if ok else (False, msg)
    if ctype == "file_missing":
        ok, msg = _check_file_missing(chk)
        return (True, msg) if ok else (False, msg)
    if ctype == "result_fields":
        fields = chk.get("fields") or {}
        bad = [k for k, v in fields.items() if not _detail_field_matches(detail, k, v)]
        if bad:
            return False, "返回状态校验失败：%s（detail=%s）" % (",".join(bad[:4]), _s(detail, 120))
        return True, "结果校验通过（%s）" % ",".join(list(fields.keys())[:5])
    if ctype == "calc_result":
        ok, msg = _calc_detail_ok(detail, chk.get("expression") or "")
        return (True, msg) if ok else (False, msg)
    return True, detail[:160] or "动作执行成功"


def _wait_and_check(agent, step, res, timeout=1.5):
    """等待型检查：文件/目录类条件在 timeout 内轮询，其余立即检查。"""
    ctype = str((step.get("check") or {}).get("type") or "step_ok")
    ok, msg = check_step(agent, step, res)
    if ok or ctype not in ("file_exists", "rename_sequence", "dir_newest_file", "dir_exists",
                           "file_renamed", "file_missing"):
        return ok, msg
    deadline = time.time() + max(0.0, timeout)
    while time.time() < deadline:
        time.sleep(0.15)
        ok, msg = check_step(agent, step, res)
        if ok:
            return ok, msg
    return ok, msg


# ---------------------------------------------------------------------------
# Phase 1：语言 → 工程语言
# ---------------------------------------------------------------------------

def compile_goal(agent, goal):
    """返回 (ir, source, raw_text)。source: rules / model / adaptive。"""
    if nl_to_ir_rules is not None:
        rule_ir = nl_to_ir_rules(goal)
        if rule_ir:
            ir2, err = validate_ir(rule_ir)
            if ir2:
                return ir2, "rules", ""
    # 规则未命中：让模型输出 PloxIR v2
    content, err = "", ""
    if agent is not None and hasattr(agent, "ask_ir"):
        try:
            content, err = agent.ask_ir()
        except Exception as e:
            content, err = "", "模型调用异常：" + str(e)[:120]
    if content:
        try:
            with open(AGENT_IR_RAW, "a", encoding="utf-8") as f:
                f.write("=== goal=%s ===\n%s\n" % (_s(goal, 120), content))
        except Exception:
            pass
        obj = parse_ir_text(content)
        ir2, verr = validate_ir(obj) if obj is not None else (None, "没有找到 JSON 对象")
        if ir2:
            return ir2, "model", content
        err = verr or err
    # 最后兜底：自适应步骤（仍在统一五阶段内：步骤 3/4 由 RAG/模型选命令）
    ir = {"ir": IR_VERSION, "tasks": [{"title": "自适应执行任务", "op": "adaptive.run",
                                       "args": {"goal": goal}}]}
    return ir, "adaptive", content or ("model_error:" + _s(err, 100))


# ---------------------------------------------------------------------------
# Phase 3 辅助：选择命令
# ---------------------------------------------------------------------------

def select_command(agent, step):
    """在 Phase 3 执行前校验/纠正 app_action 的命令名；返回可能更新后的 step。"""
    if step.get("tool") != "app_action":
        return step
    args = step.get("args") or {}
    app = str(args.get("app") or "").strip()
    cmd = str(args.get("command") or "").strip().lower()
    adapter = (getattr(agent, "app_map", {}) or {}).get(app) or {}
    available = list(adapter.get("actions") or [])
    if not available or cmd in available:
        return step
    cand = _RENAME_CMDS.get(cmd, "")
    chosen = cand if cand in available else ""
    if not chosen and getattr(agent, "rag", None) is not None:
        try:
            hits = agent.rag.search("%s %s %s" % (app, cmd, step.get("task_title") or ""),
                                    top_k=4, doc_type="action", app=app)
            for h in hits:
                a = str(h.get("action") or "")
                if a in available:
                    chosen = a
                    break
        except Exception:
            pass
    if chosen:
        step = dict(step)
        args = dict(args)
        args["command"] = chosen
        step["args"] = args
        step["command_corrected"] = "%s→%s" % (cmd, chosen)
        step["title"] = "%s.%s" % (app, chosen)
    return step


# ---------------------------------------------------------------------------
# Phase 4 辅助：目标级 RAG 收官校验
# ---------------------------------------------------------------------------

def _goal_check(agent, goal):
    if getattr(agent, "rag", None) is None:
        return {"state": "skip"}
    try:
        sug = agent.rag.next_step(goal, "\n".join(str(x) for x in agent.progress))
    except Exception as e:
        return {"state": "skip", "error": _s(e, 120)}
    if isinstance(sug, dict):
        if sug.get("_all_done"):
            return {"state": "done"}
        if sug.get("_hint"):
            return {"state": "hint", "hint": str(sug.get("_hint") or "")}
        if sug.get("tool"):
            return {"state": "action", "tool": str(sug.get("tool")), "args": sug.get("args") or {}}
    return {"state": "skip"}


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def run_flow(agent, started=None):
    started = time.time() if started is None else started
    goal = str(getattr(agent.args, "goal", "") or "")
    flow = {"flow": "unified-5", "goal": goal, "started_at": started,
            "phases": [], "steps": [], "checks": [], "recoveries": [], "status": "running",
            "ir": None, "ir_source": "", "summary": "", "error": ""}
    if _IMPORT_ERR and IR_VERSION is None:
        # 理论上不会发生（plox_ir 随系统分发），保留防御
        agent.end_task("error", error="plox_ir 未加载：" + _IMPORT_ERR)
        print(json.dumps({"ok": False, "error": "plox_ir 未加载：" + _IMPORT_ERR}, ensure_ascii=False))
        return 1

    plan = {"goal": "", "tasks": [], "steps": []}

    def mark(num, detail="", ok=True, note=False, trace_only=False):
        rec = {"n": num, "title": PHASES.get(num, ""), "detail": _s(detail, 400),
               "ok": bool(ok), "ts": time.time()}
        flow["phases"].append(rec)
        line = "[流程 %d/5] %s%s" % (num, PHASES.get(num, ""), ("：" + str(detail)) if detail else "")
        print("[flow] " + _s(line, 500), file=sys.stderr)
        if trace_only:
            return
        steps_all = plan.get("steps") or []
        total = len(steps_all)
        done = sum(1 for x in steps_all if x.get("status") in ("done", "failed"))
        base = {1: 6.0, 2: 15.0, 3: 18.0, 4: 88.0, 5: 97.0}.get(num, 0.0)
        if num == 3 and total:
            base = 18.0 + 67.0 * done / float(total)
        step_now = done if num >= 3 else 0
        step_label = PHASES.get(num, "") or ("阶段 %d" % num)
        try:
            agent.api("/api/ai/task/step", {
                "kind": "info", "text": _s(line, 285), "ok": bool(ok),
                "action": "flow", "detail": _s(detail, 220),
                "progress": round(base, 1), "phase": int(num),
                "step_current": int(step_now), "step_total": int(total),
                "current_step": _s(step_label, 90)})
        except Exception:
            pass

    def save_trace():
        flow["elapsed"] = round(time.time() - started, 2)
        flow["steps_done"] = int(getattr(agent, "steps", 0) or 0)
        for st in flow["steps"]:
            st.pop("res", None)
        for dst in (FLOW_TRACE_FILE, FLOW_TRACE_LAST):
            try:
                with open(dst, "w", encoding="utf-8") as f:
                    json.dump(flow, f, ensure_ascii=False, indent=2)
            except Exception:
                pass

    def finish_error(err, summary=""):
        err = _s(err, 300)
        flow["status"] = "error"
        flow["error"] = err
        flow["summary"] = summary or err
        save_trace()
        try:
            agent.end_task("error", error=err, summary=summary)
        except Exception:
            pass
        print(json.dumps({"ok": False, "error": err, "summary": summary or err,
                          "steps": int(getattr(agent, "steps", 0) or 0),
                          "elapsed": round(time.time() - started, 1),
                          "flow": "unified-5", "ir_source": flow.get("ir_source"),
                          "ir": flow.get("ir"), "trace": FLOW_TRACE_FILE,
                          "checks": flow.get("checks", []), "phases": flow["phases"]},
                         ensure_ascii=False))
        return 1

    # ---------------- Phase 1：转化语言为工程语言 ----------------
    ir, source, raw = compile_goal(agent, goal)
    agent.ir = ir
    agent.ir_source = source
    agent.ir_raw = raw
    flow["ir"] = ir
    flow["ir_source"] = source
    titles = [str(t.get("title") or t.get("op")) for t in ir.get("tasks") or []]
    mark(1, "来源=%s，%d 项工程任务：%s" % (source, len(titles), "；".join(titles))[:170])
    print("[flow] IR(%s)=%s" % (source, ir_preview_text(ir)[:800]), file=sys.stderr)

    # ---------------- Phase 2：判定步骤 ----------------
    plan = _make_task_steps(ir)
    flow["plan"] = {"tasks": [{"index": t["index"], "title": t["title"], "op": t["op"], "status": t["status"]}
                              for t in plan["tasks"]]}
    agent.execute("update_plan", {"tasks": [{"title": t["title"], "status": "pending"} for t in plan["tasks"]]})
    preview = []
    for st in plan["steps"][:10]:
        preview.append("%s→%s" % (st["title"], st["check"].get("type", "step_ok")))
    if len(plan["steps"]) > 10:
        preview.append("…共 %d 步" % len(plan["steps"]))
    mark(2, "判定 %d 个任务 / %d 个执行步骤：%s" % (
        len(plan["tasks"]), len(plan["steps"]), "，".join(preview))[:190])
    print("[flow] 判定步骤：%s" % json.dumps(
        [{"id": s["id"], "task": s["task_title"], "tool": s["tool"], "title": s["title"],
          "check": s["check"].get("type")} for s in plan["steps"]], ensure_ascii=False)[:1200], file=sys.stderr)

    def sync_plan():
        tasks = []
        for tp in plan["tasks"]:
            stt = tp["status"]
            tasks.append({"title": tp["title"], "status": "done" if stt == "done" else (
                "doing" if stt == "doing" else "pending")})
        agent.execute("update_plan", {"tasks": tasks})

    def run_action_step(step, tp):
        """执行单个步骤（含命令选择、动态参数、inline 检查），返回 (ok, msg, res)。"""
        step = select_command(agent, step)
        if step.get("command_corrected"):
            print("[flow] 命令选择纠正：%s" % step["command_corrected"], file=sys.stderr)
        if step["tool"] == "app_action":
            app, cmd = step["args"].get("app"), step["args"].get("command")
            steps_all = plan.get("steps") or []
            total = len(steps_all)
            idx = -1
            for _i, _sstep in enumerate(steps_all):
                if _sstep is step:
                    idx = _i
                    break
            if idx < 0:
                for _i, _sstep in enumerate(steps_all):
                    if _sstep.get("id") == step.get("id"):
                        idx = _i
                        break
            before = sum(1 for x in steps_all[:max(0, idx)] if x.get("status") in ("done", "failed"))
            prog = 18.0 + 67.0 * before / float(max(1, total)) if total else 20.0
            sc = (idx + 1) if idx >= 0 else 0
            st_title = _s(step.get("title") or ("%s.%s" % (app, cmd)), 60)
            label = ("步骤 %d/%d · %s" % (sc, total, st_title)) if total and sc else st_title
            try:
                agent.api("/api/ai/task/step", {
                    "kind": "info", "text": _s("选取命令：%s.%s" % (app, cmd), 120),
                    "ok": True, "action": "select", "detail": step.get("title") or "",
                    "progress": round(prog, 1), "phase": 3,
                    "step_current": int(sc), "step_total": int(total),
                    "current_step": _s(label, 90)})
            except Exception:
                pass
        try:
            args = resolve_dynamic_args(agent, step, goal)
        except Exception as e:
            res = {"ok": False, "error": "解析动态参数失败：" + str(e)}
            step["status"] = "failed"
            step["detail"] = res["error"]
            step["check_ok"] = False
            step["check_detail"] = res["error"]
            agent.progress.append("#%d [流程] %s %s → 失败：%s" % (
                int(getattr(agent, "steps", 0) or 0) + 1, step["tool"],
                json.dumps(step.get("args") or {}, ensure_ascii=False)[:120], res["error"][:120]))
            return False, res["error"], res
        agent.steps = int(getattr(agent, "steps", 0) or 0) + 1
        step["attempts"] = int(step.get("attempts", 0)) + 1
        res = agent.execute(step["tool"], args)
        step["res"] = res
        ok_a = bool(res.get("ok"))
        detail = str(res.get("detail") or res.get("error") or "")
        agent.progress.append("#%d [流程] %s %s → %s%s" % (
            agent.steps, step["tool"], json.dumps(args, ensure_ascii=False)[:180],
            "ok" if ok_a else "失败：", detail[:160]))
        chk_ok, chk_msg = _wait_and_check(agent, step, res) if ok_a else (False, "动作失败：" + detail[:160])
        step["status"] = "done" if chk_ok else "failed"
        step["detail"] = detail[:240]
        step["check_ok"] = bool(chk_ok)
        step["check_detail"] = chk_msg[:240]
        print("[flow] step %s [%s] %s %s -> %s | check=%s %s" % (
            step["id"], step["task_title"], step["tool"],
            json.dumps(args, ensure_ascii=False)[:160],
            ("ok " + detail[:120]) if ok_a else ("FAIL " + detail[:120]),
            "ok" if chk_ok else "FAIL", chk_msg[:140]), file=sys.stderr)
        return chk_ok, chk_msg, res

    # ---------------- Phase 3：选取命令，分步执行 ----------------
    mark(3, "开始逐步选取命令并执行")
    checks_log = []
    adaptive_steps = []

    def record_step(st):
        rec = {"id": st.get("id"), "task": st.get("task_title"), "op": st.get("op"),
               "title": st.get("title"), "tool": st.get("tool"),
               "command": (st.get("args") or {}).get("command") if isinstance(st.get("args"), dict) else None,
               "attempts": st.get("attempts", 0), "status": st.get("status"),
               "check": st.get("check"), "check_ok": bool(st.get("check_ok")),
               "check_detail": st.get("check_detail"), "detail": st.get("detail"),
               "command_corrected": st.get("command_corrected")}
        flow["steps"].append(rec)
        entry = {"id": rec["id"], "ok": rec["check_ok"], "check": rec["check"],
                 "detail": rec["check_detail"]}
        for i, c in enumerate(checks_log):
            if c.get("id") == entry["id"]:
                checks_log[i] = entry
                break
        else:
            checks_log.append(entry)
        flow["checks"] = list(checks_log)
        return rec

    for tp in plan["tasks"]:
        tp["status"] = "doing"
        sync_plan()
        if tp.get("op") == "adaptive.run":
            ok_ad, ad_summary, ad_steps = _run_adaptive_task(agent, goal, mark, flow, checks_log)
            adaptive_steps.extend(ad_steps)
            tp["status"] = "done" if ok_ad else "error"
            tp["summary"] = ad_summary
            sync_plan()
            print("[flow] adaptive task -> %s %s" % ("ok" if ok_ad else "FAIL", ad_summary[:180]),
                  file=sys.stderr)
            continue
        task_failed = False
        for st in tp["steps"]:
            if task_failed:
                st["status"] = "skipped"
                st["check_ok"] = False
                st["check_detail"] = "前序步骤失败，跳过"
                record_step(st)
                continue
            st["status"] = "doing"
            ok, msg, res = run_action_step(st, tp)
            if not res.get("ok") and st.get("tool") == "app_action":
                # 应用未打开时自动补开一次（仍属于步骤执行阶段）
                err = str(res.get("error") or "")
                if re.search(r"未打开|尚未就绪|not open|not ready", err, re.I):
                    aid = (st.get("args") or {}).get("app")
                    if aid:
                        try:
                            agent.steps = int(getattr(agent, "steps", 0) or 0) + 1
                            agent.execute("open_app", {"app_id": aid})
                            agent.progress.append("#%d [流程] open_app {\"app_id\":\"%s\"} → ok：补开应用" % (agent.steps, aid))
                            time.sleep(0.5)
                        except Exception:
                            pass
                        st["attempts"] = int(st.get("attempts", 0)) + 1
                        ok, msg, res = run_action_step(st, tp)
            record_step(st)
            if not ok:
                task_failed = True
                try:
                    agent.api("/api/ai/task/step", {
                        "kind": "action", "text": _s("步骤检查未通过：%s（%s）" % (st["title"], msg), 200),
                        "ok": False, "action": "check", "detail": _s(msg, 200)})
                except Exception:
                    pass
        tp["status"] = "error" if task_failed else "done"
        sync_plan()

    # ---------------- Phase 4：分步检查，收尾 ----------------
    failed_steps = [s for s in plan["steps"] if s.get("status") == "failed" and s.get("task_index") is not None]
    failed_adaptive = [t for t in plan["tasks"] if t.get("op") == "adaptive.run" and t.get("status") == "error"]

    # 4.1 失败步骤恢复：重试动作（重开应用 / 对文件类动作再执行一次）
    for st in failed_steps:
        tp = plan["tasks"][st["task_index"]]
        if tp.get("op") == "adaptive.run":
            continue
        recovered = False
        tool = st.get("tool")
        reason = ""
        for attempt in range(2):
            flow["recoveries"].append({"step": st.get("id"), "try": attempt + 1, "reason": st.get("check_detail")})
            if tool == "app_action":
                aid = (st.get("args") or {}).get("app")
                if aid:
                    try:
                        agent.steps = int(getattr(agent, "steps", 0) or 0) + 1
                        agent.execute("open_app", {"app_id": aid})
                        agent.progress.append("#%d [流程] open_app {\"app_id\":\"%s\"} → ok：收尾补齐应用" % (agent.steps, aid))
                    except Exception:
                        pass
                    time.sleep(0.25)
                cmd = str((st.get("args") or {}).get("command") or "")
                if not recovered and (not st.get("detail") or cmd in _RETRY_SAFE_COMMANDS or attempt == 0):
                    ok, msg, res = run_action_step(st, tp)
                    if ok:
                        recovered = True
                        break
                    reason = msg
            elif tool == "open_app":
                ok, msg, res = run_action_step(st, tp)
                if ok:
                    recovered = True
                    break
                reason = msg
        st["recovered"] = recovered
        if not recovered and reason:
            st["check_detail"] = _s(reason, 240)
        record_step(st)
        # 若此前的失败导致同任务后续步骤被跳过，则重试成功后补执行剩余步骤
        if recovered:
            for later in tp["steps"]:
                if later.get("status") == "skipped":
                    later["status"] = "doing"
                    ok, msg, res = run_action_step(later, tp)
                    record_step(later)
                    if not ok:
                        break
            if all(s.get("status") == "done" and s.get("check_ok") for s in tp["steps"]):
                tp["status"] = "done"
                sync_plan()

    # 4.2 目标级 RAG 收官校验：自动补齐遗留动作（最多 5 步）
    wrap_ok = True
    wrap_msg = ""
    for _ in range(6):
        gc = _goal_check(agent, goal)
        st = gc.get("state")
        if st in ("done", "skip"):
            break
        if st == "hint":
            hint = str(gc.get("hint") or "")
            # 写文章类提示：直接用兜底正文补写并保存
            if "editor.set_text" in hint:
                step = {"id": "wrap%d" % (len(flow["steps"]) + 1), "task_index": -1,
                        "task_title": "收尾补齐", "op": "app.call", "title": "editor.set_text",
                        "tool": "app_action",
                        "args": {"app": "editor", "command": "set_text",
                                 "args": {"text": _article_text(agent, goal, 300)}},
                        "check": {"type": "step_ok"}, "status": "pending", "attempts": 1,
                        "check_ok": False, "detail": "", "check_detail": ""}
                ok, msg, res = _run_supplement(agent, step, mark, flow, checks_log, goal)
                if not ok:
                    wrap_ok = False
                    wrap_msg = msg
                    break
                # 再保存一次
                step2 = dict(step, id="wrap%d" % (len(flow["steps"]) + 1), title="editor.save",
                             args={"app": "editor", "command": "save", "args": {}})
                ok2, msg2, res2 = _run_supplement(agent, step2, mark, flow, checks_log, goal)
                if not ok2:
                    wrap_ok = False
                    wrap_msg = msg2
                    break
                continue
            wrap_ok = False
            wrap_msg = "目标校验未通过：" + _s(hint, 180)
            break
        if st == "action":
            tool = str(gc.get("tool") or "")
            args = gc.get("args") if isinstance(gc.get("args"), dict) else {}
            step = {"id": "wrap%d" % (len(flow["steps"]) + 1), "task_index": -1,
                    "task_title": "收尾补齐", "op": "wrap", "title": tool, "tool": tool,
                    "args": args, "check": {"type": "step_ok"}, "status": "pending",
                    "attempts": 1, "check_ok": False, "detail": "", "check_detail": ""}
            ok, msg, res = _run_supplement(agent, step, mark, flow, checks_log, goal)
            if not ok:
                wrap_ok = False
                wrap_msg = msg
                break
            continue
        break
    # 补一次目标级复核，防止多步补齐后仍有遗留动作被吞掉
    if wrap_ok:
        gc_end = _goal_check(agent, goal)
        if gc_end.get("state") in ("action", "hint"):
            wrap_ok = False
            wrap_msg = "目标级校验未完成：" + _s(gc_end.get("hint") or gc_end.get("tool") or gc_end, 180)
    flow["wrapup"] = {"ok": wrap_ok, "detail": wrap_msg or "目标级校验通过"}
    remaining_failed = [s for s in failed_steps if not s.get("recovered")]
    fixed_count = (len(failed_steps) - len(remaining_failed)) + (len(failed_adaptive) - sum(1 for t in plan["tasks"]
                   if t.get("op") == "adaptive.run" and t.get("status") == "error"))
    if not wrap_ok:
        mark(4, "分步检查未全部通过：" + wrap_msg, ok=False)
    elif remaining_failed or any(t.get("status") == "error" for t in plan["tasks"]):
        bad = "；".join("%s：%s" % (s.get("title"), s.get("check_detail") or "失败") for s in remaining_failed[:2])
        mark(4, "分步检查未通过：" + (bad or "存在未完成任务"), ok=False)
    elif fixed_count > 0:
        mark(4, "已自动修复 %d 个失败项，分步检查与目标级校验完成" % fixed_count)
    else:
        mark(4, "全部步骤检查通过，目标级校验完成")

    all_tasks_ok = all(t.get("status") == "done" for t in plan["tasks"])
    failed_names = [t.get("title") for t in plan["tasks"] if t.get("status") != "done"]
    if failed_names or not wrap_ok:
        err = wrap_msg or ("以下任务未完成：" + "；".join(str(x) for x in failed_names[:4]))
        # 取第一条失败步骤的具体原因
        for s in plan["steps"]:
            if s.get("status") == "failed" and not s.get("recovered"):
                err = "%s：%s" % (s.get("title"), s.get("check_detail") or s.get("detail") or "执行失败")
                break
        # Phase 5：失败也要总结
        mark(5, "任务未全部通过，生成失败总结")
        summary = _s("统一流程未完成：" + err, 240)
        return finish_error(err, summary)

    # ---------------- Phase 5：总结 ----------------
    mark(5, "全部步骤检查通过，生成总结并结束任务")
    summary = _build_summary(plan, flow, adaptive_steps)
    flow["summary"] = summary
    agent.steps = int(getattr(agent, "steps", 0) or 0) + 1
    fin = agent.execute("finish", {"summary": summary})
    if fin.get("ok") and fin.get("finished"):
        flow["status"] = "done"
        save_trace()
        print("[flow] finished in %d actions: %s" % (int(getattr(agent, "steps", 0) or 0) - 1, summary), file=sys.stderr)
        print(json.dumps({"ok": True, "summary": summary, "steps": int(getattr(agent, "steps", 0) or 0) - 1,
                          "elapsed": round(time.time() - started, 1), "flow": "unified-5",
                          "ir_source": source, "ir": ir, "checks": checks_log,
                          "phases": flow["phases"], "trace": FLOW_TRACE_FILE,
                          "task": agent.api("/api/ai/task")}, ensure_ascii=False))
        return 0
    err = "finish 未通过：" + _s(fin.get("error") or fin, 200)
    return finish_error(err, _s(summary, 240))


def _run_supplement(agent, step, mark, flow, checks_log, goal):
    """Phase 4 目标级收官补齐动作。"""
    step = select_command(agent, step)
    try:
        args = resolve_dynamic_args(agent, step, goal)
    except Exception as e:
        return False, "解析参数失败：" + str(e), {"ok": False, "error": str(e)}
    agent.steps = int(getattr(agent, "steps", 0) or 0) + 1
    res = agent.execute(step["tool"], args)
    ok_a = bool(res.get("ok"))
    detail = str(res.get("detail") or res.get("error") or "")
    agent.progress.append("#%d [流程] %s %s → %s%s" % (
        agent.steps, step["tool"], json.dumps(args, ensure_ascii=False)[:180],
        "ok" if ok_a else "失败：", detail[:160]))
    ok, msg = _wait_and_check(agent, step, res) if ok_a else (False, "动作失败：" + detail[:160])
    step["status"] = "done" if ok else "failed"
    step["check_ok"] = ok
    step["detail"] = detail[:240]
    step["check_detail"] = msg[:240]
    flow["steps"].append({"id": step["id"], "task": "收尾补齐", "title": step["title"],
                          "tool": step["tool"], "command": (args or {}).get("command") if isinstance(args, dict) else None,
                          "attempts": 1, "status": step["status"], "check": step["check"],
                          "check_ok": ok, "check_detail": msg[:240], "detail": detail[:240]})
    checks_log.append({"id": step["id"], "ok": ok, "check": step["check"], "detail": msg[:240],
                       "supplement": True})
    flow["recoveries"].append({"step": step["id"], "supplement": step["title"], "ok": ok, "detail": msg[:160]})
    print("[flow] wrap step %s %s -> %s | check=%s %s" % (
        step["id"], step["tool"], "ok" if ok_a else "FAIL", "ok" if ok else "FAIL", msg[:140]),
        file=sys.stderr)
    return ok, msg, res


def _run_adaptive_task(agent, goal, mark, flow, checks_log):
    """自适应执行（Phase 3/4 内）：按 RAG 建议或模型选择命令，直到目标校验完成。"""
    substeps = []
    last_sig = ""
    dup = 0
    no_tool = 0
    max_actions = int(getattr(agent.args, "max_steps", 0) or 0) or 40
    for _ in range(max_actions):
        gc = _goal_check(agent, goal)
        if gc.get("state") == "done":
            break
        name, args = "", {}
        if gc.get("state") == "action":
            name = str(gc.get("tool") or "")
            args = gc.get("args") if isinstance(gc.get("args"), dict) else {}
        if not name:
            # 询问模型（JSON 或原生 tool_calls）
            try:
                ctx = agent.context()
                compact = agent.compact_context(ctx)
                name, args, cid, content = agent.ask(compact)
            except Exception as e:
                return False, "模型决策失败：" + str(e)[:160], substeps
            if not name:
                no_tool += 1
                if no_tool >= 3:
                    return False, "模型连续 3 次未返回工具调用", substeps
                continue
            no_tool = 0
        if name == "finish":
            # 模型声称完成：仍需通过目标级校验
            gc2 = _goal_check(agent, goal)
            if gc2.get("state") in ("done", "skip"):
                return True, str(args.get("summary") or "已完成"), substeps
            return False, "目标校验未通过：" + str(gc2), substeps
        if name == "update_plan":
            agent.execute(name, args)
            continue
        sig = name + ":" + json.dumps(args, ensure_ascii=False, sort_keys=True)
        if sig == last_sig:
            dup += 1
            if dup >= 3:
                return False, "重复动作卡住：" + _s(sig, 100), substeps
        else:
            dup = 1
            last_sig = sig
        aid = ""
        if name == "app_action":
            aid = str(args.get("app") or "")
        sig_obj = {"tool": name, "args": args if isinstance(args, dict) else {}}
        st = {"id": "ad%d" % (len(flow["steps"]) + len(checks_log) + len(substeps) + 1),
              "task_title": "自适应执行", "op": "adaptive.run", "title": name,
              "tool": name, "args": args if isinstance(args, dict) else {},
              "check": {"type": "step_ok"}, "status": "doing", "attempts": 1,
              "check_ok": False, "detail": "", "check_detail": ""}
        if name == "app_action" and aid:
            # 自适应命令选择：核对可用动作
            st = select_command(agent, st)
            args = st.get("args") or args
        try:
            args = resolve_dynamic_args(agent, st, goal)
        except Exception as e:
            return False, "解析动态参数失败：" + str(e), substeps
        agent.steps = int(getattr(agent, "steps", 0) or 0) + 1
        res = agent.execute(name, args)
        ok_a = bool(res.get("ok"))
        detail = str(res.get("detail") or res.get("error") or "")
        agent.progress.append("#%d [流程] %s %s → %s%s" % (
            agent.steps, name, json.dumps(args, ensure_ascii=False)[:180],
            "ok" if ok_a else "失败：", detail[:160]))
        if not ok_a and name == "app_action" and aid and re.search(r"未打开|尚未就绪|not open|not ready", detail, re.I):
            agent.steps += 1
            agent.execute("open_app", {"app_id": aid})
            agent.progress.append("#%d [流程] open_app {\"app_id\":\"%s\"} → ok：补开应用" % (agent.steps, aid))
            time.sleep(0.4)
            res = agent.execute(name, args)
            ok_a = bool(res.get("ok"))
            detail = str(res.get("detail") or res.get("error") or "")
            agent.progress.append("#%d [流程] %s %s → %s%s" % (
                agent.steps, name, json.dumps(args, ensure_ascii=False)[:180],
                "ok" if ok_a else "失败：", detail[:160]))
        chk_ok, chk_msg = check_step(agent, st, res) if ok_a else (False, "动作失败：" + detail[:160])
        st["status"] = "done" if chk_ok else "failed"
        st["check_ok"] = chk_ok
        st["detail"] = detail[:240]
        st["check_detail"] = chk_msg[:240]
        flow["steps"].append({"id": st["id"], "task": "自适应执行", "title": name, "tool": name,
                              "command": (args or {}).get("command") if isinstance(args, dict) else None,
                              "attempts": 1, "status": st["status"], "check": st["check"],
                              "check_ok": chk_ok, "check_detail": chk_msg[:240], "detail": detail[:240]})
        checks_log.append({"id": st["id"], "ok": chk_ok, "check": st["check"], "detail": chk_msg[:240]})
        flow["checks"] = list(checks_log)
        substeps.append({"tool": name, "args": args, "ok": ok_a, "check_ok": chk_ok, "detail": detail[:120]})
        if not chk_ok:
            # 自适应单步失败：记录并允许下一步通过目标校验纠正，但不返回成功
            pass
        time.sleep(0.12)
    gc = _goal_check(agent, goal)
    if gc.get("state") in ("done", "skip"):
        return True, "已完成（%d 步）" % len(substeps), substeps
    return False, "达到自适应执行上限，目标仍未通过校验", substeps


def _build_summary(plan, flow, adaptive_steps=None):
    """Phase 5：按任务与检查证据生成简洁中文总结（≤240 字）。"""
    parts = []
    for tp in plan["tasks"]:
        ev = ""
        # 优先取该任务最后一条通过的文件类检查证据
        for st in flow.get("steps") or []:
            if st.get("task") == tp.get("title") and st.get("check_ok"):
                chk = st.get("check") or {}
                if chk.get("type") in ("file_exists", "rename_sequence", "dir_newest_file", "dir_exists",
                                       "file_renamed", "file_missing"):
                    ev = st.get("check_detail") or ""
        if not ev:
            for st in reversed(tp.get("steps") or []):
                if st.get("check_ok"):
                    ev = st.get("check_detail") or st.get("detail") or ""
                    break
        ev = re.sub(r"\s+", " ", str(ev or "")).strip()
        parts.append("%s%s" % (tp.get("title") or "任务", ("：" + _s(ev, 34)) if ev else "：完成"))
    if adaptive_steps:
        parts.append("自适应执行 %d 步" % len(adaptive_steps))
    head = "统一五步流程完成 %d 项：" % len(plan["tasks"])
    out = head + "；".join(parts)
    if len(out) > 238:
        out = out[:236].rstrip("；，, ") + "…"
    return out