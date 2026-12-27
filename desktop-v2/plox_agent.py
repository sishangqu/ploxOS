#!/usr/bin/env python3
"""ploxOS 极简自研 AI 桌面代理（不依赖 OpenClaw）。

工作方式：
1. POST /api/ai/task/start 启动隔离的「AI 工作台」任务；
2. GET /api/ai/context 读取结构化窗口/目标/内置应用适配器（不截图、不猜坐标）；
3. 调用任意 OpenAI 兼容 /v1/chat/completions（llama.cpp、Qwen、云端 API 都可）
   让模型选择一次一个工具动作；
4. POST /api/ai/act 执行并等待前端确认，再进入下一步；
5. finish 或达到步数上限时 POST /api/ai/task/end，自动销毁 AI 窗口释放资源。

支持原生 tool_calls，也支持无 tools 的小模型输出 JSON；不依赖 OpenClaw。
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

try:
    from plox_ir import (IR_SYSTEM_PROMPT, nl_to_ir_rules, validate_ir, parse_ir_text,
                         compile_task_actions, ir_preview_text, reconcile_ir)
except Exception as _ir_imp_err:  # 兼容旧部署：没有 plox_ir.py 时关闭 IR 功能
    IR_SYSTEM_PROMPT = ""
    nl_to_ir_rules = validate_ir = parse_ir_text = compile_task_actions = ir_preview_text = reconcile_ir = None
    _IR_IMPORT_ERROR = str(_ir_imp_err)
else:
    _IR_IMPORT_ERROR = ""

SYSTEM_PROMPT = """你是 ploxOS 的 AI 桌面代理，只能操作隔离的 AI 精简工作台（全部是内置 Web 应用），绝不能操作用户桌面或原生应用。
规则：
1. 多任务连续执行：任务没有步数上限。目标包含多个子任务时，先用 update_plan 列出全部子任务（status=pending|doing|done），逐项连续执行；每完成一项立刻 update_plan 标为 done，再继续下一项；全部子任务 done 并核对后才调用 finish，禁止只完成一项就结束。
2. 未打开应用时先 open_app；只打开 app_adapters/catalog 里列出的应用，已打开不要重复打开。
3. 优先用 app_action 调内置应用语义动作；当前已打开应用的参数见 open_app_actions，全部动作见 app_adapters。例如 settings.set_pref {key:"animWin",value:false}、settings.open_page {page:"appearance"}、files.write_file {path,content}、editor.set_text {text}、market.search {q}、vault.status {}。
4. 语义动作没覆盖的控件，用 targets 里的 target_id 配合精细键鼠工具：click（button=left|right|middle，count=1|2，modifiers=["ctrl"]，at=[x,y] 0~1）、hover（悬停 duration_ms，leave=true 移出）、drag（target_id 起点，to_target_id 或 dx/dy 终点）、wheel（dy>0 向下，dx>0 向右）、scroll_to、key（key="Enter"/"Escape"/"ArrowDown"/"ctrl+a"）、focus、set_checked、set_value、type。绝不能猜坐标。
5. 下拉框用 set_value（select_by="label" 可按显示文字选）；复选框/开关用 set_checked 或 click；悬停才出现的菜单先 hover；列表/面板滚动用 wheel 或 scroll_to；拖拽用 drag。
6. 异步界面变化后用 wait_for（label_contains/role/app/absent）等目标出现或消失，或直接看下一次 context；一次只做一个动作。
7. 只有全部子任务真实完成才调用 finish，summary 写明实际结果（路径/字数/改了哪些设置）；动作成功后不要重复同一动作，禁止用自然语言代替工具调用，禁止把“已打开应用”或部分完成当完成。
8. 格式化磁盘、写盘安装、删除保密箱、重启桌面等危险动作只有目标明确要求才执行，并按要求提供 confirm。
9. 可在 AI 工作台使用的 25 个内置 Web 应用：about/apps/assistant/browser/calc/compat/defaults/devices/devtools/editor/files/guard/image/install/market/music/net/ppt/printer/screenshot/settings/terminal/transfer/vault/video；browser 是轻量浏览器（可 browser.search 搜索 B 站、browser.open_path 预览本地 HTML），screenshot 可截屏保存；原生应用 writer/sheetapp/pdf/mailapp 不在隔离范围，不能操作，若目标要求这些应用就直接 finish 并说明不支持。
10. 需要通知用户时调用 notify 工具（title/text/tone），例如生成报告完成后发送系统通知；最终完成调用 finish。"""

JSON_SYSTEM_PROMPT = """你是 ploxOS 的 AI 桌面代理，只操作隔离的 AI 工作台内置 Web 应用。只输出一个 JSON 对象，不要解释或 Markdown：{"tool":"工具名","args":{...}}
工具：update_plan{tasks:[{title,status:pending|doing|done}]}；open_app{app_id}；app_action{app,command,args}；notify{title,text,tone?}；click{target_id,button?,count?,at?,hold_ms?}；type{target_id,text,submit?}；set_value{target_id,value,select_by?}；set_checked{target_id,checked}；key{target_id,key,modifiers?,count?}；focus{target_id,select?}；hover{target_id,duration_ms?,leave?}；wheel{target_id,dy,dx?,times?}；scroll_to{target_id,to?/x?/y?}；drag{target_id,to_target_id?/to?/dx?/dy?}；wait_for{app?,role?,label_contains?,text_contains?,absent?,timeout_ms?}；window{id,cmd}；finish{summary}。
规则：
1. 多任务连续执行，无步数上限：可先调用一次 update_plan 列出子任务，下一步必须立即 open_app 或 app_action，禁止连续只调用 update_plan；每真正完成一项才 update_plan 标 done，全部 done 并核对后才 finish，禁止部分完成就 finish。
2. 未打开应用先 open_app；优先 app_action 语义动作，app_action 的 args 是对象，例如 {"tool":"app_action","args":{"app":"settings","command":"set_theme","args":{"theme":"dark"}}}；控件操作只用 targets 里的 target_id，不猜坐标；动作后用最新状态，不重复相同动作。
3. 一次只做一个动作，禁止用自然语言代替工具调用；开关用 set_checked，下拉用 set_value(select_by="label")，异步变化用 wait_for 或看下一次状态。
4. 25 个应用：about/apps/assistant/browser/calc/compat/defaults/devices/devtools/editor/files/guard/image/install/market/music/net/ppt/printer/screenshot/settings/terminal/transfer/vault/video；browser 是轻量浏览器（search/open_path 预览本地 HTML），screenshot 是截图工具（capture 截屏保存）；writer/sheetapp/pdf/mailapp 不在隔离范围，不能操作，若目标要求就直接 finish 说明不支持。
5. 需要通知用户时调用 notify{title,text,tone}，全部子任务核对完成后再 finish。"""


def _tool(name, desc, props, required=None):
    return {"type": "function", "function": {
        "name": name, "description": desc,
        "parameters": {"type": "object", "properties": props,
                       "required": required or []}}}


def build_tools(apps):
    app_ids = sorted(apps.keys())
    return [
        _tool("open_app", "在 AI 工作台打开一个内置应用（只允许 app_adapters 里的应用）",
              {"app_id": {"type": "string", "enum": app_ids}}, ["app_id"]),
        _tool("app_action", "调用内置应用的语义动作（优先于逐控件点击）；args 参数见 open_app_actions",
              {"app": {"type": "string", "enum": app_ids},
               "command": {"type": "string"},
               "args": {"type": "object"}}, ["app", "command"]),
        _tool("notify", "发送系统通知给用户（写入通知中心并弹出灵动岛通知）",
              {"title": {"type": "string"}, "text": {"type": "string"},
               "tone": {"type": "string", "enum": ["info", "ok", "warn"]}}, ["title", "text"]),
        _tool("click", "点击 targets 中的 target_id；支持左/右/中键、单击/双击/三击、修饰键、控件内相对位置与长按",
              {"target_id": {"type": "string"},
               "button": {"type": "string", "enum": ["left", "right", "middle"]},
               "count": {"type": "integer"},
               "modifiers": {"type": "array", "items": {"type": "string"}},
               "at": {"type": "array", "items": {"type": "number"}},
               "hold_ms": {"type": "integer"}}, ["target_id"]),
        _tool("hover", "移动鼠标悬停到 target_id，可等待出现悬浮菜单或提示；leave=true 移出",
              {"target_id": {"type": "string"}, "duration_ms": {"type": "integer"},
               "at": {"type": "array", "items": {"type": "number"}},
               "leave": {"type": "boolean"}}, ["target_id"]),
        _tool("drag", "从 target_id 拖拽到 to_target_id（或偏移 dx/dy 像素）",
              {"target_id": {"type": "string"}, "to_target_id": {"type": "string"},
               "to": {"type": "array", "items": {"type": "number"}},
               "dx": {"type": "number"}, "dy": {"type": "number"},
               "at": {"type": "array", "items": {"type": "number"}},
               "steps": {"type": "integer"}, "duration_ms": {"type": "integer"},
               "button": {"type": "string", "enum": ["left", "right", "middle"]},
               "modifiers": {"type": "array", "items": {"type": "string"}}}, ["target_id"]),
        _tool("wheel", "在 target_id 所在的可滚动区域滚动滚轮",
              {"target_id": {"type": "string"}, "dy": {"type": "number"}, "dx": {"type": "number"},
               "times": {"type": "integer"}}, ["target_id", "dy"]),
        _tool("scroll_to", "把 target_id 的最近可滚动容器滚到 top/bottom/left/right 或指定 x/y 位置",
              {"target_id": {"type": "string"},
               "to": {"type": "string", "enum": ["top", "bottom", "left", "right"]},
               "x": {"type": "number"}, "y": {"type": "number"}}, ["target_id"]),
        _tool("key", "向 target_id 控件发送按键（如 Enter、Escape、Tab、ArrowDown、ctrl+a）",
              {"target_id": {"type": "string"}, "key": {"type": "string"},
               "modifiers": {"type": "array", "items": {"type": "string"}},
               "count": {"type": "integer"}}, ["target_id", "key"]),
        _tool("focus", "聚焦 target_id 输入控件；select=true 同时全选文本",
              {"target_id": {"type": "string"}, "select": {"type": "boolean"}}, ["target_id"]),
        _tool("set_checked", "设置 target_id 复选框/单选框/开关的勾选状态",
              {"target_id": {"type": "string"}, "checked": {"type": "boolean"}},
              ["target_id", "checked"]),
        _tool("type", "向指定输入框追加输入文本",
              {"target_id": {"type": "string"}, "text": {"type": "string"},
               "submit": {"type": "boolean"}}, ["target_id", "text"]),
        _tool("set_value", "设置输入框/文本域/下拉框/复选框的值；下拉可按 label/index 选择",
              {"target_id": {"type": "string"}, "value": {"type": "string"},
               "select_by": {"type": "string", "enum": ["value", "label", "index"]}}, ["target_id", "value"]),
        _tool("wait_for", "等待目标出现或消失（例如 label_contains、role、app；absent=true 等消失）",
              {"app": {"type": "string"}, "role": {"type": "string"},
               "label_contains": {"type": "string"}, "text_contains": {"type": "string"},
               "absent": {"type": "boolean"}, "timeout_ms": {"type": "integer"}}),
        _tool("window", "操作 AI 工作台里的窗口（id 以 ai: 开头）",
              {"id": {"type": "string"}, "cmd": {"type": "string", "enum": ["focus", "min", "close"]}},
              ["id", "cmd"]),
        _tool("update_plan", "更新多任务计划：tasks 是全部子任务的标题和状态（pending/doing/done）。多任务先列出全部子任务，每完成一项立即标 done，全部 done 后才能 finish。",
              {"tasks": {"type": "array", "items": {"type": "object",
                "properties": {"title": {"type": "string"},
                               "status": {"type": "string", "enum": ["pending", "doing", "done"]}},
                "required": ["title", "status"]}}}, ["tasks"]),
        _tool("finish", "全部子任务真实完成后结束 AI 任务；还有未完成子任务时会被拒绝",
              {"summary": {"type": "string"}}, ["summary"]),
    ]


JSON_FALLBACK_PROMPT = JSON_SYSTEM_PROMPT


class HTTPError(RuntimeError):
    pass


def http_json(url, data=None, timeout=30, headers=None):
    hdr = {"content-type": "application/json"}
    if headers:
        hdr.update(headers)
    raw = None if data is None else json.dumps(data, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=raw, headers=hdr,
                                 method="POST" if raw is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", "replace")[:500]
        except Exception:
            pass
        raise HTTPError("HTTP %s: %s" % (e.code, body))
    except Exception as e:
        raise HTTPError(str(e))


class Agent:
    def __init__(self, args):
        self.args = args
        self.base = args.server.rstrip("/")
        self.apps = {}
        self.fallback_json = False
        self.use_json = str(getattr(args, "tool_format", "auto") or "auto") == "json"
        self.history = []
        self.steps = 0
        self.plan = []
        self.progress = []
        self.rag = None

    def init_rag(self):
        """可选加载 ploxOS RAG 系统工具库；不依赖第三方包，失败不影响原流程。"""
        try:
            from plox_rag import PloxRAG
            idx = os.environ.get("PLOXOS_RAG_INDEX", "").strip()
            self.rag = PloxRAG.from_json(idx) if idx else PloxRAG.from_server_py()
        except Exception as e:
            print("[agent] RAG 未加载，回退普通上下文: %s" % str(e)[:200], file=sys.stderr)
            self.rag = None

    def rag_next_step_line(self):
        """给 JSON 模式最后一条状态消息用的下一步建议；放在末尾提升小模型遵循率。"""
        if not self.rag:
            return ""
        try:
            sug = self.rag.next_step(str(self.args.goal or ""), "\n".join(str(x) for x in self.progress))
        except Exception:
            sug = None
        if isinstance(sug, dict):
            if sug.get("_hint"):
                return "下一步要求：" + str(sug.get("_hint")) + "\n"
            if sug.get("_all_done"):
                pending = [t for t in (self.plan or []) if str(t.get("status") or "") != "done"]
                if pending and all(t.get("title") for t in self.plan or []):
                    upd = {"tool": "update_plan", "args": {"tasks": [
                        {"title": t.get("title"), "status": "done"} for t in self.plan]}}
                    return ("下一步建议（只输出这一个 JSON）：" +
                            json.dumps(upd, ensure_ascii=False, separators=(",", ":")) + "\n")
                return "下一步：目标中的动作已全部完成，请调用 finish 汇报实际结果。\n"
            if sug.get("tool"):
                return ("下一步建议（只输出这一个 JSON，不要重复已完成动作）：" +
                        json.dumps(sug, ensure_ascii=False, separators=(",", ":")) + "\n")
        return ""

    def rag_text(self):
        if not self.rag:
            return ""
        q = str(self.args.goal or "") + "\n" + "\n".join(str(x) for x in self.progress[-2:])
        try:
            out = self.rag.prompt(q, char_budget=int(getattr(self.args, "rag_budget", 1200)))
            last = str(self.progress[-1]) if self.progress else ""
            out = self.rag_next_step_line() + out
            if "重复动作被跳过" in last and self.use_json:
                out = ('注意：上一步是重复动作已被跳过，绝对不要再次调用相同动作；'
                       '请立即执行目标中下一个不同的动作（下一个设置项/下一个应用/下一个子任务）。\n' + out)
            if ("先 open_app" in last or "应用未打开" in last) and self.use_json:
                # 小模型常见错误：应用没打开就 app_action；用上一步错误显式纠正下一步动作
                m = re.search(r'"app"\s*:\s*"([a-z0-9_]+)"', last)
                aid = m.group(1) if m else ""
                if not aid:
                    for a in ("settings", "calc", "editor", "files", "terminal", "market"):
                        if a in q:
                            aid = a
                            break
                if aid:
                    fix = ('上一步失败：应用未打开。下一步必须先调用 '
                           '{"tool":"open_app","args":{"app_id":"%s"}}，不要重复 app_action。\n' % aid)
                    out = fix + out
            return out
        except Exception as e:
            print("[agent] RAG 检索失败: %s" % str(e)[:160], file=sys.stderr)
            return ""

    # ---------- ploxOS API ----------
    def api(self, path, data=None, timeout=15):
        url = self.base + path
        res = http_json(url, data, timeout=timeout)
        return res if isinstance(res, dict) else {"ok": False, "error": "invalid response"}

    def start_task(self):
        res = self.api("/api/ai/task/start", {"goal": self.args.goal, "source": "plox_agent"})
        if not res.get("ok"):
            raise RuntimeError("启动 AI 工作台失败: " + str(res.get("error") or res))
        self.apps = (self.api("/api/ai/apps") or {}).get("apps") or []
        self.app_map = {a["id"]: a for a in self.apps if a.get("id")}
        if getattr(self.args, "rag", False) and self.rag is None:
            self.init_rag()
        return res

    def end_task(self, status="done", summary="", error=""):
        try:
            return self.api("/api/ai/task/end", {"status": status, "summary": summary, "error": error})
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def context(self):
        ctx = self.api("/api/ai/context")
        if not ctx.get("ok"):
            raise RuntimeError("读取 context 失败: " + str(ctx.get("error") or ctx))
        return ctx

    def compact_context(self, ctx):
        task = ctx.get("task") or {}
        wins = []
        open_ids = []
        win_cap = 4 if self.use_json else 12
        for w in (ctx.get("windows") or [])[:win_cap]:
            wid = str(w.get("id") or "")
            aid = w.get("app_id") or w.get("app") or ""
            wins.append({"id": wid, "app": aid, "title": w.get("title") or w.get("name"), "min": bool(w.get("min"))})
            if wid.startswith("ai:") and aid in self.app_map and aid not in open_ids:
                open_ids.append(aid)
        raw_targets = list((ctx.get("ui") or {}).get("targets") or [])
        active = ctx.get("active_window") or ""
        # 小模型容易在还没打开任何应用时误点 targets；无窗口时先只让它决定 open_app。
        if not wins:
            raw_targets = []
        # 优先当前窗口的目标，再补其他目标，限制数量控制上下文长度。
        raw_targets.sort(key=lambda t: (0 if t.get("win_id") == active else 1, 0 if t.get("ai") else 1))
        targets = []
        cap = min(int(self.args.max_targets), 8) if self.use_json else int(self.args.max_targets)
        for t in raw_targets:
            if not t.get("ai"):
                continue
            item = {"id": t.get("id"), "label": t.get("label") or t.get("text") or "",
                    "role": t.get("role"), "app": t.get("app")}
            if t.get("value"):
                item["value"] = str(t.get("value"))[:80]
            if t.get("checked"):
                item["checked"] = True
            if t.get("disabled"):
                item["disabled"] = True
            if t.get("expanded"):
                item["expanded"] = True
            if t.get("placeholder"):
                item["placeholder"] = str(t.get("placeholder"))[:40]
            opts = t.get("options") or []
            if opts:
                item["options"] = [{"value": str(o.get("value") or "")[:40], "label": str(o.get("label") or "")[:40],
                                    "selected": bool(o.get("selected"))} for o in opts[:12]]
            targets.append(item)
            if len(targets) >= cap:
                break
        adapters = {}
        for aid in open_ids:
            a = self.app_map.get(aid) or {}
            item = {"actions": a.get("actions") or [], "args": a.get("args") or {}}
            if a.get("pages"):
                item["pages"] = a.get("pages")
            if self.use_json:
                # 小模型上下文字段瘦身：只保留接口名与精简参数说明，控制每步状态长度
                short_args = {}
                for k, v in list((a.get("args") or {}).items())[:10]:
                    sv = str(v)
                    short_args[k] = sv[:100] + ("…" if len(sv) > 100 else "")
                slim = {"actions": (a.get("actions") or [])[:14], "args": short_args}
                if item.get("pages"):
                    slim["pages"] = item["pages"]
                item = slim
            adapters[aid] = item
        catalog = [str(a.get("id")) + ":" + str(a.get("name") or a.get("id")) for a in self.apps if a.get("id")]
        out = {
            "task_status": task.get("status"),
            "viewing_ai_workspace": bool((ctx.get("ai_workspace") or {}).get("viewing")),
            "windows": wins,
            "active_window": active,
            "targets": targets,
            "app_adapters": adapters,
            "step": self.steps,
        }
        if not self.use_json:
            # 兼容旧版原生 tool_calls 上下文；JSON 模式省去冗余字段以节省 token
            out["goal"] = task.get("goal") or self.args.goal
            out["open_app_actions"] = {aid: (adapters.get(aid) or {}).get("args") or {} for aid in open_ids}
            out["app_catalog"] = catalog
        if self.plan:
            out["plan"] = self.plan
        return out

    # ---------- LLM ----------
    def llm_headers(self):
        h = {}
        if self.args.api_key:
            h["authorization"] = "Bearer " + self.args.api_key
        return h

    def _estimate_tokens(self, messages):
        total = 0
        for m in messages:
            txt = str(m.get("content") or "")
            if m.get("tool_calls"):
                txt += json.dumps(m["tool_calls"], ensure_ascii=False)
            cjk = sum(1 for ch in txt if ord(ch) >= 0x2E80)
            total += int(cjk + max(0, len(txt) - cjk) / 3.5) + 8
        return total

    def _summary_message(self, ctx_text, limit=None):
        lines = self.progress[-120:]
        body = "\n".join(lines)
        if limit is not None and len(body) > limit:
            body = body[-limit:] if limit > 0 else "（较早步骤已折叠）"
        content = ("【历史动作摘要】目标：" + self.args.goal + "\n" + (body or "（尚无动作）") +
                   "\n请根据最新 AI 工作台状态继续下一步；还有未完成子任务时不要结束，全部完成后必须调用 finish。")
        return {"role": "user", "content": content}

    def _fit_history(self, ctx_text):
        """按 --context 预算压缩较早历史：保留系统提示 + 动作摘要 + 最近若干条完整消息。"""
        ctx_budget = int(getattr(self.args, "context", 0) or 0)
        if ctx_budget <= 0 or len(self.history) <= 1:
            return
        budget = max(1536, ctx_budget - int(self.args.max_tokens) - 512)
        if self._estimate_tokens(self.history) <= budget:
            return
        system = self.history[0]
        body = self.history[1:]
        for lim in (None, 8000, 4000, 2000, 1000, 400, 0):
            sm = self._summary_message(ctx_text, lim)
            best = None
            # 逐步扩大保留的最近消息，直到超出预算；跳过以 tool 开头的尾段避免孤儿 tool 消息。
            for k in range(1, len(body) + 1):
                tail = body[-k:]
                if tail and tail[0].get("role") == "tool":
                    continue
                cand = [system, sm] + tail
                if self._estimate_tokens(cand) <= budget:
                    best = cand
                else:
                    break
            if best is not None:
                self.history = best
                return
        # 极端情况：仅保留系统提示 + 极简摘要 + 最新状态（截断到预算）。
        ctx_keep = ctx_text[:max(200, int(budget * 2.2))]
        latest = {"role": "user", "content": "最新 AI 工作台状态：" + ctx_keep}
        self.history = [system, {"role": "user", "content": "目标：" + self.args.goal + "（历史已折叠）"}, latest]

    def chat(self, messages, use_tools=True):
        body = {
            "model": self.args.model,
            "messages": messages,
            "temperature": self.args.temperature,
            "max_tokens": self.args.max_tokens,
            "stream": False,
        }
        if use_tools:
            body["tools"] = build_tools(self.app_map)
            body["tool_choice"] = "auto"
        return http_json(self.args.llm_url, body, timeout=self.args.timeout,
                         headers=self.llm_headers())

    def summary_content(self):
        """单步决策格式（JSON 模式 / SFT）与原生多轮格式共用的进度摘要。"""
        if self.use_json:
            # SFT/JSON 模式：只带最近 8 条精简动作摘要，长任务靠计划(plan)+摘要滚动推进
            body = "\n".join(str(x)[:90] for x in self.progress[-3:])
        else:
            body = "\n".join(self.progress[-120:])
        # 32K 上下文预算下，摘要最多占用 (context - max_tokens - 约2000 给系统提示和状态) 的字符预算
        budget_chars = max(1200, int((int(getattr(self.args, "context", 32768)) - int(self.args.max_tokens) - 2200) * 2.2))
        if len(body) > budget_chars:
            body = "（更早步骤已省略）\n" + body[-budget_chars:]
        if not body:
            body = "（尚无动作；多任务请先 update_plan 列出全部子任务，再逐项执行）"
        out = "目标：" + self.args.goal + "\n历史动作摘要（已完成步骤，请继续）：\n" + body
        rt = self.rag_text()
        if rt:
            # RAG 按目标+最近动作动态检索最相关的系统工具/应用语义接口，避免每步注入全部适配器
            out += "\n\n[RAG 系统工具库] 与当前目标最相关的工具（按需调用，参数以此为准）：\n" + rt
        return out

    def ask(self, compact):
        ctx_text = json.dumps(compact, ensure_ascii=False, separators=(",", ":"))
        if self.use_json:
            # 小模型/SFT 格式：每步都重建为 系统提示 + 进度摘要 + 最新状态，历史再长也不溢出上下文；
            # 完整历史仍保留在 self.progress（供状态接口/日志查看），32K 预算用于容纳更长的动作摘要。
            self.history = [{"role": "system", "content": JSON_SYSTEM_PROMPT},
                            {"role": "user", "content": self.summary_content()},
                            {"role": "user", "content": self.rag_next_step_line() + "当前 AI 工作台状态：" + ctx_text}]
        elif not self.history:
            rt = self.rag_text()
            rag_block = ("\n[RAG 系统工具库] 与目标最相关的工具：\n" + rt + "\n") if rt else ""
            self.history = [{"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": "目标：" + self.args.goal + rag_block + "\n当前 AI 工作台状态：" + ctx_text}]
        else:
            self.history.append({"role": "user", "content": "最新 AI 工作台状态：" + ctx_text})
        if not self.use_json:
            self._fit_history(ctx_text)
        try:
            res = self.chat(self.history, use_tools=not self.use_json)
        except HTTPError as e:
            if not self.use_json and ("400" in str(e) or "tools" in str(e).lower() or "500" in str(e)):
                self.use_json = True
                self.fallback_json = True
                self.history[0]["content"] = JSON_SYSTEM_PROMPT
                res = self.chat(self.history, use_tools=False)
            else:
                raise
        msg = ((res.get("choices") or [{}])[0]).get("message") or {}
        content = msg.get("content") or ""
        # 部分推理模型会在 content 中夹带思考块；只解析 </think> 后的正文
        if "</think>" in content:
            content = content.split("</think>")[-1].strip()
        tool_calls = msg.get("tool_calls")
        if tool_calls:
            self.history.append({"role": "assistant", "content": content, "tool_calls": tool_calls})
            fn = tool_calls[0].get("function") or {}
            name = str(fn.get("name") or "")
            raw_args = fn.get("arguments") or "{}"
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else (raw_args or {})
            except Exception:
                args = {}
            return name, args if isinstance(args, dict) else {}, tool_calls[0].get("id", "call_1"), content
        # 无原生 tool_calls：尝试从 content 解析 JSON
        self.history.append({"role": "assistant", "content": content})
        parsed = parse_json_action(content)
        if parsed:
            return parsed[0], parsed[1], "", content
        return "", {}, "", content

    # ---------- execution ----------
    def _norm_args(self, args):
        out = dict(args or {})
        inner = out.pop("args", None)
        if isinstance(inner, dict):
            merged = dict(inner)
            merged.update(out)
            return merged
        return out

    def execute(self, name, args):
        if name == "update_plan":
            raw = args.get("tasks") if isinstance(args, dict) else None
            if not isinstance(raw, list):
                return {"ok": False, "error": "tasks 必须是数组，例如 [{\"title\":\"打开设置\",\"status\":\"pending\"}]"}
            plan = []
            for it in raw[:40]:
                if isinstance(it, str):
                    title, status = it.strip(), "pending"
                elif isinstance(it, dict):
                    title = str(it.get("title") or it.get("task") or it.get("name") or "").strip()
                    status = str(it.get("status") or "pending").strip().lower()
                else:
                    continue
                if status in ("done", "completed", "complete", "finished"):
                    status = "done"
                elif status in ("doing", "in_progress", "active", "running"):
                    status = "doing"
                else:
                    status = "pending"
                if title:
                    plan.append({"title": title[:120], "status": status})
            if not plan:
                return {"ok": False, "error": "计划为空；请给出全部子任务标题与状态"}
            self.plan = plan
            done = sum(1 for t in plan if t["status"] == "done")
            pending = [t["title"] for t in plan if t["status"] != "done"]
            detail = "计划已更新：%d/%d 完成" % (done, len(plan))
            if pending:
                detail += "；待完成：" + "；".join(pending[:8])
            return {"ok": True, "detail": detail}
        if name == "finish":
            summary = str(args.get("summary") or "任务完成").strip()[:240]
            pending = [t["title"] for t in self.plan if t.get("status") != "done"]
            if pending:
                return {"ok": False, "finished": False,
                        "error": "仍有未完成子任务：" + "；".join(pending[:8]) +
                                 "。请继续执行并 update_plan 把已完成项标为 done；全部完成后再调用 finish。"}
            if self.rag:
                try:
                    sug = self.rag.next_step(str(self.args.goal or ""), "\n".join(str(x) for x in self.progress))
                except Exception:
                    sug = None
                if isinstance(sug, dict) and (sug.get("tool") or sug.get("_hint")):
                    nxt = json.dumps(sug, ensure_ascii=False)[:240]
                    print("[agent] finish 被目标校验拦截: %s" % nxt, file=sys.stderr)
                    return {"ok": False, "finished": False,
                            "error": "目标检查发现仍有未完成项，暂不能 finish；下一步应先执行：" + nxt}
                if isinstance(sug, dict) and sug.get("_all_done"):
                    print("[agent] finish 目标校验通过", file=sys.stderr)
                else:
                    print("[agent] finish 目标校验无建议 rag=%s sug=%r" % (bool(self.rag), sug), file=sys.stderr)
            self.end_task("done", summary=summary or "任务完成")
            return {"ok": True, "finished": True, "summary": summary or "任务完成"}
        if name == "open_app":
            payload = {"action": "open_app", "app_id": args.get("app_id"), "wait": True, "timeout": 3.0}
        elif name == "app_action":
            payload = {"action": "app_action", "app": args.get("app"),
                       "command": args.get("command"), "args": args.get("args") or {},
                       "wait": True, "timeout": 4.5}
        elif name == "click":
            a = self._norm_args(args)
            payload = {"action": "click", "target_id": a.get("target_id"), "wait": True, "timeout": 3.0}
            for k in ("button", "count", "modifiers", "at", "hold_ms"):
                if a.get(k) is not None:
                    payload[k] = a[k]
        elif name == "hover":
            a = self._norm_args(args)
            payload = {"action": "hover", "target_id": a.get("target_id"), "wait": True, "timeout": 3.0,
                       "duration_ms": a.get("duration_ms", 120), "leave": bool(a.get("leave"))}
            if a.get("at") is not None:
                payload["at"] = a["at"]
        elif name == "drag":
            a = self._norm_args(args)
            payload = {"action": "drag", "target_id": a.get("target_id"), "wait": True, "timeout": 4.0}
            for k in ("to_target_id", "to", "dx", "dy", "steps", "duration_ms", "button", "modifiers", "at"):
                if a.get(k) is not None:
                    payload[k] = a[k]
        elif name == "wheel":
            a = self._norm_args(args)
            payload = {"action": "wheel", "target_id": a.get("target_id"), "wait": True, "timeout": 3.0,
                       "dy": a.get("dy", 0), "dx": a.get("dx", 0)}
            if a.get("times") is not None:
                payload["times"] = a["times"]
        elif name == "scroll_to":
            a = self._norm_args(args)
            payload = {"action": "scroll_to", "target_id": a.get("target_id"), "wait": True, "timeout": 3.0}
            for k in ("to", "y", "x"):
                if a.get(k) is not None:
                    payload[k] = a[k]
        elif name == "key":
            a = self._norm_args(args)
            payload = {"action": "key", "target_id": a.get("target_id"), "key": a.get("key"),
                       "modifiers": a.get("modifiers") or [], "count": a.get("count") or 1,
                       "wait": True, "timeout": 3.0}
        elif name == "focus":
            a = self._norm_args(args)
            payload = {"action": "focus", "target_id": a.get("target_id"), "select": bool(a.get("select")),
                       "wait": True, "timeout": 3.0}
        elif name == "set_checked":
            a = self._norm_args(args)
            payload = {"action": "set_checked", "target_id": a.get("target_id"), "checked": bool(a.get("checked")),
                       "wait": True, "timeout": 3.0}
        elif name == "type":
            a = self._norm_args(args)
            payload = {"action": "type", "target_id": a.get("target_id"), "text": a.get("text", ""),
                       "submit": bool(a.get("submit")), "wait": True, "timeout": 3.0}
        elif name == "set_value":
            a = self._norm_args(args)
            v = a.get("value")
            if isinstance(v, bool):
                v = "true" if v else "false"
            payload = {"action": "set_value", "target_id": a.get("target_id"), "value": v,
                       "wait": True, "timeout": 3.0}
            if a.get("select_by") in ("value", "label", "index"):
                payload["select_by"] = a["select_by"]
        elif name == "wait_for":
            a = self._norm_args(args)
            payload = {"action": "wait_for"}
            for k in ("app", "role", "label_contains", "text_contains", "value_contains", "absent", "timeout_ms"):
                if a.get(k) is not None:
                    payload[k] = a[k]
            res = self.api("/api/ai/act", payload, timeout=12)
            if res.get("ok"):
                return {"ok": True, "detail": "等待条件已满足" + ((": " + str((res.get("target") or {}).get("label") or "")) if res.get("target") else "")}
            return {"ok": False, "error": str(res.get("error") or "等待超时")[:300]}
        elif name == "window":
            payload = {"action": "window", "id": args.get("id"), "cmd": args.get("cmd"),
                       "wait": True, "timeout": 3.0}
        elif name == "notify":
            payload = {"action": "notify",
                       "title": str(args.get("title") or "系统通知")[:48],
                       "text": str(args.get("text") or args.get("message") or "")[:600],
                       "tone": str(args.get("tone") or "ok")[:8]}
        else:
            return {"ok": False, "error": "未知工具: " + str(name)}
        res = self.api("/api/ai/act", payload, timeout=12)
        if res.get("ok") and res.get("confirmed") is not False:
            detail = ""
            if isinstance(res.get("result"), dict):
                detail = res["result"].get("detail", "")
            ds = str(detail)
            if ds.startswith("{"):
                try:
                    obj = json.loads(ds)
                    if isinstance(obj, dict) and obj.get("detail"):
                        ds = str(obj.get("detail"))
                except Exception:
                    pass
            return {"ok": True, "detail": ds[:500]}
        return {"ok": False, "error": str(res.get("error") or res.get("result") or "执行失败")[:300]}

    def rag_fallback(self, current_sig, recent_sigs):
        """模型重复/循环动作时，用 RAG 工具库的 next_step 建议动作兜底；避免小模型卡死。"""
        if not self.rag:
            return None
        try:
            sug = self.rag.next_step(str(self.args.goal or ""), "\n".join(str(x) for x in self.progress))
        except Exception:
            return None
        if not isinstance(sug, dict):
            return None
        if sug.get("_all_done"):
            pending = [t for t in (self.plan or []) if str(t.get("status") or "") != "done"]
            if pending and all(t.get("title") for t in self.plan or []):
                args = {"tasks": [{"title": t.get("title"), "status": "done"} for t in self.plan]}
                fsig = "update_plan:" + json.dumps(args, ensure_ascii=False, sort_keys=True)
                if fsig == current_sig or fsig in recent_sigs[-4:]:
                    return None
                return "update_plan", args, fsig
            args = {"summary": "已完成全部子任务（RAG 工具库校验通过）"}
            fsig = "finish:" + json.dumps(args, ensure_ascii=False, sort_keys=True)
            if fsig in recent_sigs[-4:]:
                return None
            return "finish", args, fsig
        if sug.get("_hint"):
            hint = str(sug.get("_hint") or "")
            if "editor.set_text" in hint:
                text = ""
                try:
                    text = self.rag.fallback_article(str(self.args.goal or ""))
                except Exception:
                    text = ""
                if not text:
                    return None
                args = {"app": "editor", "command": "set_text", "args": {"text": text}}
                fsig = "app_action:" + json.dumps(args, ensure_ascii=False, sort_keys=True)
                if fsig in recent_sigs[-4:]:
                    return None
                return "app_action", args, fsig
            return None
        if not sug.get("tool"):
            return None
        name = str(sug.get("tool") or "")
        args = sug.get("args") if isinstance(sug.get("args"), dict) else {}
        fsig = name + ":" + json.dumps(args, ensure_ascii=False, sort_keys=True)
        if fsig in recent_sigs[-4:] and fsig != current_sig:
            return None
        if fsig == current_sig:
            # 如果上一行记录正是这个动作失败，不要用兜底反复重试同一个失败动作；
            # 但若上一行是前置动作（如 open_app）成功，则允许执行这个与当前提议相同的正确动作。
            last = str(self.progress[-1]) if self.progress else ""
            cmd = str(args.get("command") or "")
            if "→ 失败" in last and cmd and cmd in last:
                return None
        return name, args, fsig

    # ---------- 工程语言 PloxIR：自然语言先编译为 IR 再调用 ----------
    def ask_ir(self):
        """让模型只输出 PloxIR JSON（不直接产出底层工具调用）。"""
        if parse_ir_text is None:
            return "", "plox_ir 未安装：" + _IR_IMPORT_ERROR
        messages = [
            {"role": "system", "content": IR_SYSTEM_PROMPT},
            {"role": "user", "content": "用户：" + str(self.args.goal or "")},
        ]
        body = {
            "model": self.args.model,
            "messages": messages,
            "temperature": 0.0,
            "max_tokens": min(int(getattr(self.args, "max_tokens", 512) or 512), 448),
            "stream": False,
        }
        try:
            res = http_json(self.args.llm_url, body, timeout=min(float(getattr(self.args, "timeout", 120.0) or 120.0), 120.0),
                            headers=self.llm_headers())
        except Exception as e:
            return "", "模型调用失败：" + str(e)[:160]
        msg = ((res.get("choices") or [{}])[0]).get("message") or {}
        content = str(msg.get("content") or "").strip()
        if "</think>" in content:
            content = content.split("</think>")[-1].strip()
        return content, ""

    def build_ir(self):
        """先尝试模型输出 IR；auto 模式下无效则用规则编译器兜底。返回 (ir, source, raw_text)。"""
        mode = str(getattr(self.args, "ir_mode", "off") or "off").lower()
        if parse_ir_text is None:
            return None, "none", ""
        if mode in ("auto", "model"):
            content, err = self.ask_ir()
            try:
                with open("/tmp/plox_agent_ir_raw.txt", "a", encoding="utf-8") as _irf:
                    _irf.write("=== goal=%s ===\n%s\n" % (iris := str(self.args.goal or "")[:120], content or ("<EMPTY: %s>" % err)))
            except Exception:
                pass
            if content:
                obj = parse_ir_text(content)
                ir, verr = validate_ir(obj) if obj is not None else (None, "没有找到 JSON 对象")
                if ir:
                    source = "model"
                    # 语义校对：模型可能输出合法 JSON 却漏掉/重复子任务；用规则编译器已识别的意图补齐
                    try:
                        rule_ir = nl_to_ir_rules(str(self.args.goal or ""))
                        if rule_ir and reconcile_ir is not None:
                            merged, changed, added = reconcile_ir(ir, rule_ir)
                            if changed:
                                print("[agent] IR 语义校对：规则补齐/去重 tasks=%d added=%s" % (
                                    len(merged["tasks"]), ",".join(added) or "-"), file=sys.stderr)
                                ir = merged
                                source = "model+rules"
                    except Exception as _re:
                        print("[agent] IR 语义校对跳过：%s" % str(_re)[:120], file=sys.stderr)
                    print("[agent] IR 来源=%s tasks=%d %s" % (source, len(ir["tasks"]), ir_preview_text(ir)[:500]),
                          file=sys.stderr)
                    return ir, source, content
                print("[agent] IR 模型输出无效：%s；原始=%s" % (verr, content.replace("\n", " ")[:240]),
                      file=sys.stderr)
            else:
                print("[agent] IR 模型输出为空：%s" % (err or "empty"), file=sys.stderr)
            if mode == "model":
                return None, "model", content
        if mode in ("auto", "rules"):
            ir = nl_to_ir_rules(str(self.args.goal or ""))
            if ir:
                ir2, verr = validate_ir(ir)
                if ir2:
                    print("[agent] IR 来源=rules tasks=%d %s" % (len(ir2["tasks"]), ir_preview_text(ir2)[:500]),
                          file=sys.stderr)
                    return ir2, "rules", ""
        return None, "none", ""

    def run_ir_mode(self, started):
        """确定性执行 IR：编译为 app_action 序列，不再让模型逐步猜参数。"""
        mode = str(getattr(self.args, "ir_mode", "off") or "off").lower()
        if mode == "off":
            return None
        ir, source, raw = self.build_ir()
        if not ir:
            print("[agent] IR 编译未命中/无效，回退 ReAct 循环", file=sys.stderr)
            return None
        self.ir = ir
        self.ir_source = source
        self.ir_raw = raw
        plan_tasks = [{"title": t["title"], "status": "pending"} for t in ir["tasks"]]
        self.execute("update_plan", {"tasks": plan_tasks})  # 只更新本地/任务计划
        summaries = []
        actions_done = 0
        for idx, task in enumerate(ir["tasks"]):
            actions = compile_task_actions(task)
            for name, args in actions:
                actions_done += 1
                self.steps = actions_done
                res = self.execute(name, args)
                ok = bool(res.get("ok"))
                detail = str(res.get("detail") or res.get("error") or "")
                print("[agent] step %d [IR %d/%d %s]: %s %s -> %s%s" % (
                    self.steps, idx + 1, len(ir["tasks"]), task.get("op"),
                    name, json.dumps(args, ensure_ascii=False)[:140],
                    "ok" if ok else "FAIL ", detail[:180]), file=sys.stderr)
                self.progress.append("#%d [IR] %s %s → %s%s" % (
                    self.steps, name, json.dumps(args, ensure_ascii=False)[:100],
                    "ok" if ok else "失败：", detail[:140]))
                if not ok:
                    err = "IR 执行失败（%s）：%s %s -> %s" % (
                        task.get("op"), name, json.dumps(args, ensure_ascii=False)[:100], detail[:180])
                    self.end_task("error", error=err[:300])
                    print(json.dumps({"ok": False, "error": err[:300], "steps": actions_done,
                                      "elapsed": round(time.time() - started, 1),
                                      "ir_source": source, "ir": ir}, ensure_ascii=False))
                    return 1
                summaries.append("%s：%s" % (task.get("title"), detail[:110] if detail else "完成"))
            if idx < len(self.plan):
                self.plan[idx]["status"] = "done"
            self.execute("update_plan", {"tasks": self.plan})
        summary = "已完成 PloxIR 工程计划（%d 项）：%s" % (len(ir["tasks"]), "；".join(summaries))
        summary = summary[:240]
        self.steps = actions_done + 1
        res = self.execute("finish", {"summary": summary})
        if res.get("ok") and res.get("finished"):
            print("[agent] IR finished in %d actions: %s" % (actions_done, summary[:220]), file=sys.stderr)
            print(json.dumps({"ok": True, "summary": summary, "steps": actions_done,
                              "elapsed": round(time.time() - started, 1),
                              "ir_source": source, "ir": ir,
                              "task": self.api("/api/ai/task")}, ensure_ascii=False))
            return 0
        err = "IR finish 失败：" + str(res.get("error") or res)[:200]
        self.end_task("error", error=err)
        print(json.dumps({"ok": False, "error": err, "steps": actions_done,
                          "elapsed": round(time.time() - started, 1), "ir_source": source}, ensure_ascii=False))
        return 1

    def run(self):
        started = time.time()
        self.start_task()
        if str(getattr(self.args, "ir_mode", "off") or "off").lower() != "off":
            rc_ir = self.run_ir_mode(started)
            if rc_ir is not None:
                return rc_ir
        last_action_sig = ""
        last_ok_detail = ""
        actions_ok = 0
        no_tool_streak = 0
        dup_streak = 0
        fail_streak = 0
        recent_sigs = []
        try:
            while True:
                step = self.steps + 1
                if self.args.max_steps > 0 and step > self.args.max_steps:
                    summary = "达到用户设置的最大步数 %d，任务未完成" % self.args.max_steps
                    self.end_task("error", error=summary)
                    print(json.dumps({"ok": False, "error": summary, "steps": self.steps,
                                      "elapsed": round(time.time() - started, 1)}, ensure_ascii=False))
                    return 2
                self.steps = step
                ctx = self.context()
                compact = self.compact_context(ctx)
                name, args, call_id, content = self.ask(compact)
                if not name:
                    try:
                        with open("/tmp/plox_agent_parse_fail.txt", "a", encoding="utf-8") as _df:
                            _df.write("=== step %d ===\n%s\n" % (step, content or ""))
                    except Exception:
                        pass
                    txt_snip = (content or "").strip().replace("\n", " ")[:200]
                    print("[agent] step %d: 模型未返回工具调用: %s" % (step, txt_snip), file=sys.stderr)
                    no_tool_streak += 1
                    self.progress.append("#%d 未解析到工具调用：%s" % (step, txt_snip[:100]))
                    if no_tool_streak >= 3:
                        err = "模型连续 3 次未返回工具调用，任务未以 finish 结束"
                        self.end_task("error", error=err)
                        print(json.dumps({"ok": False, "error": err, "steps": self.steps,
                                          "elapsed": round(time.time() - started, 1)}, ensure_ascii=False))
                        return 1
                    hint = ('未解析到工具调用。请只输出一个 JSON 对象，例如 {"tool":"open_app","args":{"app_id":"settings"}}；'
                            '还有子任务就继续执行，全部完成后必须调用 finish。')
                    self.history.append({"role": "user", "content": hint})
                    continue
                no_tool_streak = 0
                sig = name + ":" + json.dumps(args, ensure_ascii=False, sort_keys=True)
                immediate_dup = (sig == last_action_sig)
                cycle_dup = bool(self.rag and sig in recent_sigs[-12:])
                if immediate_dup or cycle_dup:
                    dup_streak += 1
                    if dup_streak >= 4:
                        err = "重复动作卡住：连续 %d 次执行 %s" % (dup_streak, sig[:120])
                        self.end_task("error", error=err)
                        print(json.dumps({"ok": False, "error": err, "steps": self.steps,
                                          "elapsed": round(time.time() - started, 1)}, ensure_ascii=False))
                        return 1
                    fb = self.rag_fallback(sig, recent_sigs)
                    if fb:
                        name, args, sig = fb
                        # 兜底动作写入 progress，后续 RAG next_step 才会看到它已完成
                        self.progress.append("#%d RAG兜底：模型动作重复/循环，改用工具库建议 %s %s" %
                                             (step, name, json.dumps(args, ensure_ascii=False)[:90]))
                        last_action_sig = sig
                        dup_streak = 1
                    else:
                        note = "重复动作被跳过：%s（刚执行过，禁止重复）；请换一个不同动作，或把已完成项 update_plan 标 done 后执行下一项。" % sig[:100]
                        # JSON 模式每步会重建 history，提示必须写入 progress 才会进入下一步上下文
                        self.progress.append("#%d %s" % (step, note))
                        self.history.append({"role": "user", "content": note})
                        continue
                else:
                    last_action_sig = sig
                    dup_streak = 1
                result = self.execute(name, args)
                recent_sigs.append(sig)
                recent_sigs = recent_sigs[-12:]
                ok = bool(result.get("ok"))
                if name == "finish" and result.get("finished"):
                    self.progress.append("#%d finish → %s" % (step, result.get("summary")))
                    print("[agent] finished in step %d: %s" % (step, result.get("summary")), file=sys.stderr)
                    print(json.dumps({"ok": True, "summary": result.get("summary"), "steps": step,
                                      "elapsed": round(time.time() - started, 1),
                                      "task": self.api("/api/ai/task")}, ensure_ascii=False))
                    return 0
                if ok:
                    actions_ok += 1
                    fail_streak = 0
                    detail = str(result.get("detail") or "").strip()
                    if not detail and name == "open_app":
                        detail = "已打开" + str((self.app_map.get(args.get("app_id")) or {}).get("name") or args.get("app_id") or "应用")
                    if not detail and name == "app_action":
                        detail = "已执行 %s.%s" % (args.get("app"), args.get("command"))
                    if not detail:
                        detail = "已完成 " + name
                    last_ok_detail = detail[:200]
                    self.progress.append("#%d %s %s → ok：%s" % (step, name, json.dumps(args, ensure_ascii=False)[:100], detail[:120]))
                else:
                    fail_streak += 1
                    err_text = str(result.get("error") or "执行失败")
                    self.progress.append("#%d %s %s → 失败：%s" % (step, name, json.dumps(args, ensure_ascii=False)[:100], err_text[:120]))
                    if fail_streak >= 15:
                        err = "连续 15 次动作失败，任务未完成：" + err_text[:160]
                        self.end_task("error", error=err)
                        print(json.dumps({"ok": False, "error": err, "steps": self.steps,
                                          "elapsed": round(time.time() - started, 1)}, ensure_ascii=False))
                        return 1
                print("[agent] step %d: %s %s -> %s" % (
                    step, name, json.dumps(args, ensure_ascii=False)[:120],
                    "ok" if ok else "FAIL " + str(result.get("error", ""))), file=sys.stderr)
                if self.use_json or self.fallback_json:
                    self.history.append({"role": "user",
                                         "content": "动作结果：" + json.dumps(result, ensure_ascii=False)[:600]})
                elif call_id:
                    self.history.append({"role": "tool", "tool_call_id": call_id,
                                         "content": json.dumps(result, ensure_ascii=False)[:600]})
                time.sleep(0.15)
        except Exception as e:
            err = str(e)[:300]
            self.end_task("error", error=err)
            print(json.dumps({"ok": False, "error": err, "steps": self.steps}, ensure_ascii=False))
            return 1


def parse_json_action(content):
    text = str(content or "").strip()
    if not text:
        return None
    # 小模型容错：update_plan 常写成顶层 tasks（漏 args 包装）且 status 值漏引号
    norm = re.sub(r'"status\s*:\s*(pending|doing|done)\s*"', r'"status":"\1"', text)
    for extra in ("", "}", "}}"):
        try:
            obj = json.loads(norm + extra, strict=False)
        except Exception:
            continue
        if isinstance(obj, dict):
            nm = obj.get("tool") or obj.get("name") or obj.get("action")
            ar = obj.get("args") or obj.get("arguments") or obj.get("parameters")
            if nm == "update_plan" and (not isinstance(ar, dict) or not ar) and isinstance(obj.get("tasks"), list):
                return "update_plan", {"tasks": obj.get("tasks")}
    if "```" in text:
        parts = text.split("```")
        for p in parts:
            p = p.strip()
            if p.startswith("json"):
                p = p[4:].strip()
            if p.startswith("{") and p.endswith("}"):
                try:
                    obj = json.loads(p)
                    if isinstance(obj, dict) and (obj.get("tool") or obj.get("name") or obj.get("action")):
                        name = obj.get("tool") or obj.get("name") or obj.get("action")
                        args = obj.get("args") or obj.get("arguments") or obj.get("parameters") or {}
                        return str(name), args if isinstance(args, dict) else {}
                except Exception:
                    pass
    # 小模型有时一次输出多个 JSON 对象（{...},{...}）；只解析第一个完整对象，避免整段 json.loads 失败
    dec = json.JSONDecoder(strict=False)
    a = text.find("{")
    while a >= 0:
        try:
            obj, end = dec.raw_decode(text[a:])
            if isinstance(obj, dict):
                name = obj.get("tool") or obj.get("name") or obj.get("action")
                if name:
                    args = obj.get("args") or obj.get("arguments") or obj.get("parameters") or {}
                    return str(name), args if isinstance(args, dict) else {}
            a = text.find("{", a + max(1, end))
        except Exception:
            # 2B 常漏掉末尾 1~2 个闭合花括号（如 finish/update_plan），补全后重试
            for extra in ("}", "}}"):
                try:
                    obj = json.loads(text[a:].rstrip().rstrip(".") + extra, strict=False)
                    if isinstance(obj, dict):
                        name = obj.get("tool") or obj.get("name") or obj.get("action")
                        if name:
                            args = obj.get("args") or obj.get("arguments") or obj.get("parameters") or {}
                            return str(name), args if isinstance(args, dict) else {}
                except Exception:
                    pass
            a = text.find("{", a + 1)
    # finish 漏括号/多余标点的容错
    mf = re.search(r'"tool"\s*:\s*"finish"[\s\S]*?"summary"\s*:\s*"((?:[^"\\]|\\.)*)"', text)
    if mf:
        try:
            summary = json.loads('"' + mf.group(1) + '"')
        except Exception:
            summary = mf.group(1)
        return "finish", {"summary": summary}
    # 容错：2B 在长文本字符串里可能漏转义双引号，导致严格 JSON 解析失败；按 app_action 字段修复
    m = re.search(r'"app"\s*:\s*"([a-z0-9_]+)"[\s\S]*?"command"\s*:\s*"([a-z0-9_]+)"', text)
    if m:
        app, cmd = m.group(1), m.group(2)
        mt = re.search(r'"text"\s*:\s*"(.*)"\s*}\s*}\s*}\s*[.。]?\s*$', text, re.S)
        if mt and cmd == "set_text":
            raw = mt.group(1)
            # 还原常见转义（顺序注意：先处理 \\n 再处理 \"）
            raw = raw.replace('\\"', '"').replace('\\n', '\n').replace('\\r', '\r').replace('\\t', '\t').replace('\\\\', '\\')
            return "app_action", {"app": app, "command": "set_text", "args": {"text": raw}}
    return None


def main():
    ap = argparse.ArgumentParser(description="ploxOS 极简自研 AI 桌面代理（无需 OpenClaw）")
    ap.add_argument("--goal", required=True, help="要完成的桌面任务，例如：打开设置并进入外观页")
    ap.add_argument("--server", default=os.environ.get("PLOXOS_URL", "http://127.0.0.1:8765"))
    ap.add_argument("--llm-url", default=os.environ.get("PLOXOS_LLM_URL", "http://127.0.0.1:8788/v1/chat/completions"))
    ap.add_argument("--model", default=os.environ.get("PLOXOS_LLM_MODEL", "ploxos-local"))
    ap.add_argument("--api-key", default=os.environ.get("PLOXOS_LLM_API_KEY", ""))
    ap.add_argument("--max-steps", type=int, default=0, help="最大步数；0=无步骤上限（默认）")
    ap.add_argument("--max-targets", type=int, default=30)
    ap.add_argument("--max-tokens", type=int, default=1536)
    ap.add_argument("--context", type=int, default=int(os.environ.get("PLOXOS_AGENT_CONTEXT", "32768")),
                    help="上下文 token 预算，历史超过时自动折叠较早动作")
    ap.add_argument("--tool-format", choices=["auto", "native", "json"], default=os.environ.get("PLOXOS_AGENT_TOOL_FORMAT", "auto"),
                    help="native=OpenAI tool_calls；json=紧凑 JSON 动作输出（小模型/SFT 推荐）；auto=先 native 失败回退 json")
    ap.add_argument("--temperature", type=float, default=0.1)
    ap.add_argument("--timeout", type=float, default=300.0)
    ap.add_argument("--rag", action="store_true", default=os.environ.get("PLOXOS_AGENT_RAG", "") in ("1", "true", "yes"),
                    help="启用 ploxOS RAG 系统工具库：按目标动态检索最相关的工具/应用适配器")
    ap.add_argument("--rag-budget", type=int, default=int(os.environ.get("PLOXOS_RAG_BUDGET", "1200")),
                    help="RAG 工具提示的字符预算（默认 1200）")
    ap.add_argument("--ir-mode", choices=["off", "auto", "model", "rules"],
                    default=os.environ.get("PLOXOS_AGENT_IR_MODE", "off"),
                    help="工程语言 PloxIR：auto=先让模型输出 IR，无效则规则编译器兜底；model=只用模型；rules=只用规则；off=关闭")
    args = ap.parse_args()
    if args.max_steps < 0:
        args.max_steps = 0
    if args.max_targets < 5:
        args.max_targets = 5
    return Agent(args).run()


if __name__ == "__main__":
    sys.exit(main())
