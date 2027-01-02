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
import os
import re
import sys
import tempfile
import threading
import time
import uuid

MAX_TARGETS = 240
MAX_CMDS = 300
MAX_STEPS = 80
MAX_HISTORY = 30
MAX_SESSIONS = 30
MAX_SESSION_MESSAGES = 100
MAX_MESSAGE_CHARS = 8000
AI_CMDS = {"open_app", "click", "hover", "pointer", "drag", "wheel", "scroll_to",
           "key", "focus", "set_checked", "type", "set_value", "app_cmd"}

_LOCK = threading.Lock()
_HIST_LOCK = threading.Lock()
_SESS_LOCK = threading.Lock()
_UI = {"targets": [], "apps": [], "screen": {}, "active_window": "", "ts": 0.0, "report_seq": 0, "error": "", "raw_count": 0}
_CMD_QUEUE = []
_CMD_SEQ = 0
_RESULTS = {}

_TASK_SEQ = 0
_TASK = {
    "id": "", "goal": "", "status": "idle", "source": "", "workspace": None,
    "started_at": 0.0, "updated_at": 0.0, "finished_at": 0.0,
    "summary": "", "error": "",
    "progress": 0.0, "phase": 0, "phase_total": 5,
    "step_current": 0, "step_total": 0, "current_step": "",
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


def _f(value, default=0.0):
    try:
        v = float(value)
        if v != v:
            return default
        return v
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
            "progress": 2.0, "phase": 0, "phase_total": 5,
            "step_current": 0, "step_total": 0, "current_step": "AI 工作台已启动",
        })
        _STEPS.clear()
        _STEPS.append({"n": 1, "kind": "system", "text": "AI 工作台已启动：" + goal,
                       "ok": True, "ts": now})
        return _task_snap_locked()


def _num(value, default=None):
    try:
        v = float(value)
        if v != v:
            return default
        return v
    except Exception:
        return default


def task_step(kind="info", text="", ok=True, action="", detail="",
              progress=None, phase=None, step_current=None, step_total=None,
              current_step=None):
    """记录一个任务进度步骤；只有任务进行中才接受。返回快照或 ok=False。
    progress/phase/step_current/step_total/current_step 为可选结构化进度字段，
    供宿主灵动岛和主桌面 AI 窗口精简显示进度与当前步骤。"""
    now = time.time()
    with _LOCK:
        if _TASK.get("status") != "active":
            return {"ok": False, "error": "当前没有进行中的 AI 任务"}
        n = len(_STEPS) + 1
        text_s = _s(text, 300)
        rec = {"n": n, "kind": _s(kind, 20) or "info", "text": text_s,
               "action": _s(action, 24), "detail": _s(detail, 240),
               "ok": bool(ok), "ts": now}
        _STEPS.append(rec)
        if len(_STEPS) > MAX_STEPS:
            del _STEPS[:len(_STEPS) - MAX_STEPS]
        cur_p = float(_TASK.get("progress") or 0.0)
        pv = _num(progress)
        if pv is None:
            # 非统一流程的普通 Agent 动作没有显式进度：缓慢推进到 94%，避免看起来卡住
            if rec["action"] != "flow" and cur_p < 94.0:
                pv = min(94.0, cur_p + max(0.5, (95.0 - cur_p) * 0.04))
        if pv is not None:
            _TASK["progress"] = round(max(cur_p, max(0.0, min(100.0, pv))), 1)
        ph = _num(phase)
        if ph is not None:
            _TASK["phase"] = max(0, _i(ph))
        sc = _num(step_current)
        if sc is not None:
            _TASK["step_current"] = max(0, _i(sc))
        st = _num(step_total)
        if st is not None:
            _TASK["step_total"] = max(0, _i(st))
        cs = _s(current_step, 120) if current_step is not None else ""
        if cs:
            _TASK["current_step"] = cs
        elif text_s:
            _TASK["current_step"] = text_s[:120]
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
        if status == "done":
            _TASK["progress"] = 100.0
        _TASK["current_step"] = {"done": "任务已完成", "cancelled": "任务已取消", "error": "任务失败"}.get(status, status)
        label = {"done": "已完成", "cancelled": "已取消", "error": "失败"}.get(status, status)
        _STEPS.append({"n": len(_STEPS) + 1, "kind": "result", "action": "",
                       "text": (label + "：" + (_TASK.get("summary") or _TASK.get("error") or _TASK.get("goal") or "")).strip(),
                       "detail": _s(error, 240), "ok": status == "done", "ts": now})
        if len(_STEPS) > MAX_STEPS:
            del _STEPS[:len(_STEPS) - MAX_STEPS]
        snap = _task_snap_locked()
    # v4.58：任务结束后持久化历史快照；历史写入失败绝不影响任务主流程。
    try:
        _history_add(snap)
    except Exception as e:
        print("[plox_ai] ai history record failed:", str(e)[:160], file=sys.stderr)
    return snap


# ---------------- v4.58：AI 任务历史（最近 30 条，持久化到 ~/.config/ploxos/ai-history.json） ----------------
def history_path():
    """返回任务历史文件路径；支持 PLOXOS_AI_HISTORY_FILE 覆盖（测试/隔离环境）。"""
    override = (os.environ.get("PLOXOS_AI_HISTORY_FILE") or os.environ.get("PLOXOS_AI_HISTORY_PATH") or "").strip()
    if override:
        return os.path.expanduser(override)
    home = (os.environ.get("PLOXOS_HOME") or os.environ.get("HOME") or "").strip()
    if not home or home == "~":
        home = os.path.expanduser("~")
    if not home or home == "~":
        home = "/home/nova"
    return os.path.join(home, ".config", "ploxos", "ai-history.json")


