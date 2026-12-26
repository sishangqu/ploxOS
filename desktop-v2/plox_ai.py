#!/usr/bin/env python3
"""ploxOS AI 操作层：语义 UI 地图、DOM 动作队列、AI 工作台任务状态与结果反馈。

这个模块不依赖 GTK/WebKit，只维护线程安全的内存状态，供 server.py 的
/api/ai/* 路由调用；真正的 DOM 采集与点击/输入由 shell/ai_bridge.js 完成。

v4.50 增加：
- AI 工作台任务生命周期（idle / active / done / cancelled / error）；
- 与用户工作桌面隔离的 AI 命令字段（ws="ai" / background）；
- 内置应用级命令 app_cmd（settings/files/editor/terminal/calc 等适配器）。
"""
import json
import re
import threading
import time

MAX_TARGETS = 180
MAX_CMDS = 300
MAX_STEPS = 80
AI_CMDS = {"open_app", "click", "type", "set_value", "app_cmd"}

_LOCK = threading.Lock()
_UI = {"targets": [], "apps": [], "screen": {}, "active_window": "", "ts": 0.0}
_CMD_QUEUE = []
_CMD_SEQ = 0
_RESULTS = {}

_TASK_SEQ = 0
_TASK = {
    "id": "", "goal": "", "status": "idle", "source": "", "workspace": None,
    "started_at": 0.0, "updated_at": 0.0, "finished_at": 0.0,
    "summary": "", "error": "",
}
_STEPS = []


def _s(value, limit):
    text = str(value if value is not None else "")
    text = " ".join(text.replace("\x00", " ").split())
    return text[:limit]


def _i(value, default=0):
    try:
        return int(round(float(value)))
    except Exception:
        return default


def _rect(raw):
    raw = raw if isinstance(raw, dict) else {}
    return {k: max(0, _i(raw.get(k, 0))) for k in ("x", "y", "w", "h")}


# ---------------- 任务状态（AI 工作台） ----------------
def _task_snap_locked():
    now = time.time()
    snap = dict(_TASK)
    snap["steps"] = list(_STEPS)
    active = snap.get("status") == "active"
    snap["active"] = active
    if active and snap.get("started_at"):
        snap["elapsed"] = max(0.0, round(now - float(snap["started_at"]), 1))
    else:
        snap["elapsed"] = 0.0
    snap["ok"] = True
    return snap


def task_snapshot():
    with _LOCK:
        return _task_snap_locked()


def task_active():
    with _LOCK:
        return _TASK.get("status") == "active"


def task_start(goal="", source="api", workspace=None):
    global _TASK_SEQ
    goal = _s(goal, 240) or "AI 操作桌面"
    now = time.time()
    with _LOCK:
        _TASK_SEQ += 1
        tid = "ai-task-%d" % _TASK_SEQ
        _TASK.clear()
        _TASK.update({
            "id": tid, "goal": goal, "status": "active", "source": _s(source, 20) or "api",
            "workspace": workspace, "started_at": now, "updated_at": now,
            "finished_at": 0.0, "summary": "", "error": "",
        })
        _STEPS.clear()
        _STEPS.append({"n": 1, "kind": "system", "text": "AI 工作台已启动：" + goal,
                       "ok": True, "ts": now})
        return _task_snap_locked()


def task_step(kind="info", text="", ok=True, action="", detail=""):
    """记录一个任务进度步骤；只有任务进行中才接受。返回快照或 ok=False。"""
    now = time.time()
    with _LOCK:
        if _TASK.get("status") != "active":
            return {"ok": False, "error": "当前没有进行中的 AI 任务"}
        n = len(_STEPS) + 1
        rec = {"n": n, "kind": _s(kind, 20) or "info", "text": _s(text, 300),
               "action": _s(action, 24), "detail": _s(detail, 240),
               "ok": bool(ok), "ts": now}
        _STEPS.append(rec)
        if len(_STEPS) > MAX_STEPS:
            del _STEPS[:len(_STEPS) - MAX_STEPS]
        _TASK["updated_at"] = now
        return _task_snap_locked()


