#!/usr/bin/env python3
"""ploxOS 工程语言 PloxIR v1（自然语言 → 机器可执行计划 → 内置应用语义动作）。

设计目标：
- 小模型不再直接猜底层工具参数，而是先把自然语言翻译成受限的工程语言（JSON IR）；
- 运行时对 IR 做严格校验、默认值补全和确定性展开，再交给现有 app_action 执行；
- 规则编译器可在模型输出无效时兜底，保证同一套 IR 协议可被 0.5B/2B/云端模型共用。

IR 格式：
{"ir":"plox.ir.v1","tasks":[{"title":"...","op":"files.organize_desktop","args":{...}}]}
"""
from __future__ import annotations
import json
import os
import re

IR_VERSION = "plox.ir.v1"

# 每个 op 的参数定义：name -> (type, default) ；required 为空表示默认值可用
OPS = {
    "files.organize_desktop": {
        "title": "整理桌面文件并清理临时文件",
        "args": {
            "root": ("str", "/home/user/Desktop"),
            "report_path": ("str", "/home/user/Desktop/整理结果.txt"),
            "cleanup_temp": ("bool", True),
        },
    },
    "wallpaper.create_set": {
        "title": "生成柔和代码背景图并预览",
        "args": {
            "dir": ("str", "/home/user/Desktop/壁纸"),
            "count": ("int", 3),
            "query": ("str", "柔和代码背景"),
        },
    },
    "browser.tidy_tabs": {
        "title": "清理浏览器标签页并保存有用链接清单",
        "args": {
            "duplicates": ("bool", True),
            "unused_days": ("int", 7),
            "links_out": ("str", "/home/user/Desktop/浏览器链接清单.txt"),
        },
    },
    "app.call": {
        "title": "调用内置应用语义动作",
        "args": {
            "app": ("str", ""),
            "command": ("str", ""),
            "args": ("dict", {}),
        },
    },
    "notify": {
        "title": "发送系统通知",
        "args": {
            "title": ("str", "ploxOS 通知"),
            "text": ("str", ""),
            "tone": ("str", "ok"),
        },
    },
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
    "app_call": "app.call",
    "tool.call": "app.call",
}

IR_SYSTEM_PROMPT = """你是 ploxOS 的工程语言编译器（PloxIR v1）。把用户自然语言翻译成机器可执行的 JSON 计划，不直接调用工具，不解释。
只输出一个 JSON 对象，格式：
{"ir":"plox.ir.v1","tasks":[{"title":"短标题","op":"操作名","args":{...}}]}

可用操作与参数（未指定的参数可省略，运行时补默认值）：
1. files.organize_desktop
   {"root":"/home/user/Desktop","report_path":"/home/user/Desktop/整理结果.txt","cleanup_temp":true}
   含义：按用途分类整理目录顶层文件、清理临时文件、写整理结果报告。
2. wallpaper.create_set
   {"dir":"/home/user/Desktop/壁纸","count":3,"query":"柔和代码背景"}
   含义：生成/挑选适合写代码的柔和背景图到文件夹，并准备预览。
3. browser.tidy_tabs
   {"duplicates":true,"unused_days":7,"links_out":"/home/user/Desktop/浏览器链接清单.txt"}
   含义：关闭浏览器重复和很久没用的标签页，把有用链接汇总成清单文件。
4. app.call
   {"app":"应用id","command":"动作名","args":{...}}
   含义：调用其它内置应用的一个语义动作（如 settings/set_pref、files/find_large）。
5. notify
   {"title":"标题","text":"内容","tone":"ok"}

翻译规则：
- 一句自然语言包含多个需求时拆成多个 task，按出现顺序排列。
- “整理桌面/分类/清理临时文件/整理结果”用 files.organize_desktop；“找代码背景图/壁纸/保存文件夹/预览”用 wallpaper.create_set；“浏览器标签页/重复/久未使用/关掉/链接清单”用 browser.tidy_tabs。
- 所有路径必须是以 / 开头的绝对路径；未指定时使用上面的默认路径。
- 只输出 JSON 对象，不要 Markdown 代码块、不要解释。

示例（用户）：把下载目录整理好并清理临时文件，结果写到 /home/user/Downloads/整理.txt；再找 4 张适合写代码的柔和背景图保存到 /home/user/Downloads/walls，最后整理浏览器重复和 10 天没用的标签页，有用链接清单存到 /home/user/Downloads/links.txt。
示例（输出）：{"ir":"plox.ir.v1","tasks":[{"title":"整理下载目录","op":"files.organize_desktop","args":{"root":"/home/user/Downloads","report_path":"/home/user/Downloads/整理.txt","cleanup_temp":true}},{"title":"找代码背景图","op":"wallpaper.create_set","args":{"dir":"/home/user/Downloads/walls","count":4,"query":"柔和代码背景"}},{"title":"清理浏览器标签页","op":"browser.tidy_tabs","args":{"duplicates":true,"unused_days":10,"links_out":"/home/user/Downloads/links.txt"}}]}
"""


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
        n = int(v)
    except Exception:
        n = int(default)
    return max(lo, min(hi, n))