def _history_entry(snap, recorded_at=None):
    """把任务快照规整为可持久化/可回传的历史条目（完整字段 + 步骤列表）。"""
    now = time.time() if recorded_at is None else _f(recorded_at, time.time())
    raw_steps = snap.get("steps") if isinstance(snap.get("steps"), list) else []
    steps = []
    for i, st in enumerate(raw_steps):
        if not isinstance(st, dict):
            continue
        steps.append({
            "n": _i(st.get("n"), i + 1),
            "kind": _s(st.get("kind"), 20) or "info",
            "text": _s(st.get("text"), 300),
            "action": _s(st.get("action"), 24),
            "detail": _s(st.get("detail"), 240),
            "ok": bool(st.get("ok", True)),
            "ts": round(_f(st.get("ts"), 0.0), 3),
        })
    started = _f(snap.get("started_at"), 0.0)
    finished = _f(snap.get("finished_at"), now) or now
    elapsed = max(0.0, round(finished - started, 1)) if started else 0.0
    status = str(snap.get("status") or "done").strip().lower()
    if status not in ("done", "cancelled", "error"):
        status = "done"
    ws = snap.get("workspace")
    ws = int(ws) if isinstance(ws, (int, float)) and not isinstance(ws, bool) else None
    progress = _f(snap.get("progress"), 0.0)
    return {
        "id": _s(snap.get("id"), 64),
        "history_id": _s(snap.get("history_id"), 48) or ("h-%d-%s" % (int(now * 1000), uuid.uuid4().hex[:10])),
        "goal": _s(snap.get("goal"), 240),
        "status": status,
        "source": _s(snap.get("source"), 24) or "api",
        "workspace": ws,
        "started_at": round(started, 3),
        "updated_at": round(_f(snap.get("updated_at"), finished), 3),
        "finished_at": round(finished, 3),
        "recorded_at": round(now, 3),
        "elapsed": elapsed,
        "progress": round(max(0.0, min(100.0, progress)), 1),
        "phase": max(0, _i(snap.get("phase"), 0)),
        "phase_total": max(1, _i(snap.get("phase_total"), 5)),
        "step_current": max(0, _i(snap.get("step_current"), 0)),
        "step_total": max(0, _i(snap.get("step_total"), 0)),
        "current_step": _s(snap.get("current_step"), 120),
        "summary": _s(snap.get("summary"), 240),
        "error": _s(snap.get("error"), 240),
        "step_count": len(steps),
        "ok_steps": sum(1 for st in steps if st.get("ok") is not False),
        "failed_steps": sum(1 for st in steps if st.get("ok") is False),
        "steps": steps,
    }


def _history_norm(raw):
    if not isinstance(raw, dict):
        return None
    goal = _s(raw.get("goal"), 240)
    if not goal:
        return None
    rec = _history_entry(raw, recorded_at=_f(raw.get("recorded_at"), _f(raw.get("finished_at"), time.time())))
    # 保留原本记录时间，避免读取时被当前时钟覆盖
    rec["recorded_at"] = round(_f(raw.get("recorded_at"), rec["finished_at"]), 3)
    rec["goal"] = goal
    return rec


def _history_write(items):
    """原子写入历史文件；失败返回 False 且不抛出异常影响调用方。"""
    path = history_path()
    try:
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".ai-history.", suffix=".tmp", dir=folder or ".")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"version": 1, "limit": MAX_HISTORY,
                           "updated_at": round(time.time(), 3),
                           "items": list(items or [])[:MAX_HISTORY]},
                          f, ensure_ascii=False, indent=1)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
            try:
                os.chmod(path, 0o600)
            except Exception:
                pass
        except Exception:
            try:
                os.unlink(tmp)
            except Exception:
                pass
            raise
        return True
    except Exception as e:
        print("[plox_ai] ai history write failed:", str(e)[:160], file=sys.stderr)
        return False


def _history_load():
    """读取历史（新→旧）。文件缺失返回空列表；损坏时自动重置为空历史。"""
    path = history_path()
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        return []
    except Exception as e:
        print("[plox_ai] ai history corrupted, reset empty:", str(e)[:160], file=sys.stderr)
        try:
            _history_write([])
        except Exception:
            pass
        return []
    raw_items = raw.get("items") if isinstance(raw, dict) else raw
    if not isinstance(raw_items, list):
        try:
            _history_write([])
        except Exception:
            pass
        return []
    items = []
    legacy_seen = {}
    for it in raw_items:
        rec = _history_norm(it)
        if rec:
            hid = _s((it or {}).get("history_id"), 48) if isinstance(it, dict) else ""
            if not hid:
                base = "legacy-%d-%s" % (int(_f(rec.get("recorded_at"), 0) * 1000), rec.get("id") or "task")
                legacy_seen[base] = legacy_seen.get(base, 0) + 1
                hid = base if legacy_seen[base] == 1 else "%s-%d" % (base, legacy_seen[base])
            rec["history_id"] = hid
            items.append(rec)
        if len(items) >= MAX_HISTORY:
            break
    return items


