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

SYSTEM_PROMPT = """你是 ploxOS 的 AI 桌面代理，只能操作隔离的 AI 精简工作台，绝不能操作或切换用户的工作桌面。
规则：
1. 只打开 app_adapters 中列出的内置应用；已打开的应用不要重复 open_app。
2. 点击、输入必须使用 targets 中的 target_id，不能猜坐标；一次只做一个动作。
3. 优先使用 app_action：settings.open_page、files.navigate、editor.open_path/set_text/save、calc.set_expression、terminal.run。
4. 每次动作后等待新的 context，再决定下一步；任务完成后调用 finish。
5. 动作无法完成或目标已达成时调用 finish 说明原因。"""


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
        _tool("app_action", "调用内置应用的语义动作，优先于逐控件点击",
              {"app": {"type": "string", "enum": app_ids},
               "command": {"type": "string"},
               "args": {"type": "object"}}, ["app", "command"]),
        _tool("click", "点击 targets 中某个 target_id", {"target_id": {"type": "string"}}, ["target_id"]),
        _tool("type", "向指定输入框输入文本（追加）",
              {"target_id": {"type": "string"}, "text": {"type": "string"},
               "submit": {"type": "boolean"}}, ["target_id", "text"]),
        _tool("set_value", "直接设置输入框/文本域的值",
              {"target_id": {"type": "string"}, "value": {"type": "string"}}, ["target_id", "value"]),
        _tool("window", "操作 AI 工作台里的窗口（id 以 ai: 开头）",
              {"id": {"type": "string"}, "cmd": {"type": "string", "enum": ["focus", "min", "close"]}},
              ["id", "cmd"]),
        _tool("finish", "任务完成或无法继续时结束 AI 任务",
              {"summary": {"type": "string"}}, ["summary"]),
    ]


JSON_FALLBACK_PROMPT = """当前接口不支持 tool_calls。只输出一个 JSON 对象，不要输出解释或 Markdown：
{"tool":"open_app|app_action|click|type|set_value|window|finish","args":{...}}
可用工具：open_app{app_id}、app_action{app,command,args}、click{target_id}、type{target_id,text,submit}、set_value{target_id,value}、window{id,cmd}、finish{summary}。"""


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
        for w in (ctx.get("windows") or [])[:12]:
            wins.append({"id": w.get("id"), "app": w.get("app_id") or w.get("app"),
                         "title": w.get("title") or w.get("name"), "min": bool(w.get("min"))})
        raw_targets = list((ctx.get("ui") or {}).get("targets") or [])
        active = ctx.get("active_window") or ""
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
            if t.get("disabled"):
                item["disabled"] = True
            targets.append(item)
            if len(targets) >= self.args.max_targets:
                break
        adapters = {}
        for aid, a in (ctx.get("app_adapters") or {}).items():
            if aid not in self.app_map:
                continue
            item = {"actions": a.get("actions") or []}
            if a.get("pages"):
                item["pages"] = a.get("pages")
            adapters[aid] = item
        return {
            "goal": task.get("goal") or self.args.goal,
            "task_status": task.get("status"),
            "viewing_ai_workspace": bool((ctx.get("ai_workspace") or {}).get("viewing")),
            "windows": wins,
            "active_window": active,
            "targets": targets,
            "app_adapters": adapters,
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
                       "wait": True, "timeout": 3.5}
        elif name == "click":
            payload = {"action": "click", "target_id": args.get("target_id"), "wait": True, "timeout": 3.0}
        elif name == "type":
            payload = {"action": "type", "target_id": args.get("target_id"), "text": args.get("text", ""),
                       "submit": bool(args.get("submit")), "wait": True, "timeout": 3.0}
        elif name == "set_value":
            payload = {"action": "set_value", "target_id": args.get("target_id"),
                       "value": args.get("value", ""), "wait": True, "timeout": 3.0}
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

    def run(self):
        started = time.time()
        self.start_task()
        last_action_sig = ""
        try:
            for step in range(1, self.args.max_steps + 1):
                self.steps = step
                ctx = self.context()
                compact = self.compact_context(ctx)
                name, args, call_id, content = self.ask(compact)
                if not name:
                    txt_snip = (content or "").strip().replace("\n", " ")[:120]
                    hint = "没有解析到工具调用。请只输出一个 JSON 工具调用，或调用 finish。"
                    self.history.append({"role": "user", "content": hint + ("\n上一条输出：" + txt_snip if txt_snip else "")})
                    print("[agent] step %d: 模型未返回工具调用: %s" % (step, txt_snip), file=sys.stderr)
                    if self.fallback_json:
                        continue
                    continue
                # 防止重复动作陷入死循环
                sig = name + ":" + json.dumps(args, ensure_ascii=False, sort_keys=True)
                if sig == last_action_sig:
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