def _abs_path(v, default):
    s = str(v or "").strip()
    if not s or not s.startswith("/"):
        s = default
    return os.path.normpath(s)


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
            else:
                out[key] = _as_int(v, default, 0, 10 ** 6)
        elif typ == "dict":
            out[key] = v if isinstance(v, dict) else {}
        else:
            if key in ("root", "report_path", "dir", "links_out"):
                out[key] = _abs_path(v, default)
            elif op == "notify" and key == "tone":
                t = str(v or "ok").strip().lower()
                out[key] = t if t in ("info", "ok", "warn") else "ok"
            else:
                out[key] = str(v or default).strip()[:500]
    if op == "app.call":
        if not out.get("app") or not out.get("command"):
            return None, "app.call 需要 app 和 command"
        out["app"] = out["app"].lower()
        out["command"] = out["command"].lower()
    if op == "notify" and not out.get("text"):
        return None, "notify 需要 text"
    title = str(task.get("title") or spec["title"]).strip()[:120] or spec["title"]
    return {"title": title, "op": op, "args": out}, None


def validate_ir(obj):
    """严格校验并规范化 IR；返回 (normalized_ir, error)。"""
    if isinstance(obj, str):
        obj = parse_ir_text(obj)
    if not isinstance(obj, dict):
        return None, "IR 必须是 JSON 对象"
    ver = str(obj.get("ir") or obj.get("version") or obj.get("lang") or "").strip().lower()
    if ver and ver not in ("plox.ir.v1", "plox_ir_v1", "plox-ir-v1"):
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
            # 容错：补 1~2 个右花括号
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


