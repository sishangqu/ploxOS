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
import sys
import time
import urllib.error
import urllib.request

SYSTEM_PROMPT = """你是 ploxOS 的 AI 桌面代理，只能操作隔离的 AI 精简工作台（全部是内置 Web 应用），绝不能操作用户桌面或原生应用。
规则：
1. 未打开应用时先 open_app；只打开 app_adapters/catalog 里列出的应用，已打开不要重复打开。
2. 优先用 app_action 调内置应用语义动作；当前已打开应用的参数见 open_app_actions，全部动作见 app_adapters。例如 settings.set_pref {key:"animWin",value:false}、settings.open_page {page:"appearance"}、files.write_file {path,content}、editor.set_text {text}、market.search {q}、vault.status {}。
3. 语义动作没覆盖的控件，用 targets 里的 target_id 配合精细键鼠工具：click（button=left|right|middle，count=1|2，modifiers=["ctrl"]，at=[x,y] 0~1）、hover（悬停 duration_ms，leave=true 移出）、drag（target_id 起点，to_target_id 或 dx/dy 终点）、wheel（dy>0 向下，dx>0 向右）、scroll_to、key（key="Enter"/"Escape"/"ArrowDown"/"ctrl+a"）、focus、set_checked、set_value、type。绝不能猜坐标。
4. 下拉框用 set_value（select_by="label" 可按显示文字选）；复选框/开关用 set_checked 或 click；悬停才出现的菜单先 hover；列表/面板滚动用 wheel 或 scroll_to；拖拽用 drag。
5. 异步界面变化后用 wait_for（label_contains/role/app/absent）等目标出现或消失，或直接看下一次 context；一次只做一个动作。
6. 任务完成或无法继续时调用 finish，中文简短说明结果；动作成功后不要重复同一动作。
7. 格式化磁盘、写盘安装、删除保密箱、重启桌面等危险动作只有目标明确要求才执行，并按要求提供 confirm。
8. 可在 AI 工作台使用的 23 个内置 Web 应用：about/apps/assistant/calc/compat/defaults/devices/devtools/editor/files/guard/image/install/market/music/net/ppt/printer/settings/terminal/transfer/vault/video；原生应用 browser/writer/sheetapp/pdf/mailapp 不在隔离范围，不能操作。"""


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
        _tool("finish", "任务完成或无法继续时结束 AI 任务",
              {"summary": {"type": "string"}}, ["summary"]),
    ]