def task_end(status="done", summary="", error=""):
    """结束当前任务并返回快照。status: done / cancelled / error。"""
    status = str(status or "done").strip().lower()
    if status not in ("done", "cancelled", "error"):
        status = "done"
    now = time.time()
    with _LOCK:
        if _TASK.get("status") != "active":
            snap = _task_snap_locked()
            snap["already_idle"] = True
            return snap
        _TASK["status"] = status
        _TASK["summary"] = _s(summary, 240)
        _TASK["error"] = _s(error, 240)
        _TASK["updated_at"] = now
        _TASK["finished_at"] = now
        label = {"done": "已完成", "cancelled": "已取消", "error": "失败"}.get(status, status)
        _STEPS.append({"n": len(_STEPS) + 1, "kind": "result", "action": "",
                       "text": (label + "：" + (_TASK.get("summary") or _TASK.get("error") or _TASK.get("goal") or "")).strip(),
                       "detail": _s(error, 240), "ok": status == "done", "ts": now})
        if len(_STEPS) > MAX_STEPS:
            del _STEPS[:len(_STEPS) - MAX_STEPS]
        return _task_snap_locked()


# ---------------- UI 语义地图 ----------------
def ui_report(payload):
    """接收前端 ai_bridge.js 上报的语义目标，返回 ok/count。"""
    if not isinstance(payload, dict):
        return {"ok": False, "error": "invalid payload"}
    raw_targets = payload.get("targets")
    targets = []
    seen = set()
    if isinstance(raw_targets, list):
        for t in raw_targets[:MAX_TARGETS]:
            if not isinstance(t, dict):
                continue
            tid = _s(t.get("id"), 80)
            if not re.fullmatch(r"[A-Za-z0-9_:.\-]{1,80}", tid or "") or tid in seen:
                continue
            seen.add(tid)
            actions = t.get("actions") if isinstance(t.get("actions"), list) else []
            actions = [a for a in (_s(x, 16) for x in actions[:6]) if a]
            targets.append({
                "id": tid,
                "role": _s(t.get("role"), 20) or "element",
                "label": _s(t.get("label"), 120),
                "text": _s(t.get("text"), 160),
                "value": _s(t.get("value"), 160),
                "placeholder": _s(t.get("placeholder"), 80),
                "checked": bool(t.get("checked")),
                "disabled": bool(t.get("disabled")),
                "rect": _rect(t.get("rect")),
                "frame": _s(t.get("frame"), 24) or "main",
                "app": _s(t.get("app"), 40),
                "win_id": _s(t.get("win_id"), 40),
                "ai": bool(t.get("ai")),
                "actions": actions,
            })
    raw_apps = payload.get("apps")
    apps = []
    if isinstance(raw_apps, list):
        for a in raw_apps[:80]:
            if not isinstance(a, dict):
                continue
            aid = _s(a.get("id"), 60)
            if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,60}", aid or ""):
                continue
            apps.append({"id": aid, "name": _s(a.get("name"), 60),
                         "desc": _s(a.get("desc"), 100),
                         "kind": _s(a.get("kind"), 16) or "web"})
    screen = payload.get("screen") if isinstance(payload.get("screen"), dict) else {}
    with _LOCK:
        _UI.update(targets=targets, apps=apps, ts=time.time(),
                   screen={"w": max(0, _i(screen.get("w", 0))),
                           "h": max(0, _i(screen.get("h", 0)))},
                   active_window=_s(payload.get("active_window"), 60))
    return {"ok": True, "count": len(targets), "apps": len(apps)}


def ui_snapshot():
    with _LOCK:
        snap = dict(_UI)
        snap["targets"] = list(_UI["targets"])
        snap["apps"] = list(_UI["apps"])
        snap["screen"] = dict(_UI["screen"])
    snap["age"] = round(max(0.0, time.time() - snap.get("ts", 0.0)), 2)
    snap["stale"] = snap["age"] > 8.0
    return snap


# ---------------- 动作队列 ----------------
def _clean_ws(value):
    if value in (None, ""):
        return ""
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("ai", "current"):
            return v
        if re.fullmatch(r"\d{1,2}", v):
            return int(v)
        return ""
    if isinstance(value, (int, float)):
        n = int(value)
        return n if 0 <= n < 12 else ""
    return ""