def _history_add(snap):
    entry = _history_entry(snap)
    if not entry.get("goal"):
        return None
    with _HIST_LOCK:
        items = _history_load()
        items.insert(0, entry)
        items = items[:MAX_HISTORY]
        _history_write(items)
    return entry


def _history_stats(items):
    """按全部历史记录计算统计（不受筛选影响），无记录时各项为 0。"""
    source = list(items or [])
    total = len(source)
    done = sum(1 for it in source if (it or {}).get("status") == "done")
    failed = sum(1 for it in source if (it or {}).get("status") == "error")
    cancelled = sum(1 for it in source if (it or {}).get("status") == "cancelled")
    elapsed = sum(max(0.0, _f((it or {}).get("elapsed"), 0.0)) for it in source)
    return {
        "total": total,
        "done": done,
        "failed": failed,
        "cancelled": cancelled,
        "success_rate": round(done * 100.0 / total, 1) if total else 0.0,
        "avg_elapsed": round(elapsed / total, 1) if total else 0.0,
    }


def _history_status_ok(status):
    return status in ("", "all", "done", "error", "failed", "cancelled", "canceled", "unfinished")


def ai_history(q="", status="", limit=MAX_HISTORY):
    """返回任务历史（新→旧），支持关键词/状态筛选与条数限制，并返回全部历史统计。

    - q: 在 goal/summary/error/id 中做不区分大小写的子串匹配
    - status: done / error / cancelled / unfinished（error+cancelled），空或 all 不过滤
    - limit: 默认 30，限制在 1..MAX_HISTORY；非法值回退默认
    - v4.58 无参数调用兼容：响应仍包含 ok/limit/total/items
    """
    with _HIST_LOCK:
        all_items = _history_load()
    stats = _history_stats(all_items)
    raw_q = q if isinstance(q, str) else ("" if q is None else str(q))
    query = " ".join(raw_q.strip().split())[:120]
    raw_status = status if isinstance(status, str) else ("" if status is None else str(status))
    st = raw_status.strip().lower() or "all"
    if not _history_status_ok(st):
        return {
            "ok": False, "error": "无效的状态筛选：%s" % raw_status[:40],
            "limit": MAX_HISTORY, "total": len(all_items), "matched": 0,
            "stats": stats, "items": [],
        }
    if st.startswith("cancel"):
        st = "cancelled"
    if st == "failed":
        st = "error"
    try:
        lim = int(limit)
    except Exception:
        lim = MAX_HISTORY
    if lim <= 0:
        lim = MAX_HISTORY
    lim = max(1, min(MAX_HISTORY, lim))
    needle = query.lower()
    filtered = []
    for it in all_items:
        if st == "done" and (it.get("status") or "") != "done":
            continue
        if st == "error" and (it.get("status") or "") != "error":
            continue
        if st == "cancelled" and (it.get("status") or "") != "cancelled":
            continue
        if st == "unfinished" and (it.get("status") or "") not in ("error", "cancelled"):
            continue
        if needle:
            hay = " ".join(str(it.get(k) or "") for k in ("goal", "summary", "error", "id")).lower()
            if needle not in hay:
                continue
        filtered.append(it)
    return {
        "ok": True, "limit": MAX_HISTORY, "applied_limit": lim,
        "query": query, "status": st,
        "total": len(filtered), "total_all": len(all_items),
        "stats": stats, "items": filtered[:lim],
    }


def ai_history_delete(item_id):
    """按 history_id（或兼容旧版任务 id）删除单条历史并原子落盘；不存在或写入失败返回 ok=False。"""
    ident = _s(item_id, 64)
    if not ident:
        return {"ok": False, "error": "缺少任务 ID", "deleted": 0,
                "limit": MAX_HISTORY, "total": 0, "items": []}
    with _HIST_LOCK:
        items = _history_load()
        idxs = [i for i, it in enumerate(items) if (it or {}).get("history_id") == ident]
        if not idxs:
            idxs = [i for i, it in enumerate(items) if (it or {}).get("id") == ident]
        if not idxs:
            return {"ok": False, "error": "未找到该历史任务", "deleted": 0, "id": ident,
                    "limit": MAX_HISTORY, "total": len(items), "items": items,
                    "stats": _history_stats(items)}
        removed_item = items.pop(idxs[0])
        kept = items
        written = _history_write(kept)
    if not written:
        return {"ok": False, "error": "删除历史记录失败（无法写入历史文件）",
                "deleted": 0, "id": ident, "limit": MAX_HISTORY,
                "total": len(items) + 1, "items": [], "stats": _history_stats(items) }
    return {"ok": True, "deleted": 1, "id": ident,
            "history_id": removed_item.get("history_id", ""),
            "task_id": removed_item.get("id", ""), "limit": MAX_HISTORY,
            "total": len(kept), "items": [], "stats": _history_stats(kept)}


def ai_history_clear():
    """清空任务历史并持久化空记录。"""
    with _HIST_LOCK:
        items = _history_load()
        written = _history_write([])
    empty_stats = _history_stats([])
    if not written:
        return {"ok": False, "error": "清空任务历史失败（无法写入历史文件）",
                "cleared": 0, "limit": MAX_HISTORY, "total": 0, "stats": _history_stats(items),
                "items": []}
    return {"ok": True, "cleared": len(items), "limit": MAX_HISTORY, "total": 0,
            "stats": empty_stats, "items": []}



