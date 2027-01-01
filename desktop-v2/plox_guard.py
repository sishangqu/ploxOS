#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ploxOS AI 动作结构约束与状态机校验（v4.59）

零第三方依赖，供 plox_agent.py、plox_traj.py 与离线拒绝采样脚本共用：
- normalize_action / validate_action：工具名、必填字段、类型、枚举约束与 args 归一化；
- state_consistency：结合当前工作台窗口/targets/app_adapters 检查动作是否可用；
- repair_action_with_state：把重复 open_app、未打开就 app_action 等典型错步修复为下一步正确动作；
- repair_plan / action_matches_task：update_plan 状态机（禁止已完成回退、最多一个 doing、
  根据真实成功动作自动推进/纠正状态）；
- score_candidate：给拒绝采样/多候选选择打分。
"""
from __future__ import annotations

import json
import re

ACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "tool": {"type": "string", "enum": [
            "open_app", "app_action", "notify", "click", "hover", "drag", "wheel",
            "scroll_to", "key", "focus", "set_checked", "type", "set_value", "wait_for",
            "window", "update_plan", "finish",
        ]},
        "args": {"type": "object"},
    },
    "required": ["tool", "args"],
    "additionalProperties": False,
}

ALLOWED_TOOLS = tuple(ACTION_SCHEMA["properties"]["tool"]["enum"])

TOOL_ALIASES = {
    "plan": "update_plan", "updateplan": "update_plan", "done": "finish",
    "complete": "finish", "finished": "finish", "open": "open_app", "openapp": "open_app",
    "action": "app_action", "appaction": "app_action", "app": "app_action",
    "input": "type", "write": "type", "click_target": "click", "setvalue": "set_value",
    "setchecked": "set_checked", "wait": "wait_for", "scroll": "scroll_to",
    "notification": "notify", "notice": "notify",
}

APP_ALIASES = {
    "defaults": ["默认应用", "默认程序", "默认应用中心"],
    "settings": ["设置", "系统设置", "设置中心"],
    "calc": ["计算器", "计算"],
    "browser": ["浏览器", "轻量浏览器", "b站", "bilibili", "网页"],
    "editor": ["记事本", "文本编辑器", "编辑器", "文档编辑"],
    "files": ["文件管理器", "文件管理", "文件夹", "文件"],
    "terminal": ["终端", "命令行", "命令"],
    "music": ["音乐", "音乐播放器"],
    "video": ["视频", "视频播放器"],
    "screenshot": ["截图", "截屏", "截图工具"],
    "image": ["图片", "看图", "图片查看器"],
    "market": ["应用市场", "应用商店", "软件市场"],
    "apps": ["应用中心", "应用列表"],
    "about": ["关于", "系统信息"],
    "devices": ["磁盘", "磁盘管理", "设备"],
    "printer": ["打印", "打印机"],
    "devtools": ["开发者", "开发工具"],
    "guard": ["系统保护"],
    "net": ["网络", "wifi", "无线网络"],
    "compat": ["兼容层", "wine"],
    "vault": ["保密箱", "保险箱", "加密箱"],
    "transfer": ["文件互传", "互传"],
    "ppt": ["ppt", "幻灯片", "演示文稿"],
    "assistant": ["ai助手", "助手", "提问模式", "对话模式"],
}

COLOR_ALIASES = {
    "ocean": ["ocean", "海盐青", "海洋", "海蓝"],
    "forest": ["forest", "森野绿", "森林", "森绿"],
    "sunset": ["sunset", "暮霞橙", "日落", "晚霞"],
    "aurora": ["aurora", "极光"],
    "sakura": ["sakura", "樱花"],
}

TARGET_TOOLS = ("click", "hover", "drag", "wheel", "scroll_to", "key", "focus",
                "set_checked", "type", "set_value")

REQUIRED_FIELDS = {
    "open_app": ("app_id",),
    "app_action": ("app", "command"),
    "notify": ("title", "text"),
    "click": ("target_id",),
    "hover": ("target_id",),
    "drag": ("target_id",),
    "wheel": ("target_id", "dy"),
    "scroll_to": ("target_id",),
    "key": ("target_id", "key"),
    "focus": ("target_id",),
    "set_checked": ("target_id", "checked"),
    "type": ("target_id", "text"),
    "set_value": ("target_id", "value"),
    "window": ("id", "cmd"),
    "update_plan": ("tasks",),
    "finish": ("summary",),
}


def _as_dict(v):
    return v if isinstance(v, dict) else {}


def normalize_tool_name(name):
    n = str(name or "").strip().lower().replace("-", "_").replace(" ", "_")
    return TOOL_ALIASES.get(n, n)


def normalize_action(name, args):
    """归一化工具名与参数：解包嵌套 args、规范 update_plan status、截断超长字段。"""
    nm = normalize_tool_name(name)
    a = dict(args) if isinstance(args, dict) else {}
    # 小模型常见的双层 args 包装：{"app":"settings","args":{"command":"set_pref",...}}
    inner = a.get("args")
    if nm == "app_action" and isinstance(inner, dict):
        merged = dict(inner)
        for k, v in a.items():
            if k != "args" and k not in merged:
                merged[k] = v
        a = merged
    elif isinstance(inner, dict) and not any(k in a for k in ("tasks", "summary", "tool")):
        merged = dict(inner)
        for k, v in a.items():
            if k != "args" and k not in merged:
                merged[k] = v
        a = merged
    if nm == "update_plan":
        raw = a.get("tasks")
        if raw is None and isinstance(a.get("plan"), list):
            raw = a.get("plan")
        plan = []
        for it in (raw if isinstance(raw, list) else [])[:40]:
            if isinstance(it, str):
                title, status = it.strip(), "pending"
            elif isinstance(it, dict):
                title = str(it.get("title") or it.get("task") or it.get("name") or "").strip()
                status = str(it.get("status") or "pending").strip().lower()
            else:
                continue
            if status in ("done", "completed", "complete", "finished", "ok", "success"):
                status = "done"
            elif status in ("doing", "in_progress", "active", "running", "current"):
                status = "doing"
            else:
                status = "pending"
            if title:
                plan.append({"title": title[:120], "status": status})
        a = {"tasks": plan}
    elif nm == "finish":
        a = {"summary": str(a.get("summary") or a.get("message") or "任务完成").strip()[:240]}
    elif nm == "open_app":
        aid = a.get("app_id") or a.get("app") or a.get("id")
        a = {"app_id": str(aid).strip()} if aid is not None else {}
    elif nm == "app_action":
        app = a.get("app") or a.get("app_id")
        cmd = a.get("command") or a.get("action") or a.get("cmd")
        if app is not None:
            a["app"] = str(app).strip()
        if cmd is not None:
            a["command"] = str(cmd).strip()
        if "args" not in a or not isinstance(a.get("args"), dict):
            # 剩余非 app/command 字段整体作为 args
            extra = {k: v for k, v in a.items() if k not in ("app", "command")}
            a = {"app": a.get("app", ""), "command": a.get("command", ""), "args": extra}
    elif nm == "notify":
        a["title"] = str(a.get("title") or "系统通知")[:48]
        a["text"] = str(a.get("text") or a.get("message") or "")[:600]
        tone = str(a.get("tone") or "ok").lower()
        a["tone"] = tone if tone in ("info", "ok", "warn") else "ok"
    return nm, a


def validate_action(name, args, state=None, apps=None):
    """校验动作结构与（可选）当前状态一致性，返回 (ok, errors)。"""
    nm, a = normalize_action(name, args)
    errs = []
    if nm not in ALLOWED_TOOLS:
        return False, ["未知工具: %s" % str(name)[:40]]
    if not isinstance(a, dict):
        return False, ["args 必须是对象"]
    for k in REQUIRED_FIELDS.get(nm, ()):
        v = a.get(k)
        if v is None or (isinstance(v, str) and not v.strip()):
            errs.append("缺少必填字段 %s" % k)
    if nm == "app_action":
        if not isinstance(a.get("args"), dict):
            errs.append("app_action.args 必须是对象")
    if nm == "update_plan":
        tasks = a.get("tasks")
        if not isinstance(tasks, list) or not tasks:
            errs.append("update_plan.tasks 必须是非空数组")
        else:
            for i, t in enumerate(tasks):
                if not isinstance(t, dict) or not str(t.get("title") or "").strip():
                    errs.append("tasks[%d] 缺少 title" % i)
                if t.get("status") not in ("pending", "doing", "done"):
                    errs.append("tasks[%d].status 非法" % i)
    if nm in TARGET_TOOLS and state is not None:
        tid = str(a.get("target_id") or "")
        tids = {str(t.get("id")) for t in (state.get("targets") or []) if isinstance(t, dict)}
        if tids and tid and tid not in tids:
            errs.append("target_id 不在当前 targets: %s" % tid[:32])
    if state is not None:
        ok_state, issues = state_consistency(nm, a, state, apps)
        # 结构性/可修复的状态问题作为 error 返回；重复 open_app 允许由 repair 处理
        for issue in issues:
            if issue in ("app_not_open", "unknown_app", "unknown_command", "target_missing"):
                errs.append(issue)
    return len(errs) == 0, errs


def opened_apps(state):
    out = []
    for w in (state or {}).get("windows") or []:
        if not isinstance(w, dict):
            continue
        aid = str(w.get("app") or w.get("app_id") or "")
        wid = str(w.get("id") or "")
        if not aid and wid.startswith("ai:"):
            aid = wid[3:]
        if aid and aid not in out:
            out.append(aid)
    return out


def app_actions(state, app):
    a = ((state or {}).get("app_adapters") or {}).get(app) or {}
    return [str(x) for x in (a.get("actions") or [])]


def state_consistency(name, args, state, apps=None):
    """返回 (0~1 一致度, issues[])；不抛异常。"""
    nm, a = normalize_action(name, args)
    state = _as_dict(state)
    issues = []
    if nm == "open_app":
        aid = str(a.get("app_id") or "")
        if apps is not None and isinstance(apps, (dict, list, tuple)) and len(apps) > 0:
            ids = set(apps.keys()) if isinstance(apps, dict) else {str(x.get("id") if isinstance(x, dict) else x) for x in apps}
            if aid and aid not in ids:
                issues.append("unknown_app")
                return 0.15, issues
        if aid and aid in opened_apps(state):
            issues.append("already_open")
            return 0.25, issues
        return 1.0, issues
    if nm == "app_action":
        app = str(a.get("app") or "")
        cmd = str(a.get("command") or "")
        if app and app not in opened_apps(state):
            issues.append("app_not_open")
            return 0.2, issues
        allowed = app_actions(state, app)
        if allowed and cmd and cmd not in allowed:
            issues.append("unknown_command")
            return 0.35, issues
        return 1.0, issues
    if nm in TARGET_TOOLS:
        tid = str(a.get("target_id") or "")
        tids = {str(t.get("id")) for t in (state.get("targets") or []) if isinstance(t, dict)}
        if tids and tid and tid not in tids:
            issues.append("target_missing")
            return 0.15, issues
        return 1.0, issues
    if nm == "finish":
        plan = state.get("plan") if isinstance(state.get("plan"), list) else []
        pending = [t for t in plan if isinstance(t, dict) and t.get("status") != "done"]
        if pending:
            issues.append("plan_pending")
            return 0.2, issues
        return 1.0, issues
    if nm == "update_plan":
        tasks = a.get("tasks")
        if not isinstance(tasks, list) or not tasks:
            issues.append("bad_plan")
            return 0.2, issues
        return 1.0, issues
    return 0.9, issues


def extract_app_from_text(text):
    t = str(text or "").lower()
    best = ""
    pos = 10 ** 9
    for aid, aliases in APP_ALIASES.items():
        for al in aliases:
            p = t.find(al.lower())
            if p >= 0 and p < pos:
                pos = p
                best = aid
    return best


def _extract_expr(goal):
    g = str(goal or "").replace("×", "*").replace("÷", "/")
    m = re.search(r"(-?\d+(?:\.\d+)?)\s*(?:\*|x|X)\s*(-?\d+(?:\.\d+)?)", g)
    if m:
        return m.group(1) + "*" + m.group(2)
    m = re.search(r"(?:计算|算一下|算一算|等于)[^0-9\-]{0,8}([0-9+\-*/().\s]{3,})", g)
    if m:
        expr = m.group(1).strip()
        if expr:
            return expr
    return ""


def _extract_prefs(goal):
    g = str(goal or "")
    prefs = {}
    for aid, aliases in COLOR_ALIASES.items():
        for al in aliases:
            if (al.isascii() and re.search(r"(?<![a-z])" + re.escape(al) + r"(?![a-z])", g, re.I)) or \
                    (not al.isascii() and al in g):
                prefs["scheme"] = aid
                break
        if "scheme" in prefs:
            break
    m = re.search(r"(?:壁纸调暗|调暗|wallDim|变暗)[^0-9]{0,14}(\d{1,3})", g, re.I)
    if m:
        try:
            v = int(m.group(1))
            if 0 <= v <= 100:
                prefs["wallDim"] = v
        except Exception:
            pass
    m = re.search(r"(?:缩放|字体大小|界面缩放)[^0-9%]{0,14}(\d{2,3})\s*%", g)
    if m:
        try:
            v = int(m.group(1))
            if 50 <= v <= 200:
                prefs["fontScale"] = round(v / 100.0, 2)
        except Exception:
            pass
    m = re.search(r"(?:日期格式|日期)[^A-Za-z]{0,10}(ISO|iso)", g)
    if m:
        prefs["dateFmt"] = "iso"
    if re.search(r"(?:关闭|关掉|不要|禁用)[^，。；]{0,6}(?:窗口动画|动画)", g) or \
            re.search(r"(?:窗口动画|动画)[^，。；]{0,6}(?:关闭|关掉|禁用)", g):
        prefs["animWin"] = False
    if re.search(r"(?:开启|打开|启用)[^，。；]{0,6}(?:窗口动画|动画)", g):
        prefs["animWin"] = True
    return prefs


def derive_next_after_open(app, state, goal=""):
    """应用已打开时，根据目标推导下一步有意义的语义动作（只读/低风险优先）。"""
    acts = app_actions(state, app)
    g = str(goal or "")
    if app == "defaults":
        if "list" in acts or not acts:
            return "app_action", {"app": "defaults", "command": "list", "args": {}}
    if app == "settings":
        prefs = _extract_prefs(g)
        if prefs:
            if len(prefs) > 1 and ("set_prefs" in acts or not acts):
                return "app_action", {"app": "settings", "command": "set_prefs", "args": {"prefs": prefs}}
            k, v = next(iter(prefs.items()))
            if k == "scheme" and "set_pref" in acts:
                return "app_action", {"app": "settings", "command": "set_pref", "args": {"key": "scheme", "value": v}}
            if k == "animWin" and "set_pref" in acts:
                return "app_action", {"app": "settings", "command": "set_pref", "args": {"key": "animWin", "value": v}}
            if "set_prefs" in acts or not acts:
                return "app_action", {"app": "settings", "command": "set_prefs", "args": {"prefs": prefs}}
        if re.search(r"深色|暗色|夜间", g) and ("set_theme" in acts or not acts):
            return "app_action", {"app": "settings", "command": "set_theme", "args": {"theme": "dark"}}
        if re.search(r"浅色|亮色", g) and ("set_theme" in acts or not acts):
            return "app_action", {"app": "settings", "command": "set_theme", "args": {"theme": "light"}}
    if app == "calc":
        expr = _extract_expr(g)
        if expr and ("set_expression" in acts or not acts):
            return "app_action", {"app": "calc", "command": "set_expression", "args": {"expression": expr}}
    if app == "browser" and re.search(r"搜索|b站|bilibili|查找", g, re.I) and ("search" in acts or not acts):
        m = re.search(r"[“\"']([^”\"']{1,60})[”\"']", g)
        q = m.group(1) if m else ""
        if q:
            return "app_action", {"app": "browser", "command": "search", "args": {"query": q}}
    if app == "music":
        if ("shuffle" in acts or not acts) and re.search(r"随机|播放", g):
            return "app_action", {"app": "music", "command": "shuffle", "args": {}}
    if app in acts and "get_state" in acts:
        return "app_action", {"app": app, "command": "get_state", "args": {}}
    return None


def repair_action_with_state(name, args, state, goal="", apps=None):
    """把明显错步修复为当前状态下更合理的动作；返回 (name, args, reason)。"""
    nm, a = normalize_action(name, args)
    if state is None:
        return nm, a, ""
    st = _as_dict(state)
    if nm == "open_app":
        aid = str(a.get("app_id") or "")
        if aid and aid in opened_apps(st):
            nxt = derive_next_after_open(aid, st, goal)
            if nxt:
                return nxt[0], nxt[1], "app_already_open_repair:" + aid
            return nm, a, ""
    if nm == "app_action":
        app = str(a.get("app") or "")
        if app and app not in opened_apps(st) and app:
            return "open_app", {"app_id": app}, "app_not_open_repair:" + app
    return nm, a, ""


def _task_required_app(title):
    return extract_app_from_text(title)


def action_matches_task(title, name, args, detail=""):
    """保守判断一个成功动作是否完成某个计划子任务；用于 update_plan 自动推进。"""
    t = str(title or "").lower()
    if not t:
        return False
    nm, a = normalize_action(name, args)
    if nm in ("update_plan", "finish", "notify"):
        return False
    app_in_title = _task_required_app(t)
    action_app = ""
    if nm == "open_app":
        action_app = str(a.get("app_id") or "")
    elif nm == "app_action":
        action_app = str(a.get("app") or "")
    if app_in_title and action_app and app_in_title != action_app:
        return False
    blob = json.dumps(a, ensure_ascii=False).lower() + " " + str(detail or "").lower()
    if nm == "open_app":
        # 仅标题本身是“打开/进入/启动某应用”时，open_app 才算完成该任务
        if re.search(r"查看|列表|设置|色系|调暗|计算|搜索|播放|保存|写入|截图|整理|报告|通知", t):
            return False
        return bool(re.search(r"打开|进入|启动|切换到", t)) and bool(action_app)
    if nm == "app_action":
        cmd = str(a.get("command") or "").lower()
        if ("色系" in t or "调暗" in t or "walldim" in t or "配色" in t or "壁纸" in t):
            if action_app != "settings" or cmd not in ("set_pref", "set_prefs"):
                return False
            nums = re.findall(r"\d+", t)
            if nums and not any(n in blob for n in nums):
                return False
            for aid, aliases in COLOR_ALIASES.items():
                if any(al.lower() in t for al in aliases):
                    if aid not in blob:
                        return False
                    break
            return True
        if ("默认应用" in t or "查看列表" in t or "应用列表" in t):
            return action_app == "defaults" and cmd in ("list", "get_state")
        if ("计算" in t or re.search(r"\d+\s*[\*×x]\s*\d+", t)):
            if action_app != "calc" or cmd != "set_expression":
                return False
            nums = re.findall(r"\d+", t)
            # 标题常含“88*12”，参数表达式应包含这些数字
            return (not nums) or all(n in blob for n in nums[:2])
        if "搜索" in t or "b站" in t or "bilibili" in t:
            return action_app == "browser" and cmd == "search"
        if "音量" in t or "播放" in t:
            return action_app == "music" and cmd in ("shuffle", "set_volume", "play", "resume")
        if "截图" in t or "截屏" in t:
            return action_app == "screenshot" and cmd == "capture"
        if "报告" in t and ("磁盘" in t or "cpu" in t or "内存" in t):
            return action_app == "terminal" and cmd == "system_report"
        if action_app and cmd and (action_app in blob and cmd in t):
            return True
        # 通用兜底：标题中的英文词/数字在参数或结果中出现
        toks = re.findall(r"[a-z0-9_.-]{3,}", t) + re.findall(r"\d{2,}", t)
        return bool(toks) and any(tok in blob for tok in toks)
    return False


def repair_plan(tasks, prev_plan=None, success_events=None, goal=""):
    """update_plan 状态机修复：
    - 已完成项不能回退为 pending/doing；
    - 已有真实成功动作匹配的子任务自动标 done；
    - 最多一个 doing；已有进度时第一个未完成项必须是 doing；
    - 保留模型合法标 done 的项，不凭空删任务。
    返回 (new_tasks, changes[]).
    """
    prev = prev_plan if isinstance(prev_plan, list) else []
    prev_by_title = {str(t.get("title") or "").strip(): str(t.get("status") or "pending")
                     for t in prev if isinstance(t, dict) and t.get("title")}
    events = [e for e in (success_events or []) if isinstance(e, dict) and e.get("ok", True)]
    clean = []
    for it in (tasks if isinstance(tasks, list) else []):
        if isinstance(it, str):
            title, status = it.strip()[:120], "pending"
        elif isinstance(it, dict):
            title = str(it.get("title") or it.get("task") or it.get("name") or "").strip()[:120]
            status = str(it.get("status") or "pending").strip().lower()
            if status in ("completed", "complete", "finished", "done"):
                status = "done"
            elif status in ("in_progress", "doing", "active", "running"):
                status = "doing"
            else:
                status = "pending"
        else:
            continue
        if title:
            clean.append({"title": title, "status": status})
    if not clean:
        return [], []
    changes = []
    # 1) 不回退已完成
    for t in clean:
        if prev_by_title.get(t["title"]) == "done" and t["status"] != "done":
            t["status"] = "done"
            changes.append("regression_fixed:" + t["title"])
    # 2) 用成功动作自动推进匹配任务
    for t in clean:
        if t["status"] == "done":
            continue
        for ev in events:
            if action_matches_task(t["title"], ev.get("name", ""), ev.get("args") or {},
                                   ev.get("detail", "")):
                t["status"] = "done"
                changes.append("auto_done:" + t["title"])
                break
    # 3) 最多一个 doing；有进度时第一个未完成项 doing
    first_pending = None
    seen_doing = False
    has_progress = bool(events) or any(x.get("status") == "done" for x in prev if isinstance(x, dict))
    for t in clean:
        if t["status"] == "done":
            continue
        if first_pending is None:
            first_pending = t
        if t["status"] == "doing":
            if seen_doing:
                t["status"] = "pending"
                changes.append("multi_doing_fixed:" + t["title"])
            else:
                seen_doing = True
    if first_pending is not None:
        if has_progress:
            if first_pending["status"] == "pending":
                first_pending["status"] = "doing"
                changes.append("advance_doing:" + first_pending["title"])
            # 如果更早的未完成项是 pending 而后面的 doing，把 doing 归到第一项
            if not seen_doing:
                first_pending["status"] = "doing"
                changes.append("advance_doing:" + first_pending["title"])
    return clean, changes


def score_candidate(name, args, state=None, goal="", plan=None, recent_sigs=None):
    """拒绝采样候选评分（-1~1）：合法、状态一致、任务相关、非重复。"""
    ok, _ = validate_action(name, args, state=None)
    if not ok:
        return -1.0
    nm, a = normalize_action(name, args)
    cons, _issues = state_consistency(nm, a, state or {})
    s = 0.55 * cons + 0.2
    # 任务相关性：若模型动作能匹配某个未完成计划项则加分；finish 时仍有 pending 重罚
    if nm == "finish":
        pend = [t for t in (plan or []) if isinstance(t, dict) and t.get("status") != "done"]
        s += -0.8 if pend else 0.25
    elif plan:
        if any(action_matches_task(str(t.get("title") or ""), nm, a) for t in plan
               if isinstance(t, dict) and t.get("status") != "done"):
            s += 0.25
    if recent_sigs:
        sig = nm + ":" + json.dumps(a, ensure_ascii=False, sort_keys=True)
        if sig in recent_sigs[-12:]:
            s -= 0.45
    return max(-1.0, min(1.0, s))