def nl_to_ir_rules(goal):
    """确定性规则编译器：把常见的复合自然语言翻译为 PloxIR；未命中返回 None。"""
    g = str(goal or "").strip()
    if not g:
        return None
    found = []

    # ---- 1) 整理桌面/目录文件 + 清理临时文件 + 整理结果 ----
    tidy_hit = bool(re.search(r"(整理|收拾|归类|分类).{0,24}(桌面|文件|文件夹|目录)|(桌面|文件).{0,12}(比较乱|很乱|乱|整理|分类)|临时文件.{0,10}(清理|删除|清掉)", g))
    if tidy_hit:
        m = re.search(r"(整理|收拾|归类|分类)", g)
        pos = m.start() if m else 0
        root = "/home/user/Desktop"
        if re.search(r"下载(文件夹|目录|里)?", g):
            root = "/home/user/Downloads"
        elif re.search(r"文档(文件夹|目录)?", g) and not re.search(r"桌面|desktop", g, re.I):
            root = "/home/user/Documents"
        explicit = _pick_path_near(g, r"整理|结果|报告|归档|保存|写入|输出", r"链接|清单|壁纸|背景")
        if explicit and not re.search(r"\.(txt|md|json)$", explicit, re.I):
            explicit = ""
        report_path = explicit or (root + "/整理结果.txt")
        cleanup = bool(re.search(r"临时|清理|清掉|不重要", g))
        found.append((pos, {
            "title": "整理桌面文件并清理临时文件" if root.endswith("/Desktop") else "整理目录文件并清理临时文件",
            "op": "files.organize_desktop",
            "args": {"root": root, "report_path": report_path, "cleanup_temp": cleanup},
        }))

    # ---- 2) 写代码用柔和背景图/壁纸，保存到文件夹并预览 ----
    wall_hit = bool(re.search(r"壁纸|背景图|背景图片|background|wallpaper", g, re.I))
    if wall_hit:
        m = re.search(r"壁纸|背景图|背景图片|background|wallpaper", g, re.I)
        pos = m.start()
        d = "/home/user/Desktop/壁纸"
        # 显式目录路径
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
            if re.search(r"文件夹|目录", after): score += 5
            if re.search(r"(保存到|存到|放到|放进|保存至|放入)\s*$", before): score += 5
            if re.search(r"壁纸|背景|wallpaper", before, re.I): score += 2
            if score > best_dp:
                best_dp = score; dp = cand
        if dp:
            d = dp
        if not dp:
            mn = re.search(r"(?:保存到|存到|放到|放进|保存至|放入)\s*(?:一个|专门的?)?\s*(?:名为|叫做)?[“\"']?([\u4e00-\u9fffA-Za-z0-9_\-]{1,20})[”\"']?\s*(?:文件夹|目录)", g)
            if mn:
                name = mn.group(1).strip()
                if name not in ("桌面", "专门", "的", "一个", "文件夹", "目录", "它", "某个"):
                    d = "/home/user/Desktop/" + name
            elif re.search(r"(桌面|Desktop).{0,12}(文件夹|目录)", g, re.I):
                d = "/home/user/Desktop/壁纸"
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
        found.append((pos, {
            "title": "找代码背景图并保存预览",
            "op": "wallpaper.create_set",
            "args": {"dir": d, "count": cnt, "query": q},
        }))

    # ---- 3) 浏览器标签页清理 + 有用链接清单 ----
    tabs_hit = bool(re.search(r"标签页|标签|tab", g, re.I)) or (
        bool(re.search(r"浏览器", g, re.I)) and bool(re.search(r"重复|很久没用|久未使用|关掉|汇总.*链接|链接.*清单", g)))
    if tabs_hit and re.search(r"浏览器|标签页|标签|tab", g, re.I):
        m = re.search(r"标签页|标签|tab|浏览器", g, re.I)
        pos = m.start() if m else 0
        days = 7
        md = re.search(r"(?:超过|大于|很久|(\d+)\s*(?:天|日))", g)
        if md:
            if md.group(1):
                days = max(1, min(3650, int(md.group(1))))
        links = _pick_path_near(g, r"链接|清单|书签|links?", r"整理结果|壁纸|背景") or "/home/user/Desktop/浏览器链接清单.txt"
        if links and not re.search(r"\.(txt|md|json)$", links, re.I):
            links = "/home/user/Desktop/浏览器链接清单.txt"
        found.append((pos, {
            "title": "清理浏览器标签页并保存有用链接清单",
            "op": "browser.tidy_tabs",
            "args": {"duplicates": True, "unused_days": days, "links_out": links},
        }))

    if not found:
        return None
    found.sort(key=lambda x: x[0])
    return {"ir": IR_VERSION, "tasks": [t for _, t in found]}


def reconcile_ir(model_ir, rule_ir):
    """用规则编译器识别出的已知意图校对模型 IR：补齐遗漏 op、去掉重复/无关 op，保留模型给出的合法参数。

    返回 (ir, changed, added_ops)；仅在规则 IR 覆盖到已知复合任务时执行。
    """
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
    # 丢弃模型多出来且不在规则意图集合内的 task；若规则只覆盖部分目标且模型有额外 app.call/notify，予以保留
    rule_ops = {rt.get("op") for rt in rule_ir["tasks"]}
    for i, mt in enumerate(m_tasks):
        if i not in used and mt.get("op") in ("app.call", "notify") and mt.get("op") not in rule_ops:
            out.append(mt)
            used.add(i)
            changed = True
    if len(m_tasks) != len(used):
        changed = True
    if len(out) != len(m_tasks):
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
    if op == "app.call":
        return [
            ("open_app", {"app_id": a.get("app")}),
            ("app_action", {"app": a.get("app"), "command": a.get("command"), "args": a.get("args") or {}}),
        ]
    if op == "notify":
        return [("notify", {"title": a.get("title"), "text": a.get("text"), "tone": a.get("tone", "ok")})]
    return []


def ir_preview_text(ir):
    """短文本形式的 IR，用于日志/报告。"""
    try:
        return json.dumps(ir, ensure_ascii=False, separators=(",", ":"))
    except Exception:
        return str(ir)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="ploxOS 工程语言 PloxIR v1 规则编译器/校验器")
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