def cmd_push(cmd, **fields):
    global _CMD_SEQ
    cmd = _s(cmd, 20)
    if cmd not in AI_CMDS:
        return {"ok": False, "error": "unsupported ai command"}
    rec = {"ts": time.time()}
    raw_ws = fields.get("ws")
    ws = _clean_ws(raw_ws)
    if raw_ws not in (None, "") and ws == "":
        return {"ok": False, "error": "invalid ws"}
    if ws != "":
        rec["ws"] = ws
    if fields.get("background"):
        rec["background"] = True
    if cmd == "open_app":
        aid = _s(fields.get("app_id"), 60)
        if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,60}", aid or ""):
            return {"ok": False, "error": "invalid app_id"}
        rec["app_id"] = aid
        arg = _s(fields.get("arg"), 400)
        if arg:
            rec["arg"] = arg
    elif cmd == "click":
        tid = _s(fields.get("target_id"), 80)
        if not re.fullmatch(r"[A-Za-z0-9_:.\-]{1,80}", tid or ""):
            return {"ok": False, "error": "invalid target_id"}
        rec["target_id"] = tid
    elif cmd in ("type", "set_value"):
        tid = _s(fields.get("target_id"), 80)
        if tid and not re.fullmatch(r"[A-Za-z0-9_:.\-]{1,80}", tid):
            return {"ok": False, "error": "invalid target_id"}
        text = _s(fields.get("text" if cmd == "type" else "value"), 2000)
        if cmd == "type" and not text:
            return {"ok": False, "error": "empty text"}
        rec["target_id"] = tid
        rec["text"] = text
        rec["submit"] = bool(fields.get("submit"))
    elif cmd == "app_cmd":
        app = _s(fields.get("app"), 40)
        action = _s(fields.get("action"), 40)
        if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,40}", app or ""):
            return {"ok": False, "error": "invalid app"}
        if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,40}", action or ""):
            return {"ok": False, "error": "invalid app action"}
        args = fields.get("args") if isinstance(fields.get("args"), dict) else {}
        try:
            raw = json.dumps(args, ensure_ascii=False, separators=(",", ":"))
        except Exception:
            return {"ok": False, "error": "invalid args"}
        if len(raw) > 4000:
            return {"ok": False, "error": "args 过大（上限 4000 字节）"}
        rec["app"] = app
        rec["action"] = action
        rec["args"] = args
    with _LOCK:
        _CMD_SEQ += 1
        rec.update(seq=_CMD_SEQ, cmd=cmd)
        _CMD_QUEUE.append(rec)
        if len(_CMD_QUEUE) > MAX_CMDS:
            del _CMD_QUEUE[:len(_CMD_QUEUE) - 200]
    return {"ok": True, "seq": _CMD_SEQ}


def cmd_poll(since=0):
    try:
        since = int(since or 0)
    except Exception:
        since = 0
    with _LOCK:
        cmds = [dict(c) for c in _CMD_QUEUE if c["seq"] > since][-60:]
        seq = _CMD_SEQ
    return {"ok": True, "cmds": cmds, "seq": seq}


def result_report(payload):
    if not isinstance(payload, dict):
        return {"ok": False, "error": "invalid payload"}
    try:
        seq = int(payload.get("seq") or 0)
    except Exception:
        return {"ok": False, "error": "invalid seq"}
    rec = {"seq": seq, "ok": bool(payload.get("ok")),
           "detail": _s(payload.get("detail"), 600), "ts": time.time()}
    with _LOCK:
        _RESULTS[seq] = rec
        if len(_RESULTS) > 200:
            for k in sorted(_RESULTS)[:-150]:
                _RESULTS.pop(k, None)
    return {"ok": True, "seq": seq}


def wait_result(seq, timeout=1.5):
    deadline = time.time() + max(0.0, min(5.0, float(timeout)))
    while time.time() < deadline:
        with _LOCK:
            rec = _RESULTS.get(int(seq or 0))
        if rec:
            return dict(rec)
        time.sleep(0.04)
    return None


def status():
    now = time.time()
    with _LOCK:
        age = now - _UI["ts"] if _UI["ts"] else None
        active = _TASK.get("status") == "active"
        return {"ok": True, "targets": len(_UI["targets"]), "apps": len(_UI["apps"]),
                "ui_age": round(age, 2) if age is not None else None,
                "active_window": _UI["active_window"], "pending_cmds": len(_CMD_QUEUE),
                "seq": _CMD_SEQ, "task_active": active,
                "task_status": _TASK.get("status"), "task_id": _TASK.get("id", "")}