# ---------------- v4.64：AI 多会话对话中心（本地持久化，30 个会话） ----------------
def sessions_path():
    """返回多会话存储路径；支持 PLOXOS_AI_SESSIONS_FILE/PLOXOS_AI_SESSIONS_PATH 覆盖。"""
    override = (os.environ.get("PLOXOS_AI_SESSIONS_FILE") or os.environ.get("PLOXOS_AI_SESSIONS_PATH") or "").strip()
    if override:
        return os.path.expanduser(override)
    return os.path.join(os.path.dirname(history_path()), "ai-sessions.json")


def _session_title_from_text(text, fallback="新对话"):
    raw = " ".join(str(text or "").replace("\x00", " ").split()).strip()
    if not raw:
        return fallback
    return raw[:28] + ("…" if len(raw) > 28 else "")


def _session_title(text):
    raw = " ".join(str(text or "").replace("\x00", " ").split()).strip()
    return raw[:40] if raw else ""


def _session_id_ok(sid):
    return bool(re.fullmatch(r"s-[a-z0-9]{4,32}", str(sid or "")))


def _new_session_id():
    return "s-" + uuid.uuid4().hex[:10]


def _session_msg_norm(raw):
    if not isinstance(raw, dict):
        return None
    role = str(raw.get("role") or "").strip().lower()
    if role not in ("user", "assistant"):
        return None
    content = str(raw.get("content") if raw.get("content") is not None else "")
    content = content.replace("\x00", " ").strip()
    if not content:
        return None
    item = {"role": role, "content": content[:MAX_MESSAGE_CHARS]}
    if role == "assistant":
        srcs = raw.get("sources") if isinstance(raw.get("sources"), list) else []
        out_src = []
        for x in srcs[:4]:
            if not isinstance(x, dict):
                continue
            url = str(x.get("url") or "").strip()[:260]
            if not re.match(r"^https?://", url, re.I):
                continue
            out_src.append({"title": _s(x.get("title"), 90), "url": url,
                            "snippet": _s(x.get("snippet"), 140), "site": _s(x.get("site"), 40)})
        if out_src:
            item["sources"] = out_src
        sr = raw.get("search") if isinstance(raw.get("search"), dict) else None
        if sr is not None:
            item["search"] = {"mode": _s(sr.get("mode"), 8), "enabled": bool(sr.get("enabled")),
                              "used": bool(sr.get("used")), "query": _s(sr.get("query"), 120),
                              "error": _s(sr.get("error"), 120), "count": max(0, _i(sr.get("count"), 0))}
        act = str(raw.get("action") or "").strip().lower()[:20]
        if act in ("goto-ai", "plan"):
            item["action"] = act
    return item


def _session_messages_norm(raw):
    if not isinstance(raw, list):
        return []
    msgs = []
    for x in raw:
        m = _session_msg_norm(x)
        if m:
            msgs.append(m)
    return msgs[-MAX_SESSION_MESSAGES:]


def _session_preview(messages):
    msgs = messages if isinstance(messages, list) else []
    for m in reversed(msgs):
        if m.get("role") == "user" and m.get("content"):
            return _s(m.get("content"), 90)
    for m in reversed(msgs):
        if m.get("content"):
            return _s(m.get("content"), 90)
    return "还没有消息"


def _session_norm(raw):
    if not isinstance(raw, dict):
        return None
    sid = str(raw.get("id") or "").strip()
    if not _session_id_ok(sid):
        sid = _new_session_id()
    msgs = _session_messages_norm(raw.get("messages"))
    title = _session_title(raw.get("title"))
    if not title:
        first_user = next((m.get("content") for m in msgs if m.get("role") == "user" and m.get("content")), "")
        title = _session_title_from_text(first_user)
    now = time.time()
    created = _f(raw.get("created_at"), now)
    updated = _f(raw.get("updated_at"), created) or created
    return {"id": sid, "title": title[:40], "created_at": round(created, 3),
            "updated_at": round(max(created, updated), 3), "pinned": bool(raw.get("pinned")),
            "messages": msgs}


def _sessions_sort(sessions):
    out = list(sessions or [])
    out.sort(key=lambda s: (0 if s.get("pinned") else 1, -float(s.get("updated_at") or 0)))
    return out


def _sessions_default():
    return {"version": 1, "active_id": "", "updated_at": 0.0, "sessions": []}


def _sessions_norm(raw):
    data = _sessions_default()
    if isinstance(raw, dict):
        raw_list = raw.get("sessions") if isinstance(raw.get("sessions"), list) else []
        seen = set()
        sessions = []
        for item in raw_list:
            sess = _session_norm(item)
            if not sess or sess["id"] in seen:
                continue
            seen.add(sess["id"])
            sessions.append(sess)
        sessions = _sessions_sort(sessions)[:MAX_SESSIONS]
        active = str(raw.get("active_id") or "").strip()
        if active not in seen:
            active = sessions[0]["id"] if sessions else ""
        data.update({"active_id": active, "sessions": sessions,
                     "updated_at": round(_f(raw.get("updated_at"), 0.0), 3)})
    return data