JSON_FALLBACK_PROMPT = """当前接口不支持 tool_calls。只输出一个 JSON 对象，不要输出解释或 Markdown：
{"tool":"open_app|app_action|click|hover|drag|wheel|scroll_to|key|focus|set_checked|type|set_value|wait_for|window|finish","args":{...}}
参数要点：
open_app{app_id}；app_action{app,command,args}；click{target_id,button?,count?,modifiers?,at?,hold_ms?}；hover{target_id,duration_ms?,at?,leave?}；drag{target_id,to_target_id?/to?/dx?/dy?,at?,steps?,duration_ms?,button?,modifiers?}；wheel{target_id,dy,dx?,times?}；scroll_to{target_id,to?/x?/y?}；key{target_id,key,modifiers?,count?}；focus{target_id,select?}；set_checked{target_id,checked}；type{target_id,text,submit?}；set_value{target_id,value,select_by?}；wait_for{app?,role?,label_contains?,text_contains?,absent?,timeout_ms?}；window{id,cmd}；finish{summary}。"""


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
        self.history = []
        self.steps = 0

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
        for w in (ctx.get("windows") or [])[:12]:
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
            if len(targets) >= self.args.max_targets:
                break
        adapters = {}
        for aid in open_ids:
            a = self.app_map.get(aid) or {}
            item = {"actions": a.get("actions") or [], "args": a.get("args") or {}}
            if a.get("pages"):
                item["pages"] = a.get("pages")
            adapters[aid] = item
        catalog = [{"id": a.get("id"), "name": a.get("name") or a.get("id")} for a in self.apps if a.get("id")]
        return {
            "goal": task.get("goal") or self.args.goal,
            "task_status": task.get("status"),
            "viewing_ai_workspace": bool((ctx.get("ai_workspace") or {}).get("viewing")),
            "windows": wins,
            "active_window": active,
            "targets": targets,
            "app_adapters": adapters,
            "open_app_actions": {aid: (adapters.get(aid) or {}).get("args") or {} for aid in open_ids},
            "app_catalog": catalog,
        }

    # ---------- LLM ----------
    def llm_headers(self):
        h = {}
        if self.args.api_key:
            h["authorization"] = "Bearer " + self.args.api_key
        return h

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

    def ask(self, compact):
        ctx_text = json.dumps(compact, ensure_ascii=False, separators=(",", ":"))
        if not self.history:
            sys_prompt = SYSTEM_PROMPT + ("\n" + JSON_FALLBACK_PROMPT if self.fallback_json else "")
            self.history = [{"role": "system", "content": sys_prompt},
                            {"role": "user", "content": "目标：" + self.args.goal + "\n当前 AI 工作台状态：" + ctx_text}]
        else:
            self.history.append({"role": "user", "content": "最新 AI 工作台状态：" + ctx_text})
        # 控制历史长度，兼容 2K/4K 小上下文模型
        if len(self.history) > 9:
            self.history = [self.history[0], self.history[1]] + self.history[-6:]
        try:
            res = self.chat(self.history, use_tools=not self.fallback_json)
        except HTTPError as e:
            if not self.fallback_json and ("400" in str(e) or "tools" in str(e).lower() or "500" in str(e)):
                self.fallback_json = True
                self.history[0]["content"] = SYSTEM_PROMPT + "\n" + JSON_FALLBACK_PROMPT
                res = self.chat(self.history, use_tools=False)
            else:
                raise
        msg = ((res.get("choices") or [{}])[0]).get("message") or {}
        content = msg.get("content") or ""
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
        if name == "finish":
            summary = str(args.get("summary") or "任务完成").strip()[:240]
            self.end_task("done", summary=summary)
            return {"ok": True, "finished": True, "summary": summary}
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
        else:
            return {"ok": False, "error": "未知工具: " + str(name)}
        res = self.api("/api/ai/act", payload, timeout=12)
        if res.get("ok") and res.get("confirmed") is not False:
            detail = ""
            if isinstance(res.get("result"), dict):
                detail = res["result"].get("detail", "")
            return {"ok": True, "detail": str(detail)[:500]}
        return {"ok": False, "error": str(res.get("error") or res.get("result") or "执行失败")[:300]}

    def _finish_gracefully(self, started, summary):
        summary = str(summary or "任务完成").strip().replace("\n", " ")[:200] or "任务完成"
        self.end_task("done", summary=summary)
        print(json.dumps({"ok": True, "summary": summary, "steps": self.steps,
                          "elapsed": round(time.time() - started, 1),
                          "task": self.api("/api/ai/task")}, ensure_ascii=False))
        return 0

    def run(self):
        started = time.time()
        self.start_task()
        last_action_sig = ""
        last_ok_detail = ""
        actions_ok = 0
        empty_streak = 0
        try:
            for step in range(1, self.args.max_steps + 1):
                self.steps = step
                ctx = self.context()
                compact = self.compact_context(ctx)
                name, args, call_id, content = self.ask(compact)
                if not name:
                    txt_snip = (content or "").strip().replace("\n", " ")[:200]
                    print("[agent] step %d: 模型未返回工具调用: %s" % (step, txt_snip), file=sys.stderr)
                    # 小模型完成动作后常以自然语言总结收尾；已有成功动作时视为完成。
                    if actions_ok > 0:
                        return self._finish_gracefully(started, last_ok_detail or "任务完成")
                    empty_streak += 1
                    if empty_streak >= 2:
                        err = "模型未返回工具调用"
                        self.end_task("error", error=err)
                        print(json.dumps({"ok": False, "error": err, "steps": self.steps,
                                          "elapsed": round(time.time() - started, 1)}, ensure_ascii=False))
                        return 1
                    hint = "没有解析到工具调用。请只输出一个 JSON 工具调用，或调用 finish。"
                    self.history.append({"role": "user", "content": hint})
                    continue
                empty_streak = 0
                # 防止重复动作陷入死循环
                sig = name + ":" + json.dumps(args, ensure_ascii=False, sort_keys=True)
                if sig == last_action_sig:
                    if actions_ok > 0:
                        return self._finish_gracefully(started, last_ok_detail or "任务完成")
                    self.history.append({"role": "user", "content": "你刚刚执行了完全相同的动作，请换一种方式或调用 finish。"})
                    continue
                last_action_sig = sig
                result = self.execute(name, args)
                if name == "finish":
                    print("[agent] finished in step %d: %s" % (step, result.get("summary")), file=sys.stderr)
                    print(json.dumps({"ok": True, "summary": result.get("summary"), "steps": step,
                                      "elapsed": round(time.time() - started, 1),
                                      "task": self.api("/api/ai/task")}, ensure_ascii=False))
                    return 0
                if result.get("ok"):
                    actions_ok += 1
                    detail = str(result.get("detail") or "").strip()
                    if not detail and name == "open_app":
                        detail = "已打开" + str((self.app_map.get(args.get("app_id")) or {}).get("name") or args.get("app_id") or "应用")
                    if not detail and name == "app_action":
                        detail = "已执行 %s.%s" % (args.get("app"), args.get("command"))
                    last_ok_detail = detail[:200] or ("已完成 " + name)
                print("[agent] step %d: %s %s -> %s" % (
                    step, name, json.dumps(args, ensure_ascii=False)[:120],
                    "ok" if result.get("ok") else "FAIL " + result.get("error", "")), file=sys.stderr)
                if self.fallback_json:
                    self.history.append({"role": "user",
                                         "content": "动作结果：" + json.dumps(result, ensure_ascii=False)[:400]})
                elif call_id:
                    self.history.append({"role": "tool", "tool_call_id": call_id,
                                         "content": json.dumps(result, ensure_ascii=False)[:600]})
                time.sleep(0.15)
            summary = "达到最大步数 %d，任务未完成" % self.args.max_steps
            self.end_task("error", error=summary)
            print(json.dumps({"ok": False, "error": summary, "steps": self.steps,
                              "elapsed": round(time.time() - started, 1)}, ensure_ascii=False))
            return 2
        except Exception as e:
            err = str(e)[:300]
            self.end_task("error", error=err)
            print(json.dumps({"ok": False, "error": err, "steps": self.steps}, ensure_ascii=False))
            return 1