def _sessions_write(data):
    """原子写入多会话文件（0600）；失败返回 False，不抛出。"""
    path = sessions_path()
    try:
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".ai-sessions.", suffix=".tmp", dir=folder or ".")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"version": 1, "active_id": data.get("active_id") or "",
                           "updated_at": round(time.time(), 3),
                           "sessions": list(data.get("sessions") or [])[:MAX_SESSIONS]},
                          f, ensure_ascii=False, indent=1)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
            try:
                os.chmod(path, 0o600)
            except Exception:
                pass
        except Exception:
            try:
                os.unlink(tmp)
            except Exception:
                pass
            raise
        return True
    except Exception as e:
        print("[plox_ai] ai sessions write failed:", str(e)[:160], file=sys.stderr)
        return False


def _sessions_load():
    """读取多会话存储；缺失或损坏返回空结构（损坏文件会被重置为空）。"""
    path = sessions_path()
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        return _sessions_default()
    except Exception as e:
        print("[plox_ai] ai sessions corrupted, reset empty:", str(e)[:160], file=sys.stderr)
        try:
            _sessions_write(_sessions_default())
        except Exception:
            pass
        return _sessions_default()
    return _sessions_norm(raw)


def _session_full(sess):
    if not sess:
        return None
    out = {k: sess.get(k) for k in ("id", "title", "created_at", "updated_at", "pinned")}
    out["messages"] = list(sess.get("messages") or [])
    out["message_count"] = len(out["messages"])
    return out


def _session_summary(sess):
    if not sess:
        return None
    msgs = sess.get("messages") or []
    return {"id": sess.get("id"), "title": sess.get("title") or "新对话",
            "created_at": sess.get("created_at", 0), "updated_at": sess.get("updated_at", 0),
            "pinned": bool(sess.get("pinned")), "message_count": len(msgs),
            "preview": _session_preview(msgs),
            "last_role": (msgs[-1].get("role") if msgs else "")}


def _sessions_find(data, sid):
    sid = str(sid or "").strip()
    for s in data.get("sessions") or []:
        if s.get("id") == sid:
            return s
    return None


def _sessions_public(data, active_full=False, q=""):
    sessions = _sessions_sort(data.get("sessions") or [])
    active = _sessions_find(data, data.get("active_id"))
    if active is None and sessions:
        active = sessions[0]
        data["active_id"] = active.get("id")
    needle = " ".join(str(q or "").strip().split()).lower()[:120]
    matched = []
    for s in sessions:
        if needle:
            hay = " ".join([str(s.get("title") or ""), _session_preview(s.get("messages") or [])] +
                           [str(m.get("content") or "") for m in (s.get("messages") or [])]).lower()
            if needle not in hay:
                continue
        matched.append(_session_summary(s))
    out = {"ok": True, "active_id": data.get("active_id") or "",
           "sessions": matched, "total": len(sessions), "matched": len(matched),
           "active": _session_full(active) if active_full else None}
    return out


def ai_sessions_list(q=""):
    """列出全部对话摘要（置顶优先、最近更新优先），可带 q 关键词筛选。"""
    with _SESS_LOCK:
        data = _sessions_load()
        return _sessions_public(data, active_full=True, q=q)


def ai_sessions_action(data):
    """v4.64：对话增删改查动作。actions: create/save/append/rename/pin/activate/delete/clear。"""
    data = data if isinstance(data, dict) else {}
    act = str(data.get("action") or "").strip().lower()
    if act not in ("create", "save", "append", "rename", "pin", "activate", "delete", "clear"):
        return {"ok": False, "error": "无效的对话操作"}
    now = time.time()
    with _SESS_LOCK:
        store = _sessions_load()
        sessions = store.get("sessions") or []
        active_id = store.get("active_id") or ""
        result_extra = {}
        if act == "create":
            msgs = _session_messages_norm(data.get("messages"))
            title = _session_title(data.get("title"))
            if not title:
                first_user = next((m.get("content") for m in msgs if m.get("role") == "user" and m.get("content")), "")
                title = _session_title_from_text(first_user)
            sess = {"id": _new_session_id(), "title": title[:40] or "新对话",
                    "created_at": round(now, 3), "updated_at": round(now, 3),
                    "pinned": bool(data.get("pinned")), "messages": msgs}
            sessions.append(sess)
            if len(sessions) > MAX_SESSIONS:
                ordered = _sessions_sort(sessions)
                # 超出上限时淘汰最旧的未置顶会话；全部置顶时淘汰最旧会话
                keep = ordered[:MAX_SESSIONS]
                keep_ids = {x["id"] for x in keep}
                sessions[:] = [x for x in sessions if x["id"] in keep_ids]
                if sess["id"] not in keep_ids:
                    # 极端情况：新会话本身最旧？时间最新不会；保底确保新会话存在
                    sessions = ordered[:MAX_SESSIONS - 1] + [sess]
            active_id = sess["id"]
            store["sessions"] = sessions
            store["active_id"] = active_id
            result_extra["session"] = _session_full(sess)
            result_extra["active"] = _session_full(sess)
        elif act == "save":
            sid = str(data.get("id") or active_id).strip()
            sess = _sessions_find(store, sid)
            if not sess:
                return {"ok": False, "error": "对话不存在或已被删除"}
            if "messages" in data:
                sess["messages"] = _session_messages_norm(data.get("messages"))
            if "title" in data and _session_title(data.get("title")):
                sess["title"] = _session_title(data.get("title"))
            elif sess.get("title") == "新对话":
                first_user = next((m.get("content") for m in sess.get("messages") or []
                                   if m.get("role") == "user" and m.get("content")), "")
                if first_user:
                    sess["title"] = _session_title_from_text(first_user)
            sess["updated_at"] = round(now, 3)
            result_extra["session"] = _session_full(sess)
        elif act == "append":
            sid = str(data.get("id") or active_id).strip()
            sess = _sessions_find(store, sid)
            if not sess:
                return {"ok": False, "error": "对话不存在或已被删除"}
            raw_msgs = data.get("messages")
            if isinstance(raw_msgs, dict):
                raw_msgs = [raw_msgs]
            add = _session_messages_norm(raw_msgs)
            if not add:
                return {"ok": False, "error": "没有可追加的有效消息"}
            existing = list(sess.get("messages") or [])
            sess["messages"] = (existing + add)[-MAX_SESSION_MESSAGES:]
            if sess.get("title") == "新对话":
                first_user = next((m.get("content") for m in sess.get("messages") or []
                                   if m.get("role") == "user" and m.get("content")), "")
                if first_user:
                    sess["title"] = _session_title_from_text(first_user)
            sess["updated_at"] = round(now, 3)
            result_extra["session"] = _session_full(sess)
        elif act == "rename":
            sess = _sessions_find(store, data.get("id"))
            if not sess:
                return {"ok": False, "error": "对话不存在或已被删除"}
            title = _session_title(data.get("title"))
            if not title:
                return {"ok": False, "error": "标题不能为空"}
            sess["title"] = title[:40]
            result_extra["session"] = _session_full(sess)
        elif act == "pin":
            sess = _sessions_find(store, data.get("id"))
            if not sess:
                return {"ok": False, "error": "对话不存在或已被删除"}
            if "pinned" in data:
                sess["pinned"] = bool(data.get("pinned"))
            else:
                sess["pinned"] = not bool(sess.get("pinned"))
            result_extra["session"] = _session_full(sess)
        elif act == "activate":
            sess = _sessions_find(store, data.get("id"))
            if not sess:
                return {"ok": False, "error": "对话不存在或已被删除"}
            active_id = sess["id"]
            store["active_id"] = active_id
            result_extra["session"] = _session_full(sess)
            result_extra["active"] = _session_full(sess)
        elif act == "delete":
            sid = str(data.get("id") or "").strip()
            sess = _sessions_find(store, sid)
            if not sess:
                return {"ok": False, "error": "对话不存在或已被删除"}
            was_active = (sid == active_id)
            store["sessions"] = [x for x in sessions if x.get("id") != sid]
            if was_active:
                rest = _sessions_sort(store["sessions"])
                active_id = rest[0]["id"] if rest else ""
                store["active_id"] = active_id
                result_extra["active"] = _session_full(rest[0]) if rest else None
                result_extra["active_changed"] = True
            else:
                result_extra["active_changed"] = False
                result_extra["active"] = _session_full(_sessions_find(store, active_id))
            result_extra["deleted_id"] = sid
        elif act == "clear":
            sid = str(data.get("id") or active_id).strip()
            sess = _sessions_find(store, sid)
            if not sess:
                return {"ok": False, "error": "对话不存在或已被删除"}
            sess["messages"] = []
            title = _session_title(data.get("title"))
            sess["title"] = title[:40] if title else "新对话"
            sess["updated_at"] = round(now, 3)
            result_extra["session"] = _session_full(sess)
            if sid == active_id or not active_id:
                active_id = sess["id"]
                store["active_id"] = active_id
                result_extra["active"] = _session_full(sess)
        store["sessions"] = _sessions_sort(store.get("sessions") or [])
        store["active_id"] = active_id
        if not _sessions_write(store):
            return {"ok": False, "error": "无法写入对话记录文件"}
        out = _sessions_public(store, active_full=False)
        out.update(result_extra)
        out["action"] = act
        return out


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
            actions = [a for a in (_s(x, 16) for x in actions[:12]) if a]
            raw_opts = t.get("options") if isinstance(t.get("options"), list) else []
            options = []
            for o in raw_opts[:24]:
                if not isinstance(o, dict):
                    continue
                options.append({"value": _s(o.get("value"), 60), "label": _s(o.get("label"), 60),
                                "selected": bool(o.get("selected")), "disabled": bool(o.get("disabled"))})
            raw_checked = t.get("checked")
            targets.append({
                "id": tid,
                "role": _s(t.get("role"), 20) or "element",
                "tag": _s(t.get("tag"), 16),
                "type": _s(t.get("type"), 16),
                "label": _s(t.get("label"), 120),
                "text": _s(t.get("text"), 160),
                "value": _s(t.get("value"), 160),
                "placeholder": _s(t.get("placeholder"), 80),
                "checked": bool(raw_checked) if raw_checked is not None else False,
                "disabled": bool(t.get("disabled")),
                "editable": bool(t.get("editable")),
                "multiline": bool(t.get("multiline")),
                "readonly": bool(t.get("readonly")),
                "required": bool(t.get("required")),
                "expanded": bool(t.get("expanded")),
                "pressed": bool(t.get("pressed")),
                "selected": bool(t.get("selected")),
                "hint": _s(t.get("hint"), 120),
                "href": _s(t.get("href"), 160),
                "min": _s(t.get("min"), 20),
                "max": _s(t.get("max"), 20),
                "step": _s(t.get("step"), 20),
                "options": options,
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
                   active_window=_s(payload.get("active_window"), 60),
                   report_seq=_i(payload.get("report_seq", 0)),
                   error=_s(payload.get("error"), 300),
                   raw_count=len(raw_targets) if isinstance(raw_targets, list) else 0)
    return {"ok": True, "count": len(targets), "apps": len(apps), "report_seq": _i(payload.get("report_seq", 0))}


def ui_snapshot():
    with _LOCK:
        snap = dict(_UI)
        snap["targets"] = list(_UI["targets"])
        snap["apps"] = list(_UI["apps"])
        snap["screen"] = dict(_UI["screen"])
        snap["report_seq"] = _UI.get("report_seq", 0)
        snap["error"] = _UI.get("error", "")
        snap["raw_count"] = _UI.get("raw_count", 0)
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


def _tid_checked(value, required=True):
    tid = _s(value, 80)
    if not tid:
        if required:
            return None, "需要 target_id"
        return "", ""
    if not re.fullmatch(r"[A-Za-z0-9_:.\-]{1,80}", tid):
        return None, "invalid target_id"
    return tid, ""


def _mods_checked(raw):
    if raw in (None, ""):
        return []
    if not isinstance(raw, (list, tuple)):
        return None
    alias = {"ctrl": "ctrl", "control": "ctrl", "shift": "shift", "alt": "alt", "option": "alt",
             "meta": "meta", "cmd": "meta", "command": "meta", "win": "meta"}
    out = []
    for x in raw[:4]:
        key = _s(x, 12).lower()
        if key not in alias:
            return None
        if alias[key] not in out:
            out.append(alias[key])
    return out


def _at_checked(raw):
    if raw is None or raw == "":
        return None, ""
    if not isinstance(raw, (list, tuple)) or len(raw) < 2:
        return None, "at 必须是 [x,y]（0~1 相对坐标）"
    try:
        rx = max(0.0, min(1.0, float(raw[0])))
        ry = max(0.0, min(1.0, float(raw[1])))
    except Exception:
        return None, "at 必须是 [x,y]（0~1 相对坐标）"
    return [round(rx, 4), round(ry, 4)], ""


def _int_clamped(value, lo, hi, default=0):
    try:
        n = int(round(float(value)))
    except Exception:
        n = default
    return max(lo, min(hi, n))


def _num_clamped(value, lo, hi, default=0.0):
    try:
        n = float(value)
    except Exception:
        n = default
    return max(lo, min(hi, n))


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
        tid, err = _tid_checked(fields.get("target_id"))
        if err:
            return {"ok": False, "error": err}
        button = _s(fields.get("button"), 10).lower() or "left"
        if button not in ("left", "right", "middle"):
            return {"ok": False, "error": "button 仅支持 left/right/middle"}
        mods = _mods_checked(fields.get("modifiers"))
        if mods is None:
            return {"ok": False, "error": "modifiers 仅支持 ctrl/shift/alt/meta"}
        at, err = _at_checked(fields.get("at"))
        if err:
            return {"ok": False, "error": err}
        rec.update(target_id=tid, button=button,
                   count=_int_clamped(fields.get("count"), 1, 3, 1),
                   modifiers=mods, hold_ms=_int_clamped(fields.get("hold_ms"), 0, 5000, 0))
        if at is not None:
            rec["at"] = at
    elif cmd == "hover":
        tid, err = _tid_checked(fields.get("target_id"))
        if err:
            return {"ok": False, "error": err}
        mods = _mods_checked(fields.get("modifiers"))
        if mods is None:
            return {"ok": False, "error": "modifiers 仅支持 ctrl/shift/alt/meta"}
        at, err = _at_checked(fields.get("at"))
        if err:
            return {"ok": False, "error": err}
        rec.update(target_id=tid, modifiers=mods,
                   duration_ms=_int_clamped(fields.get("duration_ms", 80), 0, 5000, 80),
                   leave=bool(fields.get("leave")))
        if at is not None:
            rec["at"] = at
    elif cmd == "pointer":
        tid, err = _tid_checked(fields.get("target_id"))
        if err:
            return {"ok": False, "error": err}
        phase = _s(fields.get("phase"), 10).lower()
        if phase not in ("move", "down", "up"):
            return {"ok": False, "error": "pointer.phase 仅支持 move/down/up"}
        button = _s(fields.get("button"), 10).lower() or "left"
        if button not in ("left", "right", "middle"):
            return {"ok": False, "error": "button 仅支持 left/right/middle"}
        mods = _mods_checked(fields.get("modifiers"))
        if mods is None:
            return {"ok": False, "error": "modifiers 仅支持 ctrl/shift/alt/meta"}
        at, err = _at_checked(fields.get("at"))
        if err:
            return {"ok": False, "error": err}
        rec.update(target_id=tid, phase=phase, button=button, modifiers=mods,
                   hold_ms=_int_clamped(fields.get("hold_ms"), 0, 5000, 0),
                   click=bool(fields.get("click", True)))
        if at is not None:
            rec["at"] = at
    elif cmd == "drag":
        tid, err = _tid_checked(fields.get("target_id"))
        if err:
            return {"ok": False, "error": err}
        mods = _mods_checked(fields.get("modifiers"))
        if mods is None:
            return {"ok": False, "error": "modifiers 仅支持 ctrl/shift/alt/meta"}
        at, err = _at_checked(fields.get("at"))
        if err:
            return {"ok": False, "error": err}
        to, err = _at_checked(fields.get("to"))
        if err:
            return {"ok": False, "error": "to 必须是 [x,y]（0~1 相对坐标）"}
        to_tid = ""
        if fields.get("to_target_id"):
            to_tid, err = _tid_checked(fields.get("to_target_id"))
            if err:
                return {"ok": False, "error": err}
        button = _s(fields.get("button"), 10).lower() or "left"
        if button not in ("left", "right", "middle"):
            return {"ok": False, "error": "button 仅支持 left/right/middle"}
        dx = _num_clamped(fields.get("dx", 0), -4000, 4000, 0)
        dy = _num_clamped(fields.get("dy", 0), -4000, 4000, 0)
        if not to_tid and to is None and not dx and not dy:
            return {"ok": False, "error": "drag 需要 to_target_id / to / dx / dy 之一"}
        rec.update(target_id=tid, button=button, modifiers=mods,
                   steps=_int_clamped(fields.get("steps", 8), 1, 60, 8),
                   duration_ms=_int_clamped(fields.get("duration_ms", 220), 20, 5000, 220),
                   dx=round(dx, 2), dy=round(dy, 2))
        if at is not None:
            rec["at"] = at
        if to is not None:
            rec["to"] = to
        if to_tid:
            rec["to_target_id"] = to_tid
    elif cmd == "wheel":
        tid, err = _tid_checked(fields.get("target_id"))
        if err:
            return {"ok": False, "error": err}
        dy = _num_clamped(fields.get("dy", 0), -20000, 20000, 0)
        dx = _num_clamped(fields.get("dx", 0), -20000, 20000, 0)
        if not dy and not dx:
            return {"ok": False, "error": "wheel 需要 dy 或 dx（非零）"}
        rec.update(target_id=tid, dy=round(dy, 2), dx=round(dx, 2),
                   times=_int_clamped(fields.get("times", 1), 1, 50, 1))
    elif cmd == "scroll_to":
        tid, err = _tid_checked(fields.get("target_id"))
        if err:
            return {"ok": False, "error": err}
        to = _s(fields.get("to"), 10).lower()
        if to and to not in ("top", "bottom", "left", "right"):
            return {"ok": False, "error": "scroll_to.to 仅支持 top/bottom/left/right"}
        rec.update(target_id=tid, to=to)
        if fields.get("y") is not None:
            rec["y"] = round(_num_clamped(fields.get("y"), 0, 200000, 0), 2)
        if fields.get("x") is not None:
            rec["x"] = round(_num_clamped(fields.get("x"), 0, 200000, 0), 2)
        if not to and fields.get("y") is None and fields.get("x") is None:
            return {"ok": False, "error": "scroll_to 需要 to 或 y/x"}
    elif cmd == "key":
        tid, err = _tid_checked(fields.get("target_id"))
        if err:
            return {"ok": False, "error": err}
        key = _s(fields.get("key") or fields.get("keys"), 40)
        if not key or not re.fullmatch(r"[A-Za-z0-9_+ .\-]{1,40}", key):
            return {"ok": False, "error": "无效按键（示例：Enter、Escape、ArrowDown、ctrl+a）"}
        mods = _mods_checked(fields.get("modifiers"))
        if mods is None:
            return {"ok": False, "error": "modifiers 仅支持 ctrl/shift/alt/meta"}
        rec.update(target_id=tid, key=key, modifiers=mods,
                   count=_int_clamped(fields.get("count", 1), 1, 20, 1))
    elif cmd == "focus":
        tid, err = _tid_checked(fields.get("target_id"))
        if err:
            return {"ok": False, "error": err}
        rec.update(target_id=tid, select=bool(fields.get("select")))
    elif cmd == "set_checked":
        tid, err = _tid_checked(fields.get("target_id"))
        if err:
            return {"ok": False, "error": err}
        rec.update(target_id=tid, checked=bool(fields.get("checked")))
    elif cmd in ("type", "set_value"):
        tid, err = _tid_checked(fields.get("target_id"), required=False)
        if err:
            return {"ok": False, "error": err}
        text = _s(fields.get("text" if cmd == "type" else "value"), 2000)
        if cmd == "type" and not text:
            return {"ok": False, "error": "empty text"}
        rec["target_id"] = tid
        rec["text"] = text
        rec["submit"] = bool(fields.get("submit"))
        if cmd == "set_value":
            by = _s(fields.get("select_by"), 10).lower()
            if by in ("value", "label", "index"):
                rec["select_by"] = by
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
           "detail": _s(payload.get("detail"), 2400), "ts": time.time()}
    with _LOCK:
        _RESULTS[seq] = rec
        if len(_RESULTS) > 200:
            for k in sorted(_RESULTS)[:-150]:
                _RESULTS.pop(k, None)
    return {"ok": True, "seq": seq}


def wait_result(seq, timeout=1.5):
    deadline = time.time() + max(0.0, min(12.0, float(timeout)))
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