def parse_json_action(content):
    text = str(content or "").strip()
    if not text:
        return None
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
    a, b = text.find("{"), text.rfind("}")
    if a >= 0 and b > a:
        try:
            obj = json.loads(text[a:b + 1])
            if isinstance(obj, dict):
                name = obj.get("tool") or obj.get("name") or obj.get("action")
                if name:
                    args = obj.get("args") or obj.get("arguments") or obj.get("parameters") or {}
                    return str(name), args if isinstance(args, dict) else {}
        except Exception:
            return None
    return None


def main():
    ap = argparse.ArgumentParser(description="ploxOS 极简自研 AI 桌面代理（无需 OpenClaw）")
    ap.add_argument("--goal", required=True, help="要完成的桌面任务，例如：打开设置并进入外观页")
    ap.add_argument("--server", default=os.environ.get("PLOXOS_URL", "http://127.0.0.1:8765"))
    ap.add_argument("--llm-url", default=os.environ.get("PLOXOS_LLM_URL", "http://127.0.0.1:8788/v1/chat/completions"))
    ap.add_argument("--model", default=os.environ.get("PLOXOS_LLM_MODEL", "ploxos-local"))
    ap.add_argument("--api-key", default=os.environ.get("PLOXOS_LLM_API_KEY", ""))
    ap.add_argument("--max-steps", type=int, default=12)
    ap.add_argument("--max-targets", type=int, default=30)
    ap.add_argument("--max-tokens", type=int, default=384)
    ap.add_argument("--temperature", type=float, default=0.1)
    ap.add_argument("--timeout", type=float, default=120.0)
    args = ap.parse_args()
    if args.max_steps < 1:
        args.max_steps = 1
    if args.max_targets < 5:
        args.max_targets = 5
    return Agent(args).run()


if __name__ == "__main__":
    sys.exit(main())
