#!/usr/bin/env python3
"""ploxOS v2 shell backend.

Serves the web shell and exposes real system data / command execution
over a loopback-only HTTP API.
"""

import base64
import email
import errno
from datetime import datetime, timezone
import glob
import grp
import gzip
import hashlib
import hmac
import importlib.util
import imaplib
import ipaddress
import json
import mimetypes
import os
import secrets
import signal
import tempfile
import nova_install as nvi
import plox_transfer
import resource
import pwd
import re
import shutil
import shlex
import socket
import stat
import subprocess
import sys
import threading
import zipfile
import xml.etree.ElementTree as ET
import posixpath
import time
import urllib.error
import urllib.parse
import urllib.request
from email import policy
from email.header import decode_header, make_header
from email.parser import BytesParser
from email.utils import parseaddr, parsedate_to_datetime
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
try:
    import plox_extras
except Exception as _extras_err:
    plox_extras = None
    print("plox_extras import failed:", _extras_err, flush=True)
try:
    import plox_ai
except Exception as _ai_bridge_err:
    plox_ai = None
    print("plox_ai import failed:", _ai_bridge_err, flush=True)
try:
    import plox_ohos
except Exception as _ohos_err:
    plox_ohos = None
    print("plox_ohos import failed:", _ohos_err, flush=True)
from urllib.parse import urlparse, parse_qs, unquote, quote

SHELL_DIR = os.path.dirname(os.path.abspath(__file__)) + "/shell"
BIND = ("127.0.0.1", int(os.environ.get("PLOXOS_SHELL_PORT", "8765")))
HOME = os.environ.get("PLOXOS_HOME") or "/home/nova"
if not os.path.isdir(HOME):
    for _c in (os.path.expanduser("~"), "/root", "/"):
        if os.path.isdir(_c):
            HOME = _c
            break

_last_cpu = {"idle": 0, "total": 0}
_CPU_LOCK = threading.Lock()
_NET_LOCK = threading.Lock()
_NET_CACHE = {"ip": ("", 0.0), "label": ("", 0.0)}
_STATS_CACHE = {"at": 0.0, "data": None}
_STATS_LOCK = threading.Lock()
_GZIP_CACHE = {}
_GZIP_LOCK = threading.Lock()
_WEATHER_LOCK = threading.Lock()


def cpu_percent():
    try:
        with open("/proc/stat") as f:
            parts = f.readline().split()[1:]
        vals = [float(x) for x in parts]
        idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
        total = sum(vals)
        with _CPU_LOCK:
            d_idle = idle - _last_cpu["idle"]
            d_total = total - _last_cpu["total"]
            _last_cpu["idle"], _last_cpu["total"] = idle, total
        if d_total <= 0:
            return 0
        pct = round((1 - d_idle / d_total) * 100)
        return max(0, min(100, pct))
    except Exception:
        return 0


def mem_info():
    info = {}
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":", 1)
                info[k] = int(v.strip().split()[0]) * 1024
    except Exception:
        return {"used": 0, "total": 0, "pct": 0}
    total = info.get("MemTotal", 0)
    avail = info.get("MemAvailable", info.get("MemFree", 0))
    used = max(0, total - avail)
    return {"used": used, "total": total, "pct": round(used / total * 100) if total else 0}


def swap_info():
    info = {}
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":", 1)
                if k in ("SwapTotal", "SwapFree", "SwapCached"):
                    info[k] = int(v.strip().split()[0]) * 1024
    except Exception:
        return {"used": 0, "total": 0, "pct": 0}
    total = info.get("SwapTotal", 0)
    free = info.get("SwapFree", 0)
    used = max(0, total - free)
    return {"used": used, "total": total, "pct": round(used / total * 100) if total else 0}


def is_live_medium():
    return os.path.isdir("/run/live/medium") or os.path.isdir("/lib/live/mount/medium")


def disk_info():
    try:
        u = shutil.disk_usage("/")
        return {"used": u.used, "total": u.total, "pct": round(u.used / u.total * 100)}
    except Exception:
        return {"used": 0, "total": 0, "pct": 0}


def uptime_text():
    try:
        with open("/proc/uptime") as f:
            secs = int(float(f.read().split()[0]))
    except Exception:
        return "--"
    h, m = secs // 3600, (secs % 3600) // 60
    if h:
        return f"{h} 小时 {m} 分钟"
    return f"{m} 分钟"


def kernel_version():
    try:
        return os.uname().release
    except Exception:
        return "--"


def primary_ip():
    """本机首选 IPv4（缓存 15 秒，避免每次统计都创建 UDP 连接）。"""
    now = time.time()
    with _NET_LOCK:
        cached, ts = _NET_CACHE["ip"]
        if now - ts < 15.0:
            return cached
        ip = ""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(0.4)
            s.connect(("1.1.1.1", 80))
            ip = s.getsockname()[0]
            s.close()
        except Exception:
            ip = ""
        _NET_CACHE["ip"] = (ip, now)
        return ip


def net_label():
    """当前网络名称（缓存 15 秒；nmcli 子进程不再被高频接口反复拉起）。"""
    now = time.time()
    with _NET_LOCK:
        cached, ts = _NET_CACHE["label"]
        if now - ts < 15.0:
            return cached
    label = ""
    try:
        out = subprocess.run(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show", "--active"],
                             capture_output=True, text=True, timeout=4).stdout
        for line in out.splitlines():
            name, _, kind = line.partition(":")
            if kind in ("802-11-wireless", "802-3-ethernet"):
                label = name
                break
    except Exception:
        pass
    if not label:
        label = "有線" if primary_ip() else ""
    with _NET_LOCK:
        _NET_CACHE["label"] = (label, now)
    return label


def stats_payload():
    """带 1 秒缓存的系统统计；高并发轮询时只计算一次。"""
    now = time.time()
    with _STATS_LOCK:
        if _STATS_CACHE["data"] is not None and now - _STATS_CACHE["at"] < 1.0:
            return _STATS_CACHE["data"]
        m = mem_info()
        data = {
            "cpu": cpu_percent(), "mem": m, "swap": swap_info(), "disk": disk_info(),
            "uptime": uptime_text(), "kernel": kernel_version(), "host": socket.gethostname(),
            "ip": primary_ip(), "net": net_label(), "cores": os.cpu_count() or 1,
            "live": is_live_medium(),
        }
        _STATS_CACHE["at"] = now
        _STATS_CACHE["data"] = data
        return data


def human_ok(path):
    return isinstance(path, str) and path.startswith("/")


def canon_user_path(path):
    """兼容历史硬编码 /home/user 路径：当系统真实用户主目录不是 /home/user 时，
    在 /home/user 不存在或仅为指向真实主目录的软链接时归一化到 HOME，避免 AI 写入失败。"""
    if not isinstance(path, str):
        return path
    home = os.path.normpath(HOME)
    if home != "/home/user" and (path == "/home/user" or path.startswith("/home/user/")):
        if (not os.path.exists("/home/user")) or os.path.islink("/home/user"):
            return home + path[len("/home/user"):]
    return path

RAW_ROOTS = ["/home", "/tmp", "/media", "/mnt", "/opt", "/usr/share"]

def raw_file_ok(path):
    real = os.path.realpath(path)
    return any(real == os.path.realpath(r) or real.startswith(os.path.realpath(r) + os.sep) for r in RAW_ROOTS)


MEDIA_ROOTS = [p for p in (os.environ.get("PLOXOS_MEDIA_ROOTS") or "").split(":") if p] or [
    "/home/nova/Music", "/home/nova/Videos", "/usr/share/novaos/media"]
MEDIA_EXT = {
    "music": (".mp3", ".m4a", ".aac", ".ogg", ".wav", ".flac"),
    "video": (".mp4", ".webm", ".mkv", ".mov", ".avi", ".m4v"),
}

# ---- 本地 AI 助手（llama.cpp + PloxAI-0.8B-v13F5 内置微调模型） ----
AI_DIR = os.environ.get("PLOXOS_AI_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ai"))
AI_MODEL_FILE = os.environ.get("PLOXOS_AI_MODEL", "PloxAI-Qwen3.5-0.8B-v13F5-Q4_K_M.gguf")
AI_MODEL_PATH = os.path.join(AI_DIR, AI_MODEL_FILE)
AI_PORT = int(os.environ.get("PLOXOS_AI_PORT", "8788"))
AI_CTX = int(os.environ.get("PLOXOS_AI_CTX", "32768"))
AI_LOG = "/tmp/ploxos-ai.log"
AI_MODEL_LABEL = "PloxAI-0.8B-v13F5 · Q4_K_M"
# ---- v4.51：AI 模型库、对话/操作模式与 OpenAI 兼容 API 配置 ----
_AI_BASE_HOME = HOME if os.path.isdir(HOME) else os.path.expanduser("~")
AI_CONFIG_DIR = os.environ.get("PLOXOS_AI_CONFIG_DIR") or os.path.join(_AI_BASE_HOME, ".config", "ploxos")
AI_CONFIG_PATH = os.path.join(AI_CONFIG_DIR, "ai.json")
AI_MODELS_DIR = os.environ.get("PLOXOS_AI_MODELS_DIR") or os.path.join(_AI_BASE_HOME, ".local", "share", "ploxos", "models")
AI_CONFIG_LOCK = threading.RLock()
AI_MODEL_JOBS = {}
AI_MODEL_JOBS_LOCK = threading.Lock()
AI_OPERATE_JOBS = {}
AI_OPERATE_LOCK = threading.Lock()
AI_OPERATE_PROC = None
# v4.63：AI 任务计划预览（只读，不产生任务/历史/文件副作用）
AI_PLANS = {}
AI_PLAN_LOCK = threading.Lock()
AI_PLAN_TTL = 1800
AI_PLAN_MAX = 30
AI_RUN_MODEL_PATH = ""
AI_CONFIG_DEFAULT = {
    "model": "", "mode": "chat", "backend": "local",
    "api_base": "", "api_model": "", "api_key": "",
    "web_search": "auto", "think": "auto",
}
AI_RECOMMENDED_MODELS = [
    {
        "id": "qwen2.5-0.5b-instruct-q4_0",
        "name": "Qwen2.5-0.5B-Instruct · Q4_0（原版基座）",
        "size_mb": 409,
        "url": "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_0.gguf",
        "note": "轻量回滚模型，可下载用于低内存环境",
    },
    {
        "id": "qwen2.5-1.5b-instruct-q4_k_m",
        "name": "Qwen2.5-1.5B-Instruct · Q4_K_M",
        "size_mb": 1120,
        "url": "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf",
        "note": "中文理解与指令遵循更强，建议 4GB 以上内存",
    },
    {
        "id": "tinyllama-1.1b-chat-v1.0.Q4_K_M",
        "name": "TinyLlama-1.1B-Chat · Q4_K_M",
        "size_mb": 669,
        "url": "https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF/resolve/main/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf",
        "note": "英文对话轻量模型，约 670MB",
    },
]


def _ai_cfg_sanitize(raw):
    cfg = dict(AI_CONFIG_DEFAULT)
    if not isinstance(raw, dict):
        return cfg
    cfg["model"] = os.path.basename(str(raw.get("model") or "").strip())[:160]
    mode = str(raw.get("mode") or "chat").strip().lower()
    cfg["mode"] = mode if mode in ("chat", "operate") else "chat"
    backend = str(raw.get("backend") or "local").strip().lower()
    cfg["backend"] = backend if backend in ("local", "api") else "local"
    cfg["api_base"] = str(raw.get("api_base") or "").strip()[:500]
    cfg["api_model"] = str(raw.get("api_model") or "").strip()[:160]
    cfg["api_key"] = str(raw.get("api_key") or "").strip()[:600]
    ws = raw.get("web_search", "auto")
    if isinstance(ws, bool):
        ws = "on" if ws else "off"
    ws = str(ws or "auto").strip().lower()
    cfg["web_search"] = ws if ws in ("auto", "on", "off") else "auto"
    think = str(raw.get("think") or "auto").strip().lower()
    cfg["think"] = think if think in ("auto", "on", "off") else "auto"
    return cfg


def _ai_cfg_load():
    with AI_CONFIG_LOCK:
        try:
            if os.path.isfile(AI_CONFIG_PATH):
                with open(AI_CONFIG_PATH, "r", encoding="utf-8") as f:
                    return _ai_cfg_sanitize(json.load(f))
        except Exception:
            pass
    return dict(AI_CONFIG_DEFAULT)


def _ai_cfg_save(cfg):
    clean = _ai_cfg_sanitize(cfg)
    with AI_CONFIG_LOCK:
        try:
            os.makedirs(AI_CONFIG_DIR, mode=0o700, exist_ok=True)
            try:
                os.chmod(AI_CONFIG_DIR, 0o700)
            except Exception:
                pass
            tmp = AI_CONFIG_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(clean, f, ensure_ascii=False, indent=2)
            try:
                os.chmod(tmp, 0o600)
            except Exception:
                pass
            os.replace(tmp, AI_CONFIG_PATH)
            try:
                os.chmod(AI_CONFIG_PATH, 0o600)
            except Exception:
                pass
        except Exception as e:
            print("ai config save failed:", e, flush=True)
    return clean


def _ai_model_label(filename, source="builtin"):
    fn = os.path.basename(str(filename or ""))
    if not fn:
        return AI_MODEL_LABEL
    if fn == AI_MODEL_FILE or (source == "builtin" and fn == AI_MODEL_FILE):
        return AI_MODEL_LABEL
    stem = re.sub(r"(?i)\.gguf$", "", fn)
    return stem.replace("_", "-")


def _ai_model_path_for(model_id):
    fn = os.path.basename(str(model_id or "").strip())
    if not fn:
        return "", ""
    for root, source in ((AI_MODELS_DIR, "user"), (AI_DIR, "builtin")):
        p = os.path.join(root, fn)
        if os.path.isfile(p):
            return p, source
    return "", ""


def ai_active_model_info():
    cfg = _ai_cfg_load()
    wanted = cfg.get("model") or AI_MODEL_FILE
    p, source = _ai_model_path_for(wanted)
    if not p:
        p, source = _ai_model_path_for(AI_MODEL_FILE)
    if not p:
        p = os.path.join(AI_MODELS_DIR, AI_MODEL_FILE) if os.path.isfile(os.path.join(AI_MODELS_DIR, AI_MODEL_FILE)) else AI_MODEL_PATH
        source = "user" if p.startswith(AI_MODELS_DIR) else "builtin"
    fn = os.path.basename(p)
    try:
        size = os.path.getsize(p) if os.path.isfile(p) else 0
    except Exception:
        size = 0
    return {
        "id": fn,
        "path": p,
        "name": _ai_model_label(fn, source),
        "source": source,
        "exists": os.path.isfile(p),
        "size": size,
    }


def ai_models_list():
    cfg = _ai_cfg_load()
    active = ai_active_model_info()
    active_id = active["id"]
    out, seen = [], set()
    for root, source in ((AI_MODELS_DIR, "user"), (AI_DIR, "builtin")):
        try:
            if not os.path.isdir(root):
                continue
            names = sorted(os.listdir(root))
        except Exception:
            continue
        for fn in names:
            if not fn.lower().endswith(".gguf"):
                continue
            if fn in seen:
                continue
            p = os.path.join(root, fn)
            if not os.path.isfile(p):
                continue
            seen.add(fn)
            try:
                size = os.path.getsize(p)
            except Exception:
                size = 0
            out.append({
                "id": fn,
                "name": _ai_model_label(fn, source),
                "size": size,
                "source": source,
                "active": fn == active_id,
                "removable": source == "user",
            })
    return out


def _ai_job_public(job):
    if not job:
        return None
    now = time.time()
    elapsed = int(max(0, now - float(job.get("started") or now)))
    return {
        "id": job.get("id", ""),
        "kind": job.get("kind", ""),
        "name": job.get("name", ""),
        "status": job.get("status", ""),
        "bytes": int(job.get("bytes") or 0),
        "total": int(job.get("total") or 0),
        "pct": int(job.get("pct") or 0),
        "error": job.get("error", ""),
        "model_id": job.get("model_id", ""),
        "started": job.get("started", 0),
        "updated": job.get("updated", 0),
        "elapsed": elapsed,
    }


def _ai_job_create(kind, name, total=0, target=""):
    jid = "mj" + secrets.token_hex(5)
    now = time.time()
    job = {
        "id": jid, "kind": kind, "name": name, "status": "running",
        "bytes": 0, "total": int(total or 0), "pct": 0, "error": "",
        "model_id": "", "target": target, "started": now, "updated": now,
    }
    with AI_MODEL_JOBS_LOCK:
        AI_MODEL_JOBS[jid] = job
        if len(AI_MODEL_JOBS) > 24:
            for old in sorted(AI_MODEL_JOBS.values(), key=lambda j: j.get("started", 0))[:8]:
                if old.get("status") != "running":
                    AI_MODEL_JOBS.pop(old.get("id"), None)
    return job


def _ai_job_update(jid, **kw):
    with AI_MODEL_JOBS_LOCK:
        job = AI_MODEL_JOBS.get(jid)
        if not job:
            return None
        job.update(kw)
        job["updated"] = time.time()
        total = int(job.get("total") or 0)
        if kw.get("status") == "done":
            job["pct"] = 100
        elif total > 0:
            job["pct"] = max(0, min(100, int(float(job.get("bytes") or 0) * 100 / total)))
        return job


def ai_model_job(job_id=""):
    with AI_MODEL_JOBS_LOCK:
        if job_id:
            job = AI_MODEL_JOBS.get(job_id)
            if not job:
                return {"ok": False, "error": "任务不存在"}
            return {"ok": True, "job": _ai_job_public(job)}
        jobs = sorted(AI_MODEL_JOBS.values(), key=lambda j: j.get("started", 0), reverse=True)[:8]
        return {"ok": True, "jobs": [_ai_job_public(j) for j in jobs]}


def _ai_unique_model_filename(name):
    raw = os.path.basename(str(name or "").strip()) or "model.gguf"
    if not raw.lower().endswith(".gguf"):
        raw += ".gguf"
    raw = re.sub(r"[^A-Za-z0-9._-]+", "_", raw).strip("._") or "model.gguf"
    if not raw.lower().endswith(".gguf"):
        raw += ".gguf"
    stem = raw[:-5]
    cand, n = raw, 1
    while os.path.exists(os.path.join(AI_MODELS_DIR, cand)) or os.path.exists(os.path.join(AI_DIR, cand)):
        n += 1
        cand = f"{stem}-{n}.gguf"
    return cand


def _ai_validate_gguf(path):
    try:
        with open(path, "rb") as f:
            return f.read(4) == b"GGUF"
    except Exception:
        return False


def ai_models_payload():
    cfg = _ai_cfg_load()
    active = ai_active_model_info()
    base_dir = AI_MODELS_DIR
    probe = base_dir
    while probe and not os.path.isdir(probe):
        parent = os.path.dirname(probe)
        if parent == probe:
            break
        probe = parent
    free_bytes = 0
    try:
        free_bytes = int(shutil.disk_usage(probe or "/").free)
    except Exception:
        pass
    with AI_MODEL_JOBS_LOCK:
        jobs = [_ai_job_public(j) for j in sorted(AI_MODEL_JOBS.values(), key=lambda j: j.get("started", 0), reverse=True)[:6]]
    return {
        "ok": True,
        "models": ai_models_list(),
        "active": active,
        "storage": AI_MODELS_DIR,
        "free_bytes": free_bytes,
        "recommended": AI_RECOMMENDED_MODELS,
        "jobs": jobs,
        "config": ai_config_public(cfg),
    }


def _ai_model_download_worker(jid, url, fname):
    final = os.path.join(AI_MODELS_DIR, fname)
    part = final + ".part"
    try:
        os.makedirs(AI_MODELS_DIR, mode=0o755, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "ploxOS/4.67 AI-Model-Manager"})
        bytes_n = 0
        with urllib.request.urlopen(req, timeout=60) as resp:
            total = 0
            try:
                total = int(resp.headers.get("Content-Length") or 0)
            except Exception:
                total = 0
            if total:
                _ai_job_update(jid, total=total)
            with open(part, "wb") as f:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    f.write(chunk)
                    bytes_n += len(chunk)
                    _ai_job_update(jid, bytes=bytes_n)
        if bytes_n <= 0:
            raise RuntimeError("下载内容为空")
        if not _ai_validate_gguf(part):
            raise RuntimeError("下载的文件不是有效的 GGUF 模型（缺少 GGUF 文件头）")
        os.replace(part, final)
        _ai_job_update(jid, status="done", bytes=bytes_n, model_id=fname, pct=100)
    except Exception as e:
        try:
            if os.path.exists(part):
                os.unlink(part)
        except Exception:
            pass
        _ai_job_update(jid, status="error", error=str(e)[:240] or "下载失败")


def ai_models_download(data):
    data = data if isinstance(data, dict) else {}
    url = str(data.get("url") or "").strip()
    if not url or not re.match(r"^https?://", url, re.I):
        return {"ok": False, "error": "请输入 http:// 或 https:// 开头的 GGUF 模型下载地址"}
    if len(url) > 1200:
        return {"ok": False, "error": "下载地址过长"}
    name = str(data.get("name") or "").strip()
    if not name:
        try:
            name = os.path.basename(urlparse(url).path) or "model.gguf"
        except Exception:
            name = "model.gguf"
    fname = _ai_unique_model_filename(name)
    job = _ai_job_create("download", fname, target=fname)
    jid = job["id"]
    threading.Thread(target=_ai_model_download_worker, args=(jid, url, fname), daemon=True,
                     name="ai-model-dl").start()
    return {"ok": True, "job": _ai_job_public(job)}


def _ai_model_import_worker(jid, src, fname):
    final = os.path.join(AI_MODELS_DIR, fname)
    part = final + ".part"
    try:
        total = os.path.getsize(src)
        copied = 0
        with open(src, "rb") as rf, open(part, "wb") as wf:
            while True:
                chunk = rf.read(1024 * 1024)
                if not chunk:
                    break
                wf.write(chunk)
                copied += len(chunk)
                _ai_job_update(jid, bytes=copied)
        if copied <= 0:
            raise RuntimeError("模型文件为空")
        if not _ai_validate_gguf(part):
            raise RuntimeError("文件不是有效的 GGUF 模型（缺少 GGUF 文件头）")
        os.replace(part, final)
        _ai_job_update(jid, status="done", bytes=copied, model_id=fname, pct=100)
    except Exception as e:
        try:
            if os.path.exists(part):
                os.unlink(part)
        except Exception:
            pass
        _ai_job_update(jid, status="error", error=str(e)[:240] or "导入失败")


def ai_models_import(data):
    data = data if isinstance(data, dict) else {}
    raw_path = str(data.get("path") or "").strip()
    if not raw_path:
        return {"ok": False, "error": "请填写本地 GGUF 模型文件的绝对路径"}
    src = os.path.abspath(os.path.expanduser(raw_path))
    if not os.path.isfile(src):
        return {"ok": False, "error": "找不到模型文件：" + src[:180]}
    if not src.lower().endswith(".gguf"):
        return {"ok": False, "error": "仅支持导入 .gguf 格式模型"}
    try:
        size = os.path.getsize(src)
    except Exception:
        size = 0
    if size <= 0:
        return {"ok": False, "error": "模型文件为空"}
    if not _ai_validate_gguf(src):
        return {"ok": False, "error": "不是有效的 GGUF 模型（缺少 GGUF 文件头）"}
    src_dir = os.path.realpath(os.path.dirname(src))
    models_real = os.path.realpath(AI_MODELS_DIR)
    if src_dir == models_real:
        fn = os.path.basename(src)
        return {"ok": True, "existing": True, "model_id": fn,
                "job": {"id": "", "kind": "import", "name": fn, "status": "done",
                        "bytes": size, "total": size, "pct": 100, "model_id": fn, "error": ""}}
    if src_dir == os.path.realpath(AI_DIR):
        fn = os.path.basename(src)
        return {"ok": True, "existing": True, "model_id": fn,
                "job": {"id": "", "kind": "import", "name": fn, "status": "done",
                        "bytes": size, "total": size, "pct": 100, "model_id": fn, "error": ""}}
    fname = _ai_unique_model_filename(os.path.basename(src))
    job = _ai_job_create("import", fname, total=size, target=fname)
    jid = job["id"]
    threading.Thread(target=_ai_model_import_worker, args=(jid, src, fname), daemon=True,
                     name="ai-model-import").start()
    return {"ok": True, "job": _ai_job_public(job)}


def ai_models_select(data):
    data = data if isinstance(data, dict) else {}
    mid = os.path.basename(str(data.get("id") or "").strip())
    if not mid or not mid.lower().endswith(".gguf"):
        return {"ok": False, "error": "无效的模型 ID"}
    path, _ = _ai_model_path_for(mid)
    if not path:
        return {"ok": False, "error": "模型不存在：" + mid}
    if not _ai_validate_gguf(path):
        return {"ok": False, "error": "模型文件损坏或不是有效的 GGUF 模型"}
    cfg = _ai_cfg_load()
    cfg["model"] = "" if mid == AI_MODEL_FILE else mid
    _ai_cfg_save(cfg)
    try:
        ai_stop_local()
    except Exception:
        pass
    info = ai_active_model_info()
    return {"ok": True, "active": info, "config": ai_config_public()}


def ai_models_remove(data):
    data = data if isinstance(data, dict) else {}
    mid = os.path.basename(str(data.get("id") or "").strip())
    if not mid or not mid.lower().endswith(".gguf"):
        return {"ok": False, "error": "无效的模型 ID"}
    p = os.path.realpath(os.path.join(AI_MODELS_DIR, mid))
    if not p.startswith(os.path.realpath(AI_MODELS_DIR) + os.sep) or not os.path.isfile(p):
        return {"ok": False, "error": "只能删除导入/下载到模型库的模型，内置模型不可删除"}
    try:
        os.unlink(p)
    except Exception as e:
        return {"ok": False, "error": "删除失败：" + str(e)[:120]}
    cfg = _ai_cfg_load()
    if cfg.get("model") == mid:
        cfg["model"] = ""
        _ai_cfg_save(cfg)
        try:
            ai_stop_local()
        except Exception:
            pass
    return {"ok": True, "removed": mid, "models": ai_models_list(), "active": ai_active_model_info()}


def ai_config_public(cfg=None):
    cfg = cfg if isinstance(cfg, dict) else _ai_cfg_load()
    info = ai_active_model_info()
    key = str(cfg.get("api_key") or "")
    return {
        "ok": True,
        "mode": cfg.get("mode", "chat"),
        "backend": cfg.get("backend", "local"),
        "api_base": cfg.get("api_base", ""),
        "api_model": cfg.get("api_model", ""),
        "api_key_set": bool(key),
        "api_key_mask": "••••••••" if key else "",
        "web_search": cfg.get("web_search", "auto"),
        "think": cfg.get("think", "auto"),
        "model": info["name"],
        "model_id": info["id"],
        "model_source": info["source"],
        "model_exists": info["exists"],
    }


def ai_capabilities():
    """AI 能力发现接口：汇总模型、联网搜索、语义应用接口与可通过 API 使用的入口。"""
    cfg = _ai_cfg_load()
    info = ai_active_model_info()
    apps = AI_DESK_APPS if "AI_DESK_APPS" in globals() else {}
    actions = 0
    app_rows = []
    try:
        for aid, a in apps.items():
            acts = list(a.get("actions") or [])
            actions += len(acts)
            app_rows.append({"id": aid, "name": a.get("name") or aid, "actions": acts,
                             "count": len(acts), "desc": a.get("desc") or ""})
    except Exception:
        app_rows = []
    return {
        "ok": True, "version": current_version().get("version", ""),
        "model": {"id": info["id"], "name": info["name"], "source": info["source"],
                  "exists": info["exists"], "size": info["size"], "context": AI_CTX},
        "chat": {"backend": cfg.get("backend", "local"), "mode": cfg.get("mode", "chat"),
                 "web_search": cfg.get("web_search", "auto"), "think": cfg.get("think", "auto")},
        "web_search": {"enabled": True, "modes": ["auto", "on", "off"], "provider": "bing-rss",
                       "endpoints": ["GET/POST /api/ai/search", "GET/POST /api/ai/web_fetch"],
                       "query_params": {"q": "搜索关键词", "limit": "1-8，默认 5"},
                       "fetch_params": {"url": "公网 http/https 链接", "chars": "200-12000，默认 3000"}},
        "apps": {"count": len(app_rows), "actions": actions, "list": app_rows},
        "agent": {"tools": ["click", "type", "key", "scroll", "drag", "hover", "wheel", "focus",
                             "select", "check", "wait_for", "scroll_to", "screenshot", "open_app",
                             "app_action", "update_plan", "finish"],
                  "isolated_workspace": True, "rag": True, "task_history": True,
                  "task_history_filters": ["q", "status", "limit"],
                  "task_history_delete": True, "plan_preview": True, "task_cancel": True,
                  "sessions": True, "session_persistence": True},
        "storage": {"volumes_endpoint": "/api/storage/volumes", "auto_mount": True},
        "ohos_compat": {"version": "4.67", "phase": "phase2.5", "endpoint": "/api/ohos",
                        "hap_manage": True, "manifest_parse": True, "web_ability": True,
                        "resource_index": True, "arkts_introspection": True,
                        "multilocale": True, "batch_report": True,
                        "arkts_runtime": False, "native_runtime": False},
        "endpoints": ["/api/ai/status", "/api/ai/chat", "/api/ai/config", "/api/ai/models",
                      "/api/ai/operate", "/api/ai/search", "/api/ai/web_fetch", "/api/ai/capabilities",
                      "/api/ai/task/start", "/api/ai/act", "/api/ai/apps", "/api/ai/app_actions",
                      "/api/ai/history", "/api/ai/history/clear", "/api/ai/history/delete",
                      "/api/ai/plan", "/api/ai/operate/cancel", "/api/ai/sessions",
                      "/api/storage/volumes", "/api/fs/volumes",
                      "/api/fs/mkdir", "/api/fs/touch", "/api/fs/rename", "/api/fs/properties",
                      "/api/fs/trash", "/api/fs/trash/list", "/api/fs/trash/restore",
                      "/api/fs/trash/delete", "/api/fs/trash/empty",
                      "/api/fs/batch", "/api/fs/trash/batch", "/api/fs/batch-rename",
                      "/api/ohos"],
    }


def ai_config_set(data):
    data = data if isinstance(data, dict) else {}
    with AI_CONFIG_LOCK:
        try:
            raw = {}
            if os.path.isfile(AI_CONFIG_PATH):
                with open(AI_CONFIG_PATH, "r", encoding="utf-8") as f:
                    raw = json.load(f) or {}
        except Exception:
            raw = {}
        cfg = _ai_cfg_sanitize(raw)
        if "mode" in data:
            mode = str(data.get("mode") or "").strip().lower()
            if mode not in ("chat", "operate"):
                return {"ok": False, "error": "mode 只能是 chat 或 operate"}
            cfg["mode"] = mode
        if "backend" in data:
            backend = str(data.get("backend") or "").strip().lower()
            if backend not in ("local", "api"):
                return {"ok": False, "error": "backend 只能是 local 或 api"}
            cfg["backend"] = backend
        if "api_base" in data:
            base = str(data.get("api_base") or "").strip()[:500]
            if base and not re.match(r"^https?://", base, re.I):
                return {"ok": False, "error": "API 地址必须以 http:// 或 https:// 开头"}
            cfg["api_base"] = base
        if "api_model" in data:
            cfg["api_model"] = str(data.get("api_model") or "").strip()[:160]
        if "api_key" in data:
            key = str(data.get("api_key") or "").strip()
            # 空字符串表示保留已保存的密钥；前端不会回显真实密钥。
            if key:
                cfg["api_key"] = key[:600]
        if data.get("clear_api_key"):
            cfg["api_key"] = ""
        if "web_search" in data:
            ws = data.get("web_search")
            if isinstance(ws, bool):
                ws = "on" if ws else "off"
            ws = str(ws or "auto").strip().lower()
            if ws in ("1", "true", "yes"):
                ws = "on"
            elif ws in ("0", "false", "no"):
                ws = "off"
            if ws not in ("auto", "on", "off"):
                return {"ok": False, "error": "web_search 只能是 auto、on 或 off"}
            cfg["web_search"] = ws
        if "think" in data:
            think = str(data.get("think") or "auto").strip().lower()
            if think not in ("auto", "on", "off"):
                return {"ok": False, "error": "think 只能是 auto、on 或 off"}
            cfg["think"] = think
        _ai_cfg_save(cfg)
    return ai_config_public(cfg)


def _ai_api_chat_url(cfg):
    base = str(cfg.get("api_base") or "").strip().rstrip("/")
    if not base:
        return ""
    if re.search(r"/chat/completions$", base, re.I):
        return base
    return base + "/chat/completions"


def _ai_should_think(text):
    """按需深度思考：短问题/桌面操作不思考，长文或推理演算才开启。"""
    s = str(text or "")
    if len(s) > 220:
        return True
    return bool(re.search(r"证明|推导|为什么|原因|比较|区别|设计|方案|调试|分析|推理|解方程|规划|怎么写|如何实现|代码|详细解释", s))


def _strip_think_content(content):
    s = str(content or "")
    if "</think>" in s:
        s = s.split("</think>")[-1]
    return s.strip()


def _ai_api_call(cfg, messages, max_tokens=512, timeout=60, temperature=0.6):
    url = _ai_api_chat_url(cfg)
    model = str(cfg.get("api_model") or "").strip()
    if not url:
        return {"ok": False, "error": "尚未配置 API 接口地址（Base URL）"}
    if not re.match(r"^https?://", url, re.I):
        return {"ok": False, "error": "API 地址必须以 http:// 或 https:// 开头"}
    if not model:
        return {"ok": False, "error": "尚未配置 API 模型名"}
    headers = {"Content-Type": "application/json", "User-Agent": "ploxOS/4.67"}
    key = str(cfg.get("api_key") or "").strip()
    if key:
        headers["Authorization"] = "Bearer " + key
    base_msgs = [dict(m) for m in messages]
    cur_msgs = base_msgs
    cur_max = int(max_tokens or 512)
    started = time.time()
    for attempt in range(2):
        payload = {
            "model": model,
            "messages": cur_msgs,
            "temperature": temperature,
            "max_tokens": cur_max,
            "stream": False,
        }
        req = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                     headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8", "replace")[:400]
            except Exception:
                pass
            return {"ok": False, "error": f"API 返回 HTTP {e.code}" + (("：" + detail) if detail else ""),
                    "latency_ms": int((time.time() - started) * 1000)}
        except Exception as e:
            return {"ok": False, "error": "调用 API 失败：" + str(e)[:200],
                    "latency_ms": int((time.time() - started) * 1000)}
        msg = {}
        choice = {}
        try:
            choice = (body.get("choices") or [{}])[0] or {}
            msg = choice.get("message") or {}
            reply = _strip_think_content(msg.get("content") or "")
        except Exception:
            return {"ok": False, "error": "API 返回格式异常（需要 OpenAI 兼容的 choices[0].message.content）"}
        if reply:
            return {"ok": True, "reply": reply, "model": model, "usage": body.get("usage") or {},
                    "latency_ms": int((time.time() - started) * 1000)}
        # 空回答或只输出思考：放宽输出预算、关闭思考并追加“直接输出答案”指令重试一次
        if attempt == 0:
            cur_max = min(4096, max(256, cur_max * 2 + 64))
            cur_msgs = base_msgs + [{"role": "user", "content": "请直接输出最终答案，不要输出思考过程，也不要返回空内容。"}]
            _ = (msg.get("reasoning_content") or choice.get("finish_reason") or "")
            continue
        return {"ok": False, "error": "API 返回了空内容（已关闭思考并放宽预算重试仍为空）",
                "latency_ms": int((time.time() - started) * 1000)}


def ai_config_test(data):
    data = data if isinstance(data, dict) else {}
    saved = _ai_cfg_load()
    cfg = dict(saved)
    if data.get("api_base"):
        cfg["api_base"] = str(data.get("api_base") or "").strip()[:500]
    if data.get("api_model"):
        cfg["api_model"] = str(data.get("api_model") or "").strip()[:160]
    if data.get("api_key"):
        cfg["api_key"] = str(data.get("api_key") or "").strip()[:600]
    res = _ai_api_call(cfg, [{"role": "user", "content": "只回复：OK"}], max_tokens=16, timeout=30, temperature=0)
    out = {"ok": bool(res.get("ok")), "latency_ms": res.get("latency_ms", 0)}
    if res.get("ok"):
        out.update({"reply": str(res.get("reply") or "")[:120], "model": cfg.get("api_model", ""),
                    "api_key_set": bool(cfg.get("api_key"))})
    else:
        out["error"] = res.get("error") or "接口测试失败"
    return out


def _ai_agent_command():
    py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plox_agent.py")
    if os.path.isfile(py):
        return [sys.executable, py]
    cand = os.environ.get("PLOXOS_AGENT_BIN") or shutil.which("plox-agent") or "/usr/local/bin/plox-agent"
    if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
        return [cand]
    return None


def _ai_operate_job_public(job):
    if not job:
        return None
    return {k: job.get(k) for k in ("id", "status", "goal", "stage", "started", "updated", "elapsed", "summary", "error") if k in job or k in ("id", "status", "goal", "stage")}


def ai_operate_status(job_id=""):
    with AI_OPERATE_LOCK:
        if job_id:
            job = AI_OPERATE_JOBS.get(job_id)
            if not job:
                return {"ok": False, "error": "任务不存在"}
            cur = dict(job)
        else:
            if not AI_OPERATE_JOBS:
                return {"ok": True, "job": None}
            cur = dict(max(AI_OPERATE_JOBS.values(), key=lambda j: j.get("started", 0)))
    started = float(cur.get("started") or time.time())
    cur["elapsed"] = int(max(0, time.time() - started))
    return {"ok": True, "job": _ai_operate_job_public(cur)}


def _ai_operate_update(jid, **kw):
    with AI_OPERATE_LOCK:
        job = AI_OPERATE_JOBS.get(jid)
        if job:
            job.update(kw)
            job["updated"] = time.time()


def _ai_plan_cleanup_locked(now=None):
    now = time.time() if now is None else now
    expired = [pid for pid, p in AI_PLANS.items() if now - float(p.get("created") or 0) > AI_PLAN_TTL]
    for pid in expired:
        AI_PLANS.pop(pid, None)
    if len(AI_PLANS) > AI_PLAN_MAX:
        for old in sorted(AI_PLANS.values(), key=lambda x: x.get("created", 0))[:len(AI_PLANS) - AI_PLAN_MAX]:
            AI_PLANS.pop(old.get("plan_id"), None)


def _ai_plan_public(plan):
    if not plan:
        return None
    steps = []
    for i, st in enumerate(plan.get("steps") or []):
        item = dict(st)
        item["n"] = i + 1
        steps.append(item)
    pub = {
        "plan_id": plan.get("plan_id", ""),
        "goal": plan.get("goal", ""),
        "source": plan.get("source", "model"),
        "steps": steps,
        "steps_count": len(steps),
        "write_count": sum(1 for st in steps if st.get("write")),
        "risk": plan.get("risk", "medium"),
        "effects": list(plan.get("effects") or []),
        "can_confirm": True,
        "created": plan.get("created", 0),
        "expires_in": max(0, int(AI_PLAN_TTL - (time.time() - float(plan.get("created") or time.time())))),
    }
    return pub


_AI_PLAN_READ_ONLY_CMDS = {
    "search", "open_path", "navigate", "set_expression", "set_volume",
    "pause", "play", "resume", "toggle", "next", "prev", "shuffle",
}
_AI_PLAN_APP_NAMES = {
    "editor": "文本编辑器", "files": "文件管理器", "browser": "浏览器",
    "settings": "设置", "calc": "计算器", "music": "音乐", "terminal": "终端",
    "image": "图片查看器", "screenshot": "截图工具", "ai": "AI 工作台",
}
_AI_PLAN_CMD_TITLES = {
    "editor": {"save": "写入并保存文件", "save_as": "写入并保存文件", "open_path": "打开文件",
               "set_text": "写入文本内容", "create_card_html": "生成卡片 HTML"},
    "files": {"organize": "整理文件并输出报告", "rename_sequence": "批量重命名文件",
              "find_large": "查找大文件并输出清单", "mkdir": "新建文件夹",
              "write_file": "写入文件", "rename": "重命名项目", "delete": "删除项目",
              "navigate": "打开目录"},
    "browser": {"search": "搜索网页", "save_links": "保存链接清单", "close_tabs": "清理浏览器标签页",
                "open_path": "打开网页"},
    "settings": {"set_theme": "切换系统主题", "set_pref": "修改系统设置", "set_prefs": "批量修改系统设置"},
    "calc": {"set_expression": "计算表达式"},
    "music": {"shuffle": "随机播放音乐", "set_volume": "调整音量", "pause": "暂停音乐",
              "play": "播放音乐", "resume": "继续播放", "toggle": "切换播放状态",
              "next": "下一首", "prev": "上一首"},
    "terminal": {"system_report": "生成系统状态报告"},
    "screenshot": {"capture": "截取当前屏幕"},
    "image": {"create_wallpapers": "生成壁纸图片", "open_path": "打开图片"},
}


def _ai_plan_flat_args(args):
    args = args if isinstance(args, dict) else {}
    sub = args.get("args") if isinstance(args.get("args"), dict) else {}
    flat = dict(sub)
    flat.update(args)
    return flat


def _ai_plan_meta(tool, args):
    args = args if isinstance(args, dict) else {}
    flat = _ai_plan_flat_args(args)
    app = str(args.get("app") or args.get("app_id") or (tool if tool == "adaptive" else "") or "").strip()
    cmd = str(args.get("command") or tool or "").strip()
    path = ""
    for k in ("path", "out", "report_path", "links_out", "dir", "root"):
        if flat.get(k):
            path = str(flat.get(k))
            break
    app_name = _AI_PLAN_APP_NAMES.get(app, "")
    if not app_name:
        try:
            a = (AI_DESK_APPS or {}).get(app) if "AI_DESK_APPS" in globals() else None
            app_name = (a or {}).get("name", "") if isinstance(a, dict) else ""
        except Exception:
            app_name = ""
    title = ""
    if tool == "open_app":
        title = "打开" + (app_name or app or "应用")
        write = False
        risk = "low"
    elif tool == "notify":
        title = "发送通知"
        write = False
        risk = "low"
    elif tool == "adaptive":
        title = "由桌面代理动态规划并执行"
        write = True
        risk = "medium"
    elif tool == "app_action":
        title = (_AI_PLAN_CMD_TITLES.get(app) or {}).get(cmd, "")
        if not title:
            title = "调用 " + (app_name or app or "应用") + "：" + cmd
        write = cmd not in _AI_PLAN_READ_ONLY_CMDS
        risk = "medium" if write else "low"
        if cmd in ("delete", "trash") or (app == "files" and cmd == "organize" and flat.get("cleanup_temp", True)):
            risk = "high"
        if title and path and cmd in ("save", "save_as", "write_file", "rename", "delete", "mkdir",
                                       "open_path", "navigate", "set_expression", "search"):
            title = title + "：" + path
        elif title and cmd == "search" and flat.get("query"):
            title = title + "：" + str(flat.get("query"))[:60]
        elif title and cmd == "set_theme" and flat.get("theme"):
            title = title + "：" + str(flat.get("theme"))
        elif title and cmd == "set_expression" and flat.get("expression"):
            title = title + "：" + str(flat.get("expression"))[:60]
        elif title and cmd == "set_volume" and flat.get("value") is not None:
            title = title + "：" + str(flat.get("value"))
    else:
        title = tool or "执行动作"
        write = tool not in ("click", "type", "key", "wait", "screenshot")
        risk = "medium" if write else "low"
    detail = ""
    if tool == "app_action":
        detail = ("%s.%s" % (app or "app", cmd)).strip(".")
    elif tool == "open_app":
        detail = "在隔离 AI 工作台打开" + (app_name or app or "应用")
    return {"title": title[:120], "action": tool, "command": cmd, "app": app or ("ai" if tool == "adaptive" else ""),
            "app_name": app_name or ("AI 工作台" if tool == "adaptive" else ""), "path": path,
            "write": bool(write), "risk": risk, "detail": detail}


def _ai_plan_from_ir(ir):
    steps, effects = [], []
    risk_rank = {"low": 0, "medium": 1, "high": 2}
    max_risk = "low"
    for task in (ir.get("tasks") or []):
        title = str(task.get("title") or task.get("op") or "任务").strip()
        op = str(task.get("op") or "")
        args = task.get("args") or {}
        acts = []
        try:
            import plox_ir as _plox_ir
            acts = _plox_ir.compile_task_actions(task) if _plox_ir is not None else []
        except Exception:
            acts = []
        if not acts:
            acts = [("app_action", {"app": "", "command": op, "args": args})]
        task_flat = _ai_plan_flat_args(args)
        task_path = str(task_flat.get("path") or task_flat.get("out") or task_flat.get("report_path")
                        or task_flat.get("links_out") or task_flat.get("dir") or task_flat.get("root") or "")
        for tool, a in acts:
            st = _ai_plan_meta(tool, a)
            st["task"] = title
            if st["write"] and not st["path"] and task_path:
                st["path"] = task_path
            steps.append(st)
            if risk_rank.get(st["risk"], 1) > risk_rank.get(max_risk, 0):
                max_risk = st["risk"]
            if st["write"]:
                a2 = _ai_plan_flat_args(a)
                if st["action"] == "adaptive":
                    eff = "由桌面代理动态执行：" + title
                elif st["app"] == "settings":
                    eff = "将修改系统设置：" + (str(a2.get("theme") or a2.get("key") or "") or st["title"])
                elif st["path"]:
                    eff = ("将删除：" if st["command"] == "delete" else "将写入/修改：") + st["path"]
                else:
                    eff = "将执行写操作：" + st["title"]
                if st["app"] == "files" and st["command"] == "organize" and a2.get("cleanup_temp", True):
                    eff += "（可能清理临时文件）"
                if eff not in effects:
                    effects.append(eff)
    if not effects:
        effects.append("仅打开应用或读取信息，不修改文件")
    return steps, effects, max_risk


def ai_plan_create(data):
    """v4.63：生成 AI 操作计划预览；只读，不创建任务、不写历史、不碰文件。"""
    data = data if isinstance(data, dict) else {}
    goal = str(data.get("goal") or data.get("message") or "").strip()[:240]
    if not goal:
        return {"ok": False, "error": "请输入要 AI 操作电脑完成的任务"}
    if plox_ai is not None:
        try:
            if plox_ai.task_active():
                return {"ok": False, "error": "当前已有 AI 操作任务进行中，请先取消或等待完成"}
        except Exception:
            pass
    source = "model"
    ir = None
    steps, effects, risk = [], [], "medium"
    try:
        import plox_ir as _plox_ir
        raw = _plox_ir.nl_to_ir_rules(goal) if _plox_ir is not None else None
        if raw:
            norm, ir_err = _plox_ir.validate_ir(raw)
            if norm and not ir_err and isinstance(norm, dict):
                ir = norm
                source = "rule"
                steps, effects, risk = _ai_plan_from_ir(norm)
    except Exception:
        ir = None
    if source != "rule" or not steps:
        source = "model"
        steps = [
            {"title": "解析目标", "action": "plan", "command": "parse", "app": "", "app_name": "",
             "path": "", "write": False, "risk": "low",
             "detail": "规则未命中；确认后将加载本地模型或 API 生成执行步骤"},
            {"title": "由桌面代理动态规划并在隔离 AI 工作台执行", "action": "adaptive", "command": "run",
             "app": "ai", "app_name": "AI 工作台", "path": "", "write": True, "risk": "medium",
             "detail": "具体文件写入或应用操作以执行时规划为准，过程会在任务卡与灵动岛显示"},
            {"title": "核对结果并总结", "action": "finish", "command": "summary", "app": "",
             "app_name": "", "path": "", "write": False, "risk": "low", "detail": "检查输出并记录任务历史"},
        ]
        effects = ["规则未命中：确认后将由桌面代理动态规划，可能创建或修改文件、打开应用；任务在隔离 AI 工作台内执行"]
        risk = "medium"
    plan_id = "plan" + secrets.token_hex(5)
    now = time.time()
    plan = {"plan_id": plan_id, "goal": goal, "source": source, "ir": ir,
            "steps": steps, "effects": effects, "risk": risk, "created": now}
    with AI_PLAN_LOCK:
        _ai_plan_cleanup_locked(now)
        AI_PLANS[plan_id] = plan
        _ai_plan_cleanup_locked(now)
    pub = _ai_plan_public(plan)
    return {"ok": True, "mode": "plan", "plan": pub, "plan_id": plan_id, "goal": goal,
            "source": source, "steps": pub["steps"], "steps_count": pub["steps_count"],
            "write_count": pub["write_count"], "risk": risk, "effects": effects,
            "reply": "已生成执行计划，确认后才会开始操作；计划预览不会改动桌面或文件。"}


def _ai_operate_worker(jid, goal):
    global AI_OPERATE_PROC
    cmd = _ai_agent_command()
    if not cmd:
        err = "未找到 plox_agent.py 桌面代理"
        _ai_operate_update(jid, status="error", stage="代理缺失", error=err)
        try:
            if plox_ai is not None:
                snap = plox_ai.task_end(status="error", summary="", error=err)
                _ws_push_cmd("ai_task_end", task=snap, ws=ai_ws_index())
        except Exception:
            pass
        return
    cfg = _ai_cfg_load()
    tool_fmt = os.environ.get("PLOXOS_AGENT_TOOL_FORMAT", "auto")
    if cfg.get("backend") == "api":
        url = _ai_api_chat_url(cfg)
        if not url or not cfg.get("api_model"):
            err = "操作模式使用 API 后端前，请先配置 Base URL 和模型名"
            _ai_operate_update(jid, status="error", stage="API 配置缺失", error=err)
            try:
                if plox_ai is not None:
                    snap = plox_ai.task_end(status="error", summary="", error=err)
                    _ws_push_cmd("ai_task_end", task=snap, ws=ai_ws_index())
            except Exception:
                pass
            return
        model = cfg["api_model"]
        api_key = str(cfg.get("api_key") or "")
    else:
        # v4.58：规则编译器命中时确定性五阶段流程不需要本地大模型，直接启动代理，
        # 避免低内存/无硬件加速环境里先等模型权重加载超时，也避免白占用模型资源。
        rule_fast = False
        try:
            import plox_ir as _plox_ir
            _r_ir = _plox_ir.nl_to_ir_rules(goal) if _plox_ir is not None else None
            if _r_ir:
                _ok_ir, _ = _plox_ir.validate_ir(_r_ir)
                rule_fast = bool(_ok_ir)
        except Exception:
            rule_fast = False
        if rule_fast:
            _ai_operate_update(jid, stage="规则命中，直接执行")
        else:
            _ai_operate_update(jid, stage="加载本地模型")
            ok, err = ai_start(wait=240)
            if not ok:
                _ai_operate_update(jid, status="error", stage="模型启动失败", error=err)
                try:
                    if plox_ai is not None:
                        snap = plox_ai.task_end(status="error", summary="", error=err)
                        _ws_push_cmd("ai_task_end", task=snap, ws=ai_ws_index())
                except Exception:
                    pass
                return
        url = f"http://127.0.0.1:{AI_PORT}/v1/chat/completions"
        model = "ploxos-local"
        api_key = ""
        if os.environ.get("PLOXOS_AGENT_TOOL_FORMAT") is None:
            if rule_fast:
                tool_fmt = "json"
            else:
                low = (AI_MODEL_FILE + " " + AI_MODEL_PATH).lower()
                tool_fmt = "json" if any(tag in low for tag in ("qwen3.5", "qwen3_5", "sft", "ploxos-agent", "ploxai")) else "auto"
    env = dict(os.environ)
    env["PLOXOS_URL"] = f"http://127.0.0.1:{BIND[1]}"
    env["PLOXOS_LLM_URL"] = url
    env["PLOXOS_LLM_MODEL"] = model
    if api_key:
        env["PLOXOS_LLM_API_KEY"] = api_key
    else:
        env.pop("PLOXOS_LLM_API_KEY", None)
    ir_mode = os.environ.get("PLOXOS_AGENT_IR_MODE", "auto") or "auto"
    traj_store = os.environ.get("PLOXOS_TRAJ_STORE", "").strip() or os.path.expanduser("~/.local/share/ploxos/ai/trajectories.jsonl")
    env["PLOXOS_TRAJ_STORE"] = traj_store
    args = cmd + ["--goal", goal, "--server", f"http://127.0.0.1:{BIND[1]}",
                  "--llm-url", url, "--model", model, "--max-steps", "0",
                  "--max-tokens", "1536", "--context", str(AI_CTX),
                  "--tool-format", tool_fmt, "--timeout", "600",
                  "--rag", "--ir-mode", ir_mode,
                  "--traj-store", traj_store,
                  "--think-mode", os.environ.get("PLOXOS_AGENT_THINK_MODE", "auto")]
    _ai_operate_update(jid, stage="规划并执行")
    try:
        proc = subprocess.Popen(args, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, start_new_session=True)
        AI_OPERATE_PROC = proc
    except Exception as e:
        err = "启动桌面代理失败：" + str(e)[:160]
        _ai_operate_update(jid, status="error", stage="启动失败", error=err)
        try:
            if plox_ai is not None:
                snap = plox_ai.task_end(status="error", summary="", error=err)
                _ws_push_cmd("ai_task_end", task=snap, ws=ai_ws_index())
        except Exception:
            pass
        return
    # v4.54：默认不设总时长/步骤上限（PLOXOS_AI_OPERATE_TIMEOUT 可设秒数启用），由代理自身检测卡死
    try:
        operate_timeout = float(os.environ.get("PLOXOS_AI_OPERATE_TIMEOUT", "0") or 0)
    except Exception:
        operate_timeout = 0.0
    deadline = (time.time() + operate_timeout) if operate_timeout > 0 else None
    last_stage_tick = 0
    while proc.poll() is None:
        if deadline is not None and time.time() > deadline:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            except Exception:
                pass
            try:
                proc.wait(timeout=5)
            except Exception:
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                except Exception:
                    pass
            break
        cancel_req = False
        with AI_OPERATE_LOCK:
            _cj = AI_OPERATE_JOBS.get(jid)
            cancel_req = bool(_cj and _cj.get("cancel_requested"))
        if cancel_req:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            except Exception:
                try:
                    proc.terminate()
                except Exception:
                    pass
            try:
                proc.wait(timeout=2)
            except Exception:
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
            break
        now = time.time()
        if now - last_stage_tick > 0.8:
            last_stage_tick = now
            try:
                if plox_ai is not None:
                    snap = plox_ai.task_snapshot()
                    steps = len(snap.get("steps") or [])
                    _ai_operate_update(jid, stage=f"执行中 · {steps} 步" if steps else "规划并执行")
            except Exception:
                pass
        time.sleep(0.25)
    out, errout = "", ""
    try:
        out, errout = proc.communicate(timeout=5)
    except Exception:
        pass
    rc = proc.returncode
    AI_OPERATE_PROC = None
    with AI_OPERATE_LOCK:
        _cj = AI_OPERATE_JOBS.get(jid)
        was_cancelled = bool(_cj and _cj.get("cancel_requested"))
    if was_cancelled:
        if plox_ai is not None:
            try:
                if plox_ai.task_active():
                    snap = plox_ai.task_end(status="cancelled", summary="任务已取消", error="")
                    _ws_push_cmd("ai_task_end", task=snap, ws=ai_ws_index())
            except Exception:
                pass
        with AI_OPERATE_LOCK:
            _cj = AI_OPERATE_JOBS.get(jid)
            if _cj:
                _cj.update({"status": "cancelled", "stage": "已取消", "summary": "任务已取消",
                            "error": "", "updated": time.time()})
        return
    task = {}
    try:
        if plox_ai is not None:
            task = plox_ai.task_snapshot()
            if task.get("status") == "active":
                summary = "桌面代理异常退出（rc=%s）" % rc
                snap = plox_ai.task_end(status="error", summary="", error=summary)
                _ws_push_cmd("ai_task_end", task=snap, ws=ai_ws_index())
                task = snap
    except Exception:
        pass
    ok = rc == 0 and task.get("status") == "done"
    summary = str(task.get("summary") or "").strip()
    if not summary:
        try:
            data = json.loads((out or "").strip().splitlines()[-1]) if (out or "").strip() else {}
            summary = str(data.get("summary") or "")
        except Exception:
            pass
    if not summary:
        summary = "任务完成" if ok else "任务未完成"
    err_text = ""
    if not ok:
        err_text = str(task.get("error") or "").strip()
        if not err_text:
            blob = (errout or out or "").strip()
            err_text = blob.splitlines()[-1] if blob else "代理执行失败"
    _ai_operate_update(jid, status="done" if ok else "error", stage="已完成" if ok else "未完成",
                       summary=summary[:300], error=str(err_text)[:300] if not ok else "")


def ai_operate_start(data):
    data = data if isinstance(data, dict) else {}
    if data.get("plan_only") or data.get("preview"):
        return ai_plan_create(data)
    plan_id = str(data.get("plan_id") or "").strip()[:64]
    plan = None
    if plan_id:
        with AI_PLAN_LOCK:
            _ai_plan_cleanup_locked()
            plan = AI_PLANS.get(plan_id)
            if plan is not None:
                if time.time() - float(plan.get("created") or 0) > AI_PLAN_TTL:
                    plan = None
                AI_PLANS.pop(plan_id, None)
        if plan is None:
            return {"ok": False, "error": "执行计划不存在、已确认或已过期，请重新预览计划"}
    goal = str(data.get("goal") or data.get("message") or (plan or {}).get("goal") or "").strip()[:240]
    if not goal:
        return {"ok": False, "error": "请输入要 AI 操作电脑完成的任务"}
    if plox_ai is None:
        return {"ok": False, "error": "AI 操作层模块未加载"}
    ws = workspace_info()
    ai_idx = ws.get("ai_index", -1)
    if ai_idx < 0:
        return {"ok": False, "error": "AI 工作台未配置"}
    if plox_ai.task_active():
        return {"ok": False, "error": "当前已有 AI 操作任务进行中，请先在 AI 工作台结束后再试"}
    # v4.58：支持来源标记（如 history 表示从任务历史一键重跑）
    source = str(data.get("source") or "ai_chat").strip().lower()[:20] or "ai_chat"
    if plan is not None:
        source = "plan"
        goal = plan.get("goal") or goal
    task = plox_ai.task_start(goal, source=source, workspace=ai_idx)
    _ws_push_cmd("ai_task_start", task=task, ws=ai_idx)
    jid = "op" + secrets.token_hex(5)
    now = time.time()
    with AI_OPERATE_LOCK:
        AI_OPERATE_JOBS[jid] = {"id": jid, "status": "running", "goal": goal, "stage": "准备中",
                                "started": now, "updated": now, "summary": "", "error": ""}
        if len(AI_OPERATE_JOBS) > 20:
            for old in sorted(AI_OPERATE_JOBS.values(), key=lambda j: j.get("started", 0))[:8]:
                if old.get("status") != "running":
                    AI_OPERATE_JOBS.pop(old.get("id"), None)
    threading.Thread(target=_ai_operate_worker, args=(jid, goal), daemon=True,
                     name="ai-operate").start()
    return {"ok": True, "mode": "operate", "job": _ai_operate_job_public(AI_OPERATE_JOBS[jid]),
            "task": task, "workspace": ws, "switched": False,
            "reply": "已创建 AI 操作任务，将在隔离的 AI 工作台中执行；不会操作你当前的工作桌面。",
            "hint": "可在主桌面 AI 窗口和灵动岛查看进度与当前步骤；切到「AI 工作台」可查看任务窗口，任务结束后自动释放。"}


def ai_operate_cancel(data=None):
    """v4.63：取消进行中的 AI 操作任务（结束代理进程、标记 cancelled 并写历史）。"""
    data = data if isinstance(data, dict) else {}
    jid = str(data.get("job") or data.get("job_id") or "").strip()[:64]
    job = None
    with AI_OPERATE_LOCK:
        if jid:
            job = AI_OPERATE_JOBS.get(jid)
        else:
            running = [j for j in AI_OPERATE_JOBS.values() if j.get("status") == "running"]
            if running:
                job = max(running, key=lambda j: j.get("started", 0))
        if job and job.get("status") == "running":
            job["cancel_requested"] = True
            job["stage"] = "正在取消"
            job["updated"] = time.time()
    task_active = False
    if plox_ai is not None:
        try:
            task_active = bool(plox_ai.task_active())
        except Exception:
            task_active = False
    if job is None and not task_active:
        return {"ok": False, "error": "当前没有进行中的 AI 任务"}
    proc = AI_OPERATE_PROC
    killed = False
    if proc is not None and proc.poll() is None:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            killed = True
        except Exception:
            try:
                proc.terminate()
                killed = True
            except Exception:
                pass
        try:
            proc.wait(timeout=1.5)
        except Exception:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
    snap = None
    if plox_ai is not None:
        try:
            if plox_ai.task_active():
                snap = plox_ai.task_end(status="cancelled", summary="任务已取消", error="")
                _ws_push_cmd("ai_task_end", task=snap, ws=ai_ws_index())
            else:
                snap = plox_ai.task_snapshot()
        except Exception:
            snap = None
    updated_job = None
    if job is not None:
        with AI_OPERATE_LOCK:
            j = AI_OPERATE_JOBS.get(job.get("id"))
            if j:
                j["status"] = "cancelled"
                j["stage"] = "已取消"
                j["summary"] = "任务已取消"
                j["error"] = ""
                j["updated"] = time.time()
                j["cancel_requested"] = True
                updated_job = dict(j)
    if updated_job is None and snap is not None and snap.get("status") != "cancelled":
        return {"ok": False, "error": "当前没有进行中的 AI 任务"}
    return {"ok": True, "cancelled": True, "killed": killed,
            "job": _ai_operate_job_public(updated_job) if updated_job else None,
            "task": snap, "reply": "任务已取消，不会继续执行。"}


AI_DISABLED = os.environ.get("PLOXOS_AI_DISABLED") == "1"
AI_LOCK = threading.Lock()
AI_PROC = None
AI_ERROR = ""
AI_LAST_START = 0.0
AI_LOADING = False
AI_LOAD_START = 0.0
AI_LOAD_STAGE = ""
AI_LOAD_PROGRESS = 0
_AI_HEALTH_CACHE = {"at": -1.0, "ready": False}
_AI_HEALTH_LOCK = threading.Lock()
_BROWSER_AI_CACHE = {}
_BROWSER_AI_CACHE_LOCK = threading.Lock()
_BROWSER_AI_CACHE_TTL = 1800
_BROWSER_AI_CACHE_MAX = 24
BROWSER_AI_READ_TIMEOUT = 1800
BROWSER_AI_TOTAL_TIMEOUT = 1800
_BROWSER_AI_PROGRESS_LOCK = threading.Lock()
_BROWSER_AI_PROGRESS = {
    "job_id": "", "phase": "idle", "started": 0.0, "updated": 0.0,
    "elapsed": 0, "chars": 0, "partial": "", "message": "",
    "model": AI_MODEL_LABEL, "error": "",
}


def browser_ai_progress(job_id=""):
    with _BROWSER_AI_PROGRESS_LOCK:
        p = dict(_BROWSER_AI_PROGRESS)
    if job_id and p.get("job_id") != job_id:
        return {"ok": True, "active": False, "phase": "idle", "elapsed": 0}
    started = float(p.get("started") or 0.0)
    if started and p.get("phase") not in ("done", "error", "idle"):
        p["elapsed"] = max(0, int(time.time() - started))
    p["active"] = p.get("phase") not in ("done", "error", "idle")
    p["ok"] = True
    return p


# ---- v4.58：通用联网搜索 / 网页读取接口（AI 对话与内置应用共用） ----
GENERAL_SEARCH_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
                     "Chrome/120.0.0.0 Safari/537.36 ploxOS-Browser/4.67")
_WEB_SEARCH_CACHE = {}
_WEB_SEARCH_LOCK = threading.Lock()


def _web_clean_text(text, limit=320):
    import html as _html
    t = re.sub(r"<[^>]+>", " ", str(text or ""))
    t = _html.unescape(t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:limit] if limit else t


def _web_url_is_public(url):
    """只允许访问公网 http/https 地址，阻止本地回环/内网 SSRF。"""
    try:
        u = urllib.parse.urlparse(str(url or "").strip())
        if u.scheme not in ("http", "https") or not u.hostname:
            return False
        host = u.hostname.lower()
        if host == "localhost" or host.endswith(".local") or host.endswith(".internal"):
            return False
        port = u.port or (443 if u.scheme == "https" else 80)
        for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM):
            ip = ipaddress.ip_address(info[4][0])
            if (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
                    or ip.is_multicast or ip.is_unspecified):
                return False
        return True
    except Exception:
        return False


def _web_get(url, timeout=10, max_bytes=1200000):
    req = urllib.request.Request(url, headers={
        "User-Agent": GENERAL_SEARCH_UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        final_url = r.geturl()
        ctype = r.headers.get("content-type", "") or ""
        raw = r.read(max_bytes)
    return final_url, ctype, raw


def _web_bing_rss(query, mkt="zh-CN", max_results=5, timeout=10):
    q = str(query or "").strip()[:160]
    params = urllib.parse.urlencode({"q": q, "format": "rss", "mkt": mkt,
                                     "setlang": mkt.split("-")[0]})
    url = "https://www.bing.com/search?" + params
    try:
        _final, _ctype, raw = _web_get(url, timeout=timeout, max_bytes=800000)
        root = ET.fromstring(raw)
    except Exception as e:
        return [], str(e)[:120]
    out = []
    for it in root.iter("item"):
        title = _web_clean_text(it.findtext("title") or "", 120)
        link = str(it.findtext("link") or "").strip()
        snippet = _web_clean_text(it.findtext("description") or "", 220)
        try:
            host = (urllib.parse.urlparse(link).hostname or "").lstrip("www.") if link else ""
        except Exception:
            host = ""
        if title and re.match(r"^https?://", link, re.I):
            out.append({"title": title, "url": link, "snippet": snippet, "site": host})
        if len(out) >= max_results:
            break
    return out, ""


def web_search_query(query, limit=5):
    """通用网页搜索：必应 RSS（中文优先、英文兜底），返回结构化结果，带 2 分钟缓存。"""
    q = re.sub(r"\s+", " ", str(query or "")).strip()[:160]
    if not q:
        return {"ok": False, "error": "需要搜索关键词 query"}
    try:
        limit = max(1, min(8, int(limit or 5)))
    except Exception:
        limit = 5
    ck = (q.lower(), limit)
    now = time.time()
    with _WEB_SEARCH_LOCK:
        hit = _WEB_SEARCH_CACHE.get(ck)
        if hit and now - hit[0] < 120:
            return dict(hit[1], cached=True)
    results, err = _web_bing_rss(q, "zh-CN", limit)
    if len(results) < 2:
        extra, err2 = _web_bing_rss(q, "en-US", limit)
        seen = {r["url"] for r in results}
        for r in extra:
            if r["url"] not in seen:
                results.append(r)
                seen.add(r["url"])
        err = err or err2
    results = results[:limit]
    out = {
        "ok": bool(results) or not err,
        "query": q, "provider": "bing-rss", "count": len(results),
        "results": results, "fetched_at": int(now), "cached": False,
    }
    if not results:
        out["error"] = ("联网搜索失败：" + err) if err else "联网搜索没有找到相关结果"
    with _WEB_SEARCH_LOCK:
        if len(_WEB_SEARCH_CACHE) > 80:
            _WEB_SEARCH_CACHE.clear()
        _WEB_SEARCH_CACHE[ck] = (now, dict(out))
    return out


class _WebPageText(HTMLParser):
    _SKIP = {"script", "style", "noscript", "svg", "template", "nav", "footer", "aside", "form", "button", "select"}
    _BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "article", "section", "main", "tr", "td", "br"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip = 0
        self.in_title = False
        self.title_parts = []

    def handle_starttag(self, tag, attrs):
        tag = (tag or "").lower()
        if tag == "title":
            self.in_title = True
        elif tag in self._SKIP:
            self.skip += 1
        elif tag in self._BLOCK and not self.skip:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        tag = (tag or "").lower()
        if tag == "title":
            self.in_title = False
        elif tag in self._SKIP and self.skip:
            self.skip -= 1
        elif tag in self._BLOCK and not self.skip:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        elif not self.skip:
            self.parts.append(data)

    def text(self):
        lines = [re.sub(r"[ \t\r\f\v]+", " ", x).strip() for x in "".join(self.parts).split("\n")]
        return "\n".join(x for x in lines if x)


def web_fetch_page(url, max_chars=3000):
    """读取公网 http/https 网页并提取标题与正文（去除脚本/样式，限制长度）。"""
    u = str(url or "").strip()[:1000]
    if not re.match(r"^https?://", u, re.I):
        return {"ok": False, "error": "仅支持 http:// 或 https:// 开头的网页链接"}
    if not _web_url_is_public(u):
        return {"ok": False, "error": "出于安全考虑，仅允许读取公网网页（禁止本机与内网地址）"}
    try:
        try:
            max_chars = max(200, min(12000, int(max_chars or 3000)))
        except Exception:
            max_chars = 3000
        final_url, ctype, raw = _web_get(u, timeout=12, max_bytes=1500000)
        if final_url and final_url != u and not _web_url_is_public(final_url):
            return {"ok": False, "error": "网页跳转到了非公网地址，已阻止读取"}
        charset = ""
        m = re.search(r"charset=([\w\-]+)", ctype, re.I)
        if m:
            charset = m.group(1)
        if not charset:
            m = re.search(br"<meta[^>]+charset=[\"']?([\w\-]+)", raw[:4096], re.I)
            if m:
                charset = m.group(1).decode("ascii", "replace")
        try:
            html_text = raw.decode(charset or "utf-8", errors="replace")
        except Exception:
            html_text = raw.decode("utf-8", errors="replace")
        parser = _WebPageText()
        try:
            parser.feed(html_text)
            parser.close()
        except Exception:
            pass
        title = _web_clean_text("".join(parser.title_parts), 160)
        text = parser.text()[:max_chars]
        if not text:
            text = _web_clean_text(html_text, max_chars)
        if not text:
            return {"ok": False, "error": "网页没有可读正文", "url": final_url, "title": title}
        return {"ok": True, "url": final_url, "title": title, "text": text,
                "chars": len(text), "fetched_at": int(time.time())}
    except Exception as e:
        return {"ok": False, "error": "读取网页失败：" + str(e)[:160]}


def _ai_clean_search_query(text):
    """把口语化提问整理成搜索关键词：去掉“搜索一下/帮我查/是多少？”等提问壳。"""
    q = re.sub(r"\s+", " ", str(text or "")).strip()
    lead = (r"^(?:(?:请|麻烦|帮我|帮忙|可以|能否|能不能|我想|想)?\s*"
            r"(?:联网搜索一下|联网搜索|联网查一下|联网查|搜索一下|搜一下|搜下|查一下|查一查|查询一下|查询|搜索|"
            r"百度一下|必应一下|上网搜一下|上网搜|查查|请问|告诉我|我想知道|想知道)\s*[：:,，]?\s*)+")
    for _ in range(3):
        nq = re.sub(lead, "", q)
        if nq == q:
            break
        q = nq
    q = re.sub(r"(?:是多少啊?|是什么|是哪一年|是哪天|多少钱|怎么样|如何|吗|呢|啊|呀|吧)?[？?！!。.\s]*$", "", q)
    q = q.strip(" 的了：:，,")
    if re.search(r"天气|气温|温度", q):
        q = re.sub(r"^(?:今天|今日|现在|目前|当前|最近|近期)\s*", "", q).strip()
    return (q or re.sub(r"\s+", " ", str(text or "")).strip())[:120]


def _ai_search_excerpt(query, results, max_chars=520):
    """读取第一条搜索结果的正文并抽取与问题相关的几行，补充搜索摘要，减少小模型臆测。"""
    if not results:
        return ""
    url = str((results[0] or {}).get("url") or "").strip()
    if not url:
        return ""
    fr = web_fetch_page(url, 4000)
    if not fr.get("ok"):
        return ""
    lines = [re.sub(r"\s+", " ", x).strip() for x in (fr.get("text") or "").split("\n")]
    lines = [x for x in lines if 8 <= len(x) <= 220]
    stop = {"最新", "版本", "多少", "是什么", "怎么", "什么", "查询", "一下"}
    toks = [w.lower() for w in re.findall(r"[A-Za-z0-9._+-]{2,}", query) if w.lower() not in stop][:6]
    keys = ("最新", "版本", "发布", "时间", "价格", "天气", "温度", "下载", "官网", "release", "download", "latest")
    scored = []
    for i, line in enumerate(lines[:110]):
        low = line.lower()
        score = 0
        if re.search(r"\d+\.\d+(?:\.\d+)?|\d{4}[-年/]\d{1,2}", line):
            score += 2
        if any(t in low for t in toks):
            score += 3
        if any(k in line for k in keys):
            score += 2
        if i < 22:
            score += 1
        if score >= 3:
            scored.append((score, -i, line))
    picked = []
    for _sc, _neg, line in sorted(scored, reverse=True):
        if line in picked:
            continue
        picked.append(line)
        if len(picked) >= 4:
            break
    if not picked:
        picked = lines[:3]
    excerpt = " | ".join(picked)[:max_chars]
    return ("来源 " + url + "：" + excerpt) if excerpt else ""


def _ai_should_search(text):
    """自动联网触发：时效性问题、明确搜索请求或事实查证类问题；普通寒暄/讲解不联网。"""
    s = str(text or "").strip()
    if len(s) > 600:
        # 长段落只在明确要求搜索时联网，避免把整段文章当搜索词
        return bool(re.search(r"搜索|搜一下|查一下|联网|最新|新闻|官网", s))
    return bool(re.search(
        r"搜索|搜一下|搜下|查一下|查一查|查询|联网|百度|必应|最新|今天|今日|现在|目前|近期|最近|新闻|天气|气温|"
        r"股价|汇率|价格|多少钱|比分|赛程|比赛结果|发布日期|发布时间|版本|官网|排名|榜单|在哪|哪里|是谁|谁是|"
        r"是什么|定义|百科|实时|202[4-9]年", s))


def _ai_search_context_block(query, results):
    lines = ["【联网搜索结果】以下是刚刚通过联网搜索获得的实时网页资料（按相关性排序）。请优先依据这些资料回答用户问题；"
             "在相关事实后用 [1]、[2] 这样的编号标注来源；如果资料不足以回答，请如实说明，不要编造来源、数字或网址。"]
    for i, r in enumerate(results[:4], 1):
        title = _web_clean_text(r.get("title") or "", 70)
        link = str(r.get("url") or "")[:220]
        snip = _web_clean_text(r.get("snippet") or "", 150)
        lines.append("[%d] %s\n链接：%s\n摘要：%s" % (i, title, link, snip))
    return "\n".join(lines)


BROWSER_LAST_SEARCH_FILE = "/tmp/ploxos-browser-last-search.json"
_BROWSER_COOKIE_JAR = None


def _browser_strip_html(text):
    import html as _html
    t = re.sub(r"<[^>]+>", "", str(text or ""))
    t = _html.unescape(t)
    return re.sub(r"\s+", " ", t).strip()


def browser_web_search(query, limit=5):
    """轻量 B 站视频搜索（服务端请求公开搜索接口，返回标题、简介、作者、BV 号与链接）。"""
    q = str(query or "").strip()[:120]
    if not q:
        return {"ok": False, "error": "需要搜索关键词 query"}
    try:
        limit = max(1, min(10, int(limit or 5)))
    except Exception:
        limit = 5
    url = ("https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword="
           + urllib.request.quote(q))
    # 注意：B 站搜索接口对附加自定义 UA 后缀 / 多余请求头会返回 412；需要标准 Chrome UA + Referer，
    # 并带上首页下发的 buvid3 等 Cookie，失败时短暂重试。
    global _BROWSER_COOKIE_JAR
    try:
        import http.cookiejar as _cj
        if _BROWSER_COOKIE_JAR is None:
            _BROWSER_COOKIE_JAR = _cj.CookieJar()
        jar = _BROWSER_COOKIE_JAR
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        ua = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/120.0.0.0 Safari/537.36")
        if not any(c.name == "buvid3" for c in jar):
            try:
                hreq = urllib.request.Request("https://www.bilibili.com/", headers={"User-Agent": ua})
                with opener.open(hreq, timeout=10) as hr:
                    hr.read(2048)
            except Exception:
                pass
        data = {}
        last_err = None
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": ua, "Referer": "https://www.bilibili.com/"})
                with opener.open(req, timeout=12) as r:
                    raw = r.read(2 * 1024 * 1024).decode("utf-8", "replace")
                data = json.loads(raw or "{}")
                if isinstance(data, dict) and int(data.get("code", -1)) == 0:
                    break
                last_err = "B站搜索接口返回错误：%s" % str(data.get("message") or data.get("code"))[:120]
            except Exception as e:
                last_err = "B站搜索请求失败：" + str(e)[:160]
            time.sleep(0.7 + attempt * 0.6)
        if not isinstance(data, dict) or int(data.get("code", -1)) != 0:
            return {"ok": False, "error": last_err or "B站搜索请求失败"}
        items = ((data.get("data") or {}).get("result") or [])
    except Exception as e:
        return {"ok": False, "error": "B站搜索请求失败：" + str(e)[:160]}
    results = []
    for it in items[:limit]:
        if not isinstance(it, dict):
            continue
        bvid = str(it.get("bvid") or "").strip()
        dur = str(it.get("duration") or "").strip()
        results.append({
            "title": _browser_strip_html(it.get("title"))[:120],
            "description": _browser_strip_html(it.get("description"))[:240],
            "author": _browser_strip_html(it.get("author"))[:40],
            "bvid": bvid,
            "url": ("https://www.bilibili.com/video/" + bvid) if bvid else "",
            "duration": dur,
            "play": int(it.get("play") or 0) if isinstance(it.get("play"), (int, float)) else 0,
        })
    out = {"ok": True, "site": "bilibili", "query": q, "count": len(results), "results": results,
           "fetched_at": int(time.time())}
    try:
        with open(BROWSER_LAST_SEARCH_FILE, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False)
    except Exception:
        pass
    return out


def _browser_ai_progress_set(job_id, phase=None, **kw):
    with _BROWSER_AI_PROGRESS_LOCK:
        now = time.time()
        if _BROWSER_AI_PROGRESS.get("job_id") != job_id or phase == "preparing":
            _BROWSER_AI_PROGRESS.update({
                "job_id": job_id, "phase": "preparing", "started": now,
                "updated": now, "elapsed": 0, "chars": 0, "partial": "",
                "message": "", "error": "",
            })
        if phase:
            _BROWSER_AI_PROGRESS["phase"] = phase
        if kw.get("error") is not None:
            _BROWSER_AI_PROGRESS["error"] = str(kw.get("error") or "")[:200]
        for k in ("message", "partial", "chars"):
            if k in kw:
                _BROWSER_AI_PROGRESS[k] = kw[k]
        started = float(_BROWSER_AI_PROGRESS.get("started") or now)
        _BROWSER_AI_PROGRESS["updated"] = now
        _BROWSER_AI_PROGRESS["elapsed"] = max(0, int(now - started))


def _cpu_flags():
    try:
        with open("/proc/cpuinfo", "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if line.startswith("flags"):
                    return set(line.split(":", 1)[1].split())
    except Exception:
        pass
    return set()


def ai_runtime_name():
    """优先 AVX2，老 CPU 自动退回 SSE2 构建。"""
    flags = _cpu_flags()
    avx2 = os.path.join(AI_DIR, "runtime", "avx2", "llama-server")
    base = os.path.join(AI_DIR, "runtime", "base", "llama-server")
    if "avx2" in flags and os.path.isfile(avx2):
        return "avx2"
    if os.path.isfile(base):
        return "base"
    return "legacy"


AI_RUNTIME = ai_runtime_name()
if AI_RUNTIME == "legacy":
    AI_RUNTIME_DIR = AI_DIR
    AI_SERVER = os.path.join(AI_DIR, "llama-server")
else:
    AI_RUNTIME_DIR = os.path.join(AI_DIR, "runtime", AI_RUNTIME)
    AI_SERVER = os.path.join(AI_RUNTIME_DIR, "llama-server")


def ai_threads():
    """默认每两个逻辑核一个线程，最多 2 个；避免 AI 把整个桌面 CPU 抢满。"""
    env = os.environ.get("PLOXOS_AI_THREADS")
    if env:
        try:
            return max(1, min(16, int(env)))
        except Exception:
            pass
    cpus = os.cpu_count() or 2
    # 至少给 AI 分配到可用核心数（上限 2）：双核虚拟机/老机器也能用满两线程，
    # 网页总结在慢速环境（如 TCG 虚拟机）下不会因为只用单线程而超时。
    return max(1, min(2, cpus))

AI_SYSTEM_PROMPT = (
    "你是 ploxOS（基于 Debian 12 的本地 Linux 桌面系统）的内置本地 AI 助手，模型运行在用户自己的电脑上，并可按需联网搜索。"
    "你不是阿里云、通义千问或任何在线服务的客服；不要这样介绍自己。"
    "当用户问你是谁时，回答：我是 ploxOS 的本地系统助手，模型在本机运行，可以解释系统功能、文件操作和终端命令，也能按需联网搜索。"
    "请用简洁、准确、友好的中文回答。已知系统功能：左下角最左按钮打开工作桌面面板（最多 12 个桌面，3×4 排版，可添加、命名、重命名、删除、排序）；"
    "底部任务栏可固定和切换应用，并有应用重启按钮；点击右下角时间会弹出时钟和系统通知面板，全系统使用 24 小时制；顶部灵动岛显示当前应用与音乐；"
    "AI 工作台有提问模式（对话）和操作模式（让 AI 操作独立的精简桌面），支持本地模型库和 OpenAI 兼容 API；"
    "内置应用中心、应用市场、文件管理器、浏览器、编辑器、终端、计算器、保密箱、文件互传、图片/PPT/音乐/视频查看器、Wine 兼容层和磁盘安装器；"
    "设置里可管理默认应用、网络、外观壁纸和色系。"
    "当系统消息中提供了【联网搜索结果】或【网页正文摘录】时，优先依据它们回答，并用 [1][2] 等编号标注来源；只陈述结果或摘录里明确出现的信息，没有的日期、版本、数字不要补充或推测，找不到就直说没找到，不要编造来源或网址；只有【实时天气】时直接用它回答。"
    "不要声称已经执行了你没有执行的操作；涉及删除、格式化、安装系统或修改权限时，先提醒用户确认。"
)


def ai_system_prompt():
    m = mem_info()
    d = disk_info()
    return (AI_SYSTEM_PROMPT +
            f" 当前状态：主机 {socket.gethostname()}，内核 {kernel_version()}，"
            f"内存已用 {m.get('pct', 0)}%，根分区已用 {d.get('pct', 0)}%，"
            f"当前为{'Live 介质' if is_live_medium() else '已安装系统'}。")


def ai_health(timeout=1.0):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{AI_PORT}/health", timeout=timeout) as r:
            return 200 <= r.status < 300
    except Exception:
        return False


def _ai_ready_cached(ttl=0.35):
    """短缓存健康状态，避免前端状态轮询反复打开 loopback 连接。"""
    now = time.time()
    with _AI_HEALTH_LOCK:
        if now - _AI_HEALTH_CACHE["at"] <= ttl:
            return _AI_HEALTH_CACHE["ready"]
    ready = ai_health(timeout=0.35)
    with _AI_HEALTH_LOCK:
        _AI_HEALTH_CACHE["at"] = now
        _AI_HEALTH_CACHE["ready"] = ready
    return ready


def ai_status():
    info = ai_active_model_info()
    cfg = _ai_cfg_load()
    installed = bool(info["exists"]) and os.path.isfile(AI_SERVER)
    size = int(info.get("size") or 0)
    proc = AI_PROC
    running = bool(proc and proc.poll() is None)
    ready = _ai_ready_cached(0.35)
    loading = bool(AI_LOADING and not ready)
    elapsed = int(max(0, time.time() - AI_LOAD_START)) if AI_LOAD_START else 0
    progress = AI_LOAD_PROGRESS
    stage = AI_LOAD_STAGE
    if ready:
        progress, stage, elapsed = 100, "本地模型已就绪", elapsed
    elif loading:
        # 日志能拿到更细的阶段；拿不到就按时间平滑推进，避免进度条看起来死了。
        try:
            with open(AI_LOG, "r", encoding="utf-8", errors="replace") as f:
                tail = f.read()[-4000:].lower()
            if "loading model" in tail or "load_tensors" in tail:
                stage = "加载模型权重"
                progress = max(progress, 35)
            elif "listening" in tail or "server is listening" in tail:
                stage = "启动完成，等待响应"
                progress = max(progress, 92)
        except Exception:
            pass
        progress = max(progress, min(88, 8 + elapsed * 2))
        if not stage:
            stage = "启动本地模型"
    else:
        elapsed = 0
        if not ready and not AI_ERROR:
            stage = "待加载"
    return {
        "ok": True,
        "installed": installed,
        "ready": ready,
        "running": running,
        "loading": loading,
        "load_progress": int(max(0, min(100, progress))),
        "load_stage": stage,
        "load_elapsed": elapsed,
        "model": info["name"],
        "model_id": info["id"],
        "model_file": info["id"],
        "model_source": info["source"],
        "model_size": size,
        "mode": cfg.get("mode", "chat"),
        "ai_backend": cfg.get("backend", "local"),
        "api_model": cfg.get("api_model", ""),
        "api_key_set": bool(cfg.get("api_key")),
        "backend": "llama.cpp / CPU" + (" (AVX2)" if AI_RUNTIME == "avx2" else ""),
        "runtime": AI_RUNTIME,
        "threads": ai_threads(),
        "port": AI_PORT,
        "models_dir": AI_MODELS_DIR,
        "error": "安全模式已禁用本地 AI" if AI_DISABLED else AI_ERROR,
        "disabled": AI_DISABLED,
        "mem_limit_mb": 0,  # 不限制虚拟地址空间；由 guard 按 MemAvailable 回收
        "mem_guard": "ploxos-guard",
    }


def ai_stop_local():
    """停止当前本地 llama-server 并清空加载状态（供切换/删除模型使用）。"""
    global AI_PROC, AI_RUN_MODEL_PATH, AI_LOADING, AI_LOAD_PROGRESS, AI_LOAD_STAGE, AI_ERROR
    p = AI_PROC
    AI_PROC = None
    if p and p.poll() is None:
        try:
            os.killpg(os.getpgid(p.pid), signal.SIGTERM)
        except Exception:
            try:
                p.terminate()
            except Exception:
                pass
        try:
            p.wait(timeout=4)
        except Exception:
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGKILL)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
    # 清理未登记到 AI_PROC 的遗留 llama-server（只匹配当前 AI_PORT）。
    try:
        if shutil.which("pkill"):
            subprocess.run(["pkill", "-f", f"[l]lama-server.*--port {AI_PORT}"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
    except Exception:
        pass
    AI_RUN_MODEL_PATH = ""
    AI_LOADING = False
    AI_LOAD_PROGRESS = 0
    AI_LOAD_STAGE = "待加载"
    AI_ERROR = ""
    with _AI_HEALTH_LOCK:
        _AI_HEALTH_CACHE["at"] = -1.0
        _AI_HEALTH_CACHE["ready"] = False
    return True


def _ai_preexec():
    """让内核在内存紧张时优先回收 AI，而不是冻结桌面。

    v4.14 修复：不再对 llama.cpp 设置 RLIMIT_AS。它即使只占约 500MB 常驻，
    也会预留数 GB 虚拟地址空间；旧的 1400MB 限制会让 ggml 在
    ggml_backend_sched_new 处直接 abort，表现就是 AI 永远「待加载」。
    内存压力改由 ploxos-guard 按 MemAvailable 停止 AI 来兜底。
    """
    try:
        os.nice(5)  # AI 让出 CPU，避免加载/推理时桌面和输入法卡顿
    except Exception:
        pass
    try:
        with open("/proc/self/oom_score_adj", "w") as f:
            f.write("700")
    except Exception:
        pass


def ai_start(wait=180):
    """懒启动本地 llama-server，返回 (ok, error)。"""
    global AI_PROC, AI_ERROR, AI_LAST_START, AI_RUN_MODEL_PATH
    global AI_LOADING, AI_LOAD_START, AI_LOAD_STAGE, AI_LOAD_PROGRESS
    if AI_DISABLED:
        AI_ERROR = "安全模式已禁用本地 AI"
        return False, AI_ERROR
    info = ai_active_model_info()
    model_path = info["path"]
    if ai_health():
        if AI_RUN_MODEL_PATH and os.path.realpath(AI_RUN_MODEL_PATH) != os.path.realpath(model_path):
            ai_stop_local()
        else:
            AI_RUN_MODEL_PATH = model_path
            AI_ERROR = ""
            AI_LOADING = False
            AI_LOAD_PROGRESS = 100
            AI_LOAD_STAGE = "本地模型已就绪"
            return True, ""
    if not os.path.isfile(AI_SERVER):
        AI_ERROR = "AI 运行时未安装：" + AI_SERVER
        return False, AI_ERROR
    if not info["exists"] or not os.path.isfile(model_path):
        AI_ERROR = "AI 模型未安装：" + model_path
        return False, AI_ERROR
    with AI_LOCK:
        if ai_health():
            if AI_RUN_MODEL_PATH and os.path.realpath(AI_RUN_MODEL_PATH) != os.path.realpath(model_path):
                ai_stop_local()
            else:
                AI_RUN_MODEL_PATH = model_path
                AI_ERROR = ""
                AI_LOADING = False
                AI_LOAD_PROGRESS = 100
                AI_LOAD_STAGE = "本地模型已就绪"
                return True, ""
        if not AI_LOADING:
            AI_LOADING = True
            AI_LOAD_START = time.time()
            AI_LOAD_STAGE = "启动本地模型"
            AI_LOAD_PROGRESS = 8
        if AI_PROC and AI_PROC.poll() is None:
            # 其他请求已经启动，等它就绪即可。
            AI_LOAD_STAGE = "等待模型响应"
            AI_LOAD_PROGRESS = max(AI_LOAD_PROGRESS, 20)
        else:
            try:
                env = dict(os.environ)
                env["LD_LIBRARY_PATH"] = AI_RUNTIME_DIR + ((":" + env["LD_LIBRARY_PATH"]) if env.get("LD_LIBRARY_PATH") else "")
                env.setdefault("LLAMA_LOG_LEVEL", "error")
                threads = ai_threads()
                log = open(AI_LOG, "ab", buffering=0)
                launch_args = [AI_SERVER, "-m", model_path, "--host", "127.0.0.1",
                               "--port", str(AI_PORT), "-c", str(AI_CTX), "-t", str(threads),
                               "--no-webui", "-b", "512", "-ub", "512"]
                # v4.54：可选的 Agent 轨迹 SFT LoRA 适配器（GGUF），仅当文件存在时附加
                lora_path = os.environ.get("PLOXOS_LLM_LORA", "").strip()
                if lora_path and os.path.isfile(lora_path):
                    launch_args += ["--lora", lora_path]
                AI_PROC = subprocess.Popen(
                    launch_args,
                    cwd=AI_RUNTIME_DIR, env=env, stdout=log, stderr=subprocess.STDOUT,
                    start_new_session=True, preexec_fn=_ai_preexec,
                )
                AI_RUN_MODEL_PATH = model_path
                AI_LAST_START = time.time()
                AI_LOAD_STAGE = "加载模型权重"
                AI_LOAD_PROGRESS = 15
                AI_ERROR = ""
            except Exception as e:
                AI_LOADING = False
                AI_LOAD_PROGRESS = 0
                AI_LOAD_STAGE = "启动失败"
                AI_ERROR = "启动 AI 运行时失败：" + str(e)
                return False, AI_ERROR
        deadline = time.time() + max(5, wait)
        while time.time() < deadline:
            if ai_health(timeout=0.5):
                AI_LOADING = False
                AI_LOAD_PROGRESS = 100
                AI_LOAD_STAGE = "本地模型已就绪"
                return True, ""
            if AI_PROC and AI_PROC.poll() is not None:
                break
            elapsed = time.time() - AI_LOAD_START
            if elapsed > 2:
                AI_LOAD_STAGE = "加载模型权重"
                AI_LOAD_PROGRESS = max(AI_LOAD_PROGRESS, min(88, 15 + int(elapsed * 2)))
            time.sleep(0.35)
        tail = ""
        try:
            with open(AI_LOG, "rb") as f:
                f.seek(0, 2)
                f.seek(max(0, f.tell() - 1200))
                tail = f.read().decode("utf-8", "replace")
        except Exception:
            pass
        AI_LOADING = False
        AI_LOAD_PROGRESS = 0
        AI_LOAD_STAGE = "启动超时"
        AI_ERROR = "AI 运行时启动超时" + (("：" + tail.strip().splitlines()[-1]) if tail.strip() else "")
        return False, AI_ERROR


def ai_chat(data):
    data = data if isinstance(data, dict) else {}
    messages = data.get("messages")
    if not isinstance(messages, list):
        return {"ok": False, "error": "messages 必须是数组"}
    clean = []
    total = 0
    for m in messages[-14:]:
        if not isinstance(m, dict):
            continue
        role = m.get("role")
        content = str(m.get("content") or "").strip()
        if role not in ("user", "assistant") or not content:
            continue
        content = content[:6000]
        total += len(content)
        if total > 16000:
            break
        clean.append({"role": role, "content": content})
    if not clean or clean[-1]["role"] != "user":
        return {"ok": False, "error": "请先输入问题"}
    cfg = _ai_cfg_load()
    effective_mode = str(data.get("mode") or cfg.get("mode") or "chat").strip().lower()
    if effective_mode == "operate":
        res = ai_operate_start({"goal": clean[-1]["content"]})
        res["mode"] = "operate"
        return res
    # v4.58：联网搜索（auto 自动判定 / on 总是搜索 / off 关闭）与按需思考（auto / on / off）
    web_mode = data.get("web_search") if "web_search" in data else cfg.get("web_search", "auto")
    if isinstance(web_mode, bool):
        web_mode = "on" if web_mode else "off"
    web_mode = str(web_mode or "auto").strip().lower()
    if web_mode not in ("auto", "on", "off"):
        web_mode = "auto"
    last_user = clean[-1]["content"]
    search_query = _ai_clean_search_query(last_user)[:160]
    use_search = (web_mode == "on") or (web_mode == "auto" and _ai_should_search(last_user))
    sources = []
    search_info = {"mode": web_mode, "enabled": web_mode != "off", "used": False,
                   "query": search_query if use_search else ""}
    sys_prompt = ai_system_prompt()
    # 天气类问题优先使用本地实时天气服务（Open-Meteo），避免搜索摘要过时或不含当地实况
    if use_search and re.search(r"天气|气温|温度", last_user):
        wcity = next((c for c in CITY_COORDS if c in last_user), None)
        if not wcity and not re.search(r"(北京|上海|广州|深圳|南京|杭州|扬州|苏州|成都|重庆|武汉|西安|天津|青岛|厦门|长沙|郑州|济南|合肥|福州|昆明|沈阳|大连|哈尔滨|长春|石家庄|太原|南昌|贵阳|南宁|海口|兰州|银川|西宁|拉萨|乌鲁木齐|呼和浩特)", last_user):
            wcity = "扬州"
        if wcity:
            try:
                w = weather(wcity)
                if w.get("ok") and w.get("source") == "live":
                    wtxt = ("【实时天气】%s当前气温 %s°C，%s，风速 %s km/h，相对湿度 %s%%，%s。"
                            % (wcity, w.get("temp"), w.get("cond"), w.get("wind"), w.get("hum"), w.get("updated")))
                    sys_prompt = sys_prompt + "\n\n" + wtxt
                    search_info["weather"] = {"city": wcity, "temp": w.get("temp"), "cond": w.get("cond"),
                                              "wind": w.get("wind"), "hum": w.get("hum"), "updated": w.get("updated")}
                    if use_search and search_query in ("天气", "气温", "温度"):
                        # 没有具体地点/关键词过短时，仅用实时天气即可，避免把“天气”两个字当搜索词
                        use_search = False
                        search_info["query"] = ""
            except Exception:
                pass
    if use_search:
        sr = web_search_query(search_query, limit=4)
        if sr.get("ok") and sr.get("results"):
            sources = sr.get("results")[:4]
            search_info.update({"used": True, "provider": sr.get("provider") or "bing-rss",
                                "count": len(sources), "fetched_at": sr.get("fetched_at"),
                                "cached": bool(sr.get("cached"))})
            sys_prompt = sys_prompt + "\n\n" + _ai_search_context_block(search_query, sources)
            try:
                excerpt = _ai_search_excerpt(search_query, sources)
                if excerpt:
                    sys_prompt += "\n\n【网页正文摘录】" + excerpt
                    search_info["excerpt"] = True
            except Exception:
                pass
        else:
            search_info["error"] = sr.get("error") or "联网搜索没有找到相关结果"
    think_mode = str(data.get("think") or cfg.get("think") or "auto").strip().lower()
    if think_mode not in ("auto", "on", "off"):
        think_mode = "auto"
    if think_mode == "on":
        want_think = True
    elif think_mode == "off":
        want_think = False
    else:
        want_think = _ai_should_think(last_user)
    base_extra = {"sources": sources, "search": search_info, "think_mode": think_mode}
    if cfg.get("backend") == "api":
        api_res = _ai_api_call(
            cfg,
            [{"role": "system", "content": sys_prompt}] + clean,
            max_tokens=900 if sources else 640, timeout=90, temperature=0.6,
        )
        if not api_res.get("ok"):
            out = {"ok": False, "error": api_res.get("error") or "API 调用失败",
                   "backend": "api", "mode": "chat"}
            out.update(base_extra)
            return out
        out = {"ok": True, "reply": api_res["reply"], "model": "API · " + str(api_res.get("model") or cfg.get("api_model")),
               "backend": "api", "mode": "chat", "usage": api_res.get("usage") or {},
               "latency_ms": api_res.get("latency_ms", 0)}
        out.update(base_extra)
        return out
    info = ai_active_model_info()
    ok, err = ai_start(wait=240)
    if not ok:
        out = {"ok": False, "error": err, "installed": bool(info["exists"])}
        out.update(base_extra)
        return out
    system_msg = {"role": "system", "content": sys_prompt}
    cur_msgs = [system_msg] + [dict(m) for m in clean]
    cur_max = 640 if sources else 512
    cur_think = want_think
    cur_temp = 0.6
    last_reason = ""
    for attempt in range(3):
        payload = {
            "model": "ploxos-local",
            "messages": cur_msgs,
            "temperature": cur_temp,
            "top_p": 0.9,
            "max_tokens": cur_max,
            "stream": False,
            "cache_prompt": True,
        }
        if cur_think is not None:
            payload["chat_template_kwargs"] = {"enable_thinking": bool(cur_think)}
        resp_body = None
        for kw_try in range(2):
            req = urllib.request.Request(
                f"http://127.0.0.1:{AI_PORT}/v1/chat/completions",
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    resp_body = json.loads(r.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                detail = ""
                try:
                    detail = e.read().decode("utf-8", "replace")[:500]
                except Exception:
                    pass
                if e.code == 400 and "chat_template_kwargs" in payload and kw_try == 0:
                    payload.pop("chat_template_kwargs", None)
                    continue
                out = {"ok": False, "error": f"模型返回 HTTP {e.code}" + (("：" + detail) if detail else "")}
                out.update(base_extra)
                return out
            except Exception as e:
                out = {"ok": False, "error": "调用本地模型失败：" + str(e)}
                out.update(base_extra)
                return out
        if resp_body is None:
            out = {"ok": False, "error": "调用本地模型失败：空响应"}
            out.update(base_extra)
            return out
        choice = (resp_body.get("choices") or [{}])[0] or {}
        msg = choice.get("message") or {}
        reply = _strip_think_content(msg.get("content") or "")
        reasoning = msg.get("reasoning_content") or msg.get("reasoning") or choice.get("reasoning_content") or ""
        if reply:
            out = {"ok": True, "reply": reply, "model": info["name"],
                   "backend": "local", "mode": "chat",
                   "usage": resp_body.get("usage") or {}, "timings": resp_body.get("timings") or {},
                   "think_requested": bool(cur_think), "attempts": attempt + 1}
            out.update(base_extra)
            return out
        last_reason = "仅输出思考内容" if reasoning else "输出为空"
        if attempt == 0:
            cur_think = False
            cur_max = min(2048, max(1024, cur_max + 512))
        elif attempt == 1:
            cur_think = False
            cur_max = min(3072, max(1536, cur_max + 512))
            cur_msgs = [system_msg] + [dict(m) for m in clean] + [
                {"role": "user", "content": "请直接给出简洁的最终答案，不要输出思考过程，也不要返回空内容。"}]
        else:
            break
    out = {"ok": False, "error": "模型没有生成内容（%s；已关闭思考并放宽输出预算重试仍为空）" % (last_reason or "空回答")}
    out.update(base_extra)
    return out



# ---- v4.35 浏览器 AI 网页总结 ----
class _BrowserHTMLText(HTMLParser):
    _SKIP = {"script", "style", "noscript", "svg", "template", "nav", "footer", "aside", "form", "button", "select"}
    _BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "article", "section", "main", "tr", "td", "br"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self._SKIP:
            self._skip += 1
        elif tag in self._BLOCK and not self._skip:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self._SKIP and self._skip:
            self._skip -= 1
        elif tag in self._BLOCK and not self._skip:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def _browser_clean_text(text, limit=1900):
    try:
        import html as _html
        text = _html.unescape(str(text or ""))
    except Exception:
        pass
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    lines = [ln.strip() for ln in text.split("\n")]
    seen = set()
    out = []
    for ln in lines:
        if not ln:
            if out and out[-1] != "":
                out.append("")
            continue
        if len(ln) < 3 and ln in ("|", "·", "»", ">", "<"):
            continue
        if ln in seen:
            continue
        seen.add(ln)
        out.append(ln)
    text = "\n".join(out).strip()
    if len(text) > limit:
        head = int(limit * 0.74)
        tail = limit - head - len("\n……\n")
        text = text[:head] + "\n……\n" + text[-tail:]
    return text


def _browser_fetch_page_text(url):
    """当浏览器没有拿到可读正文时，由后端兜底抓取网页文本（仅本地回环调用）。"""
    u = urlparse(url)
    if u.scheme == "file":
        path = unquote(u.path)
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                raw = f.read(300000)
            if path.lower().endswith((".html", ".htm", ".xhtml")):
                parser = _BrowserHTMLText()
                parser.feed(raw)
                return _browser_clean_text("".join(parser.parts))
            return _browser_clean_text(raw)
        except Exception:
            return ""
    if u.scheme not in ("http", "https"):
        return ""
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) ploxOS-Browser/4.67",
        "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.5",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.6",
    })
    try:
        with urllib.request.urlopen(req, timeout=18) as r:
            ctype = r.headers.get("Content-Type", "")
            raw = r.read(700000)
            charset = "utf-8"
            m = re.search(r"charset=([\w\-]+)", ctype, re.I)
            if not m:
                m = re.search(rb"charset=[\"']?([\w\-]+)", raw[:4096], re.I)
                if m:
                    charset = m.group(1).decode("ascii", "ignore") if isinstance(m.group(1), bytes) else m.group(1)
            elif m:
                charset = m.group(1)
            try:
                html = raw.decode(charset, "replace")
            except Exception:
                html = raw.decode("utf-8", "replace")
        if "html" in ctype.lower() or "<html" in html[:500].lower() or "<body" in html[:1500].lower():
            parser = _BrowserHTMLText()
            parser.feed(html)
            text = "".join(parser.parts)
        else:
            text = html
        return _browser_clean_text(text)
    except Exception:
        return ""


def _browser_trim_tokens(text, budget):
    """按 Qwen 粗略 token 预算截取正文（英文约 3.7 字符/token，中文约 1.5 字/token）。
    本地 0.5B 模型在 CPU 上推理较慢，控制提示词长度能让网页总结在十几秒内完成。"""
    cost = 0.0
    cut = 0
    for i, ch in enumerate(text):
        cost += 0.27 if ord(ch) < 128 else 0.68
        if cost > budget:
            break
        cut = i + 1
    out = text[:cut]
    if cut < len(text) and len(out) > 40:
        floor = int(len(out) * 0.58)
        for sep in ("。", "！", "？", "\n", "；", ". ", "! ", "? "):
            pos = out.rfind(sep)
            if pos >= floor:
                out = out[:pos + len(sep)]
                break
    return out.strip()


def _browser_ai_cache_key(url, title, mode, question, page_text):
    raw = "\x1f".join([mode, question, title[:120], url[:400], page_text])
    return hashlib.sha256(raw.encode("utf-8", "ignore")).hexdigest()


def _browser_ai_cache_get(key):
    now = time.time()
    with _BROWSER_AI_CACHE_LOCK:
        item = _BROWSER_AI_CACHE.get(key)
        if not item:
            return None
        if now - item.get("at", 0.0) > _BROWSER_AI_CACHE_TTL:
            _BROWSER_AI_CACHE.pop(key, None)
            return None
        return dict(item.get("result") or {})


def _browser_ai_cache_put(key, result):
    now = time.time()
    with _BROWSER_AI_CACHE_LOCK:
        _BROWSER_AI_CACHE[key] = {"at": now, "result": dict(result)}
        if len(_BROWSER_AI_CACHE) > _BROWSER_AI_CACHE_MAX:
            keep = sorted(_BROWSER_AI_CACHE.items(),
                          key=lambda kv: kv[1].get("at", 0.0))[-_BROWSER_AI_CACHE_MAX:]
            _BROWSER_AI_CACHE.clear()
            _BROWSER_AI_CACHE.update(dict(keep))


def browser_ai_summarize(data):
    if not isinstance(data, dict):
        return {"ok": False, "error": "请求格式错误"}
    job_id = str(data.get("job_id") or "").strip()[:96]
    if not job_id:
        job_id = "srv-%d" % int(time.time() * 1000)
    _browser_ai_progress_set(job_id, "preparing", message="正在读取网页正文…")
    url = str(data.get("url") or "").strip()[:1200]
    title = str(data.get("title") or "").strip()[:120] or "未命名网页"
    mode = str(data.get("mode") or "bullets").strip().lower()
    if mode not in ("brief", "bullets", "detailed"):
        mode = "bullets"
    question = str(data.get("question") or "").strip()[:200]
    text_budget = {"brief": 130, "bullets": 220, "detailed": 300}.get(mode, 220)
    if question:
        text_budget = min(text_budget, 260)
    page_text = _browser_clean_text(data.get("text") or "", limit=3000)
    page_text = _browser_trim_tokens(page_text, text_budget)
    if len(page_text) < 40:
        _browser_ai_progress_set(job_id, "preparing", message="浏览器未提取到正文，正在由本地服务读取页面…")
        raw = _browser_fetch_page_text(url)
        page_text = _browser_trim_tokens(_browser_clean_text(raw, limit=3000), text_budget)
    if len(page_text) < 24:
        err = "这个页面没有可提取的正文（可能是图片、PDF 或需要登录）"
        _browser_ai_progress_set(job_id, "error", message=err, error=err)
        return {"ok": False, "error": err}

    cache_key = _browser_ai_cache_key(url, title, mode, question, page_text)
    cached = _browser_ai_cache_get(cache_key)
    if cached:
        cached["cached"] = True
        cached["chars"] = len(page_text)
        cached["job_id"] = job_id
        _browser_ai_progress_set(job_id, "done", message="已命中本地缓存", partial="")
        return cached

    system = "你是网页总结助手。只依据正文回答，不编造，不用 Markdown，无论正文语言必须用简体中文输出。"
    if question:
        style = f"先给结论，再依据正文回答（120 字内）。问题：{question}"
    elif mode == "brief":
        style = "用简体中文写 2 句话核心摘要，60 字内。"
    elif mode == "detailed":
        style = "写 2 段简明总结（180～260 字），涵盖主题、关键信息和结论，不要分点。"
    else:
        style = "提炼 3～5 条要点，每条 35 字内，每行以「• 」开头，不要其他文字。"
    user = f"标题：{title[:70]}\n任务：{style}\n正文：\n{page_text}"
    _browser_ai_progress_set(job_id, "loading_model",
                             message="正在准备本地 AI 模型（首次调用需先加载模型）…")
    ok, err = ai_start(wait=240)
    if not ok:
        _browser_ai_progress_set(job_id, "error", message=str(err), error=str(err))
        return {"ok": False, "error": err, "installed": ai_active_model_info()["exists"], "job_id": job_id}
    max_tok = 160 if question else (90 if mode == "brief" else (300 if mode == "detailed" else 180))
    if data.get("_retry_empty"):
        max_tok = min(480, max_tok + 120)
    payload = {
        "model": "ploxos-local",
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": 0.25,
        "top_p": 0.82,
        "repeat_penalty": 1.08,
        "max_tokens": max_tok,
        "stream": True,
        "cache_prompt": True,
    }
    if not data.get("_no_think"):
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    req = urllib.request.Request(
        f"http://127.0.0.1:{AI_PORT}/v1/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "text/event-stream"},
        method="POST",
    )
    _browser_ai_progress_set(job_id, "generating",
                             message="本地 AI 正在阅读并生成总结（慢速设备会自动延长等待时间）…",
                             partial="", chars=0)
    started = time.time()
    deadline = started + BROWSER_AI_TOTAL_TIMEOUT
    parts = []
    timings = {}
    reply = ""
    try:
        with urllib.request.urlopen(req, timeout=BROWSER_AI_READ_TIMEOUT) as r:
            for raw_line in r:
                if time.time() > deadline:
                    raise TimeoutError("本地 AI 生成超时（超过 %d 秒）" % BROWSER_AI_TOTAL_TIMEOUT)
                line = raw_line.decode("utf-8", "replace").strip()
                if not line or line.startswith(":"):
                    continue
                if line.startswith("data:"):
                    data_str = line[5:].strip()
                    if data_str == "[DONE]":
                        break
                elif line.startswith("{"):
                    data_str = line
                else:
                    continue
                try:
                    chunk = json.loads(data_str)
                except Exception:
                    continue
                if isinstance(chunk, dict):
                    if chunk.get("error"):
                        raise RuntimeError(str(chunk.get("error"))[:160])
                    if chunk.get("timings"):
                        timings = chunk.get("timings") or timings
                    choices = chunk.get("choices") or []
                    if choices:
                        ch0 = choices[0]
                        delta = ch0.get("delta") or {}
                        piece = delta.get("content")
                        if piece is None and not parts:
                            msg = ch0.get("message") or {}
                            piece = msg.get("content") or ""
                        if piece:
                            parts.append(piece)
                            reply = "".join(parts).strip()
                            _browser_ai_progress_set(job_id, "generating",
                                                     partial=reply[:4000], chars=len(reply),
                                                     message="本地 AI 正在生成总结…")
    except urllib.error.HTTPError as e:
        if e.code == 400 and "chat_template_kwargs" in payload and not data.get("_no_think"):
            d2 = dict(data)
            d2["_no_think"] = True
            d2["job_id"] = job_id
            return browser_ai_summarize(d2)
        err = f"模型返回 HTTP {e.code}"
        _browser_ai_progress_set(job_id, "error", message=err, error=err)
        return {"ok": False, "error": err, "job_id": job_id}
    except Exception as e:
        err = "本地 AI 暂时不可用：" + str(e)[:140]
        _browser_ai_progress_set(job_id, "error", message=err, error=err)
        return {"ok": False, "error": err, "job_id": job_id}
    reply = reply.strip()
    reply = re.sub(r"\*\*(.+?)\*\*", r"\1", reply)
    reply = re.sub(r"^#{1,6}\s*", "", reply, flags=re.M)
    if not reply:
        # 空回答/只产生思考内容：关闭思考并放宽输出预算重试一次
        if not data.get("_retry_empty"):
            d2 = dict(data)
            d2["_retry_empty"] = True
            d2["_no_think"] = True
            d2["job_id"] = job_id
            return browser_ai_summarize(d2)
        err = "模型没有生成总结内容（已关闭思考并放宽预算重试仍为空）"
        _browser_ai_progress_set(job_id, "error", message=err, error=err)
        return {"ok": False, "error": err, "job_id": job_id}
    elapsed = max(0.1, time.time() - started)
    result = {"ok": True, "reply": reply, "model": ai_active_model_info()["name"], "mode": mode,
              "chars": len(page_text), "question": bool(question), "cached": False,
              "timings": timings, "elapsed": round(elapsed, 1), "job_id": job_id}
    _browser_ai_progress_set(job_id, "done", partial="", chars=len(reply),
                             message="总结完成")
    try:
        _browser_ai_cache_put(cache_key, result)
    except Exception:
        pass
    return result


# ---- 系统保护 / 卡死恢复 ----
GUARD_DIR = "/run/ploxos-guard"
GUARD_STATUS = os.path.join(GUARD_DIR, "status.json")
GUARD_CMD = os.path.join(GUARD_DIR, "cmd")


def guard_status():
    data = {}
    try:
        with open(GUARD_STATUS, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = {}
    m = mem_info()
    return {
        "ok": bool(data.get("ok")),
        "available": bool(data),
        "desktop_ok": data.get("desktop_ok"),
        "heartbeat_failures": data.get("heartbeat_failures", 0),
        "mem_available_mb": data.get("mem_available_mb", round(m.get("total", 0) / 1048576 - m.get("used", 0) / 1048576)),
        "mem_total_mb": data.get("mem_total_mb", round(m.get("total", 0) / 1048576)),
        "mem_pct": data.get("mem_pct", m.get("pct", 0)),
        "load1": data.get("load1", 0),
        "ai_state": data.get("ai_state", "unknown"),
        "ai_rss_mb": data.get("ai_rss_mb", 0),
        "last_recovery": data.get("last_recovery"),
        "recoveries": data.get("recoveries") or [],
        "mode": data.get("mode", "normal"),
        "version": data.get("version", ""),
        "ts": data.get("ts", 0),
    }


def guard_command(action):
    if action not in ("restart-desktop", "restart-ai", "free-memory", "status"):
        return {"ok": False, "error": "未知恢复操作"}
    try:
        os.makedirs(GUARD_DIR, mode=0o755, exist_ok=True)
        tmp = GUARD_CMD + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"action": action, "ts": time.time()}, f)
        os.replace(tmp, GUARD_CMD)
        return {"ok": True, "action": action}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def media_allowed(path):
    real = os.path.realpath(path)
    return any(real.startswith(os.path.realpath(r) + os.sep) for r in MEDIA_ROOTS)


def media_list(kind="music"):
    exts = MEDIA_EXT.get(kind, MEDIA_EXT["music"])
    items = []
    seen = set()
    for root in MEDIA_ROOTS:
        if not os.path.isdir(root):
            continue
        for name in os.listdir(root):
            full = os.path.join(root, name)
            if name in seen or not os.path.isfile(full) or not name.lower().endswith(exts):
                continue
            try:
                items.append({"name": name, "path": full, "size": os.path.getsize(full)})
                seen.add(name)
            except Exception:
                pass
    items.sort(key=lambda x: x["name"])
    return {"ok": True, "kind": kind, "items": items}


# ---------------- 演示文稿（PPTX 内置查看器，纯标准库解析） ----------------
_PPT_NS = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
_PPT_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_PPT_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def _ppt_local(tag):
    return str(tag or "").split("}", 1)[-1]


def _ppt_xml(zf, name):
    try:
        return ET.fromstring(zf.read(name))
    except Exception:
        return None


def _ppt_rels(zf, part):
    d, b = posixpath.split(part)
    root = _ppt_xml(zf, posixpath.join(d, "_rels", b + ".rels"))
    out = {}
    if root is None:
        return out
    for rel in list(root):
        if _ppt_local(rel.tag) != "Relationship":
            continue
        rid = rel.attrib.get("Id") or ""
        target = rel.attrib.get("Target") or ""
        typ = rel.attrib.get("Type") or ""
        external = rel.attrib.get("TargetMode") == "External"
        if not rid or not target:
            continue
        if external:
            resolved = ""
        elif target.startswith("/"):
            resolved = target.lstrip("/")
        else:
            resolved = posixpath.normpath(posixpath.join(d, target))
        out[rid] = {"target": resolved, "type": typ, "external": external}
    return out


def _ppt_para_text(p):
    parts = []
    for node in p.iter():
        ln = _ppt_local(node.tag)
        if ln == "t":
            parts.append(node.text or "")
        elif ln == "br":
            parts.append("\n")
        elif ln == "tab":
            parts.append("\t")
    return "".join(parts).strip()


def _ppt_tx_paragraphs(tx):
    paras = []
    for p in tx.findall(_PPT_A + "p"):
        txt = _ppt_para_text(p)
        if not txt:
            continue
        ppr = p.find(_PPT_A + "pPr")
        lvl = 0
        if ppr is not None:
            try:
                lvl = max(0, min(8, int(ppr.attrib.get("lvl", "0"))))
            except Exception:
                lvl = 0
        paras.append({"text": txt, "lvl": lvl})
    return paras


def _ppt_collect_shapes(el, out):
    for ch in list(el):
        ln = _ppt_local(ch.tag)
        if ln == "sp":
            tx = ch.find(_PPT_NS + "txBody")
            if tx is not None:
                paras = _ppt_tx_paragraphs(tx)
                if paras:
                    ph = ch.find(".//" + _PPT_NS + "ph")
                    ph_type = (ph.attrib.get("type", "") if ph is not None else "")
                    out.append({"type": "text", "title": ph_type in ("title", "ctrTitle"), "paragraphs": paras})
        elif ln == "grpSp":
            _ppt_collect_shapes(ch, out)
        elif ln == "graphicFrame":
            tbl = ch.find(".//" + _PPT_A + "tbl")
            if tbl is not None:
                rows = []
                for tr in tbl.findall(_PPT_A + "tr"):
                    cells = []
                    for tc in tr.findall(_PPT_A + "tc"):
                        lines = []
                        for p in tc.findall(".//" + _PPT_A + "p"):
                            t = _ppt_para_text(p)
                            if t:
                                lines.append(t)
                        cells.append("\n".join(lines).strip())
                    if any(cells):
                        rows.append(cells)
                if rows:
                    out.append({"type": "table", "rows": rows})


def _ppt_slide_notes(zf, slide_rels):
    for info in slide_rels.values():
        if not info.get("type", "").endswith("/notesSlide") or not info.get("target"):
            continue
        root = _ppt_xml(zf, info["target"])
        if root is None:
            continue
        lines = []
        for p in root.iter(_PPT_A + "p"):
            t = _ppt_para_text(p)
            if t and t not in lines:
                lines.append(t)
        if lines:
            return "\n".join(lines)[:4000]
    return ""


def ppt_read(path):
    path = os.path.abspath((path or "").strip().strip('"').strip("'")) if (path or "").strip() else ""
    if not path or not os.path.isfile(path) or not raw_file_ok(path):
        return {"ok": False, "error": "演示文稿不存在或无法读取"}
    low = path.lower()
    if low.endswith(".ppt"):
        return {"ok": False, "legacy_ppt": True,
                "error": "旧版二进制 .ppt 暂不支持内置渲染，请在电脑上用 PowerPoint / WPS / LibreOffice 另存为 .pptx 后再打开"}
    if not low.endswith((".pptx", ".ppsx", ".potx")):
        return {"ok": False, "error": "仅支持 .pptx / .ppsx / .potx 演示文稿"}
    try:
        zf = zipfile.ZipFile(path)
    except Exception as e:
        return {"ok": False, "error": "无法解析演示文稿：" + str(e)}
    with zf:
        names = set(zf.namelist())
        pres_part = "ppt/presentation.xml"
        pres = _ppt_xml(zf, pres_part)
        if pres is None:
            return {"ok": False, "error": "不是有效的 PPTX 文件（缺少 presentation.xml）"}
        pres_rels = _ppt_rels(zf, pres_part)
        ratio = 16.0 / 9.0
        sld_sz = pres.find(_PPT_NS + "sldSz")
        if sld_sz is not None:
            try:
                cx, cy = float(sld_sz.attrib.get("cx", 0)), float(sld_sz.attrib.get("cy", 0))
                if cx > 0 and cy > 0:
                    ratio = max(0.5, min(3.2, cx / cy))
            except Exception:
                pass
        order = []
        sld_id_lst = pres.find(_PPT_NS + "sldIdLst")
        if sld_id_lst is not None:
            for sid in list(sld_id_lst):
                if _ppt_local(sid.tag) != "sldId":
                    continue
                rid = sid.attrib.get(_PPT_R + "id", "")
                target = (pres_rels.get(rid) or {}).get("target", "")
                if target in names and target not in order:
                    order.append(target)
        if not order:
            def _slide_num(n):
                m = re.search(r"(\d+)\.xml$", n)
                return int(m.group(1)) if m else 0
            order = sorted([n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n)], key=_slide_num)
        slides = []
        for idx, slide_part in enumerate(order, 1):
            root = _ppt_xml(zf, slide_part)
            if root is None:
                continue
            rels = _ppt_rels(zf, slide_part)
            blocks = []
            sp_tree = root.find(".//" + _PPT_NS + "spTree")
            if sp_tree is not None:
                _ppt_collect_shapes(sp_tree, blocks)
            title = ""
            kept = []
            for b in blocks:
                if b.get("type") == "text" and b.get("title") and not title:
                    title = " ".join(p["text"] for p in b.get("paragraphs", []) if p.get("text"))[:300]
                else:
                    kept.append(b)
            if not title:
                for b in kept:
                    if b.get("type") == "text" and b.get("paragraphs"):
                        first = b["paragraphs"][0]["text"]
                        head = b["paragraphs"][0]
                        if len(b["paragraphs"]) == 1 and 0 < len(first) <= 60 and head.get("lvl", 0) == 0:
                            title = first
                            kept = [x for x in kept if x is not b]
                        break
            images = []
            seen = set()
            for blip in root.iter(_PPT_A + "blip"):
                rid = blip.attrib.get(_PPT_R + "embed", "") or blip.attrib.get(_PPT_R + "link", "")
                target = (rels.get(rid) or {}).get("target", "")
                if not target or target in seen or target not in names:
                    continue
                if not target.lower().startswith("ppt/media/"):
                    continue
                seen.add(target)
                images.append("/api/ppt/media?path=%s&item=%s" % (quote(path, safe=""), quote(target, safe="")))
            slides.append({"index": idx, "title": title, "blocks": kept, "images": images,
                           "notes": _ppt_slide_notes(zf, rels)})
        if not slides:
            return {"ok": False, "error": "演示文稿中没有可显示的幻灯片"}
        return {"ok": True, "name": os.path.basename(path), "path": path, "ratio": round(ratio, 4),
                "count": len(slides), "slides": slides}


def ppt_media(path, item):
    path = (path or "").strip()
    item = (item or "").strip().lstrip("/")
    if not path or not item or not os.path.isfile(path) or not raw_file_ok(path):
        return None, None
    if not item.startswith("ppt/media/") or ".." in item.split("/"):
        return None, None
    if not path.lower().endswith((".pptx", ".ppsx", ".potx")):
        return None, None
    try:
        with zipfile.ZipFile(path) as zf:
            if item not in zf.namelist():
                return None, None
            info = zf.getinfo(item)
            if info.file_size > 80 * 1024 * 1024:
                return None, None
            data = zf.read(item)
        return data, (mimetypes.guess_type(item)[0] or "application/octet-stream")
    except Exception:
        return None, None



# ---------------- audio (ALSA) ----------------
def _audio_card():
    try:
        with open("/proc/asound/cards", "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        m = re.search(r"\s*(\d+)\s*\[", text)
        if m:
            return m.group(1)
    except Exception:
        pass
    return ""


def _amixer(args, card, timeout=6):
    try:
        p = subprocess.run(["amixer", "-c", card] + args, capture_output=True, text=True,
                           timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return 1, str(e)


AUDIO_PREF = ("Master", "Speaker", "PCM", "Headphone", "Front", "Playback")


def _audio_control(card):
    code, out = _amixer(["scontrols"], card)
    if code != 0:
        return None, out
    names = re.findall(r"'([^']+)'", out)
    if not names:
        return None, "没有可用的音量控制"
    for want in AUDIO_PREF:
        for n in names:
            if want.lower() in n.lower():
                return n, ""
    return names[0], ""


def audio_status():
    card = _audio_card()
    if not card:
        return {"ok": False, "error": "未检测到声卡（/proc/asound 为空），请检查驱动或用 USB 声卡",
                "card": "", "percent": 0, "muted": False, "control": ""}
    ctl, err = _audio_control(card)
    if not ctl:
        return {"ok": False, "error": err or "没有可用的音量控制", "card": card,
                "percent": 0, "muted": False, "control": ""}
    code, out = _amixer(["sget", ctl], card)
    if code != 0:
        return {"ok": False, "error": out.strip()[-160:] or "读取音量失败", "card": card,
                "percent": 0, "muted": False, "control": ctl}
    pct, muted = 0, False
    for line in out.splitlines():
        if "Playback" not in line and "Mono:" not in line:
            continue
        m = re.search(r"\[(\d+)%\]", line)
        if m:
            pct = int(m.group(1))
            muted = "[off]" in line
    return {"ok": True, "percent": pct, "muted": muted, "control": ctl,
            "card": card, "error": ""}


def audio_set(percent=None, muted=None):
    card = _audio_card()
    if not card:
        return {"ok": False, "error": "未检测到声卡"}
    ctl, err = _audio_control(card)
    if not ctl:
        return {"ok": False, "error": err or "没有可用的音量控制"}
    logs = []
    if percent is not None:
        try:
            pct = max(0, min(100, int(percent)))
        except Exception:
            return {"ok": False, "error": "invalid percent"}
        code, out = _amixer(["sset", ctl, "%d%%" % pct], card)
        if code != 0:
            return {"ok": False, "error": out.strip()[-160:] or "设置音量失败"}
        logs.append("volume=%d" % pct)
    if muted is not None:
        code, out = _amixer(["sset", ctl, "mute" if muted else "unmute"], card)
        if code != 0:
            return {"ok": False, "error": out.strip()[-160:] or "设置静音失败"}
        logs.append("muted=%s" % bool(muted))
    st = audio_status()
    st["log"] = " ".join(logs)
    return st


# ---------------- disks / filesystems ----------------
def _hsize(n):
    try:
        n = float(n)
    except Exception:
        return "?"
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB":
            return ("%.0f %s" if n >= 100 or u == "B" else "%.1f %s") % (n, u)
        n /= 1024.0
    return "?"


def _lsblk_json(device=None):
    cmd = ["lsblk", "-J", "-b", "-o",
           "NAME,TYPE,SIZE,MOUNTPOINT,LABEL,FSTYPE,RM,TRAN,MODEL,PTTYPE,RO,VENDOR,SERIAL"]
    if device:
        cmd.append(device)
    code, out = sh(cmd, timeout=10)
    if code != 0:
        return None, out.strip()[-200:]
    try:
        return json.loads(out), ""
    except Exception as e:
        return None, str(e)


def _protected_mounts():
    vals = set()
    try:
        with open("/proc/mounts", "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    mp = parts[1]
                    if mp == "/" or mp.startswith("/run/live") or mp.startswith("/lib/live") \
                            or mp.startswith("/run/novaos") or mp in ("/boot", "/boot/efi"):
                        vals.add(parts[0])
    except Exception:
        pass
    return vals


def _is_protected_path(src, prot):
    if not src:
        return False
    if src in prot:
        return True
    for p in prot:
        if p.startswith("/dev/") and src.startswith(p):
            return True
    return False


def _disk_tree(auto=False):
    data, err = _lsblk_json()
    if data is None:
        low = (err or "").lower()
        if "sysfs" in low or "no such file" in low:
            err = "无法读取磁盘信息（缺少 /sys）；在正常启动的 ploxOS 里应可用"
        return None, err
    prot = _protected_mounts()
    flat, disks = [], []

    def walk(dev, parent_path="", parent_rm=False, parent_tran="", parent_model=""):
        typ = dev.get("type") or ""
        name = dev.get("name") or ""
        path = "/dev/" + name if name else ""
        rm = bool(dev.get("rm")) or parent_rm
        tran = (dev.get("tran") or parent_tran or "").lower()
        model = (dev.get("model") or parent_model or "").strip()
        mp = (dev.get("mountpoint") or "").strip()
        fstype = (dev.get("fstype") or "").strip()
        node = {
            "name": name, "path": path, "type": typ,
            "label": (dev.get("label") or "").strip(), "fstype": fstype,
            "size": dev.get("size") or 0, "size_h": _hsize(dev.get("size")),
            "mountpoint": mp, "removable": rm or tran == "usb",
            "tran": tran, "model": model, "parent": parent_path,
            "pttype": (dev.get("pttype") or "").strip(),
            "ro": bool(dev.get("ro")), "vendor": (dev.get("vendor") or "").strip(),
            "protected": _is_protected_path(path, prot) or _is_protected_path(mp, prot),
            "children": [],
        }
        node["protected"] = bool(node["protected"] or any(
            (c.get("mountpoint") or "").startswith("/run/live") or (c.get("mountpoint") or "") == "/"
            for c in dev.get("children") or []))
        if typ == "part":
            flat.append(node)
        elif typ == "disk":
            disks.append(node)
        for ch in dev.get("children") or []:
            child = walk(ch, path, rm or tran == "usb", tran, model)
            node["children"].append(child)
        return node

    for d in data.get("blockdevices") or []:
        walk(d, "", bool(d.get("rm")), d.get("tran") or "", d.get("model") or "")

    # 给整盘补上 protected：任一子分区受保护
    for d in disks:
        if any(p.get("protected") for p in d["children"]):
            d["protected"] = True
        d["pttype_h"] = {"gpt": "GPT", "dos": "MBR", "": "无分区表"}.get(d["pttype"], d["pttype"])
        d["partition_count"] = len([p for p in d["children"] if p["type"] == "part"])

    for it in flat:
        parent = next((d for d in disks if d["path"] == it["parent"]), None)
        it["parent_model"] = parent["model"] if parent else ""
        it["removable"] = bool(it["removable"] or (parent and parent["removable"]))

    if auto:
        for it in flat:
            if it["removable"] and it["fstype"] and not it["mountpoint"] and not it["protected"]:
                r = disk_mount(it["path"])
                if r.get("ok") and r.get("mountpoint"):
                    it["mountpoint"] = r["mountpoint"]
    return {"disks": disks, "devices": flat}, ""


# ---------------- v4.59：存储卷（文件管理器「此电脑」与桌面存储卡片共用） ----------------
def _decode_mount_path(value):
    return (str(value or "").replace("\\040", " ").replace("\\011", "\t")
            .replace("\\012", "\n").replace("\\134", "\\"))


def _root_mount_info():
    """从 /proc/mounts 读取根挂载的源设备与文件系统类型。"""
    try:
        with open("/proc/mounts", "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 3 and _decode_mount_path(parts[1]) == "/":
                    return {"source": _decode_mount_path(parts[0]), "fstype": parts[2]}
    except Exception:
        pass
    return {"source": "", "fstype": ""}


def _fs_usage(path):
    """返回挂载点容量；statvfs 失败时回退 shutil.disk_usage。"""
    try:
        st = os.statvfs(path)
        block = st.f_frsize or st.f_bsize or 0
        total = max(0, int(st.f_blocks) * int(block))
        free = max(0, int(st.f_bavail) * int(block))
        used = max(0, total - free)
        return {"total": total, "free": free, "used": used,
                "pct": round(used * 100.0 / total) if total else 0}
    except Exception:
        try:
            u = shutil.disk_usage(path)
            return {"total": int(u.total), "free": int(u.free), "used": int(u.used),
                    "pct": round(u.used * 100.0 / u.total) if u.total else 0}
        except Exception:
            return {"total": 0, "free": 0, "used": 0, "pct": 0}


def storage_volumes(auto=False, tree=None):
    """列出可供文件管理器进入的卷/磁盘（系统盘、数据分区、可移动盘与未挂载分区）。

    - 与 disk_list 共享 lsblk 结果；挂载中的卷使用 statvfs 计算真实容量
    - 无 lsblk/sysfs 时仍返回根卷，避免文件管理器「此电脑」变空
    - 不返回伪文件系统（proc/sys/tmpfs 等），仅返回块设备上的文件系统与根卷
    """
    err = ""
    if tree is None:
        tree, err = _disk_tree(auto=auto)
    disks = (tree or {}).get("disks") or []
    root_mount = _root_mount_info()
    volumes = []
    seen_paths = set()
    seen_devices = set()

    def add_volume(node, typ):
        if not isinstance(node, dict):
            return
        mountpoint = _decode_mount_path(node.get("mountpoint") or "").strip()
        fstype = str(node.get("fstype") or "").strip()
        device = str(node.get("path") or "").strip()
        if not device or not _dev_valid(device):
            return
        # 交换区/zram 内存盘不是可浏览的用户磁盘：不显示为「数据盘」（否则会出现 0 B 可用、只读的伪磁盘）
        if mountpoint.upper() == "[SWAP]" or fstype.lower() == "swap" or os.path.basename(device).startswith("zram"):
            return
        if typ == "disk":
            # 带分区表的整盘由子分区代表；仅无分区的整盘文件系统（如 U 盘、裸 ext4 盘）作为卷显示
            if any((c or {}).get("type") == "part" for c in (node.get("children") or [])):
                return
        if not mountpoint and not fstype:
            return
        if mountpoint and mountpoint in seen_paths:
            return
        if device in seen_devices and not mountpoint:
            return
        size = int(node.get("size") or 0)
        label = str(node.get("label") or "").strip()
        removable = bool(node.get("removable") or str(node.get("tran") or "").lower() == "usb")
        if mountpoint == "/":
            kind = "system"
        elif mountpoint.startswith("/run/live") or mountpoint.startswith("/lib/live") \
                or mountpoint.startswith("/run/novaos"):
            kind = "live" if "live" in mountpoint else "data"
        elif mountpoint:
            kind = "removable" if removable else "data"
        else:
            kind = "unmounted"
        if kind == "system":
            name = "系统盘"
        elif kind == "live":
            name = "Live 启动盘"
        elif kind == "removable":
            name = label or ("可移动磁盘 %s" % os.path.basename(device))
        elif kind == "data":
            name = label or ("数据盘 %s" % os.path.basename(device))
        else:
            name = label or ("未挂载分区 %s" % os.path.basename(device))
        mounted = bool(mountpoint)
        if mounted:
            usage = _fs_usage(mountpoint)
            if not usage.get("total") and size:
                usage["total"] = size
        else:
            usage = {"total": size, "used": 0, "free": 0, "pct": 0}
        readonly = bool(node.get("ro")) or (mounted and not os.access(mountpoint, os.W_OK))
        if kind == "live":
            readonly = True
        base_id = re.sub(r"[^A-Za-z0-9]+", "-", device.replace("/dev/", "")).strip("-") or "vol"
        vol_id = "root" if mountpoint == "/" else ("vol-" + base_id)
        if any(v.get("id") == vol_id for v in volumes):
            vol_id = vol_id + "-" + str(len(volumes) + 1)
        entry = {
            "id": vol_id, "name": name, "label": label,
            "kind": kind, "device": device, "fstype": fstype or "",
            "subtitle": "%s · %s" % (device, fstype or "未知格式"),
            "mountpoint": mountpoint, "path": mountpoint if mounted else "",
            "mounted": mounted, "removable": removable,
            "readonly": readonly, "protected": bool(node.get("protected") or kind == "system"),
            "total": int(usage.get("total") or 0), "used": int(usage.get("used") or 0),
            "free": int(usage.get("free") or 0), "pct": int(usage.get("pct") or 0),
            "size": size, "size_h": _hsize(size or usage.get("total") or 0),
            "total_h": _hsize(usage.get("total") or size or 0),
            "used_h": _hsize(usage.get("used") or 0),
            "free_h": _hsize(usage.get("free") or 0),
            "model": str(node.get("model") or "").strip(),
            "tran": str(node.get("tran") or "").lower(),
        }
        volumes.append(entry)
        if mountpoint:
            seen_paths.add(mountpoint)
        seen_devices.add(device)

    def walk_children(node):
        for ch in node.get("children") or []:
            if not isinstance(ch, dict):
                continue
            ctype = ch.get("type") or ""
            if ctype == "part":
                add_volume(ch, "part")
            elif ctype == "disk":
                add_volume(ch, "disk")
            # 分区下可能有 further 子设备（如 LVM/crypt），这里不展开伪设备
    for d in disks:
        walk_children(d)
        # 无分区表的整盘文件系统
        add_volume(d, "disk")

    # 确保根卷始终存在；如果是真实根分区挂载，则沿用 lsblk 的结果
    if "/" not in seen_paths:
        root_src = root_mount.get("source") or ""
        root_fs = root_mount.get("fstype") or ""
        usage = _fs_usage("/")
        label = "Live 系统" if (root_fs in ("overlay", "tmpfs", "ramfs") or not root_src.startswith("/dev/")) else "ploxOS 系统"
        volumes.append({
            "id": "root", "name": "系统盘", "label": label,
            "kind": "system",
            "device": root_src or "overlay", "fstype": root_fs or "overlay",
            "subtitle": ("%s · %s" % (root_src or "overlay", root_fs or "overlay")),
            "mountpoint": "/", "path": "/", "mounted": True, "removable": False,
            "readonly": False, "protected": True,
            "total": int(usage["total"]), "used": int(usage["used"]),
            "free": int(usage["free"]), "pct": int(usage["pct"]),
            "size": int(usage["total"]),
            "size_h": _hsize(usage["total"]), "total_h": _hsize(usage["total"]),
            "used_h": _hsize(usage["used"]), "free_h": _hsize(usage["free"]),
            "model": "", "tran": "",
        })
        seen_paths.add("/")

    order = {"system": 0, "data": 1, "removable": 2, "live": 3, "unmounted": 4}
    volumes.sort(key=lambda v: (order.get(v.get("kind"), 9), 0 if v.get("mounted") else 1,
                                str(v.get("name") or "").lower(), v.get("device") or ""))
    mounted_list = [v for v in volumes if v.get("mounted")]
    total_bytes = sum(int(v.get("total") or 0) for v in mounted_list)
    used_bytes = sum(int(v.get("used") or 0) for v in mounted_list)
    stats = {
        "count": len(volumes), "mounted": len(mounted_list),
        "unmounted": len(volumes) - len(mounted_list),
        "disks": len(disks),
        "total_bytes": total_bytes, "used_bytes": used_bytes,
        "used_pct": round(used_bytes * 100.0 / total_bytes) if total_bytes else 0,
    }
    return {"ok": True, "volumes": volumes, "stats": stats, "error": err or ""}


def disk_list(auto=False):
    data, err = _disk_tree(auto=auto)
    if data is None:
        return {"ok": False, "error": err or "lsblk 不可用", "devices": [], "disks": []}
    data["ok"] = True
    data["count"] = len(data["devices"])
    data["disk_count"] = len(data["disks"])
    return data


def _dev_valid(device):
    return bool(re.match(r"^/dev/[A-Za-z0-9._-]+$", device or ""))


def _dev_info(device):
    data, _ = _disk_tree(False)
    if not data:
        return None
    for it in data["devices"]:
        if it["path"] == device:
            return it
    for d in data["disks"]:
        if d["path"] == device:
            return d
    return None


def disk_mount(device):
    device = (device or "").strip()
    if not _dev_valid(device):
        return {"ok": False, "error": "设备路径不合法"}
    code, out = sh(["udisksctl", "mount", "-b", device], timeout=25)
    m = re.search(r"at (/[^\s.]+)", out)
    if code == 0 and m:
        return {"ok": True, "mountpoint": m.group(1), "device": device, "via": "udisks"}
    info = _dev_info(device) or {}
    fstype = info.get("fstype", "")
    name = os.path.basename(device).replace("/", "_")
    dst = "/media/" + name
    sh(["sudo", "-n", "mkdir", "-p", dst], timeout=8)
    code2, out2 = sh(["sudo", "-n", "mount", "-t", fstype, device, dst] if fstype
                     else ["sudo", "-n", "mount", device, dst], timeout=25)
    if code2 == 0:
        sh(["sudo", "-n", "chmod", "777", dst], timeout=6)
        return {"ok": True, "mountpoint": dst, "device": device, "via": "mount"}
    msg = (out or out2 or "").strip().splitlines()
    return {"ok": False, "error": (msg[-1] if msg else "挂载失败")[:200]}


def disk_unmount(device):
    device = (device or "").strip()
    if not _dev_valid(device):
        return {"ok": False, "error": "设备路径不合法"}
    code, out = sh(["udisksctl", "unmount", "-b", device], timeout=25)
    if code == 0:
        return {"ok": True, "device": device}
    mp = (_dev_info(device) or {}).get("mountpoint", "")
    if mp:
        code2, out2 = sh(["sudo", "-n", "umount", mp], timeout=25)
        if code2 == 0:
            return {"ok": True, "device": device, "mountpoint": mp}
        out = out2
    msg = (out or "").strip().splitlines()
    return {"ok": False, "error": (msg[-1] if msg else "卸载失败")[:200]}


def _unmount_tree(disk_path):
    logs = []
    code, out = sh(["lsblk", "-ln", "-o", "NAME,MOUNTPOINT", disk_path], timeout=8)
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].startswith("/"):
            dev = "/dev/" + parts[0]
            r = disk_unmount(dev)
            logs.append(("卸载 %s：%s" % (dev, "成功" if r.get("ok") else r.get("error"))))
    return logs


def _tool(name):
    for d in ("/usr/local/sbin", "/usr/local/bin", "/usr/sbin", "/usr/bin", "/sbin", "/bin"):
        p = os.path.join(d, name)
        if os.path.exists(p) and os.access(p, os.X_OK):
            return True
    return sh(["sh", "-c", "command -v " + name], timeout=4)[0] == 0


def _confirm_ok(device, confirm):
    return (confirm or "").strip() == os.path.basename(device)


def _guard_destructive(device, confirm):
    if not _dev_valid(device):
        return "设备路径不合法"
    info = _dev_info(device)
    if info is None:
        return "未找到设备（请刷新磁盘列表）"
    if info.get("protected"):
        return "这是系统/Live 磁盘，禁止格式化或擦除"
    if not _confirm_ok(device, confirm):
        return "确认设备名不匹配，已取消"
    return ""


def disk_format(device, fstype, label, confirm):
    err = _guard_destructive(device, confirm)
    if err:
        return {"ok": False, "error": err}
    fstype = (fstype or "").strip().lower()
    tools = {"ext4": "mkfs.ext4", "vfat": "mkfs.vfat", "fat32": "mkfs.vfat",
             "exfat": "mkfs.exfat", "ntfs": "mkfs.ntfs", "swap": "mkswap"}
    if fstype not in tools:
        return {"ok": False, "error": "不支持的文件系统：%s" % fstype}
    if not _tool(tools[fstype]):
        return {"ok": False, "error": "缺少工具 %s，请先在应用中心安装" % tools[fstype]}
    label = re.sub(r"[^0-9A-Za-z _.\-]", "", label or "").strip()
    if fstype == "vfat":
        label = label.upper()[:11]
    elif fstype == "exfat":
        label = label[:15]
    elif fstype == "ntfs":
        label = label[:32]
    else:
        label = label[:16]
    info = _dev_info(device) or {}
    if info.get("mountpoint"):
        r = disk_unmount(device)
        if not r.get("ok"):
            return {"ok": False, "error": "先卸载失败：" + (r.get("error") or "")}
    sh(["sudo", "-n", "wipefs", "-a", device], timeout=15)
    cmd = {
        "ext4": ["sudo", "-n", "mkfs.ext4", "-F", "-L", label, device],
        "vfat": ["sudo", "-n", "mkfs.vfat", "-F", "32", "-n", label, device],
        "fat32": ["sudo", "-n", "mkfs.vfat", "-F", "32", "-n", label, device],
        "exfat": ["sudo", "-n", "mkfs.exfat", "-n", label, device],
        "ntfs": ["sudo", "-n", "mkfs.ntfs", "-F", "-q", "-L", label, device],
        "swap": ["sudo", "-n", "mkswap", "-L", label, device],
    }[fstype]
    code, out = sh(cmd, timeout=180)
    tail = "\n".join((out or "").strip().splitlines()[-6:])
    return {"ok": code == 0, "device": device, "fstype": fstype, "label": label,
            "log": tail, "error": "" if code == 0 else tail[:300]}


def disk_mklabel(device, scheme, confirm):
    if not _dev_valid(device):
        return {"ok": False, "error": "设备路径不合法"}
    info = _dev_info(device)
    if not info or info.get("type") != "disk":
        return {"ok": False, "error": "只能对整块磁盘创建分区表"}
    if info.get("protected"):
        return {"ok": False, "error": "这是系统/Live 磁盘，禁止重建分区表"}
    if not _confirm_ok(device, confirm):
        return {"ok": False, "error": "确认设备名不匹配，已取消"}
    scheme = (scheme or "").lower()
    if scheme not in ("gpt", "msdos"):
        return {"ok": False, "error": "分区表只能是 GPT 或 MBR"}
    logs = _unmount_tree(device)
    sh(["sudo", "-n", "wipefs", "-a", device], timeout=15)
    code, out = sh(["sudo", "-n", "parted", "-s", device, "mklabel", scheme], timeout=40)
    if code != 0:
        return {"ok": False, "error": (out or "").strip()[-300:]}
    if scheme == "gpt":
        code2, out2 = sh(["sudo", "-n", "parted", "-s", device, "mkpart", "plox", "1MiB", "100%"], timeout=60)
    else:
        code2, out2 = sh(["sudo", "-n", "parted", "-s", device, "mkpart", "primary", "1MiB", "100%"], timeout=60)
    sh(["sudo", "-n", "partprobe", device], timeout=15)
    logs.append("创建 %s 分区表并新建整盘分区：%s" % (scheme.upper(), "成功" if code2 == 0 else (out2 or "")[-160:]))
    return {"ok": code2 == 0, "device": device, "scheme": scheme, "log": "\n".join(logs)}


def disk_label(device, label, confirm):
    err = _guard_destructive(device, confirm)
    if err:
        return {"ok": False, "error": err}
    info = _dev_info(device) or {}
    fstype = info.get("fstype", "")
    label = re.sub(r"[^0-9A-Za-z _.\-]", "", label or "").strip()
    cmd = {"ext4": "e2label", "vfat": "fatlabel", "exfat": "exfatlabel", "ntfs": "ntfslabel"}.get(fstype)
    if not cmd:
        return {"ok": False, "error": "该文件系统不支持在线改卷标：%s" % (fstype or "未知")}
    if not _tool(cmd):
        return {"ok": False, "error": "缺少工具 " + cmd}
    if fstype == "vfat":
        label = label.upper()[:11]
    code, out = sh(["sudo", "-n", cmd, device, label], timeout=20)
    return {"ok": code == 0, "device": device, "label": label,
            "log": (out or "").strip()[-200:], "error": "" if code == 0 else (out or "")[-200:]}


def disk_fsck(device):
    if not _dev_valid(device):
        return {"ok": False, "error": "设备路径不合法"}
    info = _dev_info(device) or {}
    fstype = info.get("fstype", "")
    mp = info.get("mountpoint", "")
    if mp:
        return {"ok": False, "error": "请先卸载再检查文件系统"}
    cmd = {"ext4": "e2fsck", "vfat": "fsck.vfat", "exfat": "fsck.exfat", "ntfs": "ntfsfix"}.get(fstype)
    if not cmd:
        return {"ok": False, "error": "不支持检查的文件系统：%s" % (fstype or "未知")}
    args = ["sudo", "-n", cmd]
    if cmd == "e2fsck":
        args += ["-f", "-n"]
    elif cmd == "fsck.vfat":
        args += ["-n"]
    args.append(device)
    code, out = sh(args, timeout=120)
    tail = "\n".join((out or "").strip().splitlines()[-8:])
    return {"ok": code == 0, "device": device, "fstype": fstype, "log": tail,
            "error": "" if code == 0 else tail[:300]}


def disk_wipe(device, confirm):
    err = _guard_destructive(device, confirm)
    if err:
        return {"ok": False, "error": err}
    info = _dev_info(device) or {}
    if info.get("mountpoint"):
        r = disk_unmount(device)
        if not r.get("ok"):
            return {"ok": False, "error": "先卸载失败：" + (r.get("error") or "")}
    code, out = sh(["sudo", "-n", "wipefs", "-a", device], timeout=20)
    return {"ok": code == 0, "device": device, "log": (out or "").strip()[-200:],
            "error": "" if code == 0 else (out or "")[-200:]}


def disk_smart(device):
    if not _dev_valid(device):
        return {"ok": False, "error": "设备路径不合法"}
    if not _tool("smartctl"):
        return {"ok": False, "error": "未安装 smartmontools"}
    code, out = sh(["sudo", "-n", "smartctl", "-a", device], timeout=30)
    return {"ok": True, "device": device, "log": (out or "").strip()[:1600], "rc": code}


def disk_eject(device):
    if not _dev_valid(device):
        return {"ok": False, "error": "设备路径不合法"}
    info = _dev_info(device)
    if not info:
        return {"ok": False, "error": "未找到设备"}
    if info.get("protected"):
        return {"ok": False, "error": "系统磁盘不能弹出"}
    logs = _unmount_tree(device)
    code, out = sh(["udisksctl", "power-off", "-b", device], timeout=25)
    if code != 0:
        code2, out2 = sh(["sudo", "-n", "eject", device], timeout=20)
        code, out = code2, out2
    return {"ok": code == 0, "device": device, "log": "\n".join(logs + [(out or "").strip()[-160:]])}


# ---------------- power ----------------
def power_capabilities():
    """检测休眠/睡眠/热启动能力：ACPI 状态与是否存在非 zram 的磁盘交换区。"""
    states = []
    try:
        with open("/sys/power/state", "r", encoding="utf-8", errors="ignore") as f:
            states = f.read().split()
    except Exception:
        pass
    disk_swap = 0
    swap_total = 0
    try:
        with open("/proc/swaps", "r", encoding="utf-8", errors="ignore") as f:
            lines = f.read().splitlines()[1:]
        for ln in lines:
            cols = ln.split()
            if len(cols) >= 4:
                size = int(cols[2]) * 1024
                swap_total += size
                if "/dev/zram" not in cols[0] and "/dev/loop" not in cols[0]:
                    disk_swap += size
    except Exception:
        pass
    mem_total = 0
    try:
        with open("/proc/meminfo", "r", encoding="utf-8", errors="ignore") as f:
            for ln in f:
                if ln.startswith("MemTotal:"):
                    mem_total = int(ln.split()[1]) * 1024
                    break
    except Exception:
        pass
    return {
        "ok": True,
        "suspend": ("mem" in states or "freeze" in states),
        "hibernate": ("disk" in states and disk_swap >= max(1, int(mem_total * 0.6))),
        "soft_sleep": True,
        "states": states,
        "disk_swap_bytes": disk_swap,
        "swap_total_bytes": swap_total,
        "mem_total_bytes": mem_total,
        "hotstart": True,
    }


def _power_pre_lock():
    """进入睡眠/休眠前尽量锁定会话与保密箱；无账户时由前端锁屏界面处理。"""
    try:
        if _auth_users():
            with AUTH_LOCK:
                for v in AUTH_SESSIONS.values():
                    v["locked"] = True
            _auth_gate_flag(True)
            try:
                _vault_lock()
            except Exception:
                pass
    except Exception:
        pass


def _power_spawn_agent(script, arg=""):
    try:
        cmd = ["sudo", "-n", "/usr/bin/" + script]
        if arg:
            cmd.append(arg)
        subprocess.Popen(cmd, start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False


def system_power(action):
    if action == "hotstart":
        # 只重建桌面壳 / 任务栏 / 后端，保留内核、X 会话、已打开窗口与本地 AI 进程。
        try:
            subprocess.Popen(["/usr/bin/ploxos-hotstart"], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"ok": True, "action": "hotstart", "mode": "warm", "via": "ploxos-hotstart",
                    "message": "正在热启动桌面，已打开窗口会保留"}
        except Exception as e:
            return {"ok": False, "error": str(e)[:160]}
    if action in ("suspend", "sleep", "hibernate"):
        caps = power_capabilities()
        _power_pre_lock()
        if action in ("suspend", "sleep"):
            want_disk = False
        else:
            want_disk = bool(caps.get("hibernate"))
        if want_disk and _power_spawn_agent("ploxos-power-sleep", "disk"):
            return {"ok": True, "action": "hibernate", "mode": "hibernate",
                    "via": "systemd-hibernate",
                    "message": "正在休眠，会话将保存到磁盘交换区…"}
        if caps.get("suspend") and _power_spawn_agent("ploxos-power-sleep", "mem"):
            return {"ok": True, "action": action, "mode": "suspend", "via": "acpi-suspend",
                    "message": ("正在进入休眠（挂起到内存），按电源键或点击即可唤醒…"
                                if action == "hibernate" else "正在进入睡眠，按任意键或点击唤醒…")}
        # Live 环境无磁盘交换且 ACPI 挂起不可用：退化为锁屏 + 熄屏的软件深度休眠。
        return {"ok": True, "action": action, "mode": "soft", "via": "soft-sleep",
                "message": "当前环境不支持系统挂起，已切换为锁屏息屏休眠，点击任意位置唤醒"}
    if action not in ("reboot", "poweroff"):
        return {"ok": False, "error": "unknown action"}
    state = "unknown"
    code, out = sh(["systemctl", "is-system-running"], timeout=6)
    state = (out or "").strip().splitlines()[0] if out.strip() else "unknown"
    if state in ("running", "degraded", "starting", "maintenance"):
        code, log = sh(["sudo", "-n", "systemctl", action], timeout=30)
        if code == 0:
            return {"ok": True, "via": "systemd", "state": state}
    # 兜底：直接调用 poweroff/reboot
    code, log = sh(["sudo", "-n", action], timeout=30)
    if code == 0:
        return {"ok": True, "via": "binary", "state": state}
    msg = (log or "").strip().splitlines()
    return {"ok": False, "error": (msg[-1] if msg else "命令执行失败")[:200],
            "state": state}


# ---------------- audio & disk routes helper ----------------
def net_repair():
    log = []
    code, out = sh(["systemctl", "is-active", "NetworkManager"], timeout=6)
    if "active" not in (out or ""):
        code2, out2 = sh(["sudo", "-n", "systemctl", "start", "NetworkManager"], timeout=30)
        log.append("启动 NetworkManager：%s" % ("成功" if code2 == 0 else out2.strip()[:80]))
        time.sleep(1.5)
    code, out = sh(["sudo", "-n", "nmcli", "radio", "all", "on"], timeout=15)
    log.append("打开无线/网络开关：%s" % ("成功" if code == 0 else out.strip()[:80]))
    devs = net_devices().get("devices", [])
    for d in devs:
        if d.get("type") == "ethernet" and d.get("state") not in ("connected", "unmanaged"):
            c, o = sh(["sudo", "-n", "nmcli", "device", "connect", d["device"]], timeout=45)
            log.append("有线 %s：%s" % (d["device"], "已连接" if c == 0 else o.strip()[:80]))
    return {"ok": True, "log": "\n".join(log), "devices": net_devices()}


def _run_nmcli(args, timeout=40):
    try:
        p = subprocess.run(["nmcli"] + args, capture_output=True, text=True, timeout=timeout)
        if p.returncode == 0:
            return p
        low = ((p.stderr or "") + (p.stdout or "")).lower()
        if any(k in low for k in ("not authorized", "insufficient", "permission", "polkit")):
            return subprocess.run(["sudo", "-n", "nmcli"] + args, capture_output=True,
                                  text=True, timeout=timeout)
        return p
    except Exception:
        try:
            return subprocess.run(["sudo", "-n", "nmcli"] + args, capture_output=True,
                                  text=True, timeout=timeout)
        except Exception:
            return None


def _split_nmcli(line):
    # nmcli -t 用 \: 转义字段内的冒号
    parts = re.split(r"(?<!\\):", line.rstrip("\n"))
    return [x.replace("\\:", ":") for x in parts]


def wifi_networks(scan=True):
    radio = _run_nmcli(["-t", "-f", "WIFI", "radio"], timeout=5)
    wifi_on = bool(radio and "enabled" in radio.stdout)
    args = ["-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "device", "wifi", "list"]
    if scan:
        args.append("--rescan")
        args.append("yes")
    r = _run_nmcli(args, timeout=35)
    if r is None:
        return {"ok": False, "wifi": wifi_on, "networks": [], "error": "NetworkManager 未安装（缺少 nmcli）"}
    if r.returncode != 0:
        err = (r.stderr or "").strip().splitlines()
        return {"ok": False, "wifi": wifi_on, "networks": [],
                "error": _nm_err(err[-1]) if err else "nmcli failed"}
    seen = {}
    for line in r.stdout.splitlines():
        p = _split_nmcli(line)
        if len(p) < 4:
            continue
        inuse, ssid, signal, sec = p[0], p[1], p[2], p[3]
        if not ssid:
            continue
        try:
            sig = int(signal)
        except Exception:
            sig = 0
        cur = seen.get(ssid)
        if cur is None or sig > cur["signal"]:
            seen[ssid] = {"ssid": ssid, "signal": sig,
                          "security": sec.strip(), "active": inuse.strip() == "*"}
    nets = sorted(seen.values(), key=lambda n: (-n["active"], -n["signal"]))
    return {"ok": True, "wifi": wifi_on, "networks": nets}


def net_ip():
    try:
        out = subprocess.check_output(["hostname", "-I"], text=True, timeout=3).split()
        for addr in out:
            if ":" not in addr and not addr.startswith("127."):
                return addr
        return out[0] if out else ""
    except Exception:
        return ""


def _nm_err(text):
    low = (text or "").lower()
    if "nmclient" in low or "could not connect" in low or "no such file or directory" in low or "command not found" in low:
        return "NetworkManager 未运行（无法连接系统总线）"
    return (text or "").strip()


def net_devices():
    r = _run_nmcli(["-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device", "status"], timeout=8)
    out = []
    err = ""
    if r is None:
        err = "nmcli 不可用（NetworkManager 未安装或未运行）"
    elif r.returncode != 0:
        err = ((r.stderr or "") + (r.stdout or "")).strip().splitlines()
        err = err[-1] if err else "nmcli 执行失败"
    else:
        for line in r.stdout.splitlines():
            p = _split_nmcli(line)
            if len(p) >= 4:
                out.append({"device": p[0], "type": p[1], "state": p[2], "connection": p[3]})
    return {"ok": not err, "devices": out, "ip": net_ip(), "error": _nm_err(err)}


def wired_up():
    devs = net_devices()["devices"]
    eth = next((d for d in devs if d["type"] == "ethernet"), None)
    if not eth:
        return {"ok": False, "error": "未找到有线网卡"}
    r = _run_nmcli(["device", "connect", eth["device"]], timeout=45)
    if r and r.returncode == 0:
        return {"ok": True, "device": eth["device"]}
    err = ((r.stderr or r.stdout) if r else "nmcli unavailable").strip().splitlines()
    return {"ok": False, "error": (err[-1] if err else "连接失败")[:160]}


def wifi_connect(ssid, password):
    ssid = (ssid or "").strip()
    if not ssid:
        return {"ok": False, "error": "missing ssid"}
    _run_nmcli(["radio", "wifi", "on"], timeout=6)
    cmd = ["device", "wifi", "connect", ssid]
    if password:
        cmd += ["password", password]
    r = _run_nmcli(cmd, timeout=60)
    if r is None:
        return {"ok": False, "error": "NetworkManager 未安装（缺少 nmcli）"}
    if r.returncode == 0:
        return {"ok": True, "ssid": ssid}
    err = (r.stderr or r.stdout or "").strip().splitlines()
    return {"ok": False, "error": (err[-1] if err else "connect failed")[:160]}


# ---------------- time & date ----------------
TIME_CFG = "/etc/ploxos/time.json"
TZ_CHOICES = [
    ("Asia/Shanghai", "中国标准时间 · 北京/上海/广州"),
    ("Asia/Chongqing", "中国标准时间 · 重庆"),
    ("Asia/Urumqi", "中国标准时间 · 乌鲁木齐"),
    ("Asia/Hong_Kong", "香港时间"),
    ("Asia/Macau", "澳门时间"),
    ("Asia/Taipei", "台北时间"),
    ("Asia/Tokyo", "日本标准时间 · 东京"),
    ("Asia/Seoul", "韩国标准时间 · 首尔"),
    ("Asia/Singapore", "新加坡时间"),
    ("Asia/Bangkok", "中南半岛时间 · 曼谷"),
    ("Asia/Kolkata", "印度标准时间"),
    ("Asia/Dubai", "海湾时间 · 迪拜"),
    ("Europe/London", "英国时间 · 伦敦"),
    ("Europe/Paris", "中欧时间 · 巴黎/柏林"),
    ("Europe/Moscow", "莫斯科时间"),
    ("America/New_York", "美国东部时间 · 纽约"),
    ("America/Chicago", "美国中部时间 · 芝加哥"),
    ("America/Denver", "美国山地时间 · 丹佛"),
    ("America/Los_Angeles", "美国太平洋时间 · 洛杉矶"),
    ("America/Sao_Paulo", "巴西时间 · 圣保罗"),
    ("Australia/Sydney", "澳大利亚东部时间 · 悉尼"),
    ("Pacific/Auckland", "新西兰时间 · 奥克兰"),
    ("UTC", "协调世界时 UTC"),
]


def _read_json_file(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {} if default is None else default


def _write_root_json(path, obj):
    try:
        sh(["sudo", "-n", "mkdir", "-p", os.path.dirname(path)], timeout=8)
        code, _out = sh(["sudo", "-n", "tee", path], timeout=10,
                        input_text=json.dumps(obj, ensure_ascii=False, indent=2))
        sh(["sudo", "-n", "chmod", "644", path], timeout=6)
        return code == 0
    except Exception:
        return False


def _time_cfg():
    cfg = _read_json_file(TIME_CFG, {})
    if not isinstance(cfg, dict):
        cfg = {}
    cfg.setdefault("auto", True)
    cfg.setdefault("tz", "Asia/Shanghai")
    cfg.setdefault("rtc_local", False)
    return cfg


def _system_tz():
    alias = {"PRC": "Asia/Shanghai", "ROC": "Asia/Taipei", "HKT": "Asia/Hong_Kong",
             "Japan": "Asia/Tokyo", "Singapore": "Asia/Singapore", "GB": "Europe/London"}
    tz = ""
    # 以 /etc/localtime 的真实指向为准；timedatectl 只改它，/etc/timezone 可能是旧值
    try:
        real = os.path.realpath("/etc/localtime")
        if "zoneinfo/" in real:
            tz = real.split("zoneinfo/", 1)[1]
    except Exception:
        pass
    if not tz:
        try:
            with open("/etc/timezone", encoding="utf-8") as f:
                tz = f.read().strip()
        except Exception:
            pass
    return alias.get(tz, tz or "UTC")


def _timedatectl(prop):
    code, out = sh(["timedatectl", "show", "-p", prop, "--value"], timeout=5)
    return out.strip() if code == 0 else ""


def _rtc_is_local():
    try:
        with open("/etc/adjtime", encoding="utf-8") as f:
            lines = [x.strip() for x in f if x.strip()]
        return bool(lines) and lines[-1].upper() == "LOCAL"
    except Exception:
        return False


def time_status():
    cfg = _time_cfg()
    try:
        time.tzset()  # 时区被 timedatectl 修改后，长驻进程必须重新加载，否则偏移量仍是旧值
    except Exception:
        pass
    now = datetime.now().astimezone()
    off = now.utcoffset()
    return {
        "ok": True,
        "epoch": int(time.time()),
        "iso": now.isoformat(timespec="seconds"),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "tz": _system_tz(),
        "tz_label": dict(TZ_CHOICES).get(_system_tz(), _system_tz()),
        "offset": int(off.total_seconds()) if off else 0,
        "offset_text": "UTC%+d" % (int(off.total_seconds()) // 3600) if off else "UTC",
        "auto": bool(cfg.get("auto", True)),
        "rtc_local": _rtc_is_local(),
        "ntp_enabled": _timedatectl("NTP").lower() == "yes",
        "ntp_synced": _timedatectl("NTPSynchronized").lower() == "yes",
        "zones": [{"id": z, "label": l} for z, l in TZ_CHOICES],
    }


def _valid_tz(tz):
    tz = (tz or "").strip()
    if not tz or len(tz) > 64 or ".." in tz or tz.startswith("/"):
        return False
    if not re.fullmatch(r"[A-Za-z0-9_+\-/]+", tz):
        return False
    return os.path.exists("/usr/share/zoneinfo/" + tz)


def time_set_tz(tz):
    if not _valid_tz(tz):
        return {"ok": False, "error": "无效的时区"}
    code, out = sh(["sudo", "-n", "timedatectl", "set-timezone", tz], timeout=12)
    if code != 0:
        target = "/usr/share/zoneinfo/" + tz
        code2, out2 = sh(["sudo", "-n", "ln", "-sf", target, "/etc/localtime"], timeout=8)
        if code2 != 0:
            return {"ok": False, "error": (out or out2 or "设置失败")[:200]}
    # 无论走哪条路径都同步 /etc/timezone，避免状态读取到旧时区
    sh(["sudo", "-n", "sh", "-c", "printf '%s\\n' \"$1\" | tee /etc/timezone >/dev/null", "_", tz], timeout=8)
    cfg = _time_cfg()
    cfg["tz"] = tz
    _write_root_json(TIME_CFG, cfg)
    return {"ok": True, "status": time_status()}


def _apply_epoch(epoch):
    epoch = int(epoch)
    code, out = sh(["sudo", "-n", "date", "-s", "@%d" % epoch], timeout=8)
    if code != 0:
        return False, out
    # 同步硬件时钟；失败不影响系统时间
    sh(["sudo", "-n", "hwclock", "--systohc"], timeout=10)
    return True, ""


def time_set_epoch(epoch):
    cfg = _time_cfg()
    if cfg.get("auto", True):
        return {"ok": False, "error": "自动校时已开启，请先关闭再手动修改"}
    try:
        epoch = int(epoch)
    except Exception:
        return {"ok": False, "error": "时间格式错误"}
    if abs(epoch - time.time()) > 86400 * 366 * 50:
        return {"ok": False, "error": "时间超出合理范围"}
    ok, err = _apply_epoch(epoch)
    if not ok:
        return {"ok": False, "error": (err or "设置失败")[:200]}
    return {"ok": True, "status": time_status()}


def time_set_auto(on):
    cfg = _time_cfg()
    cfg["auto"] = bool(on)
    _write_root_json(TIME_CFG, cfg)
    sh(["sudo", "-n", "timedatectl", "set-ntp", "true" if on else "false"], timeout=8)
    if on:
        sh(["sudo", "-n", "systemctl", "start", "ploxos-time-sync.service"], timeout=20)
    return {"ok": True, "status": time_status()}


def time_set_rtc_local(on):
    try:
        with open("/etc/adjtime", encoding="utf-8") as f:
            lines = [x.rstrip("\n") for x in f]
    except Exception:
        lines = ["0.0 0 0.0", "0", "UTC"]
    while len(lines) < 3:
        lines.append("0" if len(lines) == 1 else "UTC")
    lines[2] = "LOCAL" if on else "UTC"
    code, out = sh(["sudo", "-n", "tee", "/etc/adjtime"], timeout=8, input_text="\n".join(lines) + "\n")
    if code != 0:
        return {"ok": False, "error": (out or "写入失败")[:200]}
    cfg = _time_cfg()
    cfg["rtc_local"] = bool(on)
    _write_root_json(TIME_CFG, cfg)
    sh(["sudo", "-n", "hwclock", "--hctosys"], timeout=10)
    return {"ok": True, "status": time_status()}


def _http_date(host):
    req = urllib.request.Request(host, method="HEAD", headers={"User-Agent": "ploxOS-time/1.0"})
    with urllib.request.urlopen(req, timeout=6) as r:
        raw = r.headers.get("Date")
    if not raw:
        raise ValueError("no Date header")
    dt = parsedate_to_datetime(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


def time_sync():
    cfg = _time_cfg()
    before = time.time()
    hosts = [
        "http://connect.rom.miui.com/generate_204",
        "http://cp.cloudflare.com",
        "http://www.baidu.com",
    ]
    last = ""
    for h in hosts:
        try:
            srv = _http_date(h)
        except Exception as e:
            last = "%s: %s" % (h, e)
            continue
        drift = srv - time.time()
        applied = False
        if cfg.get("auto", True) and abs(drift) >= 2:
            ok, err = _apply_epoch(srv)
            applied = ok
            if not ok:
                return {"ok": False, "error": (err or "校时失败")[:200], "source": h,
                        "drift": round(drift, 2)}
        return {"ok": True, "source": h, "drift": round(drift, 2), "applied": applied,
                "before": int(before), "after": int(time.time())}
    return {"ok": False, "error": "无法连接授时服务器：" + last[:160]}


# ---------------- device extra (settings) ----------------
def _read_first(path, default=""):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return default


def battery_status():
    import glob
    for d in sorted(glob.glob("/sys/class/power_supply/BAT*")):
        return {"present": True,
                "capacity": int(_read_first(d + "/capacity", "0") or 0),
                "status": _read_first(d + "/status", "Unknown"),
                "model": _read_first(d + "/model_name", "")}
    return {"present": False, "capacity": 0, "status": "未检测到电池", "model": ""}


def bluetooth_status():
    code, out = sh(["bluetoothctl", "show"], timeout=6)
    if code != 0:
        return {"ok": False, "available": False, "powered": False,
                "error": "未安装蓝牙工具或没有适配器"}
    powered = "Powered: yes" in out
    ctrl = ""
    for line in out.splitlines():
        if line.startswith("Controller "):
            ctrl = line.split()[1]
            break
    return {"ok": True, "available": bool(ctrl), "powered": powered, "controller": ctrl}


def bluetooth_power(on):
    st = bluetooth_status()
    if not st.get("available"):
        return {"ok": False, "error": "未检测到蓝牙适配器"}
    code, out = sh(["bluetoothctl", "power", "on" if on else "off"], timeout=10)
    return {"ok": code == 0, "error": "" if code == 0 else out[-160:]}


def wifi_power(on):
    code, out = sh(["nmcli", "radio", "wifi", "on" if on else "off"], timeout=15)
    return {"ok": code == 0, "error": "" if code == 0 else out[-160:]}


def firewall_status():
    code, out = sh(["ufw", "status"], timeout=8)
    if code != 0:
        return {"available": False, "active": False, "text": "未安装 ufw"}
    active = "Status: active" in out
    return {"available": True, "active": active, "text": out.strip()[:400]}


def display_info():
    code, out = sh(["xrandr", "--current"], timeout=6)
    res = ""
    rate = ""
    m = re.search(r"\*?(\d+x\d+)\s+([\d.]+)\*", out or "")
    if m:
        res, rate = m.group(1), m.group(2)
    return {"resolution": res, "rate": rate}


def device_extra():
    return {"ok": True, "battery": battery_status(), "bluetooth": bluetooth_status(),
            "firewall": firewall_status(), "display": display_info(),
            "cpu": _read_first("/proc/cpuinfo", "").split("model name")[-1].split(":")[-1].strip()[:80] if "model name" in _read_first("/proc/cpuinfo", "") else "",
            "ime": {"fcitx": bool(shutil.which("fcitx5")), "engine": "Fcitx5 · 拼音"},
            "wifi_power": sh(["nmcli", "radio", "wifi"], timeout=6)[1].strip() == "enabled"}


# ---------------- display ----------------
DISPLAY_CFG = "/etc/ploxos/display.json"


def _xrandr_output():
    code, out = sh(["xrandr", "--query"], timeout=6)
    if code != 0:
        return ""
    for line in out.splitlines():
        if " connected" in line:
            return line.split()[0]
    return ""


def display_status():
    cfg = _read_json_file(DISPLAY_CFG, {})
    out = _xrandr_output()
    return {"ok": True, "output": out, "brightness": float(cfg.get("brightness", 1.0)),
            "available": bool(out)}


def display_set_brightness(value):
    try:
        v = max(0.35, min(1.0, float(value)))
    except Exception:
        return {"ok": False, "error": "亮度值无效"}
    out = _xrandr_output()
    if not out:
        return {"ok": False, "error": "没有可调节的显示输出"}
    code, msg = sh(["xrandr", "--output", out, "--brightness", "%.2f" % v], timeout=6)
    if code != 0:
        return {"ok": False, "error": (msg or "xrandr 失败")[:200]}
    cfg = _read_json_file(DISPLAY_CFG, {})
    cfg["brightness"] = v
    _write_root_json(DISPLAY_CFG, cfg)
    return {"ok": True, "brightness": v, "output": out}


# ---------------- system update ----------------
UPDATE_CFG = "/etc/ploxos/update.json"
UPDATE_STATE = "/var/lib/ploxos/update-state.json"
UPDATE_MANIFEST = "https://raw.githubusercontent.com/sishangqu/ploxOS/main/update.json"
UPDATE_JOB = {"running": False, "ok": None, "action": "", "stage": "", "pct": 0,
              "log": "", "upgradable": 0, "latest": "", "notes": ""}
UPDATE_LOCK = threading.Lock()
_update_last = [0.0]


def _update_log(line):
    UPDATE_JOB["log"] = (UPDATE_JOB["log"] + line + "\n")[-16000:]


def _update_view():
    return {k: UPDATE_JOB.get(k) for k in
            ("running", "ok", "action", "stage", "pct", "upgradable", "latest", "notes")}


def current_version():
    vers = {"version": "4.67", "pretty": "ploxOS v4.67 (Mira)", "build": "", "kernel": os.uname().release}
    try:
        with open("/etc/os-release", encoding="utf-8") as f:
            for line in f:
                if "=" not in line:
                    continue
                k, v = line.strip().split("=", 1)
                v = v.strip().strip('"')
                if k == "NOVAOS_VERSION":
                    vers["version"] = v
                elif k == "PRETTY_NAME":
                    vers["pretty"] = v
                elif k == "BUILD_ID":
                    vers["build"] = v
    except Exception:
        pass
    return vers


def _update_cfg():
    cfg = _read_json_file(UPDATE_CFG, {})
    if not isinstance(cfg, dict):
        cfg = {}
    cfg.setdefault("channel", "stable")
    cfg.setdefault("auto", False)
    return cfg


def _apt_upgradable():
    code, out = sh(["apt", "list", "--upgradable"], timeout=30)
    if code != 0:
        return 0
    return sum(1 for line in out.splitlines() if "/" in line and "upgradable from" in line)


def _ver_tuple(v):
    nums = re.findall(r"\d+", v or "")
    return tuple(int(x) for x in nums[:4]) if nums else (0,)


def _fetch_manifest():
    try:
        req = urllib.request.Request(UPDATE_MANIFEST, headers={"User-Agent": "ploxOS-update/1.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read().decode("utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def update_status():
    cfg = _update_cfg()
    cur = current_version()
    state = _read_json_file(UPDATE_STATE, {})
    return {"ok": True, "current": cur, "channel": cfg.get("channel", "stable"),
            "auto": bool(cfg.get("auto", False)), "job": _update_view(),
            "upgradable": int(state.get("upgradable", 0) or 0),
            "last_check": state.get("last_check", 0),
            "latest": state.get("latest", ""), "notes": state.get("notes", "")}


def _update_run(cmd, stage_prefix="", index_mode=False):
    env = dict(os.environ)
    env["DEBIAN_FRONTEND"] = "noninteractive"
    env["LANG"] = "C.UTF-8"
    _update_log("$ " + " ".join(cmd))
    gets = [0]
    unpack = [0]
    setup = [0]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, bufsize=1, env=env)
        for raw in proc.stdout:
            line = raw.rstrip("\n")
            if not line.strip():
                continue
            _update_log(line)
            if index_mode and line.startswith("Get:"):
                gets[0] += 1
                UPDATE_JOB.update(pct=min(28, 5 + gets[0] * 3))
            elif line.startswith("Unpacking "):
                unpack[0] += 1
                UPDATE_JOB.update(stage="解包 %d" % unpack[0], pct=min(70, 30 + unpack[0] * 2))
            elif line.startswith("Setting up "):
                setup[0] += 1
                UPDATE_JOB.update(stage="配置 " + line[11:][:40], pct=min(95, 70 + setup[0]))
            elif line.startswith("Processing triggers"):
                UPDATE_JOB.update(stage="收尾", pct=96)
            elif line.startswith("Need to get") or line.startswith("Fetched "):
                UPDATE_JOB.update(pct=max(30, UPDATE_JOB.get("pct", 0)))
        proc.wait(timeout=600)
        return proc.returncode == 0, ""
    except Exception as e:
        _update_log("错误：%s" % e)
        return False, str(e)


def _update_worker(action):
    UPDATE_JOB.update(running=True, ok=None, action=action, stage="准备", pct=2,
                      upgradable=0, latest="", notes="")
    ok = False
    try:
        if action == "check":
            UPDATE_JOB.update(stage="更新软件索引", pct=3)
            ok, _ = _update_run(["sudo", "-n", "apt-get", "update"], index_mode=True)
            if not ok:
                UPDATE_JOB.update(running=False, ok=False, stage="索引更新失败", pct=100)
                _update_log("软件索引更新失败，请检查网络。")
                return
            UPDATE_JOB.update(stage="检查可用更新", pct=45)
            n = _apt_upgradable()
            UPDATE_JOB.update(stage="检查系统镜像", pct=70)
            man = _fetch_manifest()
            cur = current_version()["version"]
            latest = ""
            notes = ""
            if man:
                latest = str(man.get("version", "") or "")
                notes = str(man.get("notes", "") or "")
                if latest and _ver_tuple(latest) > _ver_tuple(cur):
                    UPDATE_JOB.update(stage="发现新版本 " + latest, pct=90)
                else:
                    latest = cur
            state = {"upgradable": n, "last_check": int(time.time()),
                     "latest": latest, "notes": notes}
            _write_root_json(UPDATE_STATE, state)
            UPDATE_JOB.update(upgradable=n, latest=latest, notes=notes,
                              stage="完成", pct=100, running=False, ok=True)
            _update_log("检查完成：%d 个软件包可更新。" % n)
            return
        # upgrade
        UPDATE_JOB.update(stage="准备升级", pct=5)
        ok, _ = _update_run(["sudo", "-n", "apt-get", "upgrade", "-y"])
        if not ok:
            _update_log("升级失败，可能是只读介质或磁盘空间不足。")
        UPDATE_JOB.update(running=False, ok=ok, stage=("完成" if ok else "失败"),
                          pct=100 if ok else UPDATE_JOB.get("pct", 0))
        if ok:
            n = _apt_upgradable()
            UPDATE_JOB.update(upgradable=n)
            _update_log("系统软件包升级完成，剩余可更新 %d 个。" % n)
    except Exception as e:
        _update_log("任务异常：%s" % e)
        UPDATE_JOB.update(running=False, ok=False, stage="失败")


def update_start(action):
    action = action or "check"
    if action not in ("check", "upgrade"):
        return {"ok": False, "error": "不支持的操作"}
    if not UPDATE_LOCK.acquire(blocking=False):
        return {"ok": False, "error": "已有更新任务在运行"}
    try:
        UPDATE_JOB.update(running=True, ok=None, action=action, stage="准备", pct=1, log="")
        threading.Thread(target=lambda: (_update_worker(action), UPDATE_LOCK.release()),
                         daemon=True).start()
        return {"ok": True}
    except Exception as e:
        UPDATE_LOCK.release()
        return {"ok": False, "error": str(e)}


def update_set_config(channel=None, auto=None):
    cfg = _update_cfg()
    if channel in ("stable", "beta"):
        cfg["channel"] = channel
    if auto is not None:
        cfg["auto"] = bool(auto)
    _write_root_json(UPDATE_CFG, cfg)
    return {"ok": True, "channel": cfg["channel"], "auto": cfg["auto"]}

# ---------------- users, login & lock screen ----------------
AUTH_DIR = os.path.join(HOME, ".config", "ploxos")
AUTH_USERS = os.path.join(AUTH_DIR, "users.json")
AUTH_FACE_DIR = os.path.join(AUTH_DIR, "faces")
AUTH_COOKIE = "ploxos_session"
AUTH_LOCK = threading.Lock()
AUTH_BIO_LOCK = threading.Lock()
AUTH_SESSIONS = {}
AUTH_FAILS = {}
AUTH_AVATAR_COLORS = ["#5b6cff", "#12a594", "#e0673f", "#9b5de5", "#2f80ed", "#d9488b"]
AUTH_OPEN_GET = {
    "/api/health", "/api/desk", "/api/stats", "/api/weather", "/api/time",
    "/api/ai/status", "/api/guard/status", "/api/audio", "/api/media/stream", "/api/power/capabilities",
    "/api/browser/search",
}
AUTH_OPEN_ANY = {
    "/api/auth/status", "/api/auth/login", "/api/auth/unlock",
    "/api/auth/logout", "/api/auth/caps", "/api/shell/ready",
    "/api/browser/ai", "/api/browser/ai/progress",
}
SHELL_READY_FLAG = "/tmp/ploxos-shell-ready"
BOOT_LOG = "/tmp/ploxos-boot.log"


def boot_mark(name):
    """把启动里程碑（epoch 毫秒）追加到 /tmp/ploxos-boot.log，用于冷启动对比。"""
    try:
        with open(BOOT_LOG, "a") as f:
            f.write("%s_epoch_ms=%d\n" % (name, int(time.time() * 1000)))
    except Exception:
        pass
AUTH_FACE_HELPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ploxos-face.py")
AUTH_GATE_FLAG = "/tmp/ploxos-gate"
OS_USER = pwd.getpwuid(os.getuid()).pw_name


def _auth_gate_flag(on):
    """登录页/锁屏时隐藏原生任务栏，并让桌面壳铺满全屏。"""
    try:
        if on:
            with open(AUTH_GATE_FLAG, "w") as f:
                f.write(str(int(time.time())))
            os.chmod(AUTH_GATE_FLAG, 0o644)
        elif os.path.exists(AUTH_GATE_FLAG):
            os.remove(AUTH_GATE_FLAG)
    except Exception:
        pass


def _auth_new_db():
    return {"version": 1, "users": []}


def _auth_load():
    try:
        with open(AUTH_USERS, encoding="utf-8") as f:
            db = json.load(f)
        if not isinstance(db, dict) or not isinstance(db.get("users"), list):
            return _auth_new_db()
        return db
    except Exception:
        return _auth_new_db()


def _auth_save(db):
    os.makedirs(AUTH_DIR, mode=0o700, exist_ok=True)
    tmp = AUTH_USERS + ".%d.tmp" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    os.chmod(tmp, 0o600)
    os.replace(tmp, AUTH_USERS)
    try:
        with _AUTH_USERS_LOCK:
            _AUTH_USERS_CACHE["key"] = None
    except Exception:
        pass


def _auth_public(u):
    if not u:
        return None
    return {
        "id": u.get("id"), "name": u.get("name"), "display": u.get("display") or u.get("name"),
        "role": u.get("role", "user"), "avatar": u.get("avatar") or (u.get("display") or "?")[:1].upper(),
        "color": u.get("color") or "#5b6cff", "fingerprint": bool(u.get("fingerprint")),
        "face": bool(u.get("face")), "has_password": bool(u.get("password")),
        "created": u.get("created"), "last_login": u.get("last_login"),
    }


def _auth_find(db, uid):
    for u in db.get("users") or []:
        if u.get("id") == uid:
            return u
    return None


_AUTH_USERS_LOCK = threading.Lock()
_AUTH_USERS_CACHE = {"key": None, "at": 0.0, "users": []}


def _auth_users():
    """读取账户列表；按文件 mtime/size 缓存 2 秒，避免每个 API 请求都读盘解析 JSON。"""
    try:
        st = os.stat(AUTH_USERS)
        key = (st.st_mtime_ns, st.st_size)
    except OSError:
        key = None
    now = time.time()
    with _AUTH_USERS_LOCK:
        c = _AUTH_USERS_CACHE
        if c["key"] == key and (key is None or now - c["at"] < 2.0):
            return list(c["users"])
    users = _auth_load().get("users") or []
    with _AUTH_USERS_LOCK:
        _AUTH_USERS_CACHE.update(key=key, at=now, users=list(users))
    return list(users)


def _auth_hash(password, salt=None, iterations=200000):
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), iterations)
    return {"algo": "pbkdf2_sha256", "iterations": iterations, "salt": salt,
            "hash": dk.hex()}


def _auth_verify_hash(password, rec):
    if not isinstance(rec, dict) or not rec.get("salt") or not rec.get("hash"):
        return False
    try:
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                 bytes.fromhex(rec["salt"]), int(rec.get("iterations") or 200000))
        return hmac.compare_digest(dk.hex(), rec["hash"])
    except Exception:
        return False


def _auth_token_from_cookie(header):
    if not header:
        return ""
    for part in header.split(";"):
        k, _, v = part.strip().partition("=")
        if k == AUTH_COOKIE:
            return v.strip()
    return ""


def _auth_current(cookie_header):
    token = _auth_token_from_cookie(cookie_header)
    if not token:
        return None, ""
    now = time.time()
    with AUTH_LOCK:
        sess = AUTH_SESSIONS.get(token)
        if not sess:
            return None, ""
        if now - sess.get("created", now) > 7 * 86400:
            AUTH_SESSIONS.pop(token, None)
            return None, ""
        sess["seen"] = now
        return dict(sess), token


def _auth_new_session(uid):
    token = secrets.token_urlsafe(32)
    now = time.time()
    with AUTH_LOCK:
        for k in [k for k, v in AUTH_SESSIONS.items() if now - v.get("created", now) > 7 * 86400]:
            AUTH_SESSIONS.pop(k, None)
        AUTH_SESSIONS[token] = {"uid": uid, "created": now, "seen": now, "locked": False}
    _auth_gate_flag(False)
    return token


def _auth_drop_sessions(uid=None, token=None):
    with AUTH_LOCK:
        if token:
            AUTH_SESSIONS.pop(token, None)
        if uid:
            for k in [k for k, v in AUTH_SESSIONS.items() if v.get("uid") == uid]:
                AUTH_SESSIONS.pop(k, None)


def _auth_fail_block(uid):
    now = time.time()
    arr = [t for t in AUTH_FAILS.get(uid, []) if now - t < 60]
    AUTH_FAILS[uid] = arr
    return len(arr) >= 5


def _auth_fail_note(uid):
    AUTH_FAILS.setdefault(uid, []).append(time.time())


def _auth_fail_clear(uid):
    AUTH_FAILS.pop(uid, None)


_AUTH_CAPS_CACHE = {"t": 0.0, "v": None}


def _auth_caps(force=False):
    now = time.time()
    if not force and _AUTH_CAPS_CACHE["v"] is not None and now - _AUTH_CAPS_CACHE["t"] < 12:
        return _AUTH_CAPS_CACHE["v"]
    fp_available = bool(shutil.which("fprintd-verify") and shutil.which("fprintd-list"))
    fp_enrolled = False
    fp_detail = "未安装 fprintd，无法使用指纹"
    if fp_available:
        try:
            p = subprocess.run(["fprintd-list", OS_USER], capture_output=True, text=True, timeout=2)
            out = ((p.stdout or "") + (p.stderr or "")).lower()
            if "no fingerprints" in out or "没有" in out:
                fp_detail = "已安装 fprintd，但尚未录入指纹"
            elif "finger" in out:
                fp_enrolled = True
                fp_detail = "指纹传感器已就绪，已录入指纹"
            else:
                fp_detail = "未检测到指纹传感器"
        except Exception:
            fp_detail = "指纹服务不可用（fprintd 未响应）"
    cameras = sorted(glob.glob("/dev/video*"))
    cam_available = bool(cameras and shutil.which("fswebcam"))
    has_cv2 = importlib.util.find_spec("cv2") is not None
    face_ready = bool(cam_available and has_cv2)
    if not cameras:
        cam_detail = "未检测到摄像头（/dev/video*）"
    elif not shutil.which("fswebcam"):
        cam_detail = "检测到摄像头，但缺少采集组件 fswebcam"
    elif not has_cv2:
        cam_detail = "检测到摄像头，但缺少人脸识别组件 OpenCV"
    else:
        cam_detail = "摄像头已就绪，可进行人脸录入与登录"
    caps = {
        "fingerprint": {"available": fp_available, "enrolled": fp_enrolled, "detail": fp_detail},
        "camera": {"available": cam_available, "face_ready": face_ready,
                   "device": cameras[0] if cameras else "", "detail": cam_detail},
    }
    _AUTH_CAPS_CACHE["t"] = now
    _AUTH_CAPS_CACHE["v"] = caps
    return caps


def _auth_caps_placeholder():
    """v4.24：首次启动不等 fprintd/摄像头探测，先返回占位；后台预热完成后自动补齐。"""
    cameras = sorted(glob.glob("/dev/video*"))
    fp_available = bool(shutil.which("fprintd-verify") and shutil.which("fprintd-list"))
    cam_available = bool(cameras and shutil.which("fswebcam"))
    return {
        "fingerprint": {"available": fp_available, "enrolled": False,
                        "detail": "正在后台检测指纹传感器…" if fp_available else "未安装 fprintd，无法使用指纹"},
        "camera": {"available": cam_available, "face_ready": False,
                   "device": cameras[0] if cameras else "",
                   "detail": "正在后台检测摄像头…" if cam_available else "未检测到摄像头（/dev/video*）"},
    }


def _auth_status(cookie_header):
    db = _auth_load()
    users = db.get("users") or []
    if not users and _AUTH_CAPS_CACHE["v"] is None:
        caps = _auth_caps_placeholder()
    else:
        caps = _auth_caps()
    if not users:
        _auth_gate_flag(False)
        guest = {"id": "guest", "name": "nova", "display": "Nova", "role": "admin",
                 "avatar": "N", "color": "#5b6cff", "guest": True,
                 "fingerprint": False, "face": False, "has_password": False}
        return {"ok": True, "needs_setup": True, "auto": True, "logged_in": True,
                "locked": False, "user": guest, "users": [], "caps": caps,
                "os_user": OS_USER}
    sess, token = _auth_current(cookie_header)
    u = _auth_find(db, sess.get("uid")) if sess else None
    if not u:
        _auth_gate_flag(True)
        return {"ok": True, "needs_setup": False, "auto": False, "logged_in": False,
                "locked": False, "user": None, "users": [_auth_public(x) for x in users],
                "caps": caps, "os_user": OS_USER}
    return {"ok": True, "needs_setup": False, "auto": False, "logged_in": True,
            "locked": bool(sess.get("locked")), "user": _auth_public(u),
            "users": [_auth_public(x) for x in users], "caps": caps,
            "os_user": OS_USER}


def _camera_capture(path):
    if not shutil.which("fswebcam"):
        return False, "未安装摄像头采集组件 fswebcam"
    cameras = sorted(glob.glob("/dev/video*"))
    if not cameras:
        return False, "未检测到摄像头"
    last = ""
    for dev in cameras[:3]:
        cmd = ["fswebcam", "-d", dev, "-r", "640x480", "-S", "2", "-F", "2",
               "--no-banner", "--jpeg", "88", path]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            if p.returncode == 0 and os.path.isfile(path) and os.path.getsize(path) > 1024:
                return True, dev
            last = ((p.stderr or p.stdout or "").strip().splitlines() or ["采集失败"])[-1]
        except Exception as e:
            last = str(e)
    return False, last or "摄像头采集失败"


def _face_helper(action, model, jpgs=None):
    if not os.path.isfile(AUTH_FACE_HELPER):
        return {"ok": False, "error": "人脸识别组件缺失"}
    cmd = [sys.executable, AUTH_FACE_HELPER, action, model] + list(jpgs or [])
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=40)
        if not p.stdout.strip():
            return {"ok": False, "error": (p.stderr or "人脸组件无输出").strip()[-200:]}
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception as e:
        return {"ok": False, "error": str(e)}


def _face_enroll(uid):
    if not shutil.which("fswebcam"):
        return {"ok": False, "error": "未安装摄像头采集组件"}
    os.makedirs(AUTH_FACE_DIR, mode=0o700, exist_ok=True)
    jpgs = []
    for i in range(3):
        fp = os.path.join(AUTH_FACE_DIR, f"{uid}-{int(time.time())}-{i}.jpg")
        ok, info = _camera_capture(fp)
        if not ok:
            return {"ok": False, "error": info}
        jpgs.append(fp)
        time.sleep(0.35)
    model = os.path.join(AUTH_FACE_DIR, f"{uid}.json")
    r = _face_helper("enroll", model, jpgs)
    if not r.get("ok"):
        return {"ok": False, "error": r.get("error") or "未能从照片中提取人脸"}
    return {"ok": True, "model": model, "preview": _jpg_data_uri(jpgs[0])}


def _face_verify(uid):
    db = _auth_load()
    u = _auth_find(db, uid)
    if not u or not u.get("face"):
        return {"ok": False, "error": "该账户未启用摄像头登录"}
    model = os.path.join(AUTH_FACE_DIR, f"{uid}.json")
    if not os.path.isfile(model):
        return {"ok": False, "error": "缺少人脸模型，请重新录入"}
    fp = os.path.join("/tmp", f"ploxos-face-check-{uid}.jpg")
    ok, info = _camera_capture(fp)
    if not ok:
        return {"ok": False, "error": info}
    r = _face_helper("verify", model, [fp])
    r["preview"] = _jpg_data_uri(fp)
    return r


def _fprint_try(args, timeout=40):
    """先按当前用户调用；polkit 拒绝时退回 sudo（Live 的 nova 有免密 sudo）。"""
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    out = ((p.stdout or "") + (p.stderr or "")).lower()
    if p.returncode == 0:
        return p, out
    if any(x in out for x in ("not authorized", "authentication", "polkit", "not permitted")):
        p2 = subprocess.run(["sudo", "-n"] + args, capture_output=True, text=True, timeout=timeout)
        out2 = ((p2.stdout or "") + (p2.stderr or "")).lower()
        if p2.returncode == 0 or "password is required" not in out2:
            return p2, out2
    return p, out


def _fingerprint_verify():
    if not shutil.which("fprintd-verify"):
        return {"ok": False, "error": "系统未安装指纹组件"}
    with AUTH_BIO_LOCK:
        try:
            p, out = _fprint_try(["fprintd-verify", OS_USER], timeout=40)
            if p.returncode == 0:
                return {"ok": True}
            if "no prints" in out or "not enrolled" in out:
                return {"ok": False, "error": "尚未录入指纹"}
            if "not authorized" in out or "polkit" in out:
                return {"ok": False, "error": "指纹服务未授权，请检查 polkit"}
            return {"ok": False, "error": "指纹不匹配或传感器未响应"}
        except Exception as e:
            return {"ok": False, "error": f"指纹服务超时：{e}"}


def _fingerprint_enroll():
    if not shutil.which("fprintd-enroll"):
        return {"ok": False, "error": "系统未安装指纹录入组件"}
    with AUTH_BIO_LOCK:
        try:
            p, out = _fprint_try(["fprintd-enroll", "-f", "right-index-finger", OS_USER], timeout=70)
            if p.returncode == 0:
                return {"ok": True}
            return {"ok": False, "error": "录入未完成：请把手指放在传感器上反复抬起 3 次"}
        except Exception as e:
            return {"ok": False, "error": f"指纹录入超时：{e}"}


def _jpg_data_uri(path):
    try:
        with open(path, "rb") as f:
            return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode("ascii")
    except Exception:
        return ""


def _auth_login(uid, password="", method="password"):
    db = _auth_load()
    u = _auth_find(db, uid)
    if not u:
        return {"ok": False, "error": "账户不存在"}
    if _auth_fail_block(uid):
        return {"ok": False, "error": "尝试次数过多，请 1 分钟后再试", "http": 429}
    if method == "password":
        if not _auth_verify_hash(password or "", u.get("password")):
            _auth_fail_note(uid)
            return {"ok": False, "error": "密码不正确", "http": 401}
    elif method == "fingerprint":
        if not u.get("fingerprint"):
            return {"ok": False, "error": "该账户未启用指纹登录"}
        r = _fingerprint_verify()
        if not r.get("ok"):
            _auth_fail_note(uid)
            return {"ok": False, "error": r.get("error") or "指纹验证失败", "http": 401}
    elif method == "face":
        r = _face_verify(uid)
        if not r.get("ok"):
            _auth_fail_note(uid)
            return {"ok": False, "error": r.get("error") or "人脸验证失败",
                    "preview": r.get("preview", ""), "http": 401}
        password = ""
    else:
        return {"ok": False, "error": "不支持的登录方式"}
    _auth_fail_clear(uid)
    u["last_login"] = int(time.time())
    _auth_save(db)
    token = _auth_new_session(uid)
    return {"ok": True, "token": token, "user": _auth_public(u), "method": method}


def _auth_unlock(cookie_header, password="", method="password"):
    sess, token = _auth_current(cookie_header)
    if not sess:
        return {"ok": False, "error": "登录已失效，请重新登录", "http": 401}
    db = _auth_load()
    u = _auth_find(db, sess.get("uid"))
    if not u:
        return {"ok": False, "error": "账户已被删除", "http": 401}
    if method == "password":
        if not _auth_verify_hash(password or "", u.get("password")):
            return {"ok": False, "error": "密码不正确", "http": 401}
    elif method == "fingerprint":
        if not u.get("fingerprint"):
            return {"ok": False, "error": "该账户未启用指纹"}
        r = _fingerprint_verify()
        if not r.get("ok"):
            return {"ok": False, "error": r.get("error") or "指纹验证失败", "http": 401}
    elif method == "face":
        r = _face_verify(u["id"])
        if not r.get("ok"):
            return {"ok": False, "error": r.get("error") or "人脸验证失败",
                    "preview": r.get("preview", ""), "http": 401}
    else:
        return {"ok": False, "error": "不支持的解锁方式"}
    with AUTH_LOCK:
        if token in AUTH_SESSIONS:
            AUTH_SESSIONS[token]["locked"] = False
    _auth_gate_flag(False)
    return {"ok": True, "user": _auth_public(u)}


def _auth_create(payload):
    db = _auth_load()
    users = db.get("users") or []
    name = str(payload.get("name") or "").strip()
    display = str(payload.get("display") or name).strip()[:24]
    password = str(payload.get("password") or "")
    if not name or not re.match(r"^[A-Za-z0-9_.-]{2,24}$", name):
        return {"ok": False, "error": "用户名需为 2–24 位字母、数字、点、下划线或短横线"}
    if any(str(x.get("name", "")).lower() == name.lower() for x in users):
        return {"ok": False, "error": "用户名已存在"}
    if len(password) < 4:
        return {"ok": False, "error": "密码至少 4 位"}
    uid = "u" + secrets.token_hex(4)
    first_user = not users
    color = payload.get("color") or AUTH_AVATAR_COLORS[len(users) % len(AUTH_AVATAR_COLORS)]
    if not re.match(r"^#[0-9a-fA-F]{6}$", str(color)):
        color = AUTH_AVATAR_COLORS[0]
    u = {
        "id": uid, "name": name, "display": display or name,
        "avatar": (display or name)[:1].upper(), "color": color,
        "role": "admin" if not users else ("admin" if payload.get("role") == "admin" else "user"),
        "password": _auth_hash(password), "fingerprint": False, "face": False,
        "created": int(time.time()), "last_login": 0,
    }
    users.append(u)
    db["users"] = users
    _auth_save(db)
    if first_user:
        token = _auth_new_session(uid)
        return {"ok": True, "token": token, "user": _auth_public(u)}
    return {"ok": True, "user": _auth_public(u)}


def _auth_update(uid, payload):
    db = _auth_load()
    u = _auth_find(db, uid)
    if not u:
        return {"ok": False, "error": "账户不存在"}
    if "display" in payload:
        d = str(payload.get("display") or "").strip()[:24]
        if d:
            u["display"] = d
            u["avatar"] = str(payload.get("avatar") or d[:1]).strip()[:2] or d[:1].upper()
    if "color" in payload and re.match(r"^#[0-9a-fA-F]{6}$", str(payload.get("color"))):
        u["color"] = payload["color"]
    if "role" in payload and payload["role"] in ("admin", "user"):
        if u.get("role") == "admin" and payload["role"] == "user":
            admins = [x for x in db["users"] if x.get("role") == "admin"]
            if len(admins) <= 1:
                return {"ok": False, "error": "至少保留一个管理员"}
        u["role"] = payload["role"]
    if "fingerprint" in payload:
        u["fingerprint"] = bool(payload["fingerprint"])
    if "face" in payload:
        u["face"] = bool(payload["face"])
    _auth_save(db)
    return {"ok": True, "user": _auth_public(u)}


def _auth_password(uid, old_password, new_password, session_uid, is_admin):
    if len(str(new_password or "")) < 4:
        return {"ok": False, "error": "新密码至少 4 位"}
    db = _auth_load()
    u = _auth_find(db, uid)
    if not u:
        return {"ok": False, "error": "账户不存在"}
    if uid == session_uid:
        if not _auth_verify_hash(old_password or "", u.get("password")):
            return {"ok": False, "error": "当前密码不正确"}
    elif not is_admin:
        return {"ok": False, "error": "只有管理员可以重置他人密码"}
    u["password"] = _auth_hash(new_password)
    _auth_save(db)
    if uid != session_uid:
        _auth_drop_sessions(uid=uid)
    return {"ok": True}


def _auth_delete(uid, password, session_uid, is_admin):
    db = _auth_load()
    u = _auth_find(db, uid)
    if not u:
        return {"ok": False, "error": "账户不存在"}
    if uid == session_uid:
        if not _auth_verify_hash(password or "", u.get("password")):
            return {"ok": False, "error": "请输入当前账户密码确认"}
    elif not is_admin:
        return {"ok": False, "error": "只有管理员可以删除账户"}
    if u.get("role") == "admin":
        admins = [x for x in db["users"] if x.get("role") == "admin"]
        if len(admins) <= 1 and len(db["users"]) > 1:
            return {"ok": False, "error": "至少保留一个管理员"}
    db["users"] = [x for x in db["users"] if x.get("id") != uid]
    _auth_save(db)
    _auth_drop_sessions(uid=uid)
    try:
        model = os.path.join(AUTH_FACE_DIR, f"{uid}.json")
        if os.path.isfile(model):
            os.remove(model)
    except Exception:
        pass
    return {"ok": True}


# ---------------- 保密箱：文件加密与隔离（v4.21） ----------------
VAULT_DIR = os.path.join(AUTH_DIR, "vault")
VAULT_META = os.path.join(VAULT_DIR, "vault.json")
VAULT_WRAPPED = os.path.join(VAULT_DIR, "master.enc")
VAULT_INDEX = os.path.join(VAULT_DIR, "index.enc")
VAULT_BLOBS = os.path.join(VAULT_DIR, "blobs")
VAULT_KDF_ITER = 200000      # 用户口令 → 主密钥包裹
VAULT_FAST_ITER = 20000      # 256 位随机主密钥派生子密钥
VAULT_DEFAULT_AUTOLOCK = 600  # 10 分钟无操作自动锁定
VAULT_OPENSSL = shutil.which("openssl") or "/usr/bin/openssl"
VAULT_LOCK = threading.RLock()
VAULT_STATE = {"key": None, "index": None, "last": 0.0}
VAULT_FAILS = {"count": 0, "until": 0.0}
VAULT_AUDIT = os.path.join(VAULT_DIR, "audit.log")
VAULT_FAIL_FILE = os.path.join(VAULT_DIR, "fail.json")
VAULT_JOBS = {}
VAULT_JOBS_LOCK = threading.Lock()
VAULT_TEXT_EXT = {".txt", ".md", ".markdown", ".json", ".csv", ".log", ".py", ".js", ".ts",
                  ".sh", ".css", ".html", ".htm", ".xml", ".yml", ".yaml", ".ini", ".conf",
                  ".cfg", ".c", ".h", ".cpp", ".java", ".toml", ".env", ".sql"}
VAULT_IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"}
VAULT_ARCHIVE_EXT = {".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar"}
VAULT_DOC_EXT = {".pdf", ".doc", ".docx", ".odt", ".rtf", ".xls", ".xlsx", ".ods", ".ppt", ".pptx", ".odp"}


class VaultError(Exception):
    def __init__(self, message, code=400):
        super().__init__(message)
        self.message = message
        self.code = code


def _vault_pipe_pw(password):
    r, w = os.pipe()
    try:
        os.write(w, str(password).encode("utf-8")[:1024] + b"\n")
    finally:
        os.close(w)
    return r


def _vault_enc_bytes(plain, password, iterations):
    r = _vault_pipe_pw(password)
    try:
        p = subprocess.run([VAULT_OPENSSL, "enc", "-aes-256-cbc", "-pbkdf2",
                            "-iter", str(int(iterations)), "-salt", "-pass", f"fd:{r}"],
                           input=plain, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           pass_fds=(r,), timeout=120)
    except Exception as e:
        raise VaultError("加密失败：" + str(e), 500)
    finally:
        try:
            os.close(r)
        except OSError:
            pass
    if p.returncode != 0:
        raise VaultError("加密失败", 500)
    return p.stdout


def _vault_dec_bytes(cipher, password, iterations):
    r = _vault_pipe_pw(password)
    try:
        p = subprocess.run([VAULT_OPENSSL, "enc", "-d", "-aes-256-cbc", "-pbkdf2",
                            "-iter", str(int(iterations)), "-pass", f"fd:{r}"],
                           input=cipher, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           pass_fds=(r,), timeout=120)
    except Exception:
        return None
    finally:
        try:
            os.close(r)
        except OSError:
            pass
    if p.returncode != 0:
        return None
    return p.stdout


def _vault_blob_encrypt(src, dst, key, iterations):
    """兼容入口：分块流式加密（1 MB 缓冲，不把整文件读入内存）。"""
    r = _vault_pipe_pw(key)
    p = None
    try:
        with open(src, "rb") as fin, open(dst, "wb") as fout:
            p = subprocess.Popen([VAULT_OPENSSL, "enc", "-aes-256-cbc", "-pbkdf2",
                                  "-iter", str(int(iterations)), "-salt", "-pass", f"fd:{r}"],
                                 stdin=subprocess.PIPE, stdout=fout, stderr=subprocess.PIPE, pass_fds=(r,))
            while True:
                chunk = fin.read(1024 * 1024)
                if not chunk:
                    break
                p.stdin.write(chunk)
            try:
                p.stdin.close()
            except Exception:
                pass
            err = p.stderr.read()
            try:
                rc = p.wait(timeout=1800)
            except subprocess.TimeoutExpired:
                p.kill(); p.wait()
                raise VaultError("加密超时", 500)
    except VaultError:
        raise
    except Exception as e:
        raise VaultError("加密失败：" + str(e), 500)
    finally:
        try:
            os.close(r)
        except OSError:
            pass
        if p is not None and p.poll() is None:
            try:
                p.kill()
            except Exception:
                pass
    if p.returncode != 0:
        raise VaultError("加密失败：" + (err or b"").decode("utf-8", "replace")[:120], 500)


def _vault_blob_decrypt_file(blob, dst, key, iterations):
    r = _vault_pipe_pw(key)
    try:
        with open(blob, "rb") as fin, open(dst, "wb") as fout:
            p = subprocess.Popen([VAULT_OPENSSL, "enc", "-d", "-aes-256-cbc", "-pbkdf2",
                                  "-iter", str(int(iterations)), "-pass", f"fd:{r}"],
                                 stdin=fin, stdout=fout, stderr=subprocess.PIPE, pass_fds=(r,))
            try:
                _, err = p.communicate(timeout=1800)
            except subprocess.TimeoutExpired:
                p.kill()
                p.communicate()
                raise VaultError("解密超时", 500)
    except VaultError:
        raise
    except Exception as e:
        raise VaultError("解密失败：" + str(e), 500)
    finally:
        try:
            os.close(r)
        except OSError:
            pass
    if p.returncode != 0:
        raise VaultError("解密失败：密文可能已损坏", 500)


def _vault_blob_decrypt_bytes(blob_path, key, iterations):
    r = _vault_pipe_pw(key)
    try:
        with open(blob_path, "rb") as fin:
            p = subprocess.run([VAULT_OPENSSL, "enc", "-d", "-aes-256-cbc", "-pbkdf2",
                                "-iter", str(int(iterations)), "-pass", f"fd:{r}"],
                               stdin=fin, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               pass_fds=(r,), timeout=600)
    except Exception as e:
        raise VaultError("解密失败：" + str(e), 500)
    finally:
        try:
            os.close(r)
        except OSError:
            pass
    if p.returncode != 0:
        return None
    return p.stdout


def _vault_hmac_file(path, mac_key):
    h = hmac.new(mac_key, digestmod=hashlib.sha256)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _vault_key(mk, tag):
    return hmac.new(mk, ("ploxos-" + tag).encode("utf-8"), hashlib.sha256).hexdigest()


def _vault_mac_key(mk):
    return hmac.new(mk, b"ploxos-blob-mac-v1", hashlib.sha256).digest()


def _vault_ensure_dirs():
    os.makedirs(VAULT_BLOBS, mode=0o700, exist_ok=True)
    try:
        os.chmod(VAULT_DIR, 0o700)
        os.chmod(VAULT_BLOBS, 0o700)
    except OSError:
        pass


def _vault_write_atomic(path, data):
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def _vault_audit(action, detail="", ok=True):
    try:
        _vault_ensure_dirs()
        rec = {"ts": int(time.time()), "action": str(action), "detail": str(detail)[:300], "ok": bool(ok)}
        with VAULT_LOCK:
            with open(VAULT_AUDIT, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            try:
                if os.path.getsize(VAULT_AUDIT) > 512 * 1024:
                    lines = open(VAULT_AUDIT, encoding="utf-8").read().splitlines()[-1200:]
                    with open(VAULT_AUDIT, "w", encoding="utf-8") as f:
                        f.write("\n".join(lines) + "\n")
            except Exception:
                pass
    except Exception:
        pass


def _vault_fail_load():
    try:
        with open(VAULT_FAIL_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict):
            VAULT_FAILS["count"] = int(d.get("count", 0))
            VAULT_FAILS["until"] = float(d.get("until", 0))
    except Exception:
        pass


def _vault_fail_save():
    try:
        _vault_ensure_dirs()
        _vault_write_atomic(VAULT_FAIL_FILE, json.dumps({
            "count": VAULT_FAILS["count"], "until": VAULT_FAILS["until"],
            "updated": int(time.time())}).encode("utf-8"))
    except Exception:
        pass


def _vault_force_idle_enabled():
    meta = _vault_meta_load() or {}
    return bool(meta.get("force_idle", True))


def _vault_audit_read(limit=120):
    out = []
    try:
        with open(VAULT_AUDIT, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()[-max(1, min(500, int(limit or 120))):]
        for ln in reversed(lines):
            try:
                out.append(json.loads(ln))
            except Exception:
                pass
    except Exception:
        pass
    return out


def _vault_encrypt_stream(src, dst, key, mac_key, progress=None):
    """单遍流式加密 + 同步计算 HMAC，可汇报真实进度。"""
    r = _vault_pipe_pw(key)
    p = None
    try:
        total = os.path.getsize(src)
        h = hmac.new(mac_key, digestmod=hashlib.sha256)
        with open(src, "rb") as fin, open(dst, "wb") as fout:
            p = subprocess.Popen([VAULT_OPENSSL, "enc", "-aes-256-cbc", "-pbkdf2",
                                  "-iter", str(VAULT_FAST_ITER), "-salt", "-pass", f"fd:{r}"],
                                 stdin=subprocess.PIPE, stdout=fout, stderr=subprocess.PIPE,
                                 pass_fds=(r,))
            sent = 0
            last = 0.0
            while True:
                chunk = fin.read(1024 * 1024)
                if not chunk:
                    break
                h.update(chunk)
                try:
                    p.stdin.write(chunk)
                except (BrokenPipeError, OSError):
                    break
                sent += len(chunk)
                now = time.time()
                if progress and now - last > 0.08:
                    progress(sent, total)
                    last = now
            try:
                p.stdin.close()
            except Exception:
                pass
            err = p.stderr.read()
            rc = p.wait(timeout=1800)
            if progress:
                progress(total, total)
        if rc != 0:
            raise VaultError("加密失败：" + (err or b"").decode("utf-8", "replace")[:120], 500)
        return h.hexdigest()
    finally:
        try:
            os.close(r)
        except OSError:
            pass
        if p is not None and p.poll() is None:
            try:
                p.kill()
            except Exception:
                pass


def _vault_meta_load():
    try:
        with open(VAULT_META, "r", encoding="utf-8") as f:
            m = json.load(f)
        return m if isinstance(m, dict) else None
    except Exception:
        return None


def _vault_meta_save(meta):
    _vault_ensure_dirs()
    _vault_write_atomic(VAULT_META, json.dumps(meta, ensure_ascii=False, indent=1).encode("utf-8"))


def _vault_initialized():
    return bool(os.path.isfile(VAULT_META) and os.path.isfile(VAULT_WRAPPED)
                and os.path.isfile(VAULT_OPENSSL))


def _vault_index_save(idx, mk):
    raw = json.dumps(idx, ensure_ascii=False).encode("utf-8")
    blob = _vault_enc_bytes(raw, _vault_key(mk, "index-key-v1"), VAULT_FAST_ITER)
    _vault_write_atomic(VAULT_INDEX, blob)


def _vault_update_counts(idx):
    meta = _vault_meta_load()
    if not meta:
        return
    meta["count"] = len(idx.get("items", []))
    meta["bytes"] = sum(int(x.get("size") or 0) for x in idx.get("items", []))
    _vault_meta_save(meta)


def _vault_open(password):
    """校验口令并返回 (master_key, index)；失败抛 VaultError。"""
    meta = _vault_meta_load()
    if not meta:
        raise VaultError("保密箱尚未创建")
    try:
        with open(VAULT_WRAPPED, "rb") as f:
            wrapped = f.read()
        with open(VAULT_INDEX, "rb") as f:
            index_cipher = f.read()
    except OSError:
        raise VaultError("保密箱数据不完整", 500)
    mk = _vault_dec_bytes(wrapped, password, int(meta.get("kdf_iter", VAULT_KDF_ITER)))
    bad = VaultError("口令不正确")
    if not mk or len(mk) != 32:
        raise bad
    check = hmac.new(mk, b"ploxos-vault-check-v1", hashlib.sha256).hexdigest()
    if not hmac.compare_digest(check, str(meta.get("check", ""))):
        raise bad
    idx_raw = _vault_dec_bytes(index_cipher, _vault_key(mk, "index-key-v1"), VAULT_FAST_ITER)
    if idx_raw is None:
        raise VaultError("索引解密失败，数据可能已损坏", 500)
    try:
        idx = json.loads(idx_raw.decode("utf-8"))
    except Exception:
        raise VaultError("索引格式损坏", 500)
    if not isinstance(idx, dict) or not isinstance(idx.get("items"), list):
        idx = {"items": []}
    return mk, idx


def _vault_lock():
    with VAULT_LOCK:
        VAULT_STATE["key"] = None
        VAULT_STATE["index"] = None
        VAULT_STATE["last"] = 0.0


def _vault_autolock_seconds():
    meta = _vault_meta_load() or {}
    try:
        return max(0, int(meta.get("autolock", VAULT_DEFAULT_AUTOLOCK)))
    except Exception:
        return VAULT_DEFAULT_AUTOLOCK


def _vault_touch():
    VAULT_STATE["last"] = time.time()


def _vault_is_unlocked():
    with VAULT_LOCK:
        if VAULT_STATE["key"] is None or VAULT_STATE["index"] is None:
            return False
        auto = _vault_autolock_seconds()
        if auto > 0 and time.time() - VAULT_STATE["last"] > auto:
            _vault_lock()
            return False
        return True


def _vault_require_unlocked():
    if not _vault_initialized():
        raise VaultError("保密箱尚未创建", 409)
    if VAULT_STATE["key"] is None or VAULT_STATE["index"] is None:
        raise VaultError("保密箱已锁定，请先解锁", 423)
    auto = _vault_autolock_seconds()
    if auto > 0 and time.time() - VAULT_STATE["last"] > auto:
        _vault_lock()
        raise VaultError("保密箱因长时间未使用已自动锁定", 423)
    return VAULT_STATE["index"], VAULT_STATE["key"]


def _vault_kind(name):
    ext = os.path.splitext(str(name or ""))[1].lower()
    if ext in VAULT_IMAGE_EXT:
        return "image"
    if ext in VAULT_TEXT_EXT:
        return "text"
    if ext == ".pdf":
        return "pdf"
    if ext in VAULT_DOC_EXT:
        return "doc"
    if ext in VAULT_ARCHIVE_EXT:
        return "archive"
    if ext in (".mp3", ".m4a", ".aac", ".ogg", ".wav", ".flac"):
        return "music"
    if ext in (".mp4", ".webm", ".mkv", ".mov", ".avi", ".m4v"):
        return "video"
    return "file"


def _vault_status():
    meta = _vault_meta_load()
    init = _vault_initialized()
    unlocked = _vault_is_unlocked() if init else False
    _vault_fail_load()
    now = time.time()
    lock_rem = max(0, int(VAULT_FAILS.get("until", 0) - now + 0.999))
    return {"ok": True, "initialized": init, "unlocked": unlocked,
            "count": int((meta or {}).get("count", 0)),
            "bytes": int((meta or {}).get("bytes", 0)),
            "autolock": _vault_autolock_seconds() if init else VAULT_DEFAULT_AUTOLOCK,
            "force_idle": bool((meta or {}).get("force_idle", True)),
            "fails": int(VAULT_FAILS.get("count", 0)),
            "lockout_remaining": lock_rem,
            "dir": VAULT_DIR,
            "cipher": "AES-256-CBC + PBKDF2 + HMAC-SHA256"}


def _vault_public_items(idx):
    items = []
    for it in idx.get("items", []):
        items.append({"id": it.get("id"), "name": it.get("name"), "size": int(it.get("size") or 0),
                      "kind": it.get("kind") or _vault_kind(it.get("name")), "added": int(it.get("added") or 0)})
    items.sort(key=lambda x: (-x["added"], x["name"]))
    return items


def _vault_find_item(idx, vid):
    vid = str(vid or "")
    for it in idx.get("items", []):
        if it.get("id") == vid:
            return it
    raise VaultError("保密箱中找不到该项目", 404)


def _vault_blob_path(vid):
    return os.path.join(VAULT_BLOBS, str(vid) + ".plxv")


def _vault_shred_unlink(path):
    try:
        st = os.stat(path)
        if os.path.isfile(path) and 0 < st.st_size <= 16 * 1024 * 1024:
            with open(path, "r+b") as f:
                f.write(b"\0" * st.st_size)
                f.flush()
                os.fsync(f.fileno())
    except Exception:
        pass
    try:
        os.remove(path)
    except OSError:
        pass


def _vault_add_file(path, name, move, job=None):
    if os.path.islink(path):
        raise VaultError("不支持符号链接：" + name)
    if not os.path.isfile(path):
        raise VaultError("不是文件：" + name)
    try:
        size = os.path.getsize(path)
    except OSError:
        raise VaultError("无法读取文件：" + name)
    idx = VAULT_STATE["index"]
    mk = VAULT_STATE["key"]
    vid = secrets.token_hex(8)
    while any(it.get("id") == vid for it in idx.get("items", [])):
        vid = secrets.token_hex(8)
    tmp = os.path.join(VAULT_BLOBS, "." + vid + ".part")
    dst = _vault_blob_path(vid)
    mac_key = _vault_mac_key(mk)

    def prog(sent, total):
        if job:
            with VAULT_JOBS_LOCK:
                j = VAULT_JOBS.get(job)
                if j:
                    base = int(j.get("done") or 0)
                    all_total = int(j.get("total") or 0)
                    live = base + int(sent)
                    j["file"] = name
                    j["file_sent"] = int(sent)
                    j["file_total"] = int(total)
                    j["live_done"] = live
                    if all_total > 0:
                        j["pct"] = min(99, int(live * 100 / all_total))

    try:
        mac = _vault_encrypt_stream(path, tmp, _vault_key(mk, "blob-key-v1"), mac_key, prog)
        os.replace(tmp, dst)
    except Exception:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    item = {"id": vid, "name": name, "size": size, "kind": _vault_kind(name),
            "added": int(time.time()), "mac": mac}
    idx["items"].append(item)
    try:
        _vault_index_save(idx, mk)
    except Exception:
        idx["items"].pop()
        try:
            os.remove(dst)
        except OSError:
            pass
        raise VaultError("索引写入失败", 500)
    _vault_update_counts(idx)
    if move:
        _vault_shred_unlink(path)
    if job:
        with VAULT_JOBS_LOCK:
            j = VAULT_JOBS.get(job)
            if j:
                j["done"] += int(size)
                j["live_done"] = j["done"]
                all_total = int(j.get("total") or 0)
                if all_total > 0:
                    j["pct"] = min(99, int(j["done"] * 100 / all_total))
                j["files_done"] += 1
                j["file"] = name
                j["file_sent"] = 0
    return item

def _vault_add_path(path, move=True, job=None):
    path = os.path.normpath(str(path or ""))
    if not human_ok(path) or not os.path.exists(path):
        raise VaultError("文件不存在：" + path)
    real = os.path.realpath(path)
    vreal = os.path.realpath(VAULT_DIR)
    if real == vreal or real.startswith(vreal + os.sep):
        raise VaultError("不能把保密箱自身的文件再次移入")
    if os.path.isdir(path):
        files = []
        for root, dirs, names in os.walk(path):
            dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(root, d))]
            for n in names:
                files.append(os.path.join(root, n))
        if not files:
            raise VaultError("文件夹为空：" + os.path.basename(path))
        if len(files) > 500:
            raise VaultError("文件夹内文件超过 500 个，请分批移入")
        base = os.path.dirname(path.rstrip("/")) or "/"
        added = []
        for f in files:
            rel = os.path.relpath(f, base).replace(os.sep, "/")
            added.append(_vault_add_file(f, rel, move, job))
        if move:
            shutil.rmtree(path, ignore_errors=True)
        return added
    return [_vault_add_file(path, os.path.basename(path), move, job)]


def _vault_api_setup(password):
    password = str(password or "")
    if _vault_initialized():
        raise VaultError("保密箱已创建，请直接解锁")
    if len(password) < 4:
        raise VaultError("口令至少需要 4 位")
    if len(password) > 128:
        raise VaultError("口令过长")
    if "\n" in password or "\r" in password:
        raise VaultError("口令不能包含换行")
    with VAULT_LOCK:
        _vault_ensure_dirs()
        mk = secrets.token_bytes(32)
        wrapped = _vault_enc_bytes(mk, password, VAULT_KDF_ITER)
        check = hmac.new(mk, b"ploxos-vault-check-v1", hashlib.sha256).hexdigest()
        meta = {"version": 1, "created": int(time.time()), "kdf_iter": VAULT_KDF_ITER,
                "check": check, "autolock": VAULT_DEFAULT_AUTOLOCK, "count": 0, "bytes": 0}
        _vault_write_atomic(VAULT_WRAPPED, wrapped)
        _vault_meta_save(meta)
        idx = {"items": [], "created": int(time.time())}
        _vault_index_save(idx, mk)
        VAULT_STATE["key"] = mk
        VAULT_STATE["index"] = idx
        _vault_touch()
        _vault_audit("setup", "创建保密箱")
        return {"ok": True, "initialized": True, "unlocked": True, "items": []}


def _vault_api_unlock(password):
    password = str(password or "")
    if not _vault_initialized():
        raise VaultError("保密箱尚未创建", 409)
    _vault_fail_load()
    now = time.time()
    if VAULT_FAILS["until"] > now:
        rem = int(VAULT_FAILS["until"] - now + 0.999)
        raise VaultError("尝试次数过多，请 %d 秒后再试" % rem, 429)
    try:
        mk, idx = _vault_open(password)
    except VaultError as e:
        VAULT_FAILS["count"] += 1
        c = VAULT_FAILS["count"]
        _vault_audit("unlock", "口令错误（连续第 %d 次）" % c, False)
        if c >= 5:
            if c >= 12:
                lock_s = 600
            elif c >= 8:
                lock_s = 120
            else:
                lock_s = 30
            VAULT_FAILS["until"] = now + lock_s
            VAULT_FAILS["count"] = 0
            _vault_fail_save()
            _vault_audit("lockout", "连续错误触发 %d 秒锁定" % lock_s, False)
            raise VaultError("口令连续错误过多，已锁定 %d 秒" % lock_s, 429)
        _vault_fail_save()
        e.message = "口令不正确（还可尝试 %d 次后临时锁定）" % (5 - c)
        raise e
    with VAULT_LOCK:
        VAULT_FAILS["count"] = 0
        VAULT_FAILS["until"] = 0
        _vault_fail_save()
        VAULT_STATE["key"] = mk
        VAULT_STATE["index"] = idx
        _vault_touch()
        _vault_audit("unlock", "解锁成功")
        return {"ok": True, "unlocked": True, "items": _vault_public_items(idx),
                "autolock": _vault_autolock_seconds()}

def _vault_api_list():
    with VAULT_LOCK:
        idx, _mk = _vault_require_unlocked()
        _vault_touch()
        return {"ok": True, "items": _vault_public_items(idx), "autolock": _vault_autolock_seconds(),
                "dir": VAULT_DIR}


def _vault_api_password(old, new):
    old = str(old or "")
    new = str(new or "")
    if len(new) < 4:
        raise VaultError("新口令至少需要 4 位")
    if len(new) > 128 or "\n" in new or "\r" in new:
        raise VaultError("新口令格式无效")
    with VAULT_LOCK:
        _idx, mk = _vault_require_unlocked()
        if not _vault_verify_password(old):
            raise VaultError("原口令不正确")
        meta = _vault_meta_load() or {}
        meta["kdf_iter"] = VAULT_KDF_ITER
        wrapped = _vault_enc_bytes(mk, new, VAULT_KDF_ITER)
        _vault_write_atomic(VAULT_WRAPPED, wrapped)
        meta["changed"] = int(time.time())
        _vault_meta_save(meta)
        _vault_touch()
        _vault_audit("password", "修改保密箱口令")
        return {"ok": True}


def _vault_verify_password(password):
    meta = _vault_meta_load()
    if not meta:
        return False
    try:
        with open(VAULT_WRAPPED, "rb") as f:
            wrapped = f.read()
    except OSError:
        return False
    mk = _vault_dec_bytes(wrapped, password, int(meta.get("kdf_iter", VAULT_KDF_ITER)))
    if not mk or len(mk) != 32:
        return False
    check = hmac.new(mk, b"ploxos-vault-check-v1", hashlib.sha256).hexdigest()
    return hmac.compare_digest(check, str(meta.get("check", "")))


def _vault_api_autolock(minutes):
    try:
        minutes = int(minutes)
    except Exception:
        raise VaultError("参数无效")
    if minutes < 0 or minutes > 24 * 60:
        raise VaultError("自动锁定时间范围为 0–1440 分钟")
    with VAULT_LOCK:
        meta = _vault_meta_load()
        if not meta:
            raise VaultError("保密箱尚未创建", 409)
        meta["autolock"] = minutes * 60
        _vault_meta_save(meta)
        if VAULT_STATE["key"] is not None:
            _vault_touch()
        _vault_audit("autolock", "自动锁定设为 %d 分钟" % minutes)
        return {"ok": True, "autolock": minutes * 60}


def _vault_api_force_idle(enabled):
    with VAULT_LOCK:
        meta = _vault_meta_load()
        if not meta:
            raise VaultError("保密箱尚未创建", 409)
        meta["force_idle"] = bool(enabled)
        _vault_meta_save(meta)
        _vault_audit("force_idle", "空闲强制锁定：" + ("开启" if enabled else "关闭"))
        return {"ok": True, "force_idle": bool(enabled)}


def _vault_api_job(jid):
    with VAULT_JOBS_LOCK:
        j = VAULT_JOBS.get(str(jid or ""))
        return dict(j) if j else {"ok": False, "error": "任务不存在或已过期"}


def _vault_api_add_start(paths, move=True):
    if not paths:
        raise VaultError("没有选择要移入的文件")
    with VAULT_LOCK:
        _idx, _mk = _vault_require_unlocked()
        _vault_touch()
    total = 0
    file_total = 0
    for p in paths[:500]:
        p = os.path.normpath(str(p or ""))
        if not os.path.exists(p):
            continue
        if os.path.isdir(p):
            for root, dirs, names in os.walk(p):
                dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(root, d))]
                for n in names:
                    try:
                        total += os.path.getsize(os.path.join(root, n))
                        file_total += 1
                    except OSError:
                        pass
        elif os.path.isfile(p):
            try:
                total += os.path.getsize(p)
                file_total += 1
            except OSError:
                pass
    jid = secrets.token_hex(6)
    with VAULT_JOBS_LOCK:
        # 只保留最近 20 个任务
        if len(VAULT_JOBS) > 20:
            for k in list(VAULT_JOBS.keys())[:len(VAULT_JOBS) - 15]:
                VAULT_JOBS.pop(k, None)
        VAULT_JOBS[jid] = {"ok": True, "id": jid, "running": True, "mode": "add", "total": total,
                           "done": 0, "file": "", "file_sent": 0, "file_total": 0,
                           "files_total": file_total, "files_done": 0,
                           "pct": 0, "result": None, "error": "", "started": time.time()}

    def run():
        try:
            res = _vault_api_add(paths, move, job=jid, async_mode=True)
            with VAULT_JOBS_LOCK:
                j = VAULT_JOBS.get(jid)
                if j:
                    j.update({"running": False, "done": total, "files_done": j["files_total"],
                              "pct": 100, "result": res})
            _vault_audit("add", "移入 %d 个文件（%d 字节，%s）" % (res.get("count", 0), total, "移动" if move else "复制"))
        except Exception as e:
            msg = getattr(e, "message", str(e))
            with VAULT_JOBS_LOCK:
                j = VAULT_JOBS.get(jid)
                if j:
                    j.update({"running": False, "error": msg})
            _vault_audit("add", "移入失败：" + msg, False)

    threading.Thread(target=run, daemon=True, name="plox-vault-add").start()
    return {"ok": True, "running": True, "job": _vault_api_job(jid)}


def _vault_api_add(paths, move=True, job=None, async_mode=False):
    if not paths:
        raise VaultError("没有选择要移入的文件")
    with VAULT_LOCK:
        idx, _mk = _vault_require_unlocked()
        added, errors = [], []
        for p in paths[:500]:
            try:
                added.extend(_vault_add_path(p, move, job))
            except VaultError as e:
                errors.append(e.message)
            except Exception as e:
                errors.append("移入失败：" + str(e))
        _vault_touch()
        if not async_mode and added:
            _vault_audit("add", "移入 %d 个文件（%s）" % (len(added), "移动" if move else "复制"))
        if not added:
            raise VaultError(errors[0] if errors else "没有可移入的文件")
        return {"ok": True, "added": added, "count": len(added), "errors": errors,
                "items": _vault_public_items(idx)}

def _vault_safe_parts(name):
    parts = [p for p in str(name or "").replace("\\", "/").split("/") if p not in ("", ".", "..")]
    parts = [p.replace("\x00", "") for p in parts]
    return parts or ["unnamed"]


def _vault_api_extract(vid, dest):
    with VAULT_LOCK:
        idx, mk = _vault_require_unlocked()
        item = _vault_find_item(idx, vid)
        dest = os.path.normpath(str(dest or os.path.join(HOME, "Downloads")))
        if not human_ok(dest):
            raise VaultError("提取目录无效")
        real_dest = os.path.realpath(dest)
        vreal = os.path.realpath(VAULT_DIR)
        if real_dest == vreal or real_dest.startswith(vreal + os.sep):
            raise VaultError("不能提取到保密箱目录内")
        if os.path.exists(dest) and not os.path.isdir(dest):
            raise VaultError("提取目标不是文件夹")
        try:
            os.makedirs(dest, exist_ok=True)
        except OSError as e:
            raise VaultError("无法创建目录：" + str(e))
        target = os.path.join(dest, *_vault_safe_parts(item.get("name")))
        try:
            os.makedirs(os.path.dirname(target), exist_ok=True)
        except OSError as e:
            raise VaultError("无法创建目录：" + str(e))
        if os.path.exists(target):
            base, ext = os.path.splitext(target)
            n = 1
            while os.path.exists("%s (%d)%s" % (base, n, ext)):
                n += 1
            target = "%s (%d)%s" % (base, n, ext)
        blob = _vault_blob_path(item.get("id"))
        if not os.path.isfile(blob):
            raise VaultError("密文文件缺失，无法提取", 500)
        tmp = os.path.join(os.path.dirname(target), "." + os.path.basename(target) + ".plxtmp")
        try:
            _vault_blob_decrypt_file(blob, tmp, _vault_key(mk, "blob-key-v1"), VAULT_FAST_ITER)
            if not hmac.compare_digest(_vault_hmac_file(tmp, _vault_mac_key(mk)), str(item.get("mac", ""))):
                raise VaultError("文件校验失败：密文可能已被篡改或损坏", 500)
            os.replace(tmp, target)
        except Exception:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise
        _vault_touch()
        _vault_audit("extract", "提取：" + str(item.get("name") or ""))
        return {"ok": True, "path": target, "name": item.get("name"), "size": int(item.get("size") or 0)}


def _vault_api_delete(vid):
    with VAULT_LOCK:
        idx, mk = _vault_require_unlocked()
        item = _vault_find_item(idx, vid)
        idx["items"] = [x for x in idx.get("items", []) if x.get("id") != vid]
        _vault_index_save(idx, mk)
        _vault_update_counts(idx)
        _vault_shred_unlink(_vault_blob_path(vid))
        _vault_touch()
        _vault_audit("delete", "删除：" + str(item.get("name") or ""))
        return {"ok": True, "deleted": item.get("name"), "items": _vault_public_items(idx)}


def _vault_api_rename(vid, name):
    name = str(name or "").strip().replace("\x00", "")
    if not name or len(name) > 200 or name in (".", ".."):
        raise VaultError("名称无效")
    name = name.replace("/", "_").replace("\\", "_")
    with VAULT_LOCK:
        idx, mk = _vault_require_unlocked()
        item = _vault_find_item(idx, vid)
        item["name"] = name
        item["kind"] = _vault_kind(name)
        _vault_index_save(idx, mk)
        _vault_touch()
        _vault_audit("rename", "重命名：" + str(item.get("name") or ""))
        return {"ok": True, "items": _vault_public_items(idx)}


def _vault_read_blob(item, limit=128 * 1024 * 1024):
    mk = VAULT_STATE["key"]
    blob = _vault_blob_path(item.get("id"))
    if not os.path.isfile(blob):
        raise VaultError("密文文件缺失：" + str(item.get("name") or ""), 500)
    if int(item.get("size") or 0) > limit:
        raise VaultError("文件超过 %d MB，无法在线预览，请提取后打开" % (limit // (1024 * 1024)), 413)
    data = _vault_blob_decrypt_bytes(blob, _vault_key(mk, "blob-key-v1"), VAULT_FAST_ITER)
    if data is None:
        raise VaultError("解密失败：密文可能已损坏", 500)
    if not hmac.compare_digest(hmac.new(_vault_mac_key(mk), data, hashlib.sha256).hexdigest(),
                               str(item.get("mac", ""))):
        raise VaultError("文件校验失败：密文可能已被篡改或损坏", 500)
    return data


def _vault_api_preview(vid):
    with VAULT_LOCK:
        idx, _mk = _vault_require_unlocked()
        item = _vault_find_item(idx, vid)
        _vault_touch()
        ext = os.path.splitext(str(item.get("name") or ""))[1].lower()
        if ext in VAULT_TEXT_EXT:
            if int(item.get("size") or 0) > 512 * 1024:
                return {"ok": True, "mode": "none", "name": item.get("name"),
                        "note": "文本超过 512 KB，请提取后使用文本编辑器打开"}
            data = _vault_read_blob(item)
            return {"ok": True, "mode": "text", "name": item.get("name"), "id": item.get("id"),
                    "content": data.decode("utf-8", "replace")}
        if ext in VAULT_IMAGE_EXT or ext in (".mp4", ".webm", ".m4v"):
            return {"ok": True, "mode": "media", "name": item.get("name"), "id": item.get("id"),
                    "url": "/api/vault/raw?id=" + str(item.get("id"))}
        return {"ok": True, "mode": "none", "name": item.get("name"), "id": item.get("id"),
                "note": "该文件类型不支持在线预览，请提取后使用对应应用打开"}


def _vault_api_raw(vid):
    with VAULT_LOCK:
        idx, _mk = _vault_require_unlocked()
        item = _vault_find_item(idx, vid)
        data = _vault_read_blob(item)
        _vault_touch()
        ctype = mimetypes.guess_type(str(item.get("name") or ""))[0] or "application/octet-stream"
        if ctype.startswith("text/"):
            ctype += "; charset=utf-8"
        return data, ctype


# ---------- v4.28：Web 桌面窗口状态上报 / 原生任务栏命令队列 ----------
WM_STATE = {"wins": [], "ai_wins": [], "viewport": {}, "wm": {}, "ts": 0.0}
WM_CMD_QUEUE = []
WM_CMD_SEQ = 0
WM_LOCK = threading.Lock()


def _wm_clean_win(w):
    if not isinstance(w, dict):
        return None
    rect = w.get("rect") if isinstance(w.get("rect"), dict) else {}
    return {
        "id": str(w.get("id") or "")[:60], "app_id": str(w.get("app_id") or "")[:40],
        "name": str(w.get("name") or "")[:80],
        "title": str(w.get("title") or "")[:160], "icon": str(w.get("icon") or "apps")[:30],
        "cls": str(w.get("cls") or "g-apps")[:30], "min": bool(w.get("min")),
        "focused": bool(w.get("focused")), "mode": str(w.get("mode") or "auto")[:12],
        "topmost": bool(w.get("topmost")), "bottommost": bool(w.get("bottommost")),
        "ws": int(w.get("ws", 0) or 0), "ai": bool(w.get("ai")),
        "rect": {k: int(rect.get(k, 0) or 0) for k in ("x", "y", "w", "h")},
    }


def wm_report(payload):
    global WM_STATE
    try:
        wins = payload.get("wins") if isinstance(payload, dict) else []
        clean = []
        if isinstance(wins, list):
            for w in wins[:80]:
                cw = _wm_clean_win(w)
                if cw:
                    clean.append(cw)
        aiw = payload.get("ai_wins") if isinstance(payload, dict) else []
        ai_clean = []
        if isinstance(aiw, list):
            for w in aiw[:40]:
                cw = _wm_clean_win(w)
                if cw:
                    cw["ai"] = True
                    ai_clean.append(cw)
        with WM_LOCK:
            WM_STATE = {"wins": clean, "ai_wins": ai_clean, "viewport": payload.get("viewport") or {},
                        "wm": payload.get("wm") or {}, "ts": time.time()}
        return {"ok": True, "count": len(clean), "ai_count": len(ai_clean)}
    except Exception as e:
        return {"ok": False, "error": str(e)[:120]}


def wm_cmd_push(cmd, wid=""):
    global WM_CMD_SEQ
    cmd = str(cmd or "").strip()[:20]
    if cmd not in ("focus", "toggle", "min", "close", "tile"):
        return {"ok": False, "error": "未知命令"}
    with WM_LOCK:
        WM_CMD_SEQ += 1
        rec = {"seq": WM_CMD_SEQ, "cmd": cmd, "id": str(wid or "")[:60], "ts": time.time()}
        WM_CMD_QUEUE.append(rec)
        if len(WM_CMD_QUEUE) > 200:
            del WM_CMD_QUEUE[:len(WM_CMD_QUEUE) - 150]
        return {"ok": True, "seq": WM_CMD_SEQ}


# ---------- AI 操作层：AI 工作台上下文 / 应用适配器 / 统一动作 / 截图 ----------
AI_SCREENSHOT = "/tmp/ploxos-ai-screen.png"

# v4.50：AI 精简工作台内置应用适配器。这里的应用都是 Web 内置应用，
# 通过 ai_bridge.js 在 AI 专属窗口（id=ai:<app>）内调用，不会触碰用户桌面。
AI_DESK_APPS = {
    "settings": {
        "name": "设置", "icon": "gear", "kind": "web",
        "actions": ["open_page", "back", "home", "list_pages", "set_pref", "set_prefs", "get_pref", "set_theme", "get_state"],
        "pages": ["account", "wlan", "bluetooth", "mobile", "more", "appearance", "display",
                  "sound", "notify", "battery", "storage", "security", "privacy", "apps",
                  "defaults", "defaultdesktop", "datetime", "update", "language",
                  "accessibility", "system", "about"],
        "desc": "系统设置：外观、显示、声音、通知、电池、存储、安全、默认桌面、时间、更新等",
        "args": {"open_page": "page=设置页 id 或 home", "set_pref": "key,value（key: fontScale缩放0.75-1.5/dateFmt:iso|cn|ymd|mdy/animWin/wallDim/scheme/iconSize）",
                 "set_prefs": "prefs:{key:value,...}", "get_pref": "key 可选", "set_theme": "theme=light|dark|system|toggle",
                 "back": "{}", "home": "{}", "list_pages": "{}", "get_state": "{}"},
    },
    "files": {
        "name": "文件", "icon": "folder", "kind": "web",
        "actions": ["navigate", "open_path", "up", "refresh", "mkdir", "write_file", "open_selected", "rename", "rename_sequence", "organize", "find_large", "send_to_transfer", "vault_add", "delete", "get_state"],
        "desc": "文件管理器：浏览目录、打开/写入/重命名/删除文件与文件夹、按用途整理分类/清理临时文件、送互传或移入保密箱",
        "args": {"navigate": "path 绝对路径", "open_path": "path 绝对路径", "up": "{}", "refresh": "{}",
                 "mkdir": "path 或 name", "write_file": "path 或 name + content", "open_selected": "path",
                 "rename": "path, name（同一目录内新文件名）",
                 "rename_sequence": "path, ext?（默认.png）, prefix?（默认img_）, start?=1, digits?=3, order?=mtime_asc|mtime_desc",
                 "organize": "root?（默认 /home/user/Desktop）, report_path?（默认 桌面/整理结果.txt）, cleanup_temp?=true（删除 ~$*、*.tmp、*.part、*.log、未命名*、新建文本文档*）",
                 "find_large": "path?（默认桌面/文档）, min_mb?=10, out?（清单保存路径）, paths?（多个目录）",
                 "send_to_transfer": "path", "vault_add": "path, move?=true",
                 "delete": "path（仅允许 /home、/tmp 下非主目录路径；文件直接删除，文件夹递归删除）", "get_state": "{}"},
    },
    "editor": {
        "name": "文本编辑", "icon": "edit", "kind": "web",
        "actions": ["open_path", "set_text", "append_text", "clear", "get_text", "save", "save_as", "create_card_html", "get_state"],
        "desc": "文本编辑器：打开/读取/写入/追加/保存文本文件；可生成简单卡片样式 HTML 页面",
        "args": {"open_path": "path", "set_text": "text, path?（先打开再替换）", "append_text": "text", "clear": "{}",
                 "get_text": "{}", "save": "{}", "save_as": "path, text?",
                 "create_card_html": "path（保存 .html 路径，如 /home/user/Desktop/card.html）", "get_state": "{}"},
    },
    "terminal": {
        "name": "终端", "icon": "terminal", "kind": "web",
        "actions": ["run", "system_report", "clear", "get_state"],
        "desc": "内置真实 Bash 终端：执行命令、查看并输出磁盘/CPU/内存状态报告",
        "args": {"run": "command", "system_report": "path?（默认 /home/user/Desktop/system-report.txt）",
                 "clear": "{}", "get_state": "{}"},
    },
    "calc": {
        "name": "计算器", "icon": "calc", "kind": "web",
        "actions": ["set_expression", "clear", "get_state"],
        "desc": "计算器：计算表达式",
        "args": {"set_expression": "expression", "clear": "{}", "get_state": "{}"},
    },
    "about": {
        "name": "关于", "icon": "info", "kind": "web",
        "actions": ["get_state"],
        "desc": "版本与硬件信息",
        "args": {"get_state": "{}"},
    },
    "market": {
        "name": "应用市场", "icon": "store", "kind": "web",
        "actions": ["list", "search", "set_category", "refresh", "install", "remove", "update_index", "job_status", "get_state"],
        "desc": "应用市场：搜索/分类 Debian 软件包、安装、卸载、更新索引、查看任务",
        "args": {"list": "cat?, q?", "search": "q", "set_category": "cat（如 全部/系统/网络）", "refresh": "{}",
                 "install": "pkg", "remove": "pkg, confirm:true", "update_index": "{}", "job_status": "{}", "get_state": "{}"},
    },
    "apps": {
        "name": "应用中心", "icon": "apps", "kind": "web",
        "actions": ["list", "search", "open", "refresh", "open_store", "open_compat", "get_state"],
        "desc": "应用中心：查看/搜索/打开内置应用（原生外部应用不在 AI 工作台隔离范围）",
        "args": {"list": "q?", "search": "q", "open": "id", "refresh": "{}", "open_store": "{}", "open_compat": "{}", "get_state": "{}"},
    },
    "vault": {
        "name": "保密箱", "icon": "shield", "kind": "web",
        "actions": ["status", "setup", "unlock", "lock", "list", "add", "extract", "delete", "preview", "rename",
                    "set_autolock", "set_force_idle", "change_password", "audit", "get_state"],
        "desc": "保密箱：创建/解锁/锁定、列目录、移入/提取/预览/删除/重命名、自动锁定与审计",
        "args": {"status": "{}", "setup": "password(>=4位)", "unlock": "password", "lock": "{}", "list": "{}",
                 "add": "path 或 paths[]，move?=true", "extract": "id 或 name，dest?（默认 Downloads）",
                 "delete": "id 或 name，confirm:true 或条目名", "preview": "id 或 name", "rename": "id 或 name，to",
                 "set_autolock": "minutes 0-240（0=关闭）", "set_force_idle": "on=true|false", "change_password": "old,new",
                 "audit": "limit?（1-120）", "get_state": "{}"},
    },
    "transfer": {
        "name": "文件互传", "icon": "transfer", "kind": "web",
        "actions": ["status", "refresh", "rename", "reset_code", "add_peer", "remove_peer", "select_peer", "select_path",
                    "send", "save_settings", "open_inbox", "jobs", "delete_received", "get_state"],
        "desc": "文件互传：设备名/传输码、发现与添加对端、选文件发送、设置端口/网卡、收件箱",
        "args": {"status": "{}", "refresh": "{}", "rename": "name", "reset_code": "{}", "add_peer": "addr（IP 或 IP:端口）",
                 "remove_peer": "id", "select_peer": "id", "select_path": "path", "send": "code(6位)，path?, peer?（或先 select_path/select_peer）",
                 "save_settings": "name?/port?/disc_port?/bind_ip?/iface?", "open_inbox": "{}", "jobs": "{}",
                 "delete_received": "name", "get_state": "{}"},
    },
    "image": {
        "name": "图片查看器", "icon": "image", "kind": "web",
        "actions": ["open_path", "create_wallpapers", "system_open", "get_state"],
        "desc": "图片查看器：打开图片、生成柔和代码主题壁纸并预览、用系统应用打开",
        "args": {"open_path": "path", "create_wallpapers": "dir?（默认 /home/user/Desktop/壁纸）, count?=3, query?（主题描述）",
                 "system_open": "{}", "get_state": "{}"},
    },
    "ppt": {
        "name": "演示文稿", "icon": "doc", "kind": "web",
        "actions": ["open_path", "next", "prev", "go_to", "slide_text", "system_open", "get_state"],
        "desc": "内置 PPT/PPTX 查看器：翻页、跳页、读取当前页文字",
        "args": {"open_path": "path", "next": "{}", "prev": "{}", "go_to": "page（1 起）", "slide_text": "{}",
                 "system_open": "{}", "get_state": "{}"},
    },
    "music": {
        "name": "音乐", "icon": "music", "kind": "web",
        "actions": ["list", "play", "shuffle", "pause", "resume", "toggle", "next", "prev", "seek", "set_volume", "refresh", "get_state"],
        "desc": "音乐播放器：播放列表、切歌、暂停/继续、进度、音量",
        "args": {"list": "{}", "play": "index（0 起）或 name 或 path", "shuffle": "{}（从播放列表随机选一首播放）",
                 "pause": "{}", "resume": "{}（继续播放当前曲目）", "toggle": "{}", "next": "{}", "prev": "{}",
                 "seek": "seconds 或 ratio(0-1)", "set_volume": "value(0-100)", "refresh": "{}", "get_state": "{}"},
    },
    "video": {
        "name": "视频", "icon": "video", "kind": "web",
        "actions": ["list", "play", "pause", "toggle", "next", "prev", "seek", "set_volume", "set_speed", "fullscreen",
                    "pip", "load_subtitle", "clear_subtitle", "refresh", "get_state"],
        "desc": "视频播放器：播放列表、倍速、全屏、画中画、字幕、音量、进度",
        "args": {"list": "{}", "play": "index（0 起）或 name 或 path", "pause": "{}", "toggle": "{}", "next": "{}", "prev": "{}",
                 "seek": "seconds 或 ratio(0-1)", "set_volume": "value(0-100)", "set_speed": "rate(0.25-4)",
                 "fullscreen": "on?=true|false", "pip": "on?=true|false", "load_subtitle": "path", "clear_subtitle": "{}",
                 "refresh": "{}", "get_state": "{}"},
    },
    "devices": {
        "name": "磁盘管理", "icon": "disk", "kind": "web",
        "actions": ["list", "refresh", "mount", "unmount", "fsck", "smart", "eject", "label", "format", "wipe", "mklabel", "get_state"],
        "desc": "磁盘与分区：查看、挂载/卸载、检查、SMART、弹出、卷标、格式化（高危需设备名确认）",
        "args": {"list": "{}", "refresh": "{}", "mount": "device（/dev/...）", "unmount": "device", "fsck": "device",
                 "smart": "device", "eject": "device", "label": "device,label,confirm=设备名",
                 "format": "device,fstype(ext4|vfat|exfat|ntfs|swap),label?,confirm=设备名",
                 "wipe": "device,confirm=设备名", "mklabel": "device,scheme(gpt|msdos),confirm=设备名", "get_state": "{}"},
    },
    "install": {
        "name": "系统安装", "icon": "down", "kind": "web",
        "actions": ["list_disks", "plan", "status", "start", "reboot", "refresh", "get_state"],
        "desc": "安装 ploxOS 到磁盘：查看磁盘、安装方案、进度；写盘需 ERASE+erase_disk 双重确认",
        "args": {"list_disks": "{}", "plan": "disk（/dev/...）", "status": "{}",
                 "start": "disk, confirm:'ERASE', erase_disk:true, username?, password?", "reboot": "{}",
                 "refresh": "{}", "get_state": "{}"},
    },
    "printer": {
        "name": "打印", "icon": "printer", "kind": "web",
        "actions": ["status", "install_cups", "add", "action", "remove", "list_models", "refresh", "get_state"],
        "desc": "CUPS 打印：状态、安装服务、添加/删除打印机、设为默认/测试/启用/禁用/取消任务",
        "args": {"status": "{}", "install_cups": "{}", "add": "name,uri,model?,default?", "action": "act(default|test|enable|disable|cancel),name",
                 "remove": "name", "list_models": "q?", "refresh": "{}", "get_state": "{}"},
    },
    "devtools": {
        "name": "开发者", "icon": "code", "kind": "web",
        "actions": ["open_tab", "monitor", "logs", "sandbox", "set_sandbox", "session", "set_session", "tablet",
                    "power_policy", "set_power_policy", "lock_wallpaper", "clear_lock_wallpaper",
                    "backup_list", "backup_export", "backup_import", "update_status", "update_start", "update_cancel",
                    "refresh", "get_state"],
        "desc": "开发者工具：性能监控、日志、沙箱权限、会话协议、手绘板、电源策略、锁屏壁纸、备份、系统更新",
        "args": {"open_tab": "tab=monitor|logs|sandbox|session|tablet", "monitor": "{}", "logs": "source,lines?",
                 "sandbox": "{}", "set_sandbox": "app,files(none|read|write)?,network?,background?", "session": "{}",
                 "set_session": "protocol(x11|wayland),wayland_compositor?", "tablet": "{}", "power_policy": "{}",
                 "set_power_policy": "plugged?/battery?:{screenOff,sleep,performance}", "lock_wallpaper": "path",
                 "clear_lock_wallpaper": "{}", "backup_list": "{}", "backup_export": "{}", "backup_import": "path",
                 "update_status": "{}", "update_start": "{}", "update_cancel": "{}", "refresh": "{}", "get_state": "{}"},
    },
    "guard": {
        "name": "系统保护", "icon": "shield", "kind": "web",
        "actions": ["status", "refresh", "restart_desktop", "free_memory", "get_state"],
        "desc": "桌面守护：体检、重启桌面、停止 AI 释放内存（高危动作会中断任务，需显式确认）",
        "args": {"status": "{}", "refresh": "{}", "restart_desktop": "confirm:'RESTART'", "free_memory": "confirm:'FREE'", "get_state": "{}"},
    },
    "defaults": {
        "name": "默认应用", "icon": "apps", "kind": "web",
        "actions": ["list", "set", "set_many", "reset", "get_state"],
        "desc": "按文件类型设置默认应用（image/video/music/text/pdf/doc/sheet/ppt/archive）",
        "args": {"list": "{}", "set": "kind,app", "set_many": "defaults:{kind:app,...}（或直接传映射）", "reset": "{}", "get_state": "{}"},
    },
    "net": {
        "name": "网络连接", "icon": "wifi", "kind": "web",
        "actions": ["status", "scan", "connect", "wired_up", "repair", "restart_nm", "wifi_power", "refresh", "get_state"],
        "desc": "网络设置：Wi-Fi 扫描/开关/连接、有线重连、修复、重启 NetworkManager",
        "args": {"status": "{}", "scan": "{}", "connect": "ssid,password?", "wired_up": "{}", "repair": "{}",
                 "restart_nm": "{}", "wifi_power": "on=true|false", "refresh": "{}", "get_state": "{}"},
    },
    "compat": {
        "name": "兼容层", "icon": "compat", "kind": "web",
        "actions": ["status", "install_wine", "wine_progress", "wine_check", "prefix_init", "prefix_create", "prefix_backup",
                    "prefix_reset", "prefix_delete", "install_component", "scan_apps", "register_app", "unregister_app",
                    "pe_info", "run_win", "run_appimage", "refresh", "get_state"],
        "desc": "Wine/AppImage 兼容层：状态、安装/检查 Wine、Wine 前缀管理、组件、扫描/登记 exe、PE 信息（启动类为原生窗口）",
        "args": {"status": "{}", "install_wine": "{}", "wine_progress": "{}", "wine_check": "{}",
                 "prefix_init": "name?（默认当前/ default）", "prefix_create": "name?", "prefix_backup": "name?",
                 "prefix_reset": "name?,confirm:name", "prefix_delete": "name?,confirm:name",
                 "install_component": "component,prefix?", "scan_apps": "prefix?",
                 "register_app": "path,prefix?", "unregister_app": "id", "pe_info": "path",
                 "run_win": "path,prefix?,force?", "run_appimage": "path", "refresh": "{}", "get_state": "{}"},
    },
    "browser": {
        "name": "浏览器", "icon": "globe", "kind": "web",
        "actions": ["search", "web_search", "web_fetch", "open_path", "list_tabs", "close_tabs", "save_links", "get_state"],
        "desc": "浏览器：搜索 B 站视频、通用联网网页搜索与网页正文读取、预览本地 HTML/文本，管理 AI 浏览器标签页并导出有用链接清单",
        "args": {"search": "query（B 站视频搜索关键词，如 Linux 桌面美化教程）",
                 "web_search": "query（通用联网搜索关键词）, limit?=5（1-8）",
                 "web_fetch": "url（公网 http/https 链接）, max_chars?=3000（200-12000）",
                 "open_path": "path（本地 .html/.txt 绝对路径，如 /home/user/Desktop/card.html）",
                 "list_tabs": "{}（列出 AI 浏览器标签页：标题/URL/最近使用/使用次数）",
                 "close_tabs": "duplicates?=true（关闭重复 URL）, unused_days?=7（关闭超过 N 天未用的标签）",
                 "save_links": "path?（默认 /home/user/Desktop/浏览器链接清单.txt）, title?",
                 "get_state": "{}"},
    },
    "screenshot": {
        "name": "截图工具", "icon": "image", "kind": "web",
        "actions": ["capture", "get_state"],
        "desc": "截图工具：截取当前屏幕并保存到指定文件夹，文件名自动带上当前时间",
        "args": {"capture": "dir?（默认 /home/user/Desktop/screenshot）, prefix?=Screenshot, filename?（可选）",
                 "get_state": "{}"},
    },
    "assistant": {
        "name": "AI 提问", "icon": "spark", "kind": "web",
        "actions": ["set_mode", "set_web_search", "set_think", "search", "send", "clear", "open_models", "get_state"],
        "desc": "ploxOS 内置 AI 提问窗口：对话/操作模式切换、联网搜索三态与思考策略设置、一键联网提问、发送消息、清空、打开模型/API 面板",
        "args": {"set_mode": "mode=chat|operate", "set_web_search": "mode=auto|on|off",
                 "set_think": "mode=auto|on|off", "search": "query（联网搜索并提问）, mode?=on|off",
                 "send": "text", "clear": "{}", "open_models": "{}", "get_state": "{}"},
    },
}

AI_NATIVE_APPS = [
    {"id": "browser", "name": "ploxOS 浏览器", "kind": "native", "reason": "原生独立浏览器窗口，不在 AI 工作台 iframe 隔离范围"},
    {"id": "writer", "name": "文档（AbiWord）", "kind": "native", "reason": "原生 GTK 应用，不在 AI 工作台 iframe 隔离范围"},
    {"id": "sheetapp", "name": "表格（Gnumeric）", "kind": "native", "reason": "原生 GTK 应用，不在 AI 工作台 iframe 隔离范围"},
    {"id": "pdf", "name": "PDF（Evince）", "kind": "native", "reason": "原生 GTK 应用，不在 AI 工作台 iframe 隔离范围"},
    {"id": "mailapp", "name": "邮件（Claws Mail）", "kind": "native", "reason": "原生 GTK 应用，不在 AI 工作台 iframe 隔离范围"},
]


def _ai_xdotool(args, timeout=3):
    exe = shutil.which("xdotool") or "/usr/bin/xdotool"
    if not os.path.exists(exe):
        return {"ok": False, "error": "未安装 xdotool，无法执行键鼠动作"}
    try:
        r = subprocess.run([exe] + [str(a) for a in args], env=_wm_env(),
                           capture_output=True, text=True, timeout=timeout)
        if r.returncode != 0:
            return {"ok": False, "error": (r.stderr or "xdotool 执行失败").strip()[:160]}
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)[:160]}


def ai_ws_index():
    try:
        return int(workspace_info().get("ai_index", -1))
    except Exception:
        return -1


def ai_screenshot():
    if plox_ai is not None and plox_ai.task_active():
        if int(workspace_info().get("current", 0) or 0) != ai_ws_index():
            return {"ok": False,
                    "error": "AI 任务正在后台 AI 工作台运行，为避免捕获用户桌面，仅支持 target_id 语义操作；"
                             "宿主切换到 AI 工作台后可截图"}
    tool = shutil.which("import") or "/usr/bin/import"
    if not os.path.exists(tool):
        return {"ok": False, "error": "未安装 ImageMagick（import），无法截图"}
    try:
        r = subprocess.run([tool, "-window", "root", AI_SCREENSHOT], env=_wm_env(),
                           capture_output=True, timeout=6)
        if r.returncode != 0 or not os.path.exists(AI_SCREENSHOT):
            return {"ok": False, "error": "截图失败：" + (r.stderr or b"").decode("utf-8", "replace")[:120]}
        return {"ok": True, "path": AI_SCREENSHOT,
                "url": "/api/ai/screenshot?ts=%d" % int(time.time() * 1000)}
    except Exception as e:
        return {"ok": False, "error": str(e)[:160]}


def ai_desktop_state(ai_only=False):
    with WM_LOCK:
        web_wins = [dict(w) for w in (WM_STATE.get("ai_wins") or [] if ai_only else WM_STATE["wins"])]
        viewport = dict(WM_STATE.get("viewport") or {})
        wm_meta = dict(WM_STATE.get("wm") or {})
        ts = WM_STATE.get("ts", 0.0)
    native_wins = [] if ai_only else _ws_filter_native(_wm_native_windows())
    wins = []
    for w in web_wins + native_wins:
        item = dict(w)
        is_native = bool(w.get("native") or str(w.get("id", "")).startswith("x11:"))
        item["kind"] = "native" if is_native else "web"
        item["actions"] = ["focus", "min", "close", "toggle", "tile"] if not is_native else \
            ["focus", "min", "close", "toggle"]
        wins.append(item)
    active = next((w.get("id") for w in wins if w.get("focused")), "")
    if not active and wins:
        active = wins[-1].get("id", "")
    return {"wins": wins, "native_count": len(native_wins), "viewport": viewport,
            "wm": wm_meta, "ts": ts, "active_window": active}


def _ai_fallback_apps():
    out = []
    for root, kind in ((APP_ROOT, "custom"), ("/usr/share/applications", "system")):
        try:
            for a in desktop_apps(root, limit=80):
                out.append({"id": a.get("id", ""), "name": a.get("name", ""),
                            "desc": a.get("comment", ""), "kind": kind})
        except Exception:
            pass
    return out[:120]


def ai_apps():
    apps = []
    for aid, a in AI_DESK_APPS.items():
        item = {"id": aid, "name": a.get("name", aid), "icon": a.get("icon", "apps"),
                "kind": a.get("kind", "web"), "actions": list(a.get("actions") or []),
                "args": dict(a.get("args") or {}), "desc": a.get("desc", "")}
        if a.get("pages"):
            item["pages"] = list(a["pages"])
        apps.append(item)
    return {"ok": True, "apps": apps, "native_apps": AI_NATIVE_APPS,
            "note": "apps 为可在 AI 隔离工作台打开并做语义/精细键鼠操作的内置 Web 应用；"
                    "native_apps 为原生窗口应用，不在 AI 工作台隔离范围，只能由宿主手动操作。",
            "workspace": workspace_info()}


def ai_app_actions(app_id=""):
    aid = str(app_id or "").strip()
    if aid:
        a = AI_DESK_APPS.get(aid)
        if not a:
            return {"ok": False, "error": "未知内置应用：" + aid + "；可用：" + ", ".join(sorted(AI_DESK_APPS))}
        return {"ok": True, "app": aid, "name": a.get("name", aid), "desc": a.get("desc", ""),
                "actions": list(a.get("actions") or []), "args": dict(a.get("args") or {}),
                "pages": list(a.get("pages") or [])}
    return {"ok": True, "apps": {aid: {"name": a.get("name", aid), "desc": a.get("desc", ""),
                                      "actions": list(a.get("actions") or []), "args": dict(a.get("args") or {})}
                                for aid, a in AI_DESK_APPS.items()},
            "native_apps": AI_NATIVE_APPS}


def _ai_public_adapter(a):
    item = {"name": a.get("name", ""), "kind": a.get("kind", "web"),
            "actions": list(a.get("actions") or []), "desc": a.get("desc", "")}
    if a.get("pages"):
        item["pages"] = list(a["pages"])
    return item


def ai_context():
    if plox_ai is None:
        return {"ok": False, "error": "AI 操作层模块未加载"}
    env = _wm_env()
    sw, sh_ = _screen_size(env)
    try:
        ws = workspace_info()
    except Exception:
        ws = {}
    task = plox_ai.task_snapshot()
    task_active = bool(task.get("active"))
    ai_idx = int(ws.get("ai_index", -1)) if ws else -1
    desk = ai_desktop_state(ai_only=task_active)
    ui = plox_ai.ui_snapshot()
    ui_targets = ui.get("targets") or []
    open_ids = []
    for w in desk.get("wins") or []:
        wid = str(w.get("id") or "")
        if wid.startswith("ai:"):
            open_ids.append(wid[3:])
    if task_active:
        # 任务进行中只暴露 AI 工作台内的语义目标，禁止把用户桌面元素交给模型。
        ui_targets = [t for t in ui_targets if t.get("ai")]
        apps = []
        for aid, a in AI_DESK_APPS.items():
            apps.append({"id": aid, "name": a.get("name", aid), "kind": a.get("kind", "web"),
                         "desc": a.get("desc", ""), "actions": list(a.get("actions") or [])})
    else:
        apps = ui.get("apps") or _ai_fallback_apps()
    active = ui.get("active_window") or desk.get("active_window") or ""
    return {
        "ok": True,
        "version": current_version().get("version", "4.67"),
        "ts": time.time(),
        "screen": {"w": sw, "h": sh_},
        "workspace": ws,
        "ai_workspace": {"index": ai_idx, "name": WS_AI_NAME,
                         "viewing": bool(ws and int(ws.get("current", 0) or 0) == ai_idx),
                         "task_active": task_active},
        "task": task,
        "active_window": active,
        "windows": desk["wins"],
        "ui": {"targets": ui_targets, "apps": apps, "age": ui.get("age"),
               "stale": ui.get("stale", True), "active_window": active,
               "screen": ui.get("screen", {}), "report_seq": ui.get("report_seq", 0),
               "raw_count": ui.get("raw_count", 0), "error": ui.get("error", "")},
        "apps": apps,
        "app_adapters": {aid: _ai_public_adapter(a) for aid, a in AI_DESK_APPS.items()},
        "open_app_actions": {aid: dict(AI_DESK_APPS[aid].get("args") or {}) for aid in open_ids if aid in AI_DESK_APPS},
        "native_apps": AI_NATIVE_APPS,
        "screenshot": {"available": bool(os.path.exists(shutil.which("import") or "/usr/bin/import")),
                       "url": "/api/ai/screenshot"},
        "capabilities": ["open_app", "app_action", "click", "right_click", "middle_click", "double_click",
                         "hover", "mouse_move", "mouse_down", "mouse_up", "drag", "wheel", "scroll_to",
                         "type", "set_value", "set_checked", "focus", "key", "wait_for", "window", "tile",
                         "wait", "screenshot", "task_start", "task_end"],
        "input_capabilities": {
            "click": "target_id, button(left|right|middle), count(1-3), modifiers[ctrl/shift/alt/meta], at[0..1,0..1], hold_ms",
            "hover": "target_id, duration_ms, at, leave(移出后收起悬停菜单)",
            "mouse_move/mouse_down/mouse_up": "target_id, button, at, modifiers（可组合长按/自绘拖拽）",
            "drag": "target_id, at; to_target_id+to 或 dx/dy（相对元素像素）; steps, duration_ms",
            "wheel": "target_id（滚动其最近的可滚动容器）, dy, dx, times",
            "scroll_to": "target_id, to(top|bottom|left|right) 或 y/x",
            "key": "target_id, key(Enter/Escape/Tab/ArrowDown/ctrl+a/...), modifiers, count",
            "focus": "target_id, select?（聚焦/全选文本）",
            "set_checked": "target_id, checked=true|false（复选框/单选框/开关）",
            "set_value": "target_id, value, select_by?(value|label|index)",
            "wait_for": "app?, label_contains?, role?, text_contains?, absent?, timeout_ms(<=5000)",
        },
        "hint": "AI 工作台任务进行中：先看 task 与 windows；open_app 只接受 app_adapters 中的内置应用；"
                "优先用 app_action 调语义动作（当前已打开应用的参数见 open_app_actions，全部见 /api/ai/app_actions）；"
                "其余按钮/开关/下拉可用 target_id 配合 click/right_click/double_click/hover/drag/wheel/key/set_value/set_checked；"
                "原生应用（browser/writer/sheetapp/pdf/mailapp）不在 AI 工作台隔离范围。任务结束调用 /api/ai/task/end。"
                if task_active else
                "当前没有进行中的 AI 桌面任务；先 POST /api/ai/task/start {\"goal\":\"...\"} 启动 AI 工作台。"
                "用户桌面控制需在任务内通过隔离的 AI 工作台执行。",
    }


def _ai_task_log(action, res, label=""):
    if plox_ai is None or not plox_ai.task_active():
        return
    ok = bool(res.get("ok", True))
    text = label or ("执行 " + str(action or ""))
    if not ok:
        text = text + " 失败：" + str(res.get("error") or res.get("detail") or "")[:120]
    try:
        plox_ai.task_step(kind="action", text=text, ok=ok, action=str(action or ""),
                          detail=str(res.get("error") or "")[:120])
    except Exception:
        pass


def _ai_queue(cmd, data, **fields):
    if plox_ai is None:
        return {"ok": False, "error": "AI 操作层模块未加载"}
    r = plox_ai.cmd_push(cmd, **fields)
    if r.get("ok") and data.get("wait"):
        try:
            timeout = max(0.2, min(12.0, float(data.get("timeout", 4.0))))
        except Exception:
            timeout = 4.0
        res = plox_ai.wait_result(r.get("seq"), timeout)
        r["result"] = res
        r["confirmed"] = bool(res and res.get("ok"))
        if res is None:
            r["ok"] = False
            r["error"] = "等待前端确认超时（可稍后重试/检查 AI 工作台）"
        elif not res.get("ok"):
            r["ok"] = False
            r["error"] = res.get("detail") or "前端执行失败"
    return r


def ai_task_start(data):
    if plox_ai is None:
        return {"ok": False, "error": "AI 操作层模块未加载"}
    goal = str((data or {}).get("goal") or "").strip()[:240]
    if not goal:
        return {"ok": False, "error": "goal 不能为空"}
    source = str((data or {}).get("source") or "api").strip()[:20]
    ws = workspace_info()
    ai_idx = ws.get("ai_index", -1)
    if ai_idx < 0:
        return {"ok": False, "error": "AI 工作台未配置"}
    # v4.58：由 /api/ai/operate 发起的任务已提前建好快照并标记来源（ai_chat/history 等）；
    # 代理进程随后调用 /api/ai/task/start 时不得重置快照，否则来源会丢失且任务 id 重排。
    task_now = plox_ai.task_snapshot()
    if (source == "plox_agent" and task_now.get("status") == "active"
            and task_now.get("goal") == goal):
        return {"ok": True, "task": task_now, "workspace": ws, "switched": False,
                "hint": "沿用 /api/ai/operate 已创建的任务快照（保留来源与任务 id），AI 工作台在后台按需启动。"}
    task = plox_ai.task_start(goal, source=source, workspace=ai_idx)
    _ws_push_cmd("ai_task_start", task=task, ws=ai_idx)
    return {"ok": True, "task": task, "workspace": ws, "switched": False,
            "hint": "AI 工作台已在后台按需启动，不会切换用户当前桌面；宿主可在桌面 AI 窗口和灵动岛查看进度与当前步骤，也可切到「AI 工作台」查看任务窗口。"}


def ai_task_state():
    if plox_ai is None:
        return {"ok": False, "error": "AI 操作层模块未加载"}
    snap = plox_ai.task_snapshot()
    try:
        snap["workspace"] = workspace_info()
    except Exception:
        snap["workspace"] = {}
    return snap


def ai_task_step(data):
    if plox_ai is None:
        return {"ok": False, "error": "AI 操作层模块未加载"}
    data = data if isinstance(data, dict) else {}
    kw = {}
    for k in ("progress", "phase", "step_current", "step_total", "current_step"):
        if k in data and data.get(k) is not None:
            kw[k] = data.get(k)
    return plox_ai.task_step(kind=data.get("kind", "info"), text=data.get("text", ""),
                             ok=bool(data.get("ok", True)), action=data.get("action", ""),
                             detail=data.get("detail", ""), **kw)


def ai_task_end(data):
    if plox_ai is None:
        return {"ok": False, "error": "AI 操作层模块未加载"}
    data = data if isinstance(data, dict) else {}
    snap = plox_ai.task_end(status=data.get("status", "done"),
                            summary=data.get("summary", ""), error=data.get("error", ""))
    _ws_push_cmd("ai_task_end", task=snap, ws=ai_ws_index())
    return snap


def _ai_pick(data, *names):
    return {k: data[k] for k in names if k in data}


def _ai_need_tid(data, action):
    tid = str(data.get("target_id") or data.get("id") or "").strip()
    if not tid:
        return None, {"ok": False, "error": "AI 工作台任务进行中，%s 必须提供 target_id（禁止全屏坐标/全局注入，避免影响用户桌面）" % action}
    return tid, None


def _ai_queue_input(cmd, data, tid, label, *extra):
    fields = {"target_id": tid, "ws": "ai"}
    fields.update(_ai_pick(data, *extra))
    r = _ai_queue(cmd, data, **fields)
    _ai_task_log(cmd, r, label + " " + tid)
    return r


def ai_act_wait_for(data):
    if plox_ai is None:
        return {"ok": False, "error": "AI 操作层模块未加载"}
    app = str(data.get("app") or "").strip()
    role = str(data.get("role") or "").strip().lower()
    lc = str(data.get("label_contains") if data.get("label_contains") is not None else data.get("label") or "").strip().lower()
    tc = str(data.get("text_contains") or "").strip().lower()
    vc = str(data.get("value_contains") or "").strip().lower()
    absent = bool(data.get("absent"))
    if not (app or role or lc or tc or vc):
        return {"ok": False, "error": "wait_for 需要 app/label_contains/role/text_contains/value_contains 至少一项"}
    try:
        raw_to = data.get("timeout_ms")
        if raw_to is None:
            timeout = float(data.get("timeout", 3.0) or 3.0)
        else:
            timeout = float(raw_to) / 1000.0
    except Exception:
        timeout = 3.0
    timeout = max(0.1, min(5.0, timeout))
    started = time.time()
    deadline = started + timeout
    last_match = None
    active = plox_ai.task_active()

    def match(t):
        if active and not t.get("ai"):
            return False
        if app and str(t.get("app") or "") != app:
            return False
        if role and str(t.get("role") or "").lower() != role:
            return False
        label = str(t.get("label") or "").lower()
        text = (str(t.get("text") or "") + " " + str(t.get("label") or "")).lower()
        value = str(t.get("value") or "").lower()
        if lc and lc not in label:
            return False
        if tc and tc not in text:
            return False
        if vc and vc not in value:
            return False
        return True

    while True:
        ui = plox_ai.ui_snapshot()
        hits = [t for t in (ui.get("targets") or []) if match(t)]
        if hits:
            last_match = hits[0]
        ok = (not hits) if absent else bool(hits)
        if ok:
            target = None
            if hits:
                h = hits[0]
                target = {"id": h.get("id"), "role": h.get("role"), "label": h.get("label"),
                          "value": h.get("value"), "app": h.get("app"), "disabled": bool(h.get("disabled"))}
            return {"ok": True, "matched": bool(hits), "target": target,
                    "waited_ms": int((time.time() - started) * 1000)}
        if time.time() >= deadline:
            return {"ok": False, "error": "wait_for 等待超时（%.1f 秒）" % timeout,
                    "last_target": ({"id": last_match.get("id"), "label": last_match.get("label")} if last_match else None),
                    "waited_ms": int((time.time() - started) * 1000)}
        time.sleep(0.12)


def ai_act(data):
    if plox_ai is None:
        return {"ok": False, "error": "AI 操作层模块未加载"}
    if not isinstance(data, dict):
        return {"ok": False, "error": "invalid payload"}
    action = str(data.get("action") or "").strip().lower()[:24]
    env = _wm_env()
    task_active = plox_ai.task_active()

    if action == "open_app":
        aid = str(data.get("app_id") or data.get("id") or "").strip()
        if task_active:
            if aid not in AI_DESK_APPS:
                native = next((x for x in AI_NATIVE_APPS if x["id"] == aid), None)
                if native:
                    return {"ok": False, "error": native["reason"] + "：" + aid}
                return {"ok": False, "error": "AI 工作台不允许打开该应用：" + aid +
                                                "；允许：" + ", ".join(sorted(AI_DESK_APPS))}
            r = _ai_queue("open_app", data, app_id=aid, ws="ai", background=True,
                          arg=str(data.get("arg") or "")[:400])
            _ai_task_log("open_app", r, "打开应用 " + aid)
            return r
        if str(data.get("workspace") or "").strip().lower() in ("ai", "ai 工作台", "ai工作台"):
            return {"ok": False, "error": "AI 工作台未启动：请先 POST /api/ai/task/start 启动任务"}
        r = _ai_queue("open_app", data, app_id=aid)
        _ai_task_log("open_app", r, "打开应用 " + aid)
        return r

    if action == "notify":
        return ai_notify_action(data)

    if action == "app_action":
        if not task_active:
            return {"ok": False, "error": "AI 工作台未启动：请先 POST /api/ai/task/start 启动任务"}
        app = str(data.get("app") or "").strip()
        cmd = str(data.get("command") or data.get("cmd") or "").strip().lower()
        adapter = AI_DESK_APPS.get(app)
        if not adapter:
            native = next((x for x in AI_NATIVE_APPS if x["id"] == app), None)
            if native:
                return {"ok": False, "error": native["reason"] + "：" + app}
            return {"ok": False, "error": "未知的内置应用：" + app + "；可用：" + ", ".join(sorted(AI_DESK_APPS))}
        if cmd not in (adapter.get("actions") or []):
            return {"ok": False, "error": "应用 %s 不支持动作 %s；支持：%s" %
                                           (app, cmd, "/".join(adapter.get("actions") or []))}
        args = data.get("args") if isinstance(data.get("args"), dict) else {}
        if app == "settings" and cmd == "open_page":
            page = str(args.get("page") or "").strip()
            if page != "home" and page not in (adapter.get("pages") or []):
                return {"ok": False, "error": "未知设置页：" + page + "；可用：" + ", ".join(adapter.get("pages") or [])}
            args = {"page": page}
        elif app == "settings" and cmd in ("set_pref", "set_prefs", "set_theme", "get_pref"):
            pass
        elif app == "terminal" and cmd == "run":
            command = str(args.get("command") or args.get("cmd") or "").strip()[:2000]
            if not command:
                return {"ok": False, "error": "run 需要 args.command"}
            args = {"command": command}
        elif app == "files" and cmd in ("navigate", "open_path", "open_selected"):
            path = str(args.get("path") or "").strip()[:500]
            if not path.startswith("/"):
                return {"ok": False, "error": "%s 需要绝对路径 args.path" % cmd}
            args = dict(args); args["path"] = path
        elif cmd == "list_pages" and app == "settings":
            args = {}
        if data.get("wait") is True and data.get("timeout") is None:
            data = dict(data); data["timeout"] = 4.0
        r = _ai_queue("app_cmd", data, app=app, action=cmd, args=args, ws="ai")
        _ai_task_log("app_action", r, "内置应用 %s.%s" % (app, cmd))
        return r

    if action == "click":
        tid = str(data.get("target_id") or data.get("id") or "").strip()
        if tid:
            return _ai_queue_input("click", data, tid, "点击目标", "button", "count", "modifiers", "at", "hold_ms")
        if task_active:
            return {"ok": False, "error": "AI 任务进行中请使用 target_id，禁止全屏坐标点击（避免影响用户桌面）"}
        if "x" not in data or "y" not in data:
            return {"ok": False, "error": "需要 target_id 或 x,y"}
        try:
            sw, sh_ = _screen_size(env)
            x = max(0, min(sw - 1, int(float(data.get("x")))))
            y = max(0, min(sh_ - 1, int(float(data.get("y")))))
        except Exception:
            return {"ok": False, "error": "无效坐标"}
        r = _ai_xdotool(["mousemove", "--sync", x, y, "click", 1])
        r.update(x=x, y=y)
        return r

    if action in ("right_click", "middle_click", "double_click"):
        tid = str(data.get("target_id") or data.get("id") or "").strip()
        btn_name = "right" if action == "right_click" else ("middle" if action == "middle_click" else "left")
        cnt = 2 if action == "double_click" else 1
        if tid:
            merged = dict(data)
            merged.setdefault("button", btn_name)
            merged.setdefault("count", cnt)
            return _ai_queue_input("click", merged, tid, action + " 目标", "button", "count", "modifiers", "at", "hold_ms")
        if task_active:
            return {"ok": False, "error": "AI 任务进行中 %s 必须提供 target_id" % action}
        args = []
        if "x" in data and "y" in data:
            try:
                sw, sh_ = _screen_size(env)
                args += ["mousemove", "--sync", str(max(0, min(sw - 1, int(float(data["x"]))))),
                         str(max(0, min(sh_ - 1, int(float(data["y"])))))]
            except Exception:
                return {"ok": False, "error": "无效坐标"}
        xbtn = 3 if btn_name == "right" else (2 if btn_name == "middle" else 1)
        if cnt == 2:
            args += ["click", "--repeat", "2", "--delay", "70", str(xbtn)]
        else:
            args += ["click", str(xbtn)]
        return _ai_xdotool(args)

    if action in ("hover", "mouse_move"):
        tid = str(data.get("target_id") or data.get("id") or "").strip()
        if tid:
            if action == "hover":
                return _ai_queue_input("hover", data, tid, "悬停目标", "at", "duration_ms", "leave", "modifiers")
            d0 = dict(data); d0.update({"phase": "move", "at": data.get("at"), "modifiers": data.get("modifiers")})
            return _ai_queue_input("pointer", d0, tid, "移动鼠标到目标", "phase", "at", "modifiers")
        if task_active:
            return {"ok": False, "error": "AI 任务进行中 %s 必须提供 target_id" % action}
        if "x" in data and "y" in data:
            try:
                sw, sh_ = _screen_size(env)
                x = max(0, min(sw - 1, int(float(data["x"]))))
                y = max(0, min(sh_ - 1, int(float(data["y"]))))
            except Exception:
                return {"ok": False, "error": "无效坐标"}
            return _ai_xdotool(["mousemove", "--sync", x, y])
        return {"ok": False, "error": "需要 target_id 或 x,y"}

    if action in ("mouse_down", "mouse_up"):
        tid = str(data.get("target_id") or data.get("id") or "").strip()
        if not tid:
            return {"ok": False, "error": "%s 仅支持 AI 工作台 target_id 控件" % action}
        d0 = dict(data); d0.update({"phase": "down" if action == "mouse_down" else "up",
                                     "button": data.get("button"), "at": data.get("at"),
                                     "modifiers": data.get("modifiers"), "hold_ms": data.get("hold_ms"),
                                     "click": data.get("click", True)})
        return _ai_queue_input("pointer", d0, tid, action + " 目标", "phase", "button", "at", "modifiers", "hold_ms", "click")

    if action == "drag":
        tid = str(data.get("target_id") or data.get("id") or "").strip()
        if not tid:
            return {"ok": False, "error": "drag 需要起点 target_id（可用 to_target_id 或 dx/dy 指定终点）"}
        return _ai_queue_input("drag", data, tid, "拖拽目标", "at", "to_target_id", "to", "dx", "dy",
                               "steps", "duration_ms", "button", "modifiers")

    if action in ("wheel", "scroll"):
        tid = str(data.get("target_id") or data.get("id") or "").strip()
        if tid:
            return _ai_queue_input("wheel", data, tid, "滚动目标", "dy", "dx", "times")
        if task_active:
            return {"ok": False, "error": "AI 任务进行中 %s 必须提供 target_id（滚动其最近的可滚动容器）" % action}
        dy = float(data.get("dy", data.get("delta_y", 0)) or 0)
        dx = float(data.get("dx", data.get("delta_x", 0)) or 0)
        times = max(1, min(20, int(data.get("times", 1) or 1)))
        n = min(20, max(1, int(max(abs(dy), abs(dx)) / 100) or 1)) * times
        btn = "5" if dy > 0 else ("4" if dy < 0 else ("7" if dx > 0 else "6"))
        return _ai_xdotool(["click", "--repeat", str(n), "--delay", "25", btn])

    if action == "scroll_to":
        tid = str(data.get("target_id") or data.get("id") or "").strip()
        if not tid:
            return {"ok": False, "error": "scroll_to 需要 target_id"}
        return _ai_queue_input("scroll_to", data, tid, "滚动到位置", "to", "y", "x")

    if action == "focus":
        tid = str(data.get("target_id") or data.get("id") or "").strip()
        if not tid:
            return {"ok": False, "error": "focus 需要 target_id"}
        return _ai_queue_input("focus", data, tid, "聚焦目标", "select")

    if action == "set_checked":
        tid = str(data.get("target_id") or data.get("id") or "").strip()
        if not tid:
            return {"ok": False, "error": "set_checked 需要 target_id"}
        if "checked" not in data:
            return {"ok": False, "error": "set_checked 需要 checked=true|false"}
        return _ai_queue_input("set_checked", data, tid, "设置勾选状态", "checked")

    if action in ("type", "set_value"):
        text = str(data.get("text" if action == "type" else "value") or "")[:2000]
        tid = str(data.get("target_id") or "").strip()
        if task_active:
            if not tid:
                return {"ok": False, "error": "AI 任务进行中必须提供 target_id，禁止向用户桌面发送键鼠输入"}
            fields = {"target_id": tid, "submit": bool(data.get("submit")), "ws": "ai"}
            fields["text" if action == "type" else "value"] = text
            if action == "set_value" and data.get("select_by") in ("value", "label", "index"):
                fields["select_by"] = data["select_by"]
            r = _ai_queue(action, data, **fields)
            _ai_task_log(action, r, ("输入到 " if action == "type" else "设置值 ") + tid)
            return r
        if action == "type" and not text:
            return {"ok": False, "error": "text 不能为空"}
        if tid or data.get("web"):
            fields = {"target_id": tid, "submit": bool(data.get("submit"))}
            fields["text" if action == "type" else "value"] = text
            if action == "set_value" and data.get("select_by") in ("value", "label", "index"):
                fields["select_by"] = data["select_by"]
            r = _ai_queue(action, data, **fields)
            _ai_task_log(action, r, ("输入到 " if action == "type" else "设置值 ") + tid)
            return r
        if action != "type":
            return {"ok": False, "error": "set_value 需要 target_id"}
        r = _ai_xdotool(["type", "--delay", "12", "--clearmodifiers", "--", text], timeout=8)
        if r.get("ok") and data.get("submit"):
            r2 = _ai_xdotool(["key", "--clearmodifiers", "--", "Return"])
            if not r2.get("ok"):
                r.update(ok=False, error=r2.get("error", "回车失败"))
        return r

    if action == "key":
        tid = str(data.get("target_id") or "").strip()
        if task_active:
            if not tid:
                return {"ok": False, "error": "AI 任务进行中 key 必须提供 target_id（仅向 AI 工作台控件发按键）；禁止全局按键注入"}
            return _ai_queue_input("key", data, tid, "按键", "key", "keys", "modifiers", "count")
        if tid:
            return _ai_queue_input("key", data, tid, "按键", "key", "keys", "modifiers", "count")
        keys = str(data.get("keys") or "").strip()
        if not keys:
            k0 = str(data.get("key") or "").strip()
            mods0 = data.get("modifiers") if isinstance(data.get("modifiers"), list) else []
            keys = "+".join([str(x) for x in mods0[:4]] + ([k0] if k0 else []))
        if not re.fullmatch(r"[A-Za-z0-9_+\-]{1,40}", keys or ""):
            return {"ok": False, "error": "无效按键（示例：Return、ctrl+l、Escape）"}
        return _ai_xdotool(["key", "--clearmodifiers", "--", keys])

    if action == "wait_for":
        if task_active:
            data = dict(data)
        return ai_act_wait_for(data)

    if action == "open_url":
        if task_active:
            return {"ok": False, "error": "AI 工作台任务进行中不启动宿主原生浏览器；请使用内置应用"}
        url = str(data.get("url") or "").strip()[:600]
        try:
            u = urlparse(url)
        except Exception:
            return {"ok": False, "error": "无效 URL"}
        if u.scheme not in ("http", "https") or not u.netloc:
            return {"ok": False, "error": "仅允许 http/https URL"}
        browser = "/usr/bin/plox-browser"
        cmd = [browser, url] if os.path.exists(browser) else (["xdg-open", url] if shutil.which("xdg-open") else [])
        if not cmd:
            return {"ok": False, "error": "未找到 plox-browser/xdg-open"}
        try:
            subprocess.Popen(cmd, start_new_session=True, env=env)
            return {"ok": True, "url": url, "browser": os.path.basename(cmd[0])}
        except Exception as e:
            return {"ok": False, "error": str(e)[:160]}

    if action == "switch_workspace":
        if task_active:
            return {"ok": False, "error": "AI 任务进行中不能切换用户工作桌面；宿主可手动切到「AI 工作台」查看"}
        if data.get("delta") is not None:
            return workspace_switch(delta=data.get("delta"))
        return workspace_switch(to=data.get("to", data.get("index")))

    if action == "window":
        cmd = str(data.get("cmd") or "").strip().lower()
        if cmd not in ("focus", "toggle", "min", "close", "tile"):
            return {"ok": False, "error": "窗口命令仅支持 focus/toggle/min/close/tile"}
        wid = str(data.get("id") or data.get("window_id") or "").strip()
        if not wid:
            return {"ok": False, "error": "需要窗口 id"}
        if task_active and not wid.startswith("ai:"):
            return {"ok": False, "error": "AI 任务只能操作 AI 工作台窗口（id 以 ai: 开头）"}
        if wid.startswith("x11:"):
            return wm_native_cmd(cmd, wid[4:])
        r = wm_cmd_push(cmd, wid)
        _ai_task_log("window", r, "窗口 " + cmd + " " + wid)
        return r

    if action == "tile":
        if task_active:
            return {"ok": True, "skipped": True,
                    "hint": "AI 工作台窗口在宿主切换到该桌面时自动铺放；无需额外铺屏"}
        r_native = tile_windows()
        r_web = wm_cmd_push("tile", "")
        return {"ok": bool(r_native.get("ok", True)), "native": r_native, "web": r_web}

    if action == "wait":
        try:
            ms = max(50, min(5000, int(float(data.get("ms", 300)))))
        except Exception:
            ms = 300
        time.sleep(ms / 1000.0)
        return {"ok": True, "waited_ms": ms}

    if action == "screenshot":
        return ai_screenshot()

    return {"ok": False, "error": "未知 action；支持 open_app/app_action/click/right_click/middle_click/double_click/"
                                   "hover/mouse_move/mouse_down/mouse_up/drag/wheel/scroll/scroll_to/type/set_value/"
                                   "set_checked/focus/key/wait_for/open_url/switch_workspace/window/tile/wait/screenshot"}


# ---------- v4.44 / v4.50：多工作桌面（虚拟工作区）与 AI 精简工作台 ----------
# v4.46：支持最多 12 个工作桌面，可新建 / 命名 / 重命名 / 删除 / 排序
# v4.50：末尾固定保留「AI 工作台」，只给 AI 操作任务使用，用户可切换查看。
WS_DEFAULT_NAMES = ["桌面 1"]
WS_AI_NAME = "AI 工作台"
WS_MAX = 12
WS_CFG = os.path.join(HOME, ".config", "ploxos", "workspaces.json")
_WS_LOCK = threading.Lock()
_WS_STATE = {"current": 0, "names": list(WS_DEFAULT_NAMES),
             "kinds": ["normal"] * len(WS_DEFAULT_NAMES), "ver": 1, "loaded": False}
_WS_NATIVE = {}          # 原生 X11/Wine 窗口 wid -> 工作桌面编号（按工作桌面隔离显示）
_WS_SWITCH_HIDDEN = set()  # 因切换工作桌面而被最小化的原生窗口，回到所属桌面时恢复


def _ws_clean_names(raw):
    out = []
    if isinstance(raw, list):
        for x in raw[:WS_MAX]:
            t = " ".join(str(x or "").replace("\n", " ").replace("\r", " ").split()).strip()
            if t:
                out.append(t[:20])
    return out or list(WS_DEFAULT_NAMES)


def _ws_clean_kinds(raw, n):
    kinds = []
    if isinstance(raw, list):
        for x in raw[:n]:
            v = str(x or "").strip().lower()
            kinds.append("ai" if v == "ai" else "normal")
    while len(kinds) < n:
        kinds.append("normal")
    # 只保留一个 AI 工作台
    seen_ai = False
    for i in range(len(kinds)):
        if kinds[i] == "ai":
            if seen_ai:
                kinds[i] = "normal"
            seen_ai = True
    return kinds


def _ws_ensure_ai(names, kinds):
    """确保有且只有一个 AI 工作台，并固定放在最右侧。"""
    names = list(names)
    kinds = list(kinds)
    ai_idx = -1
    for i, k in enumerate(kinds):
        if k == "ai":
            ai_idx = i
            break
    if ai_idx < 0:
        for i, nm in enumerate(names):
            if nm in (WS_AI_NAME, "AI 桌面"):
                ai_idx = i
                kinds[i] = "ai"
                break
    if ai_idx < 0:
        if len(names) >= WS_MAX:
            names = names[:WS_MAX - 1]
            kinds = kinds[:WS_MAX - 1]
        names.append(WS_AI_NAME)
        kinds.append("ai")
        ai_idx = len(names) - 1
    elif ai_idx != len(names) - 1:
        n = names.pop(ai_idx)
        kinds.pop(ai_idx)
        names.append(n)
        kinds.append("ai")
    return names[:WS_MAX], kinds[:WS_MAX], len(names[:WS_MAX]) - 1


def _ws_load_locked():
    if _WS_STATE.get("loaded"):
        return
    _WS_STATE["loaded"] = True
    names = list(WS_DEFAULT_NAMES)
    kinds = ["normal"] * len(names)
    cur = 0
    try:
        with open(WS_CFG, "r", encoding="utf-8") as f:
            cfg = json.load(f) or {}
        names = _ws_clean_names(cfg.get("names"))
        kinds = _ws_clean_kinds(cfg.get("kinds"), len(names))
        cur = int(cfg.get("current", 0) or 0) % len(names)
    except Exception:
        names = list(WS_DEFAULT_NAMES)
        kinds = ["normal"] * len(names)
        cur = 0
    # v4.58：新默认只有一个普通桌面 + 一个 AI 工作台；旧版未改动过的 4 桌面默认配置自动收敛。
    _old_default = ["桌面 1", "桌面 2", "桌面 3", "桌面 4"]
    _plain = [k for k in kinds if k != "ai"]
    if names in (_old_default, _old_default + [WS_AI_NAME]) and all(k == "normal" for k in _plain):
        names = ["桌面 1"]
        kinds = ["normal"]
    names, kinds, ai_idx = _ws_ensure_ai(names, kinds)
    if cur == ai_idx or cur >= len(names) or cur < 0:
        cur = 0
    _WS_STATE["names"] = names
    _WS_STATE["kinds"] = kinds
    _WS_STATE["current"] = cur
    try:
        _ws_persist(cur, names, kinds)
    except Exception:
        pass


def _ws_snap_locked():
    _ws_load_locked()
    names = list(_WS_STATE.get("names") or WS_DEFAULT_NAMES)
    kinds = _ws_clean_kinds(_WS_STATE.get("kinds"), len(names))
    cur = int(_WS_STATE.get("current", 0) or 0) % len(names)
    ai_index = len(names) - 1 if kinds and kinds[-1] == "ai" else -1
    return {"ok": True, "current": cur, "total": len(names), "names": names,
            "kinds": kinds, "ai_index": ai_index, "ai_name": WS_AI_NAME,
            "ver": int(_WS_STATE.get("ver", 1) or 1)}


def workspace_info():
    with _WS_LOCK:
        return _ws_snap_locked()


def _ws_persist(cur, names, kinds=None):
    try:
        os.makedirs(os.path.dirname(WS_CFG), exist_ok=True)
        if kinds is None:
            kinds = ["normal"] * len(names)
        tmp = WS_CFG + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"current": cur, "names": list(names), "kinds": list(kinds)}, f, ensure_ascii=False, indent=2)
        os.replace(tmp, WS_CFG)
    except Exception:
        pass


def _ws_push_cmd(cmd, **kw):
    global WM_CMD_SEQ
    with WM_LOCK:
        WM_CMD_SEQ += 1
        rec = {"seq": WM_CMD_SEQ, "cmd": cmd, "ts": time.time()}
        rec.update(kw)
        WM_CMD_QUEUE.append(rec)
        if len(WM_CMD_QUEUE) > 200:
            del WM_CMD_QUEUE[:len(WM_CMD_QUEUE) - 150]


def _wm_is_hidden(wid):
    try:
        xp = subprocess.run([shutil.which("xprop") or "xprop", "-id", wid, "_NET_WM_STATE"],
                            capture_output=True, text=True, timeout=0.6, env=_wm_x_env()).stdout
        return "_NET_WM_STATE_HIDDEN" in xp
    except Exception:
        return False


def _x11_iconify(wid):
    """用 XIconifyWindow 最小化原生窗口（Openbox 标准 ICCCM 路径，无需 xdotool）。"""
    try:
        import ctypes
        x11 = ctypes.CDLL("libX11.so.6")
        x11.XOpenDisplay.restype = ctypes.c_void_p
        x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
        x11.XIconifyWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int]
        x11.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
        x11.XCloseDisplay.argtypes = [ctypes.c_void_p]
        d = x11.XOpenDisplay(b":0")
        if not d:
            return False
        try:
            w = int(str(wid), 16)
            x11.XIconifyWindow(d, w, 0)
            x11.XSync(d, 0)
        finally:
            x11.XCloseDisplay(d)
        return True
    except Exception:
        return False


def _ws_restore_native(to_ws):
    """恢复映射到 to_ws 且是被工作桌面切换隐藏的原生窗口。"""
    env = _wm_x_env()
    wmctrl = shutil.which("wmctrl") or "/usr/bin/wmctrl"
    for wid, ws in list(_WS_NATIVE.items()):
        if ws != to_ws or wid not in _WS_SWITCH_HIDDEN:
            continue
        try:
            r = subprocess.run([wmctrl, "-i", "-a", wid], capture_output=True, text=True,
                               timeout=1.2, env=env)
            if r.returncode != 0:
                subprocess.run([wmctrl, "-i", "-R", wid], capture_output=True, text=True,
                               timeout=1.2, env=env)
        except Exception:
            pass
        _WS_SWITCH_HIDDEN.discard(wid)


def _ws_native_apply(old, new):
    """切换工作桌面时隔离原生 X11/Wine 窗口：离开的窗口最小化，所属窗口恢复。"""
    try:
        wins = _wm_native_windows(max_age=0)
    except Exception:
        return
    ids = []
    for w in wins:
        wid = str(w.get("wid") or "")
        if not wid:
            continue
        ids.append(wid)
        if wid not in _WS_NATIVE:
            _WS_NATIVE[wid] = old
    for k in list(_WS_NATIVE.keys()):
        if k not in ids:
            _WS_NATIVE.pop(k, None)
            _WS_SWITCH_HIDDEN.discard(k)
    # 先把旧桌面仍未最小化的原生窗口收起来
    for wid in ids:
        if _WS_NATIVE.get(wid) != old or wid in _WS_SWITCH_HIDDEN:
            continue
        if _wm_is_hidden(wid):
            continue
        if _x11_iconify(wid):
            _WS_SWITCH_HIDDEN.add(wid)
    # 恢复新桌面所属、且是被工作桌面切换隐藏的窗口
    _ws_restore_native(new)
    with _WM_NATIVE_LOCK:
        _WM_NATIVE_CACHE["ts"] = 0.0


def _ws_filter_native(wins):
    cur = int(workspace_info().get("current", 0) or 0)
    out = []
    for w in wins:
        wid = str(w.get("wid") or "")
        if wid:
            if wid not in _WS_NATIVE:
                _WS_NATIVE[wid] = cur
            if _WS_NATIVE.get(wid) != cur:
                continue
        out.append(w)
    return out


def workspace_switch(to=None, delta=None):
    """切换工作桌面：先更新后端共享状态并持久化，再推送命令给 Web 窗口管理器。"""
    with _WS_LOCK:
        info = _ws_snap_locked()
        total = info["total"]
        cur = info["current"]
        names = list(info["names"])
        kinds = list(info["kinds"])
        try:
            if to is not None and str(to) != "":
                nxt = int(to) % total
            else:
                nxt = (cur + int(delta or 1)) % total
        except Exception:
            nxt = (cur + 1) % total
        changed = nxt != cur
        _WS_STATE["current"] = nxt
        if changed:
            _WS_STATE["ver"] = info["ver"] + 1
        info = _ws_snap_locked()
        info["changed"] = changed
    if changed:
        _ws_persist(nxt, names, kinds)
        _ws_native_apply(cur, nxt)
        _ws_push_cmd("workspace", ws=nxt)
    return info


def workspace_add(name=None):
    """新建工作桌面（最多 12 个，含 AI 工作台）：插在 AI 工作台之前并切换过去。"""
    with _WS_LOCK:
        info = _ws_snap_locked()
        names = list(info["names"])
        kinds = list(info["kinds"])
        if len(names) >= WS_MAX:
            return {"ok": False, "error": "最多只能创建 12 个工作桌面（含 AI 工作台）", **info}
        old_cur = info["current"]
        total_old = len(names)
        ai_idx = len(names) - 1 if kinds and kinds[-1] == "ai" else len(names)
        raw = " ".join(str(name or "").split()).strip()[:20]
        if not raw:
            n = 1
            while ("桌面 %d" % n) in names:
                n += 1
            raw = "桌面 %d" % n
        new_idx = ai_idx
        names.insert(new_idx, raw)
        kinds.insert(new_idx, "normal")
        map_ = [(i if i < new_idx else i + 1) for i in range(total_old)]
        _WS_STATE["names"] = names
        _WS_STATE["kinds"] = kinds
        _WS_STATE["current"] = new_idx
        _WS_STATE["ver"] = info["ver"] + 1
        _ws_persist(new_idx, names, kinds)
        info = _ws_snap_locked()
        info["added"] = new_idx
    for wid, ws in list(_WS_NATIVE.items()):
        if 0 <= ws < len(map_):
            _WS_NATIVE[wid] = map_[ws]
    _ws_native_apply(old_cur, new_idx)
    _ws_push_cmd("workspace_sync", names=info["names"], kinds=info["kinds"], current=info["current"], map=map_)
    return info


def workspace_rename(index, name):
    with _WS_LOCK:
        info = _ws_snap_locked()
        names = list(info["names"])
        kinds = list(info["kinds"])
        try:
            idx = int(index)
        except Exception:
            return {"ok": False, "error": "无效的工作桌面编号", **info}
        if idx < 0 or idx >= len(names):
            return {"ok": False, "error": "无效的工作桌面编号", **info}
        new_name = " ".join(str(name or "").split()).strip()[:20]
        if not new_name:
            return {"ok": False, "error": "桌面名称不能为空", **info}
        names[idx] = new_name
        _WS_STATE["names"] = names
        _WS_STATE["ver"] = info["ver"] + 1
        _ws_persist(info["current"], names, kinds)
        info = _ws_snap_locked()
    _ws_push_cmd("workspace_sync", names=info["names"], kinds=info["kinds"], current=info["current"],
                 map=list(range(len(info["names"]))))
    return info


def workspace_delete(index):
    with _WS_LOCK:
        info = _ws_snap_locked()
        names = list(info["names"])
        kinds = list(info["kinds"])
        total = len(names)
        try:
            idx = int(index)
        except Exception:
            return {"ok": False, "error": "无效的工作桌面编号", **info}
        if idx < 0 or idx >= total:
            return {"ok": False, "error": "无效的工作桌面编号", **info}
        if kinds[idx] == "ai":
            return {"ok": False, "error": "AI 工作台是系统保留桌面，不能删除", **info}
        if sum(1 for k in kinds if k != "ai") <= 1:
            return {"ok": False, "error": "至少保留一个用户工作桌面", **info}
        if total <= 1:
            return {"ok": False, "error": "至少保留一个工作桌面", **info}
        old_cur = info["current"]
        if idx < old_cur:
            new_cur = old_cur - 1
        elif idx == old_cur:
            # 删除当前桌面时优先回到前一个普通桌面，绝不自动落到 AI 工作台
            if idx > 0 and kinds[idx - 1] != "ai":
                new_cur = idx - 1
            elif idx < total - 1 and kinds[idx + 1] != "ai":
                new_cur = idx
            else:
                new_cur = 0
        else:
            new_cur = old_cur
        names.pop(idx)
        kinds.pop(idx)
        map_ = []
        for i in range(total):
            if i == idx:
                map_.append(new_cur)
            elif i < idx:
                map_.append(i)
            else:
                map_.append(i - 1)
        _WS_STATE["names"] = names
        _WS_STATE["kinds"] = kinds
        _WS_STATE["current"] = new_cur
        _WS_STATE["ver"] = info["ver"] + 1
        _ws_persist(new_cur, names, kinds)
        info = _ws_snap_locked()
    for wid, ws in list(_WS_NATIVE.items()):
        if 0 <= ws < len(map_):
            _WS_NATIVE[wid] = map_[ws]
    _ws_restore_native(new_cur)
    with _WM_NATIVE_LOCK:
        _WM_NATIVE_CACHE["ts"] = 0.0
    _ws_push_cmd("workspace_sync", names=info["names"], kinds=info["kinds"], current=info["current"], map=map_)
    return info


def workspace_reorder(src, dst):
    with _WS_LOCK:
        info = _ws_snap_locked()
        names = list(info["names"])
        kinds = list(info["kinds"])
        total = len(names)
        ai_idx = len(names) - 1 if kinds and kinds[-1] == "ai" else total
        try:
            a, b = int(src), int(dst)
        except Exception:
            return {"ok": False, "error": "无效的排序位置", **info}
        if a < 0 or a >= total or b < 0 or b >= total:
            return {"ok": False, "error": "无效的排序位置", **info}
        if a == b:
            return info
        if a >= ai_idx or b >= ai_idx:
            return {"ok": False, "error": "AI 工作台固定在最右侧，不能参与排序", **info}
        old_cur = info["current"]
        ids = list(range(ai_idx))
        moved = ids.pop(a)
        ids.insert(b, moved)
        ids.append(ai_idx)
        map_ = [0] * total
        for new_pos, old_pos in enumerate(ids):
            map_[old_pos] = new_pos
        new_names = [names[old_pos] for old_pos in ids]
        new_kinds = [kinds[old_pos] for old_pos in ids]
        new_cur = map_[old_cur]
        _WS_STATE["names"] = new_names
        _WS_STATE["kinds"] = new_kinds
        _WS_STATE["current"] = new_cur
        _WS_STATE["ver"] = info["ver"] + 1
        _ws_persist(new_cur, new_names, new_kinds)
        info = _ws_snap_locked()
    for wid, ws in list(_WS_NATIVE.items()):
        if 0 <= ws < len(map_):
            _WS_NATIVE[wid] = map_[ws]
    with _WM_NATIVE_LOCK:
        _WM_NATIVE_CACHE["ts"] = 0.0
    _ws_push_cmd("workspace_sync", names=info["names"], kinds=info["kinds"], current=info["current"], map=map_)
    return info


def workspace_move_window(win_id, target):
    """v4.46：把指定窗口移动到目标工作桌面（Win11 任务视图 / 窗口菜单）。"""
    with _WS_LOCK:
        info = _ws_snap_locked()
        total = len(info["names"])
        cur = int(info["current"])
        try:
            idx = int(target)
        except Exception:
            return {"ok": False, "error": "无效的桌面编号", **info}
        if idx < 0 or idx >= total:
            return {"ok": False, "error": "无效的桌面编号", **info}
        if info.get("ai_index") == idx:
            return {"ok": False, "error": "AI 工作台为 AI 专用，不能手动放入用户窗口", **info}
        wid = str(win_id or "").strip()
        if not wid:
            return {"ok": False, "error": "缺少窗口编号", **info}
        if idx == cur:
            return {"ok": False, "error": "窗口已在当前桌面", **info}
        target_name = info["names"][idx]
    if wid.startswith("x11:"):
        raw = wid[4:]
        try:
            int(raw, 16)
        except Exception:
            return {"ok": False, "error": "无效的原生窗口编号", **info}
        with _WS_LOCK:
            _WS_NATIVE[raw] = idx
            _WS_SWITCH_HIDDEN.add(raw)
        ok_icon = _x11_iconify(raw)
        with _WM_NATIVE_LOCK:
            _WM_NATIVE_CACHE["ts"] = 0.0
        out = dict(info)
        out.update({"ok": True, "id": wid, "ws": idx, "name": target_name, "native": True,
                    "iconified": bool(ok_icon)})
        return out
    _ws_push_cmd("window_move", id=wid, ws=idx)
    out = dict(info)
    out.update({"ok": True, "id": wid, "ws": idx, "name": target_name})
    return out


# ---------- v4.31：原生 X11 / Wine 窗口纳入任务栏与窗口管理 ----------
_WM_NATIVE_CACHE = {"ts": 0.0, "wins": [], "err": ""}
_WM_NATIVE_LOCK = threading.Lock()
_WM_SKIP_TOKENS = ("nova-shell", "nova-taskbar", "nova-dock", "nova-session", "ploxos-panic",
                   "任务栏", "novaos 桌面", "novaos", "desktop")


def _wm_x_env():
    env = dict(os.environ)
    env.setdefault("DISPLAY", ":0")
    return env


def _wm_wid_norm(w):
    try:
        return "0x%08x" % int(str(w).strip(), 16)
    except Exception:
        return str(w or "").strip().lower()


def _wm_native_windows(max_age=0.45):
    now = time.time()
    with _WM_NATIVE_LOCK:
        if now - _WM_NATIVE_CACHE["ts"] < max_age:
            return list(_WM_NATIVE_CACHE["wins"])
    env = _wm_x_env()
    wmctrl = shutil.which("wmctrl") or "/usr/bin/wmctrl"
    xprop = shutil.which("xprop") or "/usr/bin/xprop"
    out_wins = []
    err = ""
    try:
        if not os.path.exists(wmctrl):
            raise FileNotFoundError("wmctrl")
        raw = subprocess.run([wmctrl, "-lxG"], capture_output=True, text=True,
                             timeout=0.8, env=env).stdout
        active = ""
        try:
            ap = subprocess.run([xprop, "-root", "-notype", "_NET_ACTIVE_WINDOW"],
                                capture_output=True, text=True, timeout=0.5, env=env).stdout
            m = re.search(r"0x[0-9a-fA-F]+", ap)
            if m:
                active = _wm_wid_norm(m.group(0))
        except Exception:
            pass
        for line in raw.splitlines():
            p = line.split(None, 8)
            if len(p) < 8:
                continue
            wid, cls = p[0], p[6]
            title = p[8].strip() if len(p) > 8 else ""
            try:
                x, y, w, h = (int(v) for v in p[2:6])
            except Exception:
                continue
            low = (cls + " " + title).lower()
            if any(tok in low for tok in _WM_SKIP_TOKENS):
                continue
            if title.strip().lower() in ("novaos", "桌面", "desktop"):
                continue
            try:
                xp = subprocess.run([xprop, "-id", wid, "_NET_WM_STATE", "_NET_WM_WINDOW_TYPE"],
                                    capture_output=True, text=True, timeout=0.5, env=env).stdout
            except Exception:
                xp = ""
            if "_NET_WM_WINDOW_TYPE_DOCK" in xp or "_NET_WM_WINDOW_TYPE_DESKTOP" in xp:
                continue
            if w <= 20 or h <= 20:
                continue
            appkey = cls.split(".")[0].strip().lower() or "app"
            is_wine = any(k in low for k in ("wine", "weixin", "wechat", "7zfm", "7zg", "gimp",
                                             "notepad", "explorer", "cmd.exe")) or cls.lower().endswith(".wine")
            if is_wine:
                icon, klass = "wine", "g-wine"
                # 每个 exe 独立分组；任务栏会按 name 前缀匹配 wine 图标
                name = "wine-" + re.sub(r"[^a-z0-9_-]", "", appkey)[:24]
                if name == "wine-":
                    name = "wine-app"
            else:
                icon, klass = "apps", "g-apps"
                if any(k in appkey for k in ("netsurf", "firefox", "chromium", "chrome", "browser")):
                    icon, klass = "globe", "g-browser"
                elif any(k in appkey for k in ("pcmanfm", "nautilus", "files", "thunar")):
                    icon, klass = "folder", "g-files"
                elif any(k in appkey for k in ("code", "editor", "mousepad", "gedit")):
                    icon, klass = "code", "g-editor"
                elif "gimp" in appkey:
                    icon, klass = "image", "g-image"
                name = re.sub(r"[^a-z0-9_-]", "", appkey)[:24] or "app"
            norm = _wm_wid_norm(wid)
            out_wins.append({
                "id": "x11:" + norm, "name": name,
                "title": (title or cls or appkey)[:160],
                "icon": icon, "cls": klass,
                "min": "_NET_WM_STATE_HIDDEN" in xp,
                "focused": bool(active and norm == active),
                "mode": "auto", "topmost": False, "bottommost": False,
                "rect": {"x": x, "y": y, "w": w, "h": h},
                "native": True, "wid": norm, "class": cls,
            })
    except Exception as e:
        err = str(e)[:120]
        with _WM_NATIVE_LOCK:
            out_wins = list(_WM_NATIVE_CACHE["wins"])
    with _WM_NATIVE_LOCK:
        _WM_NATIVE_CACHE.update(ts=time.time(), wins=out_wins, err=err)
    return list(out_wins)


def wm_native_cmd(cmd, wid):
    wid = _wm_wid_norm(wid)
    if not re.fullmatch(r"0x[0-9a-f]{4,12}", wid):
        return {"ok": False, "error": "无效窗口 ID"}
    env = _wm_x_env()
    wmctrl = shutil.which("wmctrl") or "/usr/bin/wmctrl"
    try:
        if cmd in ("focus", "toggle"):
            r = subprocess.run([wmctrl, "-i", "-a", wid], capture_output=True, text=True,
                               timeout=1.2, env=env)
            if r.returncode != 0:
                subprocess.run([wmctrl, "-i", "-R", wid], capture_output=True, text=True,
                               timeout=1.2, env=env)
        elif cmd == "min":
            hidden = False
            try:
                xp = subprocess.run([shutil.which("xprop") or "xprop", "-id", wid, "_NET_WM_STATE"],
                                    capture_output=True, text=True, timeout=0.6, env=env).stdout
                hidden = "_NET_WM_STATE_HIDDEN" in xp
            except Exception:
                pass
            if hidden:
                subprocess.run([wmctrl, "-i", "-a", wid], capture_output=True, text=True,
                               timeout=1.2, env=env)
            else:
                subprocess.run([wmctrl, "-i", "-r", wid, "-b", "add,hidden"],
                               capture_output=True, text=True, timeout=1.2, env=env)
        elif cmd == "close":
            subprocess.run([wmctrl, "-i", "-c", wid], capture_output=True, text=True,
                           timeout=1.2, env=env)
        else:
            return {"ok": False, "error": "原生窗口不支持该命令"}
    except Exception as e:
        return {"ok": False, "error": str(e)[:120]}
    with _WM_NATIVE_LOCK:
        _WM_NATIVE_CACHE["ts"] = 0.0
    return {"ok": True, "native": True}


class Handler(BaseHTTPRequestHandler):
    server_version = "NovaShell/2.0"
    protocol_version = "HTTP/1.1"
    timeout = 30

    def log_message(self, fmt, *args):
        pass

    # ---------- helpers ----------
    def _send(self, code, body, ctype="application/json; charset=utf-8", cache=False):
        if isinstance(body, str):
            body = body.encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store" if not cache else "max-age=3600")
            for k, v in getattr(self, "_extra_headers", []):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, OSError):
            self.close_connection = True

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def _body(self):
        raw_len = self.headers.get("Content-Length")
        if not raw_len:
            return {}
        try:
            length = int(raw_len)
        except (TypeError, ValueError):
            self.close_connection = True
            return {}
        if length <= 0:
            return {}
        if length > 16 * 1024 * 1024:
            # 防止畸形/超大请求把内存吃满；不读取正文，直接断开
            self.close_connection = True
            return {}
        try:
            raw = self.rfile.read(length)
            obj = json.loads(raw.decode("utf-8"))
            return obj if isinstance(obj, dict) else {}
        except Exception:
            return {}

    def _auth_cookie(self, token):
        self._extra_headers = getattr(self, "_extra_headers", [])
        self._extra_headers.append(("Set-Cookie",
            f"{AUTH_COOKIE}={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=604800"))

    def _auth_clear_cookie(self):
        self._extra_headers = getattr(self, "_extra_headers", [])
        self._extra_headers.append(("Set-Cookie",
            f"{AUTH_COOKIE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"))

    def _auth_gate(self, method, path):
        """返回 None 表示放行；返回 (code, error) 表示拦截。"""
        if not path.startswith("/api/"):
            return None
        if path in AUTH_OPEN_ANY:
            return None
        if method == "GET" and path in AUTH_OPEN_GET:
            return None
        if not _auth_users():
            # 没有任何账户 → 自动登录，所有本地 API 可用
            return None
        sess, _token = _auth_current(self.headers.get("Cookie"))
        if not sess:
            return (401, {"ok": False, "error": "需要登录", "auth": "required"})
        if sess.get("locked") and path not in ("/api/auth/unlock", "/api/auth/logout",
                                               "/api/auth/status"):
            return (423, {"ok": False, "error": "系统已锁定", "auth": "locked"})
        if path.startswith("/api/auth/"):
            return None
        return None

    # ---------- v4.28 扩展路由 ----------
    def _extras_get(self, path, parsed):
        if plox_extras is None:
            return self._json({"ok": False, "error": "扩展模块未加载"}, 500)
        try:
            q = parse_qs(parsed.query)
            if path == "/api/monitor/sample":
                return self._json(plox_extras.monitor_sample())
            if path == "/api/monitor/logs":
                try:
                    _log_lines = int(q.get("lines", ["180"])[0])
                except Exception:
                    _log_lines = 180
                return self._json(plox_extras.monitor_logs(q.get("source", ["server"])[0],
                                                           max(1, min(_log_lines, 2000))))
            if path == "/api/state/fast":
                return self._json(plox_extras.fast_state())
            if path == "/api/power/capabilities":
                return self._json(power_capabilities())
            if path == "/api/power/policy":
                return self._json(plox_extras.power_status())
            if path == "/api/extras/update/check":
                return self._json(plox_extras.check_self_update(current_version().get("version", "4.67")))
            if path == "/api/extras/update/download":
                return self._json(plox_extras.update_download_status())
            if path == "/api/extras/bluetooth":
                return self._json(plox_extras.bluetooth_full())
            if path == "/api/extras/printer":
                return self._json(plox_extras.printer_status())
            if path == "/api/extras/tablet":
                return self._json(plox_extras.tablet_status())
            if path == "/api/extras/sandbox":
                return self._json(plox_extras.sandbox_get())
            if path == "/api/extras/session":
                return self._json(plox_extras.session_get())
            if path == "/api/extras/lock-wallpaper":
                return self._json(plox_extras.lock_wallpaper_get())
            if path == "/api/extras/wallpaper":
                return self._json(plox_extras.wallpaper_get())
            if path == "/api/extras/wallpaper/image":
                raw, ctype = plox_extras.wallpaper_image()
                if raw is None:
                    return self._json({"ok": False, "error": "尚未设置桌面壁纸"}, 404)
                return self._send(200, raw, ctype=ctype, cache=False)
            if path == "/api/extras/notifications":
                lim = q.get("limit", ["40"])[0]
                return self._json(plox_extras.notifications_get(lim))
            if path == "/api/wm/state":
                with WM_LOCK:
                    web_wins = list(WM_STATE["wins"])
                    viewport = WM_STATE["viewport"]
                    wm_meta = WM_STATE["wm"]
                    ts = WM_STATE["ts"]
                native_wins = _ws_filter_native(_wm_native_windows())
                # 原生窗口如果已被用户最小化，仍保留在状态里（任务栏需要显示并支持恢复）；
                # 自动铺屏逻辑由 tile_windows 自己跳过 hidden 窗口。
                return self._json({"ok": True, "wins": web_wins + native_wins,
                                   "native_count": len(native_wins),
                                   "workspace": workspace_info(),
                                   "viewport": viewport, "wm": wm_meta,
                                   "ts": ts, "server_ts": time.time()})
            if path == "/api/wm/cmd":
                try:
                    since = int(q.get("since", ["0"])[0])
                except Exception:
                    since = 0
                with WM_LOCK:
                    cmds = [c for c in WM_CMD_QUEUE if c["seq"] > since][-60:]
                    seq = WM_CMD_SEQ
                return self._json({"ok": True, "cmds": cmds, "seq": seq})
            if path == "/api/extras/backups":
                items = []
                d = os.path.join(HOME, "Downloads")
                try:
                    for n in sorted(os.listdir(d), reverse=True):
                        if n.startswith("ploxOS-config-") and n.endswith(".zip"):
                            fp = os.path.join(d, n)
                            items.append({"name": n, "path": fp, "size": os.path.getsize(fp),
                                          "mtime": int(os.path.getmtime(fp))})
                except Exception:
                    pass
                return self._json({"ok": True, "backups": items[:20], "dir": d})
            if path == "/api/compat/state":
                return self._json(compat_component_state())
            if path == "/api/compat/component/progress":
                return self._json({"ok": True, "job": dict(WINE_COMP_JOB)})
            if path == "/api/compat/prefixes":
                return self._json({"ok": True, "prefixes": compat_prefix_list(),
                                   "arch_i386": _wine_arch_i386(),
                                   "backup_dir": os.path.join(APP_ROOT, "prefix-backups")})
        except Exception as e:
            return self._json({"ok": False, "error": str(e)[:200]}, 500)
        return self._json({"ok": False, "error": "not found"}, 404)

    def _extras_post(self, path, data):
        if plox_extras is None:
            return self._json({"ok": False, "error": "扩展模块未加载"}, 500)
        try:
            if path == "/api/wm/report":
                return self._json(wm_report(data))
            if path == "/api/wm/cmd":
                wid = str(data.get("id", "") or "")
                if wid.startswith("x11:"):
                    return self._json(wm_native_cmd(data.get("cmd", ""), wid[4:]))
                return self._json(wm_cmd_push(data.get("cmd", ""), wid))
            if path == "/api/extras/reclaim":
                return self._json(plox_extras.memory_reclaim())
            if path == "/api/power/policy":
                return self._json(plox_extras.power_policy_set(data))
            if path == "/api/extras/backup/export":
                return self._json(plox_extras.backup_export(data.get("ui")))
            if path == "/api/extras/backup/import":
                return self._json(plox_extras.backup_import(data.get("path", "")))
            if path == "/api/extras/bluetooth/scan":
                return self._json(plox_extras.bluetooth_scan(data.get("seconds", 5)))
            if path == "/api/extras/bluetooth/action":
                return self._json(plox_extras.bluetooth_action(
                    data.get("action", ""), data.get("mac", ""), data.get("value")))
            if path == "/api/extras/printer/install":
                return self._json(plox_extras.printer_install())
            if path == "/api/extras/printer/add":
                return self._json(plox_extras.printer_add(data))
            if path == "/api/extras/printer/remove":
                return self._json(plox_extras.printer_remove(data.get("name", "")))
            if path == "/api/extras/printer/action":
                return self._json(plox_extras.printer_action(data.get("action", ""), data.get("name", "")))
            if path == "/api/extras/update/download":
                return self._json(plox_extras.update_download_start(current_version().get("version", "4.67")))
            if path == "/api/extras/update/cancel":
                return self._json(plox_extras.update_download_cancel())
            if path == "/api/extras/sandbox":
                return self._json(plox_extras.sandbox_set(data.get("permissions") or data.get("apps") or {}))
            if path == "/api/extras/session":
                return self._json(plox_extras.session_set(data))
            if path == "/api/extras/lock-wallpaper":
                return self._json(plox_extras.lock_wallpaper_set(data))
            if path == "/api/extras/wallpaper":
                return self._json(plox_extras.wallpaper_set(data))
            if path == "/api/extras/notifications":
                return self._json(plox_extras.notifications_action(data))
        except Exception as e:
            return self._json({"ok": False, "error": str(e)[:200]}, 500)
        return self._json({"ok": False, "error": "not found"}, 404)

    # ---------- routes ----------
    # ---------- 保密箱路由（v4.21） ----------
    def _vault_get(self, path, parsed):
        try:
            if path == "/api/vault/status":
                return self._json(_vault_status())
            if path == "/api/vault/audit":
                q = parse_qs(parsed.query)
                return self._json({"ok": True, "entries": _vault_audit_read(q.get("limit", ["120"])[0])})
            if path == "/api/vault/job":
                q = parse_qs(parsed.query)
                return self._json(_vault_api_job(q.get("id", [""])[0]))
            if path == "/api/vault/list":
                return self._json(_vault_api_list())
            if path == "/api/vault/preview":
                q = parse_qs(parsed.query)
                return self._json(_vault_api_preview(q.get("id", [""])[0]))
            if path == "/api/vault/raw":
                q = parse_qs(parsed.query)
                data, ctype = _vault_api_raw(q.get("id", [""])[0])
                rng = self.headers.get("Range") or ""
                m = re.match(r"bytes=(\d*)-(\d*)", rng)
                if m and (m.group(1) or m.group(2)):
                    size = len(data)
                    if m.group(1):
                        start = int(m.group(1))
                        end = int(m.group(2)) if m.group(2) else size - 1
                    else:
                        start = max(0, size - int(m.group(2)))
                        end = size - 1
                    end = min(end, size - 1)
                    if start > end or start >= size:
                        return self._send(416, "", "text/plain")
                    self.send_response(206)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
                    self.send_header("Content-Length", str(end - start + 1))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    try:
                        self.wfile.write(data[start:end + 1])
                    except (BrokenPipeError, ConnectionResetError):
                        pass
                    return
                self._extra_headers = [("Accept-Ranges", "bytes")]
                return self._send(200, data, ctype)
        except VaultError as e:
            return self._json({"ok": False, "error": e.message, "status": _vault_status()}, e.code)
        return self._send(404, json.dumps({"error": "not found"}), "application/json")

    def _vault_post(self, path, data):
        try:
            if path == "/api/vault/setup":
                r = _vault_api_setup(data.get("password"))
            elif path == "/api/vault/unlock":
                r = _vault_api_unlock(data.get("password"))
            elif path == "/api/vault/lock":
                _vault_lock()
                r = {"ok": True, "locked": True}
            elif path == "/api/vault/password":
                r = _vault_api_password(data.get("old"), data.get("new"))
            elif path == "/api/vault/autolock":
                r = _vault_api_autolock(data.get("minutes"))
            elif path == "/api/vault/add":
                paths = data.get("paths")
                if not isinstance(paths, list):
                    paths = [data.get("path")] if data.get("path") else []
                plist = [str(p) for p in paths if p]
                if data.get("async"):
                    r = _vault_api_add_start(plist, bool(data.get("move", True)))
                else:
                    r = _vault_api_add(plist, bool(data.get("move", True)))
            elif path == "/api/vault/force-idle":
                r = _vault_api_force_idle(bool(data.get("enabled", True)))
            elif path == "/api/vault/extract":
                r = _vault_api_extract(data.get("id"), data.get("dest"))
            elif path == "/api/vault/delete":
                r = _vault_api_delete(data.get("id"))
            elif path == "/api/vault/rename":
                r = _vault_api_rename(data.get("id"), data.get("name"))
            else:
                return self._send(404, json.dumps({"error": "not found"}), "application/json")
            r.setdefault("status", _vault_status())
            return self._json(r)
        except VaultError as e:
            return self._json({"ok": False, "error": e.message, "status": _vault_status()}, e.code)

    # ---------- 文件互传路由（v4.22） ----------
    def _transfer_get(self, path, parsed):
        try:
            if path == "/api/transfer/status":
                return self._json(plox_transfer.status())
            if path == "/api/transfer/peers":
                return self._json({"ok": True, "peers": plox_transfer.peers()})
            if path == "/api/transfer/jobs":
                return self._json({"ok": True, "jobs": plox_transfer.jobs()})
            if path == "/api/transfer/received":
                return self._json({"ok": True, "items": plox_transfer.received(),
                                   "inbox": plox_transfer.INBOX})
            if path == "/api/transfer/refresh":
                return self._json(plox_transfer.refresh())
        except plox_transfer.TransferError as e:
            return self._json({"ok": False, "error": e.message}, e.code)
        except Exception as e:
            return self._json({"ok": False, "error": "互传服务异常：" + str(e)[:100]}, 500)
        return self._json({"ok": False, "error": "not found"}, 404)

    def _transfer_post(self, path, data):
        try:
            if path == "/api/transfer/send":
                peer = data.get("peer") or data.get("peer_id") or ""
                r = plox_transfer.send_file(peer, data.get("path"), data.get("code"), data.get("addr"))
            elif path == "/api/transfer/peer/add":
                r = plox_transfer.add_peer(data.get("addr") or data.get("address"))
            elif path == "/api/transfer/peer/remove":
                r = plox_transfer.remove_peer(data.get("id") or data.get("key"))
            elif path == "/api/transfer/code/reset":
                r = plox_transfer.reset_code()
            elif path == "/api/transfer/name":
                r = plox_transfer.set_name(data.get("name"))
            elif path == "/api/transfer/refresh":
                r = plox_transfer.refresh()
            elif path == "/api/transfer/received/delete":
                r = plox_transfer.delete_received(data.get("name"))
            elif path == "/api/transfer/settings":
                r = plox_transfer.update_settings(data)
            else:
                return self._json({"ok": False, "error": "not found"}, 404)
            return self._json(r)
        except plox_transfer.TransferError as e:
            return self._json({"ok": False, "error": e.message}, e.code)
        except Exception as e:
            return self._json({"ok": False, "error": "互传服务异常：" + str(e)[:100]}, 500)

    def do_GET(self):
        try:
            return self._handle_GET()
        except (BrokenPipeError, ConnectionResetError, socket.timeout):
            self.close_connection = True
        except Exception:
            import traceback
            traceback.print_exc()
            try:
                self._json({"ok": False, "error": "服务端内部错误"}, 500)
            except Exception:
                self.close_connection = True

    def _handle_GET(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        blocked = self._auth_gate("GET", path)
        if blocked:
            return self._json(blocked[1], blocked[0])

        if path == "/api/workspaces":
            return self._json(workspace_info())
        if path.startswith("/api/extras/") or path.startswith("/api/monitor/") or path.startswith("/api/wm/") or path == "/api/state/fast" or path == "/api/power/policy" or path == "/api/power/capabilities":
            return self._extras_get(path, parsed)
        if path.startswith("/api/compat/"):
            if path in ("/api/compat/wine-progress",):
                return self._json(compat_wine_progress())
            return self._extras_get(path, parsed)
        if path.startswith("/api/transfer/"):
            return self._transfer_get(path, parsed)
        if path.startswith("/api/vault/"):
            return self._vault_get(path, parsed)
        if path in ("/", "/index.html"):
            d = (parse_qs(parsed.query).get("d", ["0"])[0] or "0")
            if d not in ("0", ""):
                full = os.path.join(SHELL_DIR, "index.html")
                try:
                    html = open(full, encoding="utf-8").read()
                    html = html.replace('id="home" class="screen active"', 'id="home" class="screen"')
                    html = html.replace('id="desk" class="screen"', 'id="desk" class="screen active"')
                    return self._send(200, html.encode("utf-8"),
                                      "text/html; charset=utf-8", cache=False)
                except Exception:
                    pass
            return self._static("index.html")
        if path.startswith("/static/"):
            return self._static(path[len("/static/"):])
        if path == "/favicon.ico":
            return self._send(204, b"", "image/x-icon")
        if path == "/api/auth/status":
            return self._json(_auth_status(self.headers.get("Cookie")))
        if path == "/api/auth/caps":
            return self._json({"ok": True, "caps": _auth_caps()})
        if path == "/api/weather":
            q = parse_qs(parsed.query)
            return self._json(weather((q.get("city", ["扬州"])[0] or "扬州").strip()))
        if path == "/api/health":
            return self._json({"ok": True, "ts": time.time(), "pid": os.getpid()})
        if path == "/api/ai/status":
            return self._json(ai_status())
        if path == "/api/ai/config":
            return self._json(ai_config_public())
        if path == "/api/ai/models":
            return self._json(ai_models_payload())
        if path == "/api/ai/models/job":
            q = parse_qs(parsed.query)
            return self._json(ai_model_job((q.get("id", [""])[0] or "").strip()[:64]))
        if path == "/api/ai/operate/status":
            q = parse_qs(parsed.query)
            return self._json(ai_operate_status((q.get("job", [""])[0] or "").strip()[:64]))
        if path == "/api/ai/context":
            return self._json(ai_context())
        if path == "/api/ai/apps":
            return self._json(ai_apps())
        if path == "/api/ai/app_actions":
            q = parse_qs(parsed.query)
            return self._json(ai_app_actions((q.get("app") or [""])[0]))
        if path == "/api/ai/task":
            return self._json(ai_task_state())
        if path == "/api/ai/sessions":
            if plox_ai is None:
                return self._json({"ok": False, "error": "AI 操作层模块未加载"}, 500)
            q = parse_qs(parsed.query)
            return self._json(plox_ai.ai_sessions_list(q.get("q", [""])[0]))
        if path == "/api/ai/history":
            if plox_ai is None:
                return self._json({"ok": False, "error": "AI 操作层模块未加载"}, 500)
            q = parse_qs(parsed.query)
            return self._json(plox_ai.ai_history(
                q=q.get("q", [""])[0],
                status=q.get("status", [""])[0],
                limit=q.get("limit", [str(plox_ai.MAX_HISTORY)])[0]))
        if path == "/api/ai/cmd":
            q = parse_qs(parsed.query)
            if plox_ai is None:
                return self._json({"ok": False, "error": "AI 操作层模块未加载"}, 500)
            return self._json(plox_ai.cmd_poll(q.get("since", ["0"])[0]))
        if path == "/api/ai/bridge":
            if plox_ai is None:
                return self._json({"ok": False, "error": "AI 操作层模块未加载"}, 500)
            return self._json(plox_ai.status())
        if path == "/api/ai/screenshot":
            if not os.path.exists(AI_SCREENSHOT):
                return self._json({"ok": False, "error": "尚未截图"}, 404)
            try:
                with open(AI_SCREENSHOT, "rb") as f:
                    return self._send(200, f.read(), "image/png", cache=False)
            except Exception as e:
                return self._json({"ok": False, "error": str(e)[:120]}, 500)
        if path == "/api/ai/search":
            q = parse_qs(parsed.query)
            query = (q.get("q", [""])[0] or q.get("query", [""])[0] or "").strip()
            return self._json(web_search_query(query, (q.get("limit", ["5"])[0] or "5")))
        if path == "/api/ai/web_fetch":
            q = parse_qs(parsed.query)
            return self._json(web_fetch_page((q.get("url", [""])[0] or "").strip(),
                                             (q.get("chars", [q.get("max_chars", ["3000"])[0]])[0] or "3000")))
        if path == "/api/ai/capabilities":
            return self._json(ai_capabilities())
        if path == "/api/browser/search":
            q = parse_qs(parsed.query)
            return self._json(browser_web_search((q.get("q", [""])[0] or "").strip(), (q.get("limit", ["5"])[0] or "5")))
        if path == "/api/browser/ai/progress":
            q = parse_qs(parsed.query)
            return self._json(browser_ai_progress((q.get("job_id", [""])[0] or "").strip()[:96]))
        if path == "/api/guard/status":
            return self._json(guard_status())
        if path == "/api/stats":
            return self._json(stats_payload())
        if path == "/api/fs/list":
            q = parse_qs(parsed.query)
            target = q.get("path", [HOME])[0]
            hidden = (q.get("hidden", ["0"])[0] or "0").strip().lower() in ("1", "true", "yes", "on")
            query_text = (q.get("q", [""])[0] or "").strip()
            sort_by = (q.get("sort", ["name"])[0] or "name").strip().lower()
            order = (q.get("order", ["asc"])[0] or "asc").strip().lower()
            recursive = (q.get("recursive", ["0"])[0] or "0").strip().lower() in ("1", "true", "yes", "on")
            limit_raw = q.get("limit", ["400"])[0] or "400"
            return self._json(list_dir(target, show_hidden=hidden, q=query_text, sort=sort_by,
                                        order=order, recursive=recursive, limit=limit_raw))
        if path == "/api/fs/properties":
            q = parse_qs(parsed.query)
            return self._json(fs_properties(q.get("path", [""])[0]))
        if path == "/api/fs/trash/list":
            return self._json(fs_trash_list())
        if path in ("/api/storage/volumes", "/api/fs/volumes"):
            q = parse_qs(parsed.query)
            auto = (q.get("auto", ["1"])[0] or "1").strip().lower() not in ("0", "false", "no", "off")
            return self._json(storage_volumes(auto=auto))
        if path == "/api/desk":
            return self._json(desk_info())
        if path == "/api/fs/read":
            q = parse_qs(parsed.query)
            target = q.get("path", [""])[0]
            return self._json(read_file(target))
        if path == "/api/fs/raw":
            q = parse_qs(parsed.query)
            return self._stream_media(q.get("path", [""])[0], allow_any=True)
        if path == "/api/panel":
            panel = PENDING_PANEL.pop() if PENDING_PANEL else None
            PENDING_PANEL.clear()
            return self._json({"ok": True, "panel": panel})
        if path == "/api/apps":
            q = parse_qs(parsed.query)
            if q.get("fresh", ["0"])[0] in ("1", "true", "yes"):
                _APPS_CACHE.clear()
            return self._json({"custom": desktop_apps(APP_ROOT, limit=200),
                               "system": desktop_apps("/usr/share/applications", limit=200)})
        if path == "/api/data":
            return self._json(data_partition())
        if path == "/api/install/disks":
            return self._json(nvi.install_disks())
        if path == "/api/install/plan":
            q = parse_qs(parsed.query)
            return self._json(nvi.install_plan(q.get("disk", [""])[0]))
        if path == "/api/install/status":
            return self._json(nvi.install_status())
        if path == "/api/stress/status":
            return self._json(nvi.stress_status())
        if path == "/api/pkg/search":
            q = parse_qs(parsed.query)
            return self._json(pkg_search(q.get("q", [""])[0]))
        if path == "/api/compat":
            return self._json(compat_status())
        if path == "/api/ohos":
            if plox_ohos is None:
                return self._json({"ok": False, "error": "鸿蒙兼容层模块未加载"})
            return self._json(plox_ohos.ohos_status())
        if path == "/api/ohos/icon":
            q = parse_qs(parsed.query)
            icon = plox_ohos.icon_payload(q.get("bundle", [""])[0]) if plox_ohos is not None else None
            if not icon:
                return self._send(404, b"", "application/octet-stream")
            return self._send(200, icon[0], icon[1], cache=True)
        if path == "/api/compat/wine-progress":
            return self._json(compat_wine_progress())
        if path == "/api/persist":
            return self._json(persist_status())
        if path == "/api/net/wifi":
            q = parse_qs(parsed.query)
            scan = q.get("scan", ["1"])[0] not in ("0", "false")
            return self._json(wifi_networks(scan))
        if path == "/api/net/devices":
            return self._json(net_devices())
        if path == "/api/audio":
            return self._json(audio_status())
        if path == "/api/time":
            return self._json(time_status())
        if path == "/api/time/zones":
            return self._json({"ok": True, "zones": [{"id": z, "label": l} for z, l in TZ_CHOICES]})
        if path == "/api/display":
            return self._json(display_status())
        if path == "/api/device/extra":
            return self._json(device_extra())
        if path == "/api/update":
            return self._json(update_status())
        if path == "/api/update/job":
            return self._json({"ok": True, "job": _update_view()})
        if path == "/api/disk/list":
            q = parse_qs(parsed.query)
            auto = q.get("auto", ["0"])[0] not in ("0", "false")
            return self._json(disk_list(auto))
        if path == "/api/disk/smart":
            q = parse_qs(parsed.query)
            return self._json(disk_smart(q.get("device", [""])[0]))
        if path == "/api/market/list":
            q = parse_qs(parsed.query)
            return self._json(market_list(q.get("q", [""])[0], q.get("cat", ["全部"])[0]))
        if path == "/api/market/job":
            return self._json(market_job_state())
        if path == "/api/media/list":
            q = parse_qs(parsed.query)
            kind = q.get("kind", ["music"])[0]
            return self._json(media_list("video" if kind == "video" else "music"))
        if path == "/api/media/stream":
            q = parse_qs(parsed.query)
            return self._stream_media(q.get("path", [""])[0])
        if path == "/api/ppt/read":
            q = parse_qs(parsed.query)
            return self._json(ppt_read(unquote(q.get("path", [""])[0])))
        if path == "/api/ppt/media":
            q = parse_qs(parsed.query)
            data, ctype = ppt_media(unquote(q.get("path", [""])[0]), unquote(q.get("item", [""])[0]))
            if data is None:
                return self._send(404, "not found", "text/plain; charset=utf-8")
            return self._send(200, data, ctype, cache=True)
        return self._send(404, json.dumps({"error": "not found"}), "application/json")

    def do_POST(self):
        try:
            return self._handle_POST()
        except (BrokenPipeError, ConnectionResetError, socket.timeout):
            self.close_connection = True
        except Exception:
            import traceback
            traceback.print_exc()
            try:
                self._json({"ok": False, "error": "服务端内部错误"}, 500)
            except Exception:
                self.close_connection = True

    def _handle_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        blocked = self._auth_gate("POST", path)
        if blocked:
            return self._json(blocked[1], blocked[0])
        data = self._body()

        if path == "/api/workspaces/switch":
            return self._json(workspace_switch(data.get("to"), data.get("delta")))
        if path == "/api/workspaces/add":
            return self._json(workspace_add(data.get("name")))
        if path == "/api/workspaces/rename":
            return self._json(workspace_rename(data.get("index"), data.get("name")))
        if path == "/api/workspaces/delete":
            return self._json(workspace_delete(data.get("index")))
        if path == "/api/workspaces/reorder":
            return self._json(workspace_reorder(data.get("from"), data.get("to")))
        if path == "/api/workspaces/move_window":
            return self._json(workspace_move_window(data.get("id"), data.get("ws")))

        # ---------- AI 操作层：UI 地图上报 / 动作执行 / 结果回传 ----------
        if path == "/api/ai/ui":
            if plox_ai is None:
                return self._json({"ok": False, "error": "AI 操作层模块未加载"}, 500)
            return self._json(plox_ai.ui_report(data))
        if path == "/api/ai/result":
            if plox_ai is None:
                return self._json({"ok": False, "error": "AI 操作层模块未加载"}, 500)
            return self._json(plox_ai.result_report(data))
        if path == "/api/ai/act":
            return self._json(ai_act(data))
        if path == "/api/ai/task/start":
            return self._json(ai_task_start(data))
        if path == "/api/ai/task/step":
            return self._json(ai_task_step(data))
        if path == "/api/ai/task/end":
            return self._json(ai_task_end(data))
        if path == "/api/ai/sessions":
            if plox_ai is None:
                return self._json({"ok": False, "error": "AI 操作层模块未加载"}, 500)
            return self._json(plox_ai.ai_sessions_action(data if isinstance(data, dict) else {}))
        if path == "/api/ai/history/clear":
            if plox_ai is None:
                return self._json({"ok": False, "error": "AI 操作层模块未加载"}, 500)
            return self._json(plox_ai.ai_history_clear())
        if path == "/api/ai/history/delete":
            if plox_ai is None:
                return self._json({"ok": False, "error": "AI 操作层模块未加载"}, 500)
            return self._json(plox_ai.ai_history_delete((data or {}).get("id", "")))

        # ---------- v4.24：Web 桌面首帧就绪通知（任务栏按顺序滑入） ----------
        if path == "/api/shell/ready":
            try:
                with open(SHELL_READY_FLAG, "w") as f:
                    f.write(str(int(time.time() * 1000)) + " js\n")
                os.chmod(SHELL_READY_FLAG, 0o644)
            except Exception:
                pass
            boot_mark("first_paint")
            return self._json({"ok": True})

        if path.startswith("/api/extras/") or path.startswith("/api/wm/") or path == "/api/power/policy":
            return self._extras_post(path, data)
        if path.startswith("/api/transfer/"):
            return self._transfer_post(path, data)
        if path.startswith("/api/vault/"):
            return self._vault_post(path, data)

        # ---------- 登录、锁屏与用户管理 ----------
        if path == "/api/auth/login":
            method = str(data.get("method") or "password")
            r = _auth_login(str(data.get("user_id") or ""), str(data.get("password") or ""), method)
            if r.get("ok") and r.get("token"):
                old_token = _auth_token_from_cookie(self.headers.get("Cookie"))
                if old_token:
                    _auth_drop_sessions(token=old_token)
                self._auth_cookie(r["token"])
                r.pop("token", None)
            return self._json(r, int(r.pop("http", 200)))
        if path == "/api/auth/unlock":
            method = str(data.get("method") or "password")
            r = _auth_unlock(self.headers.get("Cookie"), str(data.get("password") or ""), method)
            return self._json(r, int(r.pop("http", 200)))
        if path == "/api/auth/lock":
            sess, _tok = _auth_current(self.headers.get("Cookie"))
            if not sess:
                return self._json({"ok": False, "error": "需要登录"}, 401)
            with AUTH_LOCK:
                for k, v in AUTH_SESSIONS.items():
                    if v.get("uid") == sess.get("uid"):
                        v["locked"] = True
            _auth_gate_flag(True)
            try:
                if _vault_force_idle_enabled():
                    _vault_lock()
            except Exception:
                _vault_lock()
            return self._json({"ok": True, "locked": True})
        if path == "/api/auth/logout":
            token = _auth_token_from_cookie(self.headers.get("Cookie"))
            _auth_drop_sessions(token=token)
            _auth_gate_flag(True)
            _vault_lock()
            self._auth_clear_cookie()
            return self._json({"ok": True})
        if path == "/api/auth/users/create":
            if _auth_users():
                sess, _tok = _auth_current(self.headers.get("Cookie"))
                if not sess:
                    return self._json({"ok": False, "error": "需要登录"}, 401)
            r = _auth_create(data)
            if r.get("ok") and r.get("token"):
                self._auth_cookie(r["token"])
                r.pop("token", None)
            return self._json(r, 200 if r.get("ok") else 400)
        if path.startswith("/api/auth/users/"):
            sess, _tok = _auth_current(self.headers.get("Cookie"))
            if not sess:
                return self._json({"ok": False, "error": "需要登录"}, 401)
            db = _auth_load()
            me = _auth_find(db, sess.get("uid")) or {}
            is_admin = me.get("role") == "admin"
            if path == "/api/auth/users/update":
                target = str(data.get("id") or "")
                if target != sess.get("uid") and not is_admin:
                    return self._json({"ok": False, "error": "没有权限"}, 403)
                if target != sess.get("uid") and ("role" in data or "fingerprint" in data or "face" in data):
                    pass
                r = _auth_update(target, data)
                return self._json(r, 200 if r.get("ok") else 400)
            if path == "/api/auth/users/delete":
                r = _auth_delete(str(data.get("id") or ""), str(data.get("password") or ""),
                                 sess.get("uid"), is_admin)
                if r.get("ok") and data.get("id") == sess.get("uid"):
                    self._auth_clear_cookie()
                return self._json(r, 200 if r.get("ok") else 400)
        if path == "/api/auth/password":
            sess, _tok = _auth_current(self.headers.get("Cookie"))
            if not sess:
                return self._json({"ok": False, "error": "需要登录"}, 401)
            db = _auth_load()
            me = _auth_find(db, sess.get("uid")) or {}
            r = _auth_password(str(data.get("id") or sess.get("uid")),
                               str(data.get("old_password") or ""),
                               str(data.get("new_password") or ""),
                               sess.get("uid"), me.get("role") == "admin")
            return self._json(r, 200 if r.get("ok") else 400)
        if path == "/api/auth/fingerprint/enroll":
            sess, _tok = _auth_current(self.headers.get("Cookie"))
            if not sess:
                return self._json({"ok": False, "error": "需要登录"}, 401)
            r = _fingerprint_enroll()
            if r.get("ok"):
                _auth_update(sess.get("uid"), {"fingerprint": True})
            return self._json(r, 200 if r.get("ok") else 400)
        if path == "/api/auth/face/enroll":
            sess, _tok = _auth_current(self.headers.get("Cookie"))
            if not sess:
                return self._json({"ok": False, "error": "需要登录"}, 401)
            r = _face_enroll(sess.get("uid"))
            if r.get("ok"):
                _auth_update(sess.get("uid"), {"face": True})
            return self._json(r, 200 if r.get("ok") else 400)
        if path == "/api/auth/biometric/disable":
            sess, _tok = _auth_current(self.headers.get("Cookie"))
            if not sess:
                return self._json({"ok": False, "error": "需要登录"}, 401)
            kind = str(data.get("kind") or "")
            if kind not in ("fingerprint", "face"):
                return self._json({"ok": False, "error": "未知类型"}, 400)
            _auth_update(sess.get("uid"), {kind: False})
            return self._json({"ok": True})

        if path == "/api/term":
            return self._json(run_command(str(data.get("cmd", "")), data.get("cwd") or HOME))
        if path == "/api/desk/switch":
            return self._json(desk_switch(data.get("to"), data.get("delta")))
        if path == "/api/desk/default":
            return self._json(desk_default_set(data.get("desktop", data.get("default", 0))))
        if path == "/api/fs/open":
            return self._json(open_with_app(data.get("path", "")))
        if path == "/api/fs/delete":
            return self._json(delete_path(data.get("path", "")))
        if path == "/api/fs/rename":
            return self._json(fs_rename(data.get("path", ""), data.get("name", "")))
        if path == "/api/fs/properties":
            return self._json(fs_properties(data.get("path", "")))
        if path == "/api/fs/trash":
            return self._json(fs_trash(data.get("path", "")))
        if path == "/api/fs/trash/restore":
            return self._json(fs_trash_restore(data.get("id", "")))
        if path == "/api/fs/trash/delete":
            return self._json(fs_trash_delete(data.get("id", "")))
        if path == "/api/fs/trash/empty":
            return self._json(fs_trash_empty())
        if path == "/api/fs/trash/list":
            return self._json(fs_trash_list())
        if path == "/api/fs/trash/batch":
            r = fs_trash_batch(data.get("ids"), data.get("action", "delete"))
            return self._json(r, 200 if r.get("ok") else 400)
        if path == "/api/fs/batch":
            act = str(data.get("action") or "").strip().lower()
            if act == "trash":
                r = fs_batch_trash(data.get("paths"))
            elif act in ("copy", "move"):
                r = fs_batch_paste(data.get("paths"), data.get("dest", ""), act, data.get("conflict", "ask"))
            else:
                r = {"ok": False, "error": "未知批量操作（支持 trash/copy/move）"}
            return self._json(r, 200 if r.get("ok") else 400)
        if path == "/api/fs/batch-rename":
            r = fs_batch_rename(data)
            return self._json(r, 200 if r.get("ok") else 400)
        if path == "/api/fs/rename_sequence":
            return self._json(fs_rename_sequence(data))
        if path == "/api/fs/find_large":
            return self._json(fs_find_large(data))
        if path == "/api/fs/organize":
            return self._json(fs_organize_desktop(data))
        if path == "/api/fs/card_html":
            return self._json(card_html_write(data))
        if path == "/api/wallpaper/set":
            return self._json(wallpaper_generate_set(data))
        if path == "/api/system/report":
            return self._json(system_report_write(data))
        if path == "/api/screenshot/capture":
            return self._json(screenshot_capture_action(data))
        if path == "/api/ai/notify":
            return self._json(ai_notify_action(data))
        if path == "/api/fs/touch":
            if data.get("dir") is not None and data.get("name") is not None:
                p, perr = _fs_child_path(data.get("dir"), data.get("name"))
                if perr:
                    return self._json({"ok": False, "error": perr}, 400)
            else:
                p = data.get("path")
            r = fs_touch(p, data.get("content", ""))
            return self._json(r, 200 if r.get("ok") else 400)
        if path == "/api/fs/write":
            return self._json(write_file(data.get("path", ""), data.get("content", "")))
        if path == "/api/fs/mkdir":
            strict = True
            if data.get("dir") is not None and data.get("name") is not None:
                p, perr = _fs_child_path(data.get("dir"), data.get("name"))
                if perr:
                    return self._json({"ok": False, "error": perr}, 400)
            else:
                p = data.get("path")
                strict = bool(data.get("strict", False))
            r = fs_mkdir(p, strict=strict)
            return self._json(r, 200 if r.get("ok") else 400)
        if path == "/api/calc":
            return self._json(calc(str(data.get("expr", ""))))
        if path == "/api/ai/chat":
            return self._json(ai_chat(data))
        if path == "/api/ai/search":
            return self._json(web_search_query(data.get("query") or data.get("q") or data.get("keyword") or "",
                                               data.get("limit", 5)))
        if path == "/api/ai/web_fetch":
            return self._json(web_fetch_page(data.get("url") or "", data.get("max_chars", data.get("chars", 3000))))
        if path == "/api/ai/config":
            return self._json(ai_config_set(data))
        if path == "/api/ai/config/test":
            return self._json(ai_config_test(data))
        if path == "/api/ai/models/download":
            return self._json(ai_models_download(data))
        if path == "/api/ai/models/import":
            return self._json(ai_models_import(data))
        if path == "/api/ai/models/select":
            return self._json(ai_models_select(data))
        if path == "/api/ai/models/remove":
            return self._json(ai_models_remove(data))
        if path == "/api/ai/operate":
            return self._json(ai_operate_start(data))
        if path == "/api/ai/plan":
            return self._json(ai_plan_create(data))
        if path == "/api/ai/operate/cancel":
            return self._json(ai_operate_cancel(data))
        if path == "/api/browser/ai":
            return self._json(browser_ai_summarize(data))
        if path == "/api/guard":
            return self._json(guard_command(str(data.get("action", ""))))
        if path == "/api/panic":
            # 主后端还活着时的备用路径；真正的“永不失灵”入口在 guard 的 8766 端口。
            try:
                subprocess.Popen(["/usr/bin/ploxos-panic"], start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return self._json({"ok": True, "action": "panic"})
            except Exception as e:
                return self._json({"ok": False, "error": str(e)}, 500)
        if path == "/api/power":
            action = data.get("action")
            if action in ("reboot", "poweroff", "suspend", "sleep", "hibernate", "hotstart"):
                res = system_power(action)
                return self._json(res)
            return self._json({"ok": False, "error": "unknown action"}, 400)
        if path == "/api/launch":
            app = data.get("app")
            if app == "browser":
                url = str(data.get("url") or "").strip()
                cmd = ["/usr/bin/plox-browser"]
                if url:
                    cmd.append(url)
                try:
                    subprocess.Popen(cmd, start_new_session=True)
                    return self._json({"ok": True, "browser": "plox-browser"})
                except Exception as e:
                    return self._json({"ok": False, "error": str(e)[:120]}, 500)
            return self._json({"ok": False}, 400)
        if path == "/api/panel":
            pid = (data.get("id") or "").strip()
            if pid:
                PENDING_PANEL.append(pid)
            return self._json({"ok": bool(pid)})
        if path == "/api/windows/tile":
            return self._json(tile_windows())
        if path == "/api/net/wifi/connect":
            return self._json(wifi_connect(data.get("ssid", ""), data.get("password", "")))
        if path == "/api/net/wired/up":
            return self._json(wired_up())
        if path == "/api/net/repair":
            return self._json(net_repair())
        if path == "/api/net/restart":
            code, out = sh(["sudo", "-n", "systemctl", "restart", "NetworkManager"], timeout=45)
            return self._json({"ok": code == 0, "log": out.strip()[-300:]})
        if path == "/api/audio":
            return self._json(audio_set(data.get("percent"), data.get("muted")))
        if path == "/api/time":
            if "tz" in data:
                return self._json(time_set_tz(data.get("tz")))
            if "epoch" in data:
                return self._json(time_set_epoch(data.get("epoch")))
            if "auto" in data:
                return self._json(time_set_auto(data.get("auto")))
            if "rtc_local" in data:
                return self._json(time_set_rtc_local(data.get("rtc_local")))
            return self._json({"ok": False, "error": "缺少参数"})
        if path == "/api/time/sync":
            return self._json(time_sync())
        if path == "/api/display/brightness":
            return self._json(display_set_brightness(data.get("value", 1)))
        if path == "/api/net/wifi/power":
            return self._json(wifi_power(bool(data.get("on"))))
        if path == "/api/bluetooth/power":
            return self._json(bluetooth_power(bool(data.get("on"))))
        if path == "/api/update/check":
            return self._json(update_start("check"))
        if path == "/api/update/start":
            return self._json(update_start("upgrade"))
        if path == "/api/update/config":
            return self._json(update_set_config(data.get("channel"), data.get("auto")))
        if path == "/api/disk/mount":
            return self._json(disk_mount(data.get("device", "")))
        if path == "/api/disk/unmount":
            return self._json(disk_unmount(data.get("device", "")))
        if path.startswith("/api/disk/op/"):
            # 路径式接口，便于终端/脚本调用：
            # /api/disk/op/mklabel/dev/sda/gpt/sda
            # /api/disk/op/format/dev/sda1/vfat/PLOXUSB/sda1
            parts = [x for x in path[len("/api/disk/op/"):].split("/") if x]
            action = parts[0] if parts else ""
            if action == "mklabel" and len(parts) >= 4:
                dev = "/" + "/".join(parts[1:-2])
                return self._json(disk_mklabel(dev, parts[-2], parts[-1]))
            if action == "format" and len(parts) >= 5:
                dev = "/" + "/".join(parts[1:-3])
                return self._json(disk_format(dev, parts[-3], parts[-2], parts[-1]))
            if action == "wipe" and len(parts) >= 3:
                dev = "/" + "/".join(parts[1:-1])
                return self._json(disk_wipe(dev, parts[-1]))
            if action == "label" and len(parts) >= 4:
                dev = "/" + "/".join(parts[1:-2])
                return self._json(disk_label(dev, parts[-2], parts[-1]))
            return self._json({"ok": False, "error": "bad op path"}, 400)
        if path == "/api/disk/format":
            return self._json(disk_format(data.get("device", ""), data.get("fstype", ""),
                                          data.get("label", ""), data.get("confirm", "")))
        if path == "/api/disk/mklabel":
            return self._json(disk_mklabel(data.get("device", ""), data.get("scheme", ""),
                                           data.get("confirm", "")))
        if path == "/api/disk/label":
            return self._json(disk_label(data.get("device", ""), data.get("label", ""),
                                         data.get("confirm", "")))
        if path == "/api/disk/fsck":
            return self._json(disk_fsck(data.get("device", "")))
        if path == "/api/disk/wipe":
            return self._json(disk_wipe(data.get("device", ""), data.get("confirm", "")))
        if path == "/api/disk/eject":
            return self._json(disk_eject(data.get("device", "")))
        if path == "/api/app":
            return self._json(launch_exec(data.get("exec", ""), data.get("app", "")))
        if path == "/api/pkg/install":
            return self._json(pkg_install(data.get("name", "")))
        if path == "/api/pkg/install-deb":
            return self._json(pkg_install_deb(data.get("path", "")))
        if path == "/api/pkg/update":
            return self._json(pkg_update())
        if path == "/api/market/install":
            return self._json(market_start(data.get("pkg", ""), "install"))
        if path == "/api/market/remove":
            return self._json(market_start(data.get("pkg", ""), "remove"))
        if path == "/api/market/index":
            return self._json(market_start("", "index"))
        if path == "/api/persist":
            return self._json(persist_create(data.get("device", "")))
        if path == "/api/install/start":
            return self._json(nvi.install_start(data.get("disk", ""), data.get("confirm", "")))
        if path == "/api/install/reboot":
            return self._json(nvi.install_reboot())
        if path == "/api/stress/start":
            return self._json(nvi.stress_start(data.get("seconds", 12)))
        if path == "/api/ohos":
            if plox_ohos is None:
                return self._json({"ok": False, "error": "鸿蒙兼容层模块未加载"})
            return self._json(plox_ohos.handle_action(data))
        if path == "/api/compat":
            act = data.get("action")
            if act == "install-wine":
                return self._json(compat_install_wine())
            if act == "install-wine-persist":
                return self._json(compat_install_wine_persist())
            if act == "wine-check":
                return self._json(compat_wine_check())
            if act in ("run-appimage", "run-win"):
                return self._json(compat_run(act, data.get("path", ""), data.get("prefix"), bool(data.get("force")), data.get("name", "")))
            if act == "register-app":
                return self._json(compat_wine_register(data.get("prefix", "default"), data.get("path", ""), data.get("name", "")))
            if act == "scan-apps":
                return self._json(compat_wine_scan(data.get("prefix")))
            if act == "unregister-app":
                return self._json(compat_wine_unregister(data.get("id", "")))
            if act == "pe-info":
                return self._json(compat_pe_info(data.get("path", "")))
            if act == "install-component":
                return self._json(compat_install_component(data.get("component", ""), data.get("prefix", "default")))
            if act == "prefix-create":
                return self._json(compat_prefix_create(data.get("name", "")))
            if act == "prefix-init":
                return self._json(compat_prefix_init(data.get("name", "default")))
            if act == "prefix-backup":
                return self._json(compat_prefix_backup(data.get("name", "default")))
            if act == "prefix-reset":
                return self._json(compat_prefix_reset(data.get("name", "default")))
            if act == "prefix-delete":
                return self._json(compat_prefix_delete(data.get("name", "")))
            return self._json({"ok": False, "error": "unknown action"}, 400)
        return self._send(404, "{}", "application/json")

    # ---------- implementations ----------
    def do_HEAD(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/media/stream":
            q = parse_qs(parsed.query)
            return self._stream_media(q.get("path", [""])[0], head=True)
        return self._send(404, "", "text/plain")

    def _stream_media(self, path, head=False, allow_any=False):
        path = unquote(path or "")
        if not path or not os.path.isfile(path) or (allow_any and not raw_file_ok(path)) or (not allow_any and not media_allowed(path)):
            return self._send(404, "not found", "text/plain; charset=utf-8")
        size = os.path.getsize(path)
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        start, end = 0, size - 1
        rng = self.headers.get("Range")
        if rng and rng.startswith("bytes="):
            part = rng[6:].split(",")[0].strip()
            a, _, b = part.partition("-")
            try:
                if a:
                    start = int(a)
                    end = int(b) if b else size - 1
                else:
                    start = max(0, size - int(b))
            except Exception:
                start, end = 0, size - 1
        end = min(end, size - 1)
        if start > end:
            return self._send(416, "", "text/plain")
        length = end - start + 1
        self.send_response(206 if rng else 200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        if rng:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.end_headers()
        if head:
            return
        try:
            with open(path, "rb") as f:
                f.seek(start)
                while length > 0:
                    chunk = f.read(min(256 * 1024, length))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    length -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _static(self, rel):
        rel = rel.lstrip("/")
        full = os.path.normpath(os.path.join(SHELL_DIR, rel))
        if not full.startswith(SHELL_DIR) or not os.path.isfile(full):
            return self._send(404, "not found", "text/plain; charset=utf-8")
        try:
            st = os.stat(full)
            etag = '"%x-%x"' % (int(st.st_mtime), st.st_size)
        except OSError:
            return self._send(404, "not found", "text/plain; charset=utf-8")
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        accept = (self.headers.get("Accept-Encoding") or "").lower()
        gz_ok = "gzip" in accept and st.st_size > 2048 and (
            ctype.startswith("text/") or "javascript" in ctype or "json" in ctype or
            "svg" in ctype)
        tag = etag + ("-gz" if gz_ok else "")
        if tag and self.headers.get("If-None-Match") == tag:
            try:
                self.send_response(304)
                self.send_header("ETag", tag)
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Vary", "Accept-Encoding")
                self.end_headers()
            except OSError:
                self.close_connection = True
            return
        try:
            body = None
            encoding = None
            if gz_ok:
                key = (full, st.st_mtime_ns, st.st_size)
                with _GZIP_LOCK:
                    body = _GZIP_CACHE.get(key)
                if body is None:
                    pre = full + ".gz"
                    try:
                        pst = os.stat(pre)
                        if pst.st_size > 0 and pst.st_mtime >= st.st_mtime:
                            with open(pre, "rb") as pf:
                                body = pf.read()
                    except OSError:
                        body = None
                if body is None:
                    with open(full, "rb") as f:
                        raw = f.read()
                    body = gzip.compress(raw, compresslevel=1)
                with _GZIP_LOCK:
                    if len(_GZIP_CACHE) > 24:
                        _GZIP_CACHE.clear()
                    _GZIP_CACHE[key] = body
                encoding = "gzip"
            else:
                with open(full, "rb") as f:
                    body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Vary", "Accept-Encoding")
            if tag:
                self.send_header("ETag", tag)
            if encoding:
                self.send_header("Content-Encoding", encoding)
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, OSError):
            self.close_connection = True


def list_dir(path, show_hidden=False, q="", sort="name", order="asc", recursive=False, limit=400):
    path = canon_user_path(path)
    if not human_ok(path):
        path = HOME
    path = os.path.normpath(path)
    requested = path
    fallback = False
    if not os.path.isdir(path):
        path = HOME
        fallback = True
    qtext = str(q or "").strip()[:120]
    qlow = qtext.lower()
    sort = sort if sort in ("name", "size", "mtime", "type") else "name"
    order = "desc" if str(order or "").lower() == "desc" else "asc"
    try:
        limit = max(1, min(400, int(limit or 400)))
    except Exception:
        limit = 400
    hidden_ok = bool(show_hidden)
    recursive_search = bool(recursive) and bool(qtext)
    entries = []
    total_entries = 0
    truncated = False

    def entry_for(full, name, rel=None):
        try:
            st = os.stat(full)
            kind = "dir" if os.path.isdir(full) else "file"
            return {"name": name, "path": full, "type": kind, "size": st.st_size,
                    "mtime": int(st.st_mtime), "hidden": name.startswith("."),
                    "ext": os.path.splitext(name)[1].lower().lstrip("."),
                    "rel": rel or name}
        except OSError:
            return None

    try:
        if recursive_search:
            for root, dirs, files in os.walk(path, followlinks=False):
                dirs[:] = [d for d in dirs if (hidden_ok or not d.startswith("."))
                           and d not in ("proc", "sys", "dev", "run")
                           and not os.path.islink(os.path.join(root, d))]
                for nm in dirs + files:
                    if nm.startswith(".") and not hidden_ok:
                        continue
                    if qlow and qlow not in nm.lower():
                        continue
                    full = os.path.join(root, nm)
                    rel = os.path.relpath(full, path)
                    ent = entry_for(full, nm, rel)
                    if ent:
                        total_entries += 1
                        if len(entries) < limit:
                            entries.append(ent)
                        else:
                            truncated = True
                    if len(entries) >= limit and truncated:
                        break
                if truncated:
                    break
        else:
            names = []
            try:
                names = os.listdir(path)
            except PermissionError:
                names = []
            for name in names:
                if name.startswith(".") and not hidden_ok:
                    continue
                if qlow and qlow not in name.lower():
                    continue
                full = os.path.join(path, name)
                ent = entry_for(full, name)
                if ent:
                    total_entries += 1
                    if len(entries) < limit:
                        entries.append(ent)
            truncated = total_entries > len(entries)
    except PermissionError:
        pass

    def sort_key(e):
        if sort == "size":
            return (e.get("size", 0), e.get("name", "").lower())
        if sort == "mtime":
            return (e.get("mtime", 0), e.get("name", "").lower())
        if sort == "type":
            return (e.get("ext", ""), e.get("name", "").lower())
        return (e.get("name", "").lower(), e.get("name", ""))

    entries.sort(key=sort_key, reverse=(order == "desc"))
    entries.sort(key=lambda e: 0 if e.get("type") == "dir" else 1)

    # 当前目录所属挂载点（供文件管理器显示卷信息）
    mount = path
    fstype = ""
    try:
        with open("/proc/mounts", "r", encoding="utf-8", errors="ignore") as f:
            best = 0
            for line in f:
                parts = line.split()
                if len(parts) < 3:
                    continue
                mp = _decode_mount_path(parts[1])
                if (path == mp or path.startswith(mp.rstrip("/") + "/")) and len(mp) >= best:
                    best = len(mp)
                    mount = mp
                    fstype = parts[2]
    except Exception:
        pass
    name = os.path.basename(path.rstrip("/")) or "/"
    parent = os.path.dirname(path.rstrip("/")) or "/"
    return {"ok": True, "path": path, "requested": requested, "fallback": fallback,
            "name": name, "parent": parent, "mount": mount, "fstype": fstype,
            "entries": entries, "total": total_entries, "truncated": truncated,
            "show_hidden": hidden_ok, "q": qtext, "sort": sort, "order": order,
            "recursive": recursive_search, "limit": limit}


# ---------------- v4.60：文件管理器文件操作、回收站与属性 ----------------
TRASH_ROOT = os.path.join(HOME, ".local", "share", "ploxOS", "Trash")
FS_WRITE_ROOTS = ("/media/", "/mnt/", "/tmp/")


def _fs_norm_path(raw):
    if not isinstance(raw, str):
        return None, "路径参数不合法"
    raw = raw.strip()
    if not raw or "\x00" in raw or not raw.startswith("/"):
        return None, "路径必须是绝对路径"
    if any(part == ".." for part in raw.split("/")):
        return None, "路径不允许包含 .."
    p = os.path.normpath(canon_user_path(raw))
    if not p.startswith("/"):
        return None, "路径不合法"
    return p, ""


def _fs_name_ok(name):
    if not isinstance(name, str):
        return False, "名称不合法"
    name = name.strip()
    if not name:
        return False, "名称不能为空"
    if len(name.encode("utf-8")) > 240:
        return False, "名称过长（最多 240 字节）"
    if name in (".", "..") or "/" in name or "\\" in name or "\x00" in name \
            or any(ord(ch) < 32 for ch in name):
        return False, "名称不能包含斜杠、控制字符或 . / .."
    return True, name


def _fs_protected_paths():
    home = os.path.normpath(HOME)
    names = ("Desktop", "Downloads", "Documents", "Pictures", "Music", "Videos")
    out = {"/", "/home", "/tmp", "/media", "/mnt", home, "/home/user", "/home/nova"}
    for n in names:
        out.add(os.path.join(home, n))
        out.add(os.path.join("/home/user", n))
    return {os.path.realpath(x) for x in out} | out


def _fs_guard_write(path, reject_common=False):
    """校验写操作路径：仅允许主目录、/media、/mnt、/tmp 下的具体路径，拒绝受保护目录/越界/软链接逃逸。"""
    p, err = _fs_norm_path(path)
    if err:
        return None, err
    try:
        real = os.path.realpath(p)
    except Exception:
        real = p
    guarded = _fs_protected_paths()
    if p in guarded or real in guarded:
        return None, "不能修改这个受保护路径"
    home_real = os.path.realpath(HOME)
    allowed = [home_real + os.sep, "/media/", "/mnt/", "/tmp/"]
    if not any(real.startswith(root) for root in allowed):
        return None, "只能修改主目录、/media、/mnt 或 /tmp 下的文件"
    if reject_common and (real in guarded or p in guarded):
        return None, "拒绝修改用户常用目录本身"
    return p, ""


def _fs_child_path(dir_raw, name):
    d, err = _fs_norm_path(dir_raw)
    if err:
        return None, err
    ok, nm = _fs_name_ok(name)
    if not ok:
        return None, nm
    p = os.path.normpath(os.path.join(d, nm))
    if os.path.dirname(p) != d:
        return None, "名称不合法"
    return p, ""


def _fs_err(e):
    if isinstance(e, PermissionError):
        return "没有权限：目标位置是只读卷或当前用户不可写"
    if isinstance(e, FileExistsError):
        return "已存在同名文件或文件夹"
    if isinstance(e, FileNotFoundError):
        return "路径不存在或上级目录不存在"
    if isinstance(e, OSError) and getattr(e, "errno", None) in (30, 13):
        return "没有权限：目标位置是只读卷或当前用户不可写"
    return "操作失败：" + str(e)[:140]


def fs_mkdir(path, strict=True):
    p, err = _fs_guard_write(path)
    if err:
        return {"ok": False, "error": err}
    if os.path.exists(p):
        if os.path.isdir(p) and not strict:
            return {"ok": True, "path": p, "existed": True}
        return {"ok": False, "error": "已存在同名文件或文件夹"}
    parent = os.path.dirname(p)
    if not os.path.isdir(parent):
        return {"ok": False, "error": "上级目录不存在"}
    if not os.access(parent, os.W_OK):
        return {"ok": False, "error": "没有权限：目标位置是只读卷或当前用户不可写"}
    try:
        os.mkdir(p, 0o755)
        return {"ok": True, "path": p, "name": os.path.basename(p)}
    except Exception as e:
        return {"ok": False, "error": _fs_err(e)}


def fs_touch(path, content=""):
    p, err = _fs_guard_write(path)
    if err:
        return {"ok": False, "error": err}
    if not isinstance(content, str):
        content = ""
    if os.path.lexists(p):
        return {"ok": False, "error": "已存在同名文件或文件夹"}
    parent = os.path.dirname(p)
    if not os.path.isdir(parent):
        return {"ok": False, "error": "上级目录不存在"}
    if not os.access(parent, os.W_OK):
        return {"ok": False, "error": "没有权限：目标位置是只读卷或当前用户不可写"}
    try:
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        try:
            if content:
                os.write(fd, content.encode("utf-8"))
        finally:
            os.close(fd)
        return {"ok": True, "path": p, "name": os.path.basename(p), "bytes": len(content.encode("utf-8"))}
    except Exception as e:
        return {"ok": False, "error": _fs_err(e)}


def fs_rename(path, name):
    p, err = _fs_guard_write(path, reject_common=True)
    if err:
        return {"ok": False, "error": err}
    if not os.path.lexists(p):
        return {"ok": False, "error": "文件或文件夹不存在"}
    ok, nm = _fs_name_ok(name)
    if not ok:
        return {"ok": False, "error": nm}
    target = os.path.normpath(os.path.join(os.path.dirname(p), nm))
    if target == p:
        return {"ok": True, "path": p, "name": nm, "unchanged": True}
    if os.path.lexists(target):
        return {"ok": False, "error": "已存在同名文件或文件夹，不能覆盖"}
    parent = os.path.dirname(p)
    if not os.access(parent, os.W_OK):
        return {"ok": False, "error": "没有权限：目标位置是只读卷或当前用户不可写"}
    try:
        os.rename(p, target)
        return {"ok": True, "path": target, "name": nm, "old_path": p}
    except Exception as e:
        return {"ok": False, "error": _fs_err(e)}


def _fs_mount_info(path):
    mount, fstype, opts = path, "", ""
    try:
        with open("/proc/mounts", "r", encoding="utf-8", errors="ignore") as f:
            best = -1
            for line in f:
                parts = line.split()
                if len(parts) < 4:
                    continue
                mp = _decode_mount_path(parts[1])
                if (path == mp or path.startswith(mp.rstrip("/") + "/")) and len(mp) > best:
                    best = len(mp)
                    mount, fstype, opts = mp, parts[2], parts[3]
    except Exception:
        pass
    return mount, fstype, ("ro" in opts.split(","))


def fs_properties(path):
    p, err = _fs_norm_path(path)
    if err:
        return {"ok": False, "error": err}
    if not os.path.lexists(p):
        return {"ok": False, "error": "文件或文件夹不存在"}
    try:
        st = os.lstat(p)
    except Exception as e:
        return {"ok": False, "error": _fs_err(e)}
    if stat.S_ISDIR(st.st_mode):
        kind, type_label = "dir", "文件夹"
    elif stat.S_ISLNK(st.st_mode):
        kind, type_label = "symlink", "符号链接"
    elif stat.S_ISREG(st.st_mode):
        kind, type_label = "file", "文件"
    else:
        kind, type_label = "other", "其他"
    name = os.path.basename(p.rstrip("/")) or p
    size = int(st.st_size) if kind != "dir" else 0
    children = None
    if kind == "dir":
        try:
            children = len(os.listdir(p))
            size = children
        except Exception:
            children = None
    mount, fstype, mount_ro = _fs_mount_info(p)
    try:
        owner = pwd.getpwuid(st.st_uid).pw_name
    except Exception:
        owner = str(st.st_uid)
    try:
        group = grp.getgrgid(st.st_gid).gr_name
    except Exception:
        group = str(st.st_gid)
    readonly = (not os.access(p, os.W_OK)) or mount_ro
    return {"ok": True, "name": name, "path": p, "kind": kind, "type_label": type_label,
            "size": size, "size_h": (str(size) + " 项") if kind == "dir" else _hsize(size),
            "children": children, "mtime": int(st.st_mtime),
            "mtime_text": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)),
            "permissions": stat.filemode(st.st_mode), "mode": oct(st.st_mode & 0o7777),
            "uid": st.st_uid, "gid": st.st_gid, "owner": owner, "group": group,
            "readonly": bool(readonly), "writable": not bool(readonly),
            "hidden": name.startswith("."), "extension": os.path.splitext(name)[1].lower(),
            "mount": mount, "fstype": fstype, "mount_readonly": bool(mount_ro)}


def _trash_paths():
    root = os.path.normpath(TRASH_ROOT)
    return root, os.path.join(root, "items"), os.path.join(root, "index.json")


def _trash_ensure():
    root, items, manifest = _trash_paths()
    os.makedirs(items, mode=0o700, exist_ok=True)
    return root, items, manifest


def _trash_load():
    _, _, manifest = _trash_paths()
    try:
        with open(manifest, "r", encoding="utf-8") as f:
            raw = json.load(f)
        items = raw.get("items") if isinstance(raw, dict) else raw
        out = []
        for it in items if isinstance(items, list) else []:
            if not isinstance(it, dict):
                continue
            if not it.get("id") or not it.get("original") or not it.get("stored"):
                continue
            out.append(it)
        return out
    except Exception:
        return []


def _trash_save(items):
    root, _, manifest = _trash_ensure()
    tmp = manifest + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"version": 1, "items": items}, f, ensure_ascii=False, indent=2)
        os.chmod(tmp, 0o600)
        os.replace(tmp, manifest)
        try:
            os.chmod(manifest, 0o600)
        except Exception:
            pass
        return True
    except Exception:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except Exception:
            pass
        return False


def _trash_size(path):
    total = 0
    try:
        if os.path.islink(path) or os.path.isfile(path):
            return int(os.lstat(path).st_size)
        for root, dirs, files in os.walk(path, followlinks=False):
            for fn in files:
                try:
                    total += int(os.lstat(os.path.join(root, fn)).st_size)
                except OSError:
                    pass
    except Exception:
        pass
    return total


def _trash_stored_abs(stored):
    root, _, _ = _trash_paths()
    if not isinstance(stored, str) or not stored or stored.startswith("/"):
        return ""
    full = os.path.normpath(os.path.join(root, stored))
    try:
        if os.path.commonpath([full, os.path.join(root, "items")]) != os.path.join(root, "items"):
            return ""
    except Exception:
        return ""
    return full


def _trash_public(it):
    out = dict(it)
    stored = _trash_stored_abs(it.get("stored", ""))
    out["exists"] = bool(stored and os.path.lexists(stored))
    out["deleted_at_text"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(float(it.get("deleted_at") or 0)))
    out["size_h"] = _hsize(int(it.get("size") or 0))
    out["original_dir"] = os.path.dirname(str(it.get("original") or ""))
    return out


def fs_trash(path):
    p, err = _fs_guard_write(path, reject_common=True)
    if err:
        return {"ok": False, "error": err}
    if not os.path.lexists(p):
        return {"ok": False, "error": "文件或文件夹不存在"}
    root, items_dir, _ = _trash_ensure()
    item_id = "trash-%d-%s" % (int(time.time() * 1000), secrets.token_hex(4))
    name = os.path.basename(p.rstrip("/")) or "item"
    kind = "dir" if (os.path.isdir(p) and not os.path.islink(p)) else "file"
    size = _trash_size(p)
    item_dir = os.path.join(items_dir, item_id)
    stored_rel = os.path.join("items", item_id, name)
    stored_abs = os.path.join(item_dir, name)
    try:
        os.makedirs(item_dir, mode=0o700, exist_ok=True)
        if not os.access(os.path.dirname(p), os.W_OK):
            raise PermissionError("readonly parent")
        try:
            os.rename(p, stored_abs)
        except OSError:
            shutil.move(p, stored_abs)
    except Exception as e:
        try:
            if os.path.isdir(item_dir) and not os.listdir(item_dir):
                os.rmdir(item_dir)
        except Exception:
            pass
        return {"ok": False, "error": _fs_err(e)}
    item = {"id": item_id, "name": name, "original": p, "original_dir": os.path.dirname(p),
            "kind": kind, "size": int(size), "deleted_at": int(time.time()),
            "stored": stored_rel}
    items = _trash_load()
    items.insert(0, item)
    if not _trash_save(items):
        # 回滚移动，避免文件丢失
        try:
            shutil.move(stored_abs, p)
            os.rmdir(item_dir)
        except Exception:
            pass
        return {"ok": False, "error": "回收站索引写入失败，已恢复原文件"}
    return {"ok": True, "item": _trash_public(item), "total": len(items)}


def fs_trash_list():
    items = _trash_load()
    pub = []
    total_size = 0
    for it in items:
        stored = _trash_stored_abs(it.get("stored", ""))
        if not stored or not os.path.lexists(stored):
            continue
        p = _trash_public(it)
        pub.append(p)
        total_size += int(it.get("size") or 0)
    root, _, _ = _trash_paths()
    return {"ok": True, "items": pub, "total": len(pub), "total_size": total_size,
            "total_size_h": _hsize(total_size), "dir": root}


def _trash_remove_files(stored_abs):
    if os.path.isdir(stored_abs) and not os.path.islink(stored_abs):
        shutil.rmtree(stored_abs)
    elif os.path.lexists(stored_abs):
        os.remove(stored_abs)
    # 清理空的 item 目录
    item_dir = os.path.dirname(stored_abs)
    root, items_dir, _ = _trash_paths()
    try:
        if os.path.commonpath([item_dir, items_dir]) == items_dir and os.path.isdir(item_dir) and not os.listdir(item_dir):
            os.rmdir(item_dir)
    except Exception:
        pass


def fs_trash_restore(item_id):
    if not isinstance(item_id, str) or not item_id.strip():
        return {"ok": False, "error": "缺少回收站条目编号"}
    item_id = item_id.strip()
    items = _trash_load()
    item = next((x for x in items if x.get("id") == item_id), None)
    if not item:
        return {"ok": False, "error": "回收站中找不到该条目"}
    stored_abs = _trash_stored_abs(item.get("stored", ""))
    if not stored_abs or not os.path.lexists(stored_abs):
        return {"ok": False, "error": "回收站文件已不存在"}
    original, err = _fs_guard_write(item.get("original", ""), reject_common=False)
    if err:
        return {"ok": False, "error": "原位置不可恢复：" + err}
    if os.path.lexists(original):
        return {"ok": False, "error": "原位置已存在同名文件或文件夹，恢复已取消（不会覆盖）"}
    try:
        parent = os.path.dirname(original)
        if not os.path.isdir(parent):
            os.makedirs(parent, exist_ok=True)
        shutil.move(stored_abs, original)
    except Exception as e:
        return {"ok": False, "error": _fs_err(e)}
    items = [x for x in items if x.get("id") != item_id]
    _trash_save(items)
    item_dir = os.path.dirname(stored_abs)
    root, items_dir, _ = _trash_paths()
    try:
        if os.path.commonpath([item_dir, items_dir]) == items_dir and os.path.isdir(item_dir) and not os.listdir(item_dir):
            os.rmdir(item_dir)
    except Exception:
        pass
    return {"ok": True, "item": _trash_public(item), "path": original, "total": len(items)}


def fs_trash_delete(item_id):
    if not isinstance(item_id, str) or not item_id.strip():
        return {"ok": False, "error": "缺少回收站条目编号"}
    item_id = item_id.strip()
    items = _trash_load()
    item = next((x for x in items if x.get("id") == item_id), None)
    if not item:
        return {"ok": False, "error": "回收站中找不到该条目"}
    stored_abs = _trash_stored_abs(item.get("stored", ""))
    try:
        if stored_abs:
            _trash_remove_files(stored_abs)
    except Exception as e:
        return {"ok": False, "error": _fs_err(e)}
    items = [x for x in items if x.get("id") != item_id]
    _trash_save(items)
    return {"ok": True, "id": item_id, "total": len(items)}


def fs_trash_empty():
    items = _trash_load()
    errors = []
    cleared = 0
    for it in items:
        stored_abs = _trash_stored_abs(it.get("stored", ""))
        try:
            if stored_abs and os.path.lexists(stored_abs):
                _trash_remove_files(stored_abs)
            cleared += 1
        except Exception as e:
            errors.append(str(e)[:80])
    # 清理 items 下残余空目录，仅限回收站内部
    root, items_dir, _ = _trash_ensure()
    try:
        for entry in os.listdir(items_dir):
            full = os.path.join(items_dir, entry)
            if os.path.isdir(full) and not os.listdir(full):
                os.rmdir(full)
    except Exception:
        pass
    still = fs_trash_list()["items"] if errors else []
    if errors:
        # 仅保留删除失败的条目
        keep_ids = {x["id"] for x in still}
        _trash_save([x for x in items if x.get("id") in keep_ids])
        return {"ok": False, "cleared": cleared, "total": len(still), "errors": errors}
    _trash_save([])
    return {"ok": True, "cleared": cleared, "total": 0, "errors": []}


# ---------------- v4.62 (Yuki)：批量操作、复制/剪切/粘贴与冲突处理 ----------------
_FS_BATCH_MAX = 200


def _fs_guard_dir_dest(raw):
    """校验粘贴/拖拽的目标目录：允许主目录及其子目录、/media、/mnt、/tmp 下的子目录。"""
    p, err = _fs_norm_path(raw)
    if err:
        return None, err
    if not os.path.isdir(p):
        return None, "目标不是文件夹"
    real = os.path.realpath(p)
    home_real = os.path.realpath(HOME)
    allowed = (real == home_real or real.startswith(home_real + os.sep)
               or real.startswith("/media/") or real.startswith("/mnt/") or real.startswith("/tmp/"))
    if not allowed:
        return None, "只能粘贴到主目录、/media、/mnt 或 /tmp 下的文件夹"
    tops = {"/", "/home", "/tmp", "/media", "/mnt", "/home/user"}
    try:
        real_tops = {os.path.realpath(x) for x in tops}
    except Exception:
        real_tops = set()
    if p in tops or real in real_tops:
        return None, "不能粘贴到这个受保护路径"
    if not os.access(real, os.W_OK):
        return None, "没有权限：目标位置是只读卷或当前用户不可写"
    return p, ""


def _fs_unique_target(dest_dir, name, is_dir, reserved=None):
    reserved = reserved or set()
    def taken(cand):
        return cand in reserved or os.path.lexists(os.path.join(dest_dir, cand))
    if not taken(name):
        return name
    if is_dir or not os.path.splitext(name)[1]:
        stem, ext = name, ""
    else:
        stem, ext = os.path.splitext(name)
    for i in range(2, 10000):
        cand = "%s (%d)%s" % (stem, i, ext)
        if not taken(cand):
            return cand
    raise OSError("无法生成不冲突的名称")


def _fs_remove_any(path):
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path)
    elif os.path.lexists(path):
        os.unlink(path)


def fs_batch_paste(paths, dest, mode="copy", conflict="ask"):
    """批量复制/移动：逐项汇报结果；ask/error 冲突预检不落盘，rename 自动保留两者，skip 跳过，overwrite 覆盖。"""
    mode = str(mode or "").strip().lower()
    if mode not in ("copy", "move"):
        return {"ok": False, "error": "未知粘贴方式（copy/move）"}
    conflict = str(conflict or "ask").strip().lower()
    if conflict not in ("ask", "error", "rename", "skip", "overwrite"):
        conflict = "ask"
    if not isinstance(paths, list):
        return {"ok": False, "error": "paths 必须是数组"}
    if not paths:
        return {"ok": False, "error": "没有选择任何项目"}
    if len(paths) > _FS_BATCH_MAX:
        return {"ok": False, "error": "单次最多处理 %d 个项目" % _FS_BATCH_MAX}
    dest_dir, derr = _fs_guard_dir_dest(dest)
    if derr:
        return {"ok": False, "error": derr}
    pre_errors = []
    sources = []
    seen = set()
    for raw in paths:
        if not isinstance(raw, str):
            pre_errors.append({"path": "", "ok": False, "error": "路径参数不合法"})
            continue
        p, err = _fs_guard_write(raw, reject_common=True)
        if not err and not os.path.lexists(p):
            err = "文件或文件夹不存在"
        if not err and os.path.islink(p):
            err = "不允许复制或移动符号链接"
        if err:
            pre_errors.append({"path": raw, "name": os.path.basename(str(raw).rstrip("/")), "ok": False, "error": err})
            continue
        if p in seen:
            continue
        seen.add(p)
        sources.append(p)
    # 若同时选择了父目录与其中的子项，只保留父目录，避免重复复制
    pruned = []
    for p in sources:
        nested = False
        for q in sources:
            if p != q and p.startswith(q.rstrip("/") + "/") and os.path.isdir(q) and not os.path.islink(q):
                nested = True
                break
        if not nested:
            pruned.append(p)
    sources = pruned
    # 冲突预检（ask/error 不修改任何文件）
    conflicts = []
    seen_names = set()
    if conflict in ("ask", "error"):
        for src in sources:
            name = os.path.basename(src.rstrip("/"))
            target = os.path.join(dest_dir, name)
            self_move = (mode == "move" and os.path.normpath(target) == os.path.normpath(src))
            if not self_move and (os.path.lexists(target) or name in seen_names):
                conflicts.append({"source": src, "name": name, "target": target,
                                  "kind": "dir" if os.path.isdir(src) else "file"})
            seen_names.add(name)
        if conflicts:
            return {"ok": False, "conflict": True, "mode": mode, "dest": dest_dir,
                    "conflict_policy": conflict, "conflicts": conflicts,
                    "error": "目标位置已存在同名项目（%d 项）" % len(conflicts),
                    "items": list(pre_errors), "total": len(sources) + len(pre_errors),
                    "succeeded": 0, "skipped": 0, "failed": len(pre_errors)}
    items = list(pre_errors)
    succeeded = skipped = 0
    failed = len(pre_errors)
    reserved = set()
    for src in sources:
        name = os.path.basename(src.rstrip("/"))
        is_dir = os.path.isdir(src) and not os.path.islink(src)
        target = os.path.join(dest_dir, name)
        if os.path.normpath(target) == os.path.normpath(src):
            if mode == "move":
                items.append({"source": src, "name": name, "ok": True, "skipped": True,
                              "reason": "already_in_dest", "target": target, "kind": "dir" if is_dir else "file"})
                skipped += 1
                continue
            if conflict == "skip":
                items.append({"source": src, "name": name, "ok": True, "skipped": True,
                              "reason": "exists", "target": target, "kind": "dir" if is_dir else "file"})
                skipped += 1
                continue
            if conflict == "rename":
                pass  # 后续统一按重命名处理
            else:
                items.append({"source": src, "name": name, "ok": False,
                              "error": "不能覆盖源文件或文件夹自身", "target": target})
                failed += 1
                continue
        exists = os.path.lexists(target) or name in reserved
        if exists and conflict == "skip":
            items.append({"source": src, "name": name, "ok": True, "skipped": True,
                          "reason": "exists", "target": target, "kind": "dir" if is_dir else "file"})
            skipped += 1
            continue
        if exists and (conflict == "rename" or (conflict == "overwrite" and name in reserved)):
            try:
                newname = _fs_unique_target(dest_dir, name, is_dir, reserved)
            except Exception as e:
                items.append({"source": src, "name": name, "ok": False, "error": _fs_err(e), "target": target})
                failed += 1
                continue
            target = os.path.join(dest_dir, newname)
            name = newname
        # 防止把目录复制/移动进它自身或子目录
        real_src = os.path.realpath(src)
        real_dest_dir = os.path.realpath(dest_dir)
        if real_dest_dir == real_src or real_dest_dir.startswith(real_src + os.sep):
            items.append({"source": src, "name": name, "ok": False,
                          "error": "不能复制或移动到自身或子目录", "target": target})
            failed += 1
            continue
        reserved.add(name)
        stage = None
        try:
            exists_target = os.path.lexists(target)
            if mode == "move" and not exists_target:
                try:
                    os.rename(src, target)
                    items.append({"source": src, "name": name, "ok": True,
                                  "action": "moved", "target": target, "kind": "dir" if is_dir else "file"})
                    succeeded += 1
                    continue
                except OSError as e:
                    if getattr(e, "errno", None) != errno.EXDEV:
                        raise
            token = secrets.token_hex(6)
            stage = os.path.join(dest_dir, ".ploxos-stage-%s" % token)
            if is_dir:
                shutil.copytree(src, stage, symlinks=True)
            else:
                shutil.copy2(src, stage)
            if exists_target:
                _fs_remove_any(target)
            os.rename(stage, target)
            stage = None
            if mode == "move":
                try:
                    _fs_remove_any(src)
                except Exception as e:
                    items.append({"source": src, "name": name, "ok": False, "partial": True, "target": target,
                                  "error": "已复制到目标位置，但删除源失败：" + _fs_err(e)})
                    failed += 1
                    continue
            items.append({"source": src, "name": name, "ok": True,
                          "action": ("copied" if mode == "copy" else "moved"),
                          "target": target, "kind": "dir" if is_dir else "file"})
            succeeded += 1
        except Exception as e:
            if stage and os.path.lexists(stage):
                try:
                    _fs_remove_any(stage)
                except Exception:
                    pass
            items.append({"source": src, "name": name, "ok": False, "error": _fs_err(e), "target": target})
            failed += 1
    return {"ok": failed == 0, "mode": mode, "dest": dest_dir, "conflict_policy": conflict,
            "items": items, "total": len(items), "succeeded": succeeded,
            "skipped": skipped, "failed": failed, "errors": [x.get("error") for x in items if not x.get("ok")]}


def fs_batch_trash(paths):
    """批量移入回收站：逐项汇报成功/失败，不因单个失败中断整批。"""
    if not isinstance(paths, list):
        return {"ok": False, "error": "paths 必须是数组"}
    if not paths:
        return {"ok": False, "error": "没有选择任何项目"}
    if len(paths) > _FS_BATCH_MAX:
        return {"ok": False, "error": "单次最多处理 %d 个项目" % _FS_BATCH_MAX}
    items = []
    succeeded = failed = 0
    for raw in paths:
        r = fs_trash(raw)
        if r.get("ok"):
            succeeded += 1
            it = r.get("item") or {}
            items.append({"path": it.get("original", raw), "name": it.get("name", ""),
                          "ok": True, "id": it.get("id", ""), "item": it})
        else:
            failed += 1
            items.append({"path": raw if isinstance(raw, str) else "", "ok": False,
                          "error": r.get("error", "移入回收站失败")})
    return {"ok": failed == 0, "items": items, "total": len(items),
            "succeeded": succeeded, "failed": failed,
            "errors": [x.get("error") for x in items if not x.get("ok")]}


def fs_trash_batch(ids, action="delete"):
    """回收站批量恢复或永久删除：逐项汇报，不因单个失败中断整批。"""
    action = str(action or "delete").strip().lower()
    if action not in ("delete", "restore"):
        return {"ok": False, "error": "未知回收站批量操作（delete/restore）"}
    if not isinstance(ids, list):
        return {"ok": False, "error": "ids 必须是数组"}
    if not ids:
        return {"ok": False, "error": "没有选择任何项目"}
    if len(ids) > _FS_BATCH_MAX:
        return {"ok": False, "error": "单次最多处理 %d 个项目" % _FS_BATCH_MAX}
    items = []
    succeeded = failed = 0
    for raw_id in ids:
        if not isinstance(raw_id, str) or not raw_id.strip():
            failed += 1
            items.append({"id": "", "ok": False, "error": "缺少回收站条目编号"})
            continue
        r = fs_trash_delete(raw_id) if action == "delete" else fs_trash_restore(raw_id)
        if r.get("ok"):
            succeeded += 1
            items.append({"id": raw_id, "ok": True, "path": r.get("path", ""), "item": r.get("item")})
        else:
            failed += 1
            items.append({"id": raw_id, "ok": False, "error": r.get("error", "操作失败")})
    return {"ok": failed == 0, "action": action, "items": items, "total": len(ids),
            "succeeded": succeeded, "failed": failed,
            "errors": [x.get("error") for x in items if not x.get("ok")]}


# ---------------- v4.62 (Yuki)：文件管理器批量重命名（模式生成 + 全量预检 + 两阶段落盘） ----------------
_FS_RENAME_MODES = ("replace", "affix", "number")


def _fs_batch_rename_gen(name, is_dir, index, mode, spec):
    """按规则生成单个新名称：replace 查找替换 / affix 前后缀 / number 连续编号。"""
    name = str(name or "")
    spec = spec if isinstance(spec, dict) else {}
    if mode == "replace":
        find = spec.get("find")
        find = "" if find is None else str(find)
        if not find:
            return None, "查找内容不能为空"
        if len(find) > 200:
            return None, "查找内容过长"
        repl = spec.get("replace")
        repl = "" if repl is None else str(repl)
        if len(repl) > 200:
            return None, "替换内容过长"
        include_ext = spec.get("include_ext", True)
        if is_dir or include_ext:
            return name.replace(find, repl), ""
        stem, ext = os.path.splitext(name)
        return stem.replace(find, repl) + ext, ""
    if mode == "affix":
        prefix = spec.get("prefix")
        prefix = "" if prefix is None else str(prefix)
        suffix = spec.get("suffix")
        suffix = "" if suffix is None else str(suffix)
        if len(prefix) > 120 or len(suffix) > 120:
            return None, "前缀或后缀过长"
        if not prefix and not suffix:
            return None, "前缀和后缀不能同时为空"
        keep_ext = spec.get("keep_ext", True)
        if is_dir or not keep_ext:
            return prefix + name + suffix, ""
        stem, ext = os.path.splitext(name)
        return prefix + stem + suffix + ext, ""
    if mode == "number":
        prefix = spec.get("prefix")
        prefix = "" if prefix is None else str(prefix)
        if len(prefix) > 120:
            return None, "编号前缀过长"
        try:
            start = int(spec.get("start") if spec.get("start") is not None else 1)
        except Exception:
            return None, "起始值必须是整数"
        if start < 0 or start > 99999999:
            return None, "起始值范围 0–99999999"
        try:
            digits = int(spec.get("digits") if spec.get("digits") is not None else 3)
        except Exception:
            return None, "位数必须是整数"
        if digits < 1 or digits > 8:
            return None, "位数必须在 1–8 之间"
        keep_ext = spec.get("keep_ext", True)
        num = str(start + index).zfill(digits)
        if is_dir or not keep_ext:
            return prefix + num, ""
        stem, ext = os.path.splitext(name)
        return prefix + num + ext, ""
    return None, "未知批量重命名模式（支持 replace/affix/number）"


def fs_batch_rename(data):
    """批量重命名：支持显式 items:[{path,name}] 或 mode+paths 规则生成；先全量预检，任何非法/冲突整批不落盘。"""
    data = data if isinstance(data, dict) else {}
    preview = bool(data.get("preview"))
    pre_errors = []
    cand = []
    raw_items = data.get("items")
    if raw_items is not None:
        if not isinstance(raw_items, list):
            return {"ok": False, "error": "items 必须是数组"}
        if not raw_items:
            return {"ok": False, "error": "没有选择任何项目"}
        if len(raw_items) > _FS_BATCH_MAX:
            return {"ok": False, "error": "单次最多重命名 %d 个项目" % _FS_BATCH_MAX}
        for idx, it in enumerate(raw_items):
            if not isinstance(it, dict):
                pre_errors.append({"index": idx, "path": "", "new_name": "", "ok": False, "error": "项目参数不合法"})
                continue
            nm = it.get("name", it.get("new_name"))
            cand.append({"index": idx, "raw_path": it.get("path"), "new_name": nm})
    else:
        mode = str(data.get("mode") or "").strip().lower()
        if mode not in _FS_RENAME_MODES:
            return {"ok": False, "error": "未知批量重命名模式（支持 replace/affix/number）"}
        paths = data.get("paths")
        if not isinstance(paths, list):
            return {"ok": False, "error": "paths 必须是数组"}
        if not paths:
            return {"ok": False, "error": "没有选择任何项目"}
        if len(paths) > _FS_BATCH_MAX:
            return {"ok": False, "error": "单次最多重命名 %d 个项目" % _FS_BATCH_MAX}
        # 先校验规则参数本身（即使没有路径也能给出明确错误）
        _probe_name, probe_err = _fs_batch_rename_gen("x.txt", False, 0, mode, data)
        if probe_err:
            return {"ok": False, "error": probe_err}
        for idx, raw in enumerate(paths):
            p0, e0 = _fs_norm_path(raw) if isinstance(raw, str) else (None, "路径参数不合法")
            nm_base = os.path.basename((p0 or str(raw)).rstrip("/")) if raw else ""
            is_dir = bool(p0 and not e0 and os.path.lexists(p0) and not os.path.islink(p0) and os.path.isdir(p0))
            gen_name, gerr = _fs_batch_rename_gen(nm_base, is_dir, idx, mode, data)
            cand.append({"index": idx, "raw_path": raw, "new_name": gen_name, "_gen_error": gerr})
    # 全量预检
    items = []
    for pe in pre_errors:
        items.append({"index": pe["index"], "path": "", "name": "", "new_name": "", "ok": False,
                      "error": pe["error"]})
    seen_sources = {}
    for c in cand:
        idx = c["index"]
        raw_path = c.get("raw_path")
        new_name = c.get("new_name")
        item = {"index": idx, "path": raw_path if isinstance(raw_path, str) else "",
                "name": os.path.basename(str(raw_path).rstrip("/")) if isinstance(raw_path, str) else "",
                "new_name": new_name if isinstance(new_name, str) else "", "ok": False}
        err = c.get("_gen_error") or ""
        p = None
        target = None
        if not err:
            if not isinstance(raw_path, str):
                err = "路径参数不合法"
            else:
                p, err = _fs_guard_write(raw_path, reject_common=True)
        if not err and not os.path.lexists(p):
            err = "文件或文件夹不存在"
        if not err and os.path.islink(p):
            err = "不允许重命名符号链接"
        if not err and p in seen_sources:
            err = "同一次批量重命名中重复选择了同一路径"
        if not err:
            ok, nm = _fs_name_ok(new_name)
            if not ok:
                err = nm
            else:
                new_name = nm
                parent = os.path.dirname(p)
                target = os.path.normpath(os.path.join(parent, new_name))
                if os.path.dirname(target) != parent or target == parent:
                    err = "名称不合法"
                elif not os.path.isdir(parent):
                    err = "上级目录不存在"
                elif not os.access(parent, os.W_OK):
                    err = "没有权限：目标位置是只读卷或当前用户不可写"
        if err:
            item["error"] = err
            items.append(item)
            continue
        seen_sources[p] = idx
        item.update({"path": p, "name": os.path.basename(p), "new_name": new_name,
                     "parent": os.path.dirname(p), "target": target})
        items.append(item)
    # 重复目标名检测（含未改动项）
    target_claims = {}
    for item in items:
        if "target" not in item:
            continue
        t = item["target"]
        if t in target_claims:
            err = "批量重命名后存在重复名称：" + os.path.basename(t)
            if not item.get("_dup_err"):
                item["error"] = err
                item["_dup_err"] = True
            other = target_claims[t]
            if other is not item and not other.get("error"):
                other["error"] = err
                other["_dup_err"] = True
        else:
            target_claims[t] = item
    # 与磁盘已有文件/文件夹冲突检测；允许目标为同批源路径（交换/链式改名由两阶段 rename 安全处理）
    selected_sources = set(seen_sources.keys())
    for item in items:
        if item.get("error") or "target" not in item:
            continue
        t = item["target"]
        if t == item["path"]:
            continue
        if os.path.lexists(t) and t not in selected_sources:
            item["error"] = "已存在同名文件或文件夹，不能覆盖：" + os.path.basename(t)
            item["conflict"] = True
    errors = []
    conflicts = []
    for item in items:
        for k in ("_dup_err",):
            item.pop(k, None)
        if item.get("error"):
            errors.append(item["error"])
            if item.get("conflict") or "重复名称" in item["error"]:
                item["conflict"] = True
                conflicts.append({"path": item.get("path", ""), "name": item.get("name", ""),
                                  "new_name": item.get("new_name", ""), "target": item.get("target", ""),
                                  "error": item["error"]})
    if errors:
        for item in items:
            if not item.get("error"):
                item["error"] = "整批预检未通过，未修改"
                item["blocked"] = True
            if "parent" in item:
                item.pop("parent", None)
        msg = errors[0] if len(errors) == 1 else ("批量重命名预检失败（%d 项问题）" % len(errors))
        return {"ok": False, "preview": preview, "error": msg, "conflict": bool(conflicts),
                "conflicts": conflicts, "errors": errors, "items": items, "total": len(items),
                "renamed": 0, "unchanged": 0, "failed": len(items)}
    changed = [it for it in items if it["target"] != it["path"]]
    unchanged = [it for it in items if it["target"] == it["path"]]
    if preview:
        for it in items:
            it.pop("parent", None)
            it["ok"] = True
            it["unchanged"] = (it["target"] == it["path"])
        return {"ok": True, "preview": True, "items": items, "total": len(items),
                "renamed": 0, "would_rename": len(changed), "unchanged": len(unchanged),
                "mapping": [{"from": it["path"], "to": it["target"]} for it in changed]}
    if not changed:
        for it in items:
            it.pop("parent", None)
            it["ok"] = True
            it["unchanged"] = True
        return {"ok": True, "preview": False, "items": items, "total": len(items),
                "renamed": 0, "unchanged": len(unchanged), "mapping": []}
    # 两阶段 rename：先全部改为同目录临时名，再改到目标名；任何失败尝试回滚。
    token = secrets.token_hex(6)
    temps = []
    try:
        for i, it in enumerate(changed):
            tmp = os.path.join(it["parent"], ".plox-batchrename-%s-%d.tmp" % (token, i))
            while os.path.lexists(tmp):
                tmp = os.path.join(it["parent"], ".plox-batchrename-%s-%d-%s.tmp" % (token, i, secrets.token_hex(2)))
            os.rename(it["path"], tmp)
            it["_tmp"] = tmp
            temps.append(it)
        for it in changed:
            os.rename(it["_tmp"], it["target"])
            it["_done"] = True
    except Exception as e:
        # 已改到目标名的先退回临时名，再把所有临时名恢复为原路径
        for it in reversed(changed):
            if it.get("_done"):
                try:
                    if os.path.lexists(it["target"]):
                        os.rename(it["target"], it["_tmp"])
                    it.pop("_done", None)
                except Exception:
                    pass
        for it in reversed(temps):
            try:
                if os.path.lexists(it["_tmp"]):
                    os.rename(it["_tmp"], it["path"])
            except Exception:
                pass
        err_msg = "批量重命名执行失败，已尝试回滚：" + _fs_err(e)
        for it in items:
            it.pop("parent", None)
            it.pop("_tmp", None)
            it.pop("_done", None)
            if it.get("target") != it.get("path") and it.get("_was_changed") is not None:
                pass
        for it in changed:
            it["ok"] = False
            it["error"] = err_msg
        for it in unchanged:
            it["ok"] = False
            it["blocked"] = True
            it["error"] = "整批执行失败，未修改"
        for it in items:
            it["ok"] = False
            if not it.get("error"):
                it["error"] = err_msg
        return {"ok": False, "preview": False, "error": err_msg, "conflict": False, "conflicts": [],
                "errors": [err_msg], "items": items, "total": len(items), "renamed": 0,
                "unchanged": 0, "failed": len(items)}
    mapping = []
    for it in changed:
        it.pop("parent", None)
        it.pop("_tmp", None)
        it.pop("_done", None)
        old_path = it["path"]
        it["old_path"] = old_path
        it["path"] = it["target"]
        it["name"] = os.path.basename(it["target"])
        it["new_name"] = it["name"]
        it["ok"] = True
        it["renamed"] = True
        it["unchanged"] = False
        mapping.append({"from": old_path, "to": it["target"]})
    for it in unchanged:
        it.pop("parent", None)
        it["ok"] = True
        it["renamed"] = False
        it["unchanged"] = True
    return {"ok": True, "preview": False, "items": items, "total": len(items),
            "renamed": len(changed), "unchanged": len(unchanged), "failed": 0, "mapping": mapping,
            "errors": []}


def read_file(path):
    path = canon_user_path(path)
    if not human_ok(path) or not os.path.isfile(path):
        return {"ok": False, "content": "", "error": "not a file"}
    try:
        with open(path, "rb") as f:
            raw = f.read(2 * 1024 * 1024)
        return {"ok": True, "content": raw.decode("utf-8", errors="replace")}
    except Exception as e:
        return {"ok": False, "content": "", "error": str(e)}


def write_file(path, content):
    path = canon_user_path(path)
    if not human_ok(path) or not isinstance(content, str):
        return {"ok": False, "error": "bad path"}
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return {"ok": True, "bytes": len(content.encode("utf-8")), "path": path}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ---------- 桌面与文件（v3.9） ----------
DESKTOP_DIR = os.path.join(HOME, "Desktop")
DESK_NAMES = ["主页", "桌面"]
OPEN_WITH = [
    ((".csv", ".gnumeric", ".xls", ".xlsx"), "gnumeric"),
    ((".odt", ".doc", ".docx", ".rtf", ".txt", ".abw"), "abiword"),
    ((".pdf",), "evince"),
]


def ensure_desktop_dir():
    """首次启动准备一个桌面目录，放两份示例文件，双击就能打开。"""
    try:
        os.makedirs(DESKTOP_DIR, exist_ok=True)
        if os.listdir(DESKTOP_DIR):
            return
        with open(os.path.join(DESKTOP_DIR, "欢迎.txt"), "w", encoding="utf-8") as f:
            f.write("ploxOS 桌面\n\n这个桌面上的文件都是真实文件，双击用默认应用打开。\n"
                    "右键可以新建文本、文件夹；图标可以拖动排序。\n")
        with open(os.path.join(DESKTOP_DIR, "示例数据.csv"), "w", encoding="utf-8") as f:
            f.write("月份,收入,支出\n1月,12000,8600\n2月,13500,9100\n3月,15000,9800\n")
    except Exception:
        pass


_DESK_CACHE = {"at": 0.0, "data": None}
DESK_DEFAULT_CFG = os.path.join(HOME, ".config", "ploxos", "desktop.json")


def desk_default_get():
    """读取默认桌面：0=主页（小组件），1=桌面（文件图标）。"""
    try:
        with open(DESK_DEFAULT_CFG, "r", encoding="utf-8") as f:
            v = int((json.load(f) or {}).get("default_desktop", 0))
        return 1 if v == 1 else 0
    except Exception:
        return 0


def desk_default_set(value):
    """保存默认桌面并立即切换，开机时 nova-session 也会按该配置进入。"""
    to = 1 if str(value) in ("1", "desk", "桌面", "true", "True") else 0
    try:
        os.makedirs(os.path.dirname(DESK_DEFAULT_CFG), exist_ok=True)
        tmp = DESK_DEFAULT_CFG + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"default_desktop": to}, f, ensure_ascii=False, indent=2)
        os.replace(tmp, DESK_DEFAULT_CFG)
    except Exception as e:
        return {"ok": False, "error": "保存失败：" + str(e)[:120]}
    r = desk_switch(to=to)
    if r.get("ok"):
        r["default"] = to
        return r
    return {"ok": False, "error": r.get("error") or "切换失败", "default": to}


def desk_info(force=False):
    """读取当前 Openbox 桌面；0.8s 短缓存避免 shell/taskbar/浏览器并发各跑一次 wmctrl。"""
    now = time.time()
    hit = _DESK_CACHE.get("data")
    if not force and hit and now - _DESK_CACHE.get("at", 0.0) < 0.8:
        return dict(hit)
    out = ""
    try:
        out = subprocess.run(["wmctrl", "-d"], capture_output=True, text=True, timeout=4,
                             env=dict(os.environ, DISPLAY=":0")).stdout
    except Exception:
        pass
    cur, total = 0, len(DESK_NAMES)
    for line in out.splitlines():
        parts = line.split()
        if not parts or not parts[0].isdigit():
            continue
        total = max(total, int(parts[0]) + 1)
        if "*" in line:
            cur = int(parts[0])
    data = {"current": cur, "total": total, "names": DESK_NAMES,
            "default": desk_default_get()}
    _DESK_CACHE.update(at=now, data=dict(data))
    return data


def desk_switch(to=None, delta=None):
    info = desk_info()
    total = info["total"]
    if to is None:
        to = info["current"] + (delta or 1)
    to = int(to) % total
    try:
        subprocess.run(["wmctrl", "-s", str(to)], timeout=4,
                       env=dict(os.environ, DISPLAY=":0"), check=False)
        _DESK_CACHE.update(at=time.time(), data={"current": to, "total": total,
                                                  "names": DESK_NAMES, "default": desk_default_get()})
        return {"ok": True, "current": to, "total": total, "default": desk_default_get()}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def open_with_app(path):
    path = os.path.normpath(path or "")
    if not human_ok(path) or not os.path.exists(path):
        return {"ok": False, "error": "文件不存在"}
    if os.path.isdir(path):
        return {"ok": True, "kind": "dir", "path": path}
    low = path.lower()
    for exts, app in OPEN_WITH:
        if low.endswith(exts):
            return launch_exec("%s %s" % (app, shlex.quote(path)))
    return launch_exec("xdg-open %s" % shlex.quote(path))


def delete_path(path):
    """删除文件或文件夹（AI 文件接口）。仅允许用户主目录与 /tmp 下的具体路径，禁止删除主目录本身。"""
    if not isinstance(path, str):
        return {"ok": False, "error": "参数不合法"}
    raw = os.path.normpath(canon_user_path(path.strip()))
    if not raw.startswith("/") or not human_ok(raw) or raw in ("/", "/home", "/tmp", HOME) or not os.path.lexists(raw):
        return {"ok": False, "error": "不能删除这个路径"}
    real = os.path.realpath(raw)
    protected = {os.path.realpath("/"), os.path.realpath("/home"), os.path.realpath("/tmp"),
                 os.path.realpath(HOME), os.path.realpath("/home/user"), os.path.realpath("/home/nova")}
    if real in protected or not any(real.startswith(root) for root in
                                    (os.path.realpath("/home") + os.sep, os.path.realpath("/tmp") + os.sep)):
        return {"ok": False, "error": "只能删除主目录或 /tmp 下的具体文件/文件夹"}
    if raw in ("/home/user/Desktop", "/home/user/Downloads", "/home/user/Documents", "/home/user/Pictures",
               "/home/user/Music", "/home/user/Videos"):
        return {"ok": False, "error": "拒绝删除用户常用目录本身"}
    try:
        kind = "dir" if os.path.isdir(raw) and not os.path.islink(raw) else "file"
        if kind == "dir":
            shutil.rmtree(raw)
        else:
            os.remove(raw)
        return {"ok": True, "kind": kind, "path": raw}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def fs_rename_sequence(data):
    """按修改时间排序批量重命名目录下指定扩展名的文件，例如 PNG -> img_001.png。"""
    path = os.path.normpath(str(data.get("path") or "/").strip()[:500])
    if not human_ok(path) or not os.path.isdir(path):
        return {"ok": False, "error": "目录不存在或路径不合法"}
    ext = str(data.get("ext") or ".png").strip().lower()[:12]
    if not ext.startswith("."):
        ext = "." + ext
    prefix = str(data.get("prefix") or "img_").strip()[:40] or "img_"
    digits = max(1, min(6, int(data.get("digits") or 3)))
    try:
        start = max(0, int(data.get("start") if data.get("start") is not None else 1))
    except Exception:
        start = 1
    order = str(data.get("order") or "mtime").strip().lower()
    try:
        names = []
        for n in os.listdir(path):
            full = os.path.join(path, n)
            if os.path.isfile(full) and n.lower().endswith(ext):
                st = os.stat(full)
                names.append((n, st.st_mtime_ns, st.st_size))
        if not names:
            return {"ok": False, "error": "目录中没有 " + ext + " 文件"}
        names.sort(key=lambda x: (x[1], x[0]), reverse=(order == "desc"))
        # 两阶段改名，避免 img_001.png 等目标名与现有文件冲突
        tmp_names = []
        for i, (n, _, _) in enumerate(names):
            src = os.path.join(path, n)
            tmp = os.path.join(path, ".ploxseq_%d_%d.tmp" % (os.getpid(), i))
            os.rename(src, tmp)
            tmp_names.append(tmp)
        mapping = []
        for i, (n, mt, sz) in enumerate(names):
            new_name = "%s%0*d%s" % (prefix, digits, start + i, ext)
            dst = os.path.join(path, new_name)
            os.rename(tmp_names[i], dst)
            mapping.append({"from": n, "to": new_name, "mtime": int(mt // 1000000000)})
        return {"ok": True, "path": path, "count": len(mapping), "order": "mtime_desc" if order == "desc" else "mtime_asc",
                "prefix": prefix, "ext": ext, "mapping": mapping}
    except Exception as e:
        return {"ok": False, "error": "批量重命名失败：" + str(e)[:160]}


CARD_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ploxOS 卡片</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; min-height: 100vh; display: grid; place-items: center;
    font-family: -apple-system, "Segoe UI", "Noto Sans SC", sans-serif;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 24px;
  }
  .card {
    width: min(380px, 100%); background: #fff; border-radius: 20px;
    padding: 28px; box-shadow: 0 24px 60px rgba(30, 24, 80, .28);
    transition: transform .2s ease, box-shadow .2s ease;
  }
  .card:hover { transform: translateY(-4px); box-shadow: 0 30px 70px rgba(30, 24, 80, .34); }
  .badge {
    display: inline-block; padding: 5px 12px; border-radius: 999px;
    background: #eef0ff; color: #5b5bd6; font-size: 12px; font-weight: 700;
    letter-spacing: .04em;
  }
  .card h1 { margin: 16px 0 10px; font-size: 24px; color: #1c1b2e; }
  .card p { margin: 0 0 22px; color: #66657a; font-size: 15px; line-height: 1.7; }
  .btn {
    display: inline-block; padding: 12px 22px; border-radius: 12px;
    background: linear-gradient(135deg, #5b6cff, #8b5cf6); color: #fff;
    font-size: 14px; font-weight: 700; text-decoration: none; cursor: pointer;
    border: 0; box-shadow: 0 8px 20px rgba(91, 108, 255, .32);
  }
  .meta { margin-top: 18px; display: flex; gap: 10px; flex-wrap: wrap; font-size: 12px; color: #8a899c; }
</style>
</head>
<body>
  <article class="card">
    <span class="badge">PLOXOS · CARD</span>
    <h1>你好，ploxOS！</h1>
    <p>这是一个由 ploxOS 生成的简单卡片样式页面，用来验证 HTML 文件的创建、保存与浏览器预览能力。</p>
    <button class="btn" type="button">开始探索</button>
    <div class="meta"><span>卡片</span><span>圆角</span><span>渐变背景</span><span>悬停动效</span></div>
  </article>
</body>
</html>
"""


def card_html_write(data):
    """生成简单卡片样式 HTML 页面并保存（供 AI 工作台创建 card.html 使用）。"""
    path = os.path.normpath(str(data.get("path") or "/home/user/Desktop/card.html").strip()[:500])
    if not human_ok(path) or not path.lower().endswith((".html", ".htm")):
        return {"ok": False, "error": "需要一个 .html 文件路径"}
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(CARD_HTML_TEMPLATE)
        return {"ok": True, "path": path, "bytes": len(CARD_HTML_TEMPLATE.encode("utf-8")),
                "title": "ploxOS 卡片", "preview": CARD_HTML_TEMPLATE[:260]}
    except Exception as e:
        return {"ok": False, "error": "生成卡片 HTML 失败：" + str(e)[:120]}


def fs_organize_desktop(data):
    """按用途整理目录顶层文件、清理临时文件并写出整理结果报告（供 AI files.organize 使用）。"""
    root = os.path.normpath(str((data or {}).get("root") or "/home/user/Desktop").strip()[:500])
    if not human_ok(root) or root in ("/", HOME) or not os.path.isdir(root):
        return {"ok": False, "error": "目录不存在或路径不合法：" + root}
    report_path = os.path.normpath(str((data or {}).get("report_path") or os.path.join(root, "整理结果.txt")).strip()[:500])
    if not human_ok(report_path) or report_path in ("/", HOME):
        return {"ok": False, "error": "report_path 必须是绝对文件路径"}
    cleanup_temp = data.get("cleanup_temp", True)
    if isinstance(cleanup_temp, str):
        cleanup_temp = cleanup_temp.strip().lower() in ("1", "true", "yes", "on", "是")
    else:
        cleanup_temp = bool(cleanup_temp)
    cat_map = [
        ("文档", (".md", ".txt", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".pdf", ".csv", ".rtf", ".odt")),
        ("图片", (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg")),
        ("代码", (".py", ".js", ".ts", ".jsx", ".tsx", ".json", ".html", ".htm", ".css", ".scss", ".sh", ".bash",
                  ".c", ".h", ".cpp", ".hpp", ".java", ".go", ".rs", ".rb", ".php", ".sql", ".yaml", ".yml", ".toml", ".ini", ".xml")),
        ("压缩包", (".zip", ".tar", ".gz", ".tgz", ".xz", ".7z", ".rar", ".bz2")),
        ("音视频", (".mp3", ".wav", ".flac", ".ogg", ".m4a", ".mp4", ".mkv", ".mov", ".avi", ".webm", ".wmv")),
    ]
    temp_ext = (".tmp", ".temp", ".part", ".log", ".bak", ".swp", ".crdownload")

    def is_temp(name):
        low = name.lower()
        return (name.startswith("~$") or name.startswith("未命名") or name.startswith("新建文本文档")
                or low.startswith(".~lock") or low.endswith(temp_ext))

    def classify(name):
        low = name.lower()
        for cat, exts in cat_map:
            if low.endswith(exts):
                return cat
        return "其他"

    removed, moved, skipped = [], [], []
    cats = {}
    try:
        names = sorted(os.listdir(root))
        for name in names:
            full = os.path.join(root, name)
            if os.path.abspath(full) == os.path.abspath(report_path):
                continue
            if os.path.islink(full) or not os.path.isfile(full):
                continue
            if name.startswith(".") and not is_temp(name):
                skipped.append(name)
                continue
            if is_temp(name) and cleanup_temp:
                os.remove(full)
                removed.append(name)
                continue
            cat = "临时文件" if is_temp(name) else classify(name)
            cat_dir = os.path.join(root, cat)
            os.makedirs(cat_dir, exist_ok=True)
            dst = os.path.join(cat_dir, name)
            if os.path.exists(dst):
                stem, ext = os.path.splitext(name)
                i = 1
                while os.path.exists(dst):
                    dst = os.path.join(cat_dir, "%s_%d%s" % (stem, i, ext))
                    i += 1
            shutil.move(full, dst)
            item = {"file": name, "category": cat, "to": os.path.relpath(dst, root)}
            moved.append(item)
            cats.setdefault(cat, []).append(name)
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        lines = ["桌面整理结果", "生成时间：" + now, "整理目录：" + root, ""]
        lines.append("一、已清理临时文件（%d 个）" % len(removed))
        if removed:
            for n in removed:
                lines.append("- " + n)
        else:
            lines.append("- 无")
        lines.append("")
        lines.append("二、已分类归档（%d 个）" % len(moved))
        if moved:
            for cat in sorted(cats.keys()):
                lines.append("- %s（%d 个）：%s" % (cat, len(cats[cat]), "、".join(cats[cat])))
        else:
            lines.append("- 无")
        if skipped:
            lines.append("")
            lines.append("三、已跳过隐藏/特殊文件：%s" % "、".join(skipped[:20]))
        lines.append("")
        lines.append("说明：本报告由 ploxOS 文件整理接口自动生成；已有子目录保持不动，仅整理目录顶层文件。")
        report_text = "\n".join(lines) + "\n"
        os.makedirs(os.path.dirname(report_path), exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_text)
        detail = "已整理 %d 个文件到分类文件夹，清理 %d 个临时文件，报告：%s" % (len(moved), len(removed), report_path)
        return {"ok": True, "root": root, "report_path": report_path, "removed": removed,
                "moved": moved, "categories": {k: len(v) for k, v in cats.items()},
                "count": len(moved), "report_preview": report_text[:600], "detail": detail}
    except Exception as e:
        return {"ok": False, "error": "整理失败：" + str(e)[:180]}


def wallpaper_generate_set(data):
    """生成柔和代码主题背景图并输出预览拼接图（供 AI image.create_wallpapers 使用）。"""
    import random
    try:
        from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
    except Exception as e:
        return {"ok": False, "error": "Pillow 不可用：" + str(e)[:100]}
    d = os.path.normpath(str((data or {}).get("dir") or "/home/user/Desktop/壁纸").strip()[:500])
    if not human_ok(d) or d in ("/", HOME):
        return {"ok": False, "error": "壁纸目录不合法：" + d}
    try:
        count = int((data or {}).get("count") if (data or {}).get("count") is not None else 3)
    except Exception:
        count = 3
    count = max(2, min(6, count))
    query = str((data or {}).get("query") or "柔和代码背景")[:80]
    themes = [
        ("雾蓝代码", (13, 22, 38), (34, 56, 86), (108, 166, 255)),
        ("暖灰代码", (28, 25, 22), (62, 52, 43), (217, 168, 108)),
        ("薄荷代码", (12, 30, 27), (36, 66, 58), (111, 209, 182)),
        ("暮紫代码", (23, 19, 39), (58, 42, 85), (194, 167, 255)),
        ("深海代码", (8, 23, 36), (22, 56, 74), (98, 190, 220)),
        ("暖沙代码", (36, 28, 24), (78, 64, 52), (236, 188, 132)),
    ]
    snippets = [
        "const focus = () => {", "  return createFlow(state);", "};",
        "/* build · ship · iterate */", "fn main() {", "    let mut ideas = Vec::new();", "}",
        "while (curious) {", "  learn();", "  improve();", "}",
        "function render(mood) {", "  return ui.soft(mood);", "}",
        "git commit -m \"keep it simple\"", "// 保持专注，代码自然清晰",
    ]
    try:
        os.makedirs(d, exist_ok=True)
        w, h = 1920, 1080
        font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
        files, names = [], []
        rng = random.Random(20261227)
        for i in range(count):
            name, top, bottom, accent = themes[i % len(themes)]
            names.append(name)
            base = ImageOps.colorize(Image.linear_gradient("L").resize((w, h), Image.Resampling.LANCZOS),
                                     black=top, white=bottom).convert("RGBA")
            glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            for _ in range(3):
                cx = rng.randint(200, w - 200); cy = rng.randint(160, h - 160); rr = rng.randint(260, 460)
                alpha = rng.randint(26, 48)
                gd.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=accent + (alpha,))
            glow = glow.filter(ImageFilter.GaussianBlur(170))
            img = Image.alpha_composite(base, glow)
            layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer)
            try:
                f_big = ImageFont.truetype(font_path, 40)
                f_small = ImageFont.truetype(font_path, 25)
            except Exception:
                f_big = f_small = ImageFont.load_default()
            # 柔和代码雨/代码片段，低对比度，不喧宾夺主
            x0, y0 = 150, 150
            for j, line in enumerate(snippets[(i % 3):] + snippets[:i % 3]):
                y = y0 + j * 58
                if y > h - 100:
                    break
                col = (235, 240, 255, 22) if not line.strip().startswith(("//", "/*")) else accent + (34,)
                ld.text((x0, y), line, font=f_big if j % 4 == 0 else f_small, fill=col)
            # 右下角大括号装饰
            ld.text((w - 400, h - 360), "{", font=ImageFont.truetype(font_path, 300) if os.path.exists(font_path) else f_big, fill=accent + (18,))
            img = Image.alpha_composite(img, layer)
            # 轻微暗角与顶部渐变，让画面更柔和
            shade = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            sd = ImageDraw.Draw(shade)
            for k in range(160):
                a = int(55 * (1 - k / 160.0) ** 2)
                sd.rectangle((0, k, w, k + 1), fill=(0, 0, 0, a))
                sd.rectangle((0, h - 1 - k, w, h - k), fill=(0, 0, 0, a))
            img = Image.alpha_composite(img, shade).convert("RGB")
            fn = "coding_wallpaper_%02d.png" % (i + 1)
            fp = os.path.join(d, fn)
            img.save(fp, "PNG", optimize=True)
            files.append(fp)
        # 拼接预览图
        tw, th, gap, cap = 600, 338, 14, 34
        cols = min(3, count)
        rows = (count + cols - 1) // cols
        sheet_w = cols * tw + gap * (cols + 1)
        sheet_h = rows * (th + cap) + gap * (rows + 1)
        sheet = Image.new("RGB", (sheet_w, sheet_h), (18, 20, 27))
        sd = ImageDraw.Draw(sheet)
        try:
            f_cap = ImageFont.truetype(font_path, 20)
        except Exception:
            f_cap = ImageFont.load_default()
        for i, fp in enumerate(files):
            r, c = divmod(i, cols)
            x = gap + c * (tw + gap)
            y = gap + r * (th + cap + gap)
            im = Image.open(fp).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            sheet.paste(im, (x, y))
            sd.text((x + 6, y + th + 6), "%s · %s" % (os.path.basename(fp), names[i]), font=f_cap, fill=(220, 226, 240))
        preview = os.path.join(d, "preview.png")
        sheet.save(preview, "PNG", optimize=True)
        detail = "已生成 %d 张柔和代码背景图到 %s，预览图：%s" % (count, d, preview)
        return {"ok": True, "dir": d, "files": files, "preview": preview, "preview_url": "/api/fs/raw?path=" + quote(preview, safe=""),
                "count": count, "query": query, "themes": names, "detail": detail}
    except Exception as e:
        return {"ok": False, "error": "生成壁纸失败：" + str(e)[:180]}


def fs_find_large(data):
    """遍历桌面/文档目录，找出大于指定 MB 的文件，输出文件名、大小、路径清单。"""
    raw_paths = data.get("paths") if data.get("paths") is not None else data.get("path")
    if isinstance(raw_paths, str):
        roots = [raw_paths]
    elif isinstance(raw_paths, list) and raw_paths:
        roots = [str(x) for x in raw_paths]
    else:
        roots = ["/home/user/Desktop", "/home/user/Documents", "/home/user/文档", "/home/user/Desktop/文档"]
    try:
        min_mb = float(data.get("min_mb") if data.get("min_mb") is not None else 10)
    except Exception:
        min_mb = 10.0
    min_bytes = int(min_mb * 1024 * 1024)
    out_path = str(data.get("out") or "").strip()
    scanned = []
    seen_roots = []
    for r in roots:
        r = os.path.normpath(str(r).strip() or "/")
        if not os.path.isdir(r) or not human_ok(r):
            continue
        if any(r == x or r.startswith(x.rstrip("/") + "/") for x in seen_roots):
            continue
        seen_roots.append(r)
        scanned.append(r)
    items = []
    seen_files = set()
    for root in scanned:
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", "node_modules")]
            for n in filenames:
                full = os.path.normpath(os.path.join(dirpath, n))
                if full in seen_files:
                    continue
                try:
                    st = os.stat(full)
                except Exception:
                    continue
                if not os.path.isfile(full) or st.st_size <= min_bytes:
                    continue
                seen_files.add(full)
                mb = st.st_size / 1024.0 / 1024.0
                size_h = ("%.2f MB" % mb) if mb < 1024 else ("%.2f GB" % (mb / 1024.0))
                items.append({"name": n, "path": full, "size": st.st_size, "size_h": size_h,
                              "mtime": int(st.st_mtime)})
    items.sort(key=lambda x: (-x["size"], x["path"]))
    lines = ["大文件清单（大于 %g MB）" % min_mb, "扫描目录：" + "、".join(scanned or roots),
             "共 %d 个文件" % len(items), ""]
    if items:
        for i, it in enumerate(items, 1):
            lines.append("%d. 文件名：%s" % (i, it["name"]))
            lines.append("   大小：%s（%d 字节）" % (it["size_h"], it["size"]))
            lines.append("   路径：%s" % it["path"])
            lines.append("")
    else:
        lines.append("未找到大于 %g MB 的文件。" % min_mb)
    text = "\n".join(lines).rstrip() + "\n"
    if out_path:
        if not human_ok(out_path):
            return {"ok": False, "error": "输出路径不合法"}
        try:
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(text)
        except Exception as e:
            return {"ok": False, "error": "写入清单失败：" + str(e)[:120]}
    return {"ok": True, "paths": scanned, "min_mb": min_mb, "count": len(items),
            "items": items[:100], "out": out_path, "text": text}


def system_report_write(data):
    """采集磁盘/CPU/内存状态并保存为文本报告（终端.system_report 使用）。"""
    path = os.path.normpath(str(data.get("path") or "/home/user/Desktop/system-report.txt").strip()[:500])
    if not human_ok(path):
        return {"ok": False, "error": "报告路径不合法"}
    now = time.time()
    # CPU 使用率：读取 /proc/stat 两次
    def _cpu_totals():
        try:
            with open("/proc/stat", encoding="utf-8") as f:
                parts = [int(x) for x in f.readline().split()[1:9]]
            idle = parts[3] + (parts[4] if len(parts) > 4 else 0)
            return sum(parts), idle
        except Exception:
            return 0, 0
    t1, i1 = _cpu_totals()
    time.sleep(0.22)
    t2, i2 = _cpu_totals()
    cpu_pct = round(max(0.0, min(100.0, (1.0 - (i2 - i1) / max(1, t2 - t1)) * 100.0)), 1)
    cpu_model = "未知"
    try:
        for line in open("/proc/cpuinfo", encoding="utf-8", errors="replace"):
            if line.lower().startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break
    except Exception:
        pass
    cores = os.cpu_count() or 0
    try:
        la = os.getloadavg()
        load_s = "%.2f / %.2f / %.2f" % la
    except Exception:
        load_s = "未知"
    uptime_s = 0.0
    try:
        uptime_s = float(open("/proc/uptime").read().split()[0])
    except Exception:
        pass
    # 内存信息
    mem = {}
    try:
        for line in open("/proc/meminfo", encoding="utf-8"):
            if ":" in line:
                k, v = line.split(":", 1)
                mem[k] = v.strip()
    except Exception:
        pass
    def _kb(key):
        try:
            return int((mem.get(key) or "0").split()[0])
        except Exception:
            return 0
    mem_total = _kb("MemTotal"); mem_avail = _kb("MemAvailable"); mem_free = _kb("MemFree")
    swap_total = _kb("SwapTotal"); swap_free = _kb("SwapFree")
    mem_used = max(0, mem_total - mem_avail)
    mem_pct = round(mem_used * 100.0 / mem_total, 1) if mem_total else 0.0
    def gb(kb):
        return kb / 1024.0 / 1024.0
    # 磁盘信息
    disk_lines = []
    try:
        df = subprocess.run(["df", "-hT", "/", "/home/user"], capture_output=True, text=True, timeout=4)
        if df.returncode == 0 and df.stdout.strip():
            for ln in df.stdout.strip().splitlines():
                disk_lines.append(ln)
    except Exception:
        pass
    disk_sections = []
    for label, mount in (("根分区 /", "/"), ("用户分区 /home/user", "/home/user")):
        try:
            u = shutil.disk_usage(mount)
            pct = round(u.used * 100.0 / u.total, 1) if u.total else 0.0
            disk_sections.append("%s：总计 %.2f GB，已用 %.2f GB，可用 %.2f GB，使用率 %.1f%%" % (
                label, u.total / 1024**3, u.used / 1024**3, u.free / 1024**3, pct))
        except Exception:
            pass
    host = socket.gethostname()
    lines = [
        "ploxOS 系统状态报告",
        "生成时间：" + time.strftime("%Y-%m-%d %H:%M:%S"),
        "主机名：" + host,
        "运行时间：%.1f 小时" % (uptime_s / 3600.0),
        "=" * 42,
        "【CPU】",
        "型号：" + cpu_model,
        "核心数：" + str(cores),
        "当前使用率：%.1f%%" % cpu_pct,
        "平均负载（1/5/15 分钟）：" + load_s,
        "",
        "【内存】",
        "总内存：%.2f GB（%d kB）" % (gb(mem_total), mem_total),
        "已用内存：%.2f GB" % gb(mem_used),
        "剩余内存：%.2f GB（约 %d MB，MemAvailable）" % (gb(mem_avail), mem_avail // 1024),
        "空闲内存：%.2f GB（MemFree）" % gb(mem_free),
        "内存使用率：%.1f%%" % mem_pct,
        "Swap：总计 %.2f GB，剩余 %.2f GB" % (gb(swap_total), gb(swap_free)),
        "",
        "【磁盘占用】",
    ] + disk_sections + [""]
    if disk_lines:
        lines += ["df -hT 输出："] + disk_lines + [""]
    text = "\n".join(lines).rstrip() + "\n"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    except Exception as e:
        return {"ok": False, "error": "保存报告失败：" + str(e)[:140]}
    return {"ok": True, "path": path, "bytes": len(text.encode("utf-8")), "text": text[:1600],
            "cpu_pct": cpu_pct, "mem_pct": mem_pct, "generated_at": time.strftime("%Y-%m-%d %H:%M:%S")}


def screenshot_capture_action(data):
    """调用现有 ai_screenshot() 截取当前屏幕，并复制保存到指定文件夹（文件名带当前时间）。"""
    res = ai_screenshot()
    if not res.get("ok"):
        return res
    dirp = os.path.normpath(str(data.get("dir") or "/home/user/Desktop/screenshot").strip()[:400])
    if not dirp.startswith("/") or not human_ok(dirp):
        return {"ok": False, "error": "保存文件夹不合法"}
    prefix = re.sub(r"[^A-Za-z0-9_-]", "", str(data.get("prefix") or "Screenshot"))[:30] or "Screenshot"
    filename = str(data.get("filename") or "").strip()
    if filename:
        filename = re.sub(r"[^A-Za-z0-9_.-]", "_", filename)[:120]
    if not filename:
        filename = "%s_%s.png" % (prefix, time.strftime("%Y%m%d_%H%M%S"))
    if not filename.lower().endswith(".png"):
        filename += ".png"
    try:
        os.makedirs(dirp, exist_ok=True)
        target = os.path.join(dirp, filename)
        shutil.copyfile(AI_SCREENSHOT, target)
        return {"ok": True, "path": target, "filename": filename, "dir": dirp,
                "bytes": os.path.getsize(target),
                "captured_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "url": res.get("url") or "/api/ai/screenshot"}
    except Exception as e:
        return {"ok": False, "error": "保存截图失败：" + str(e)[:140]}


def ai_notify_action(data):
    """AI 完成通知：写入系统通知中心，并向主桌面推送灵动岛通知展示。"""
    global WM_CMD_SEQ
    if not isinstance(data, dict):
        return {"ok": False, "error": "参数无效"}
    text = " ".join(str(data.get("text") or data.get("message") or data.get("sub") or "").split()).strip()[:600]
    if not text:
        return {"ok": False, "error": "通知内容不能为空"}
    title = " ".join(str(data.get("title") or "系统通知").split()).strip()[:48] or "系统通知"
    tone = data.get("tone") if data.get("tone") in ("info", "ok", "warn") else "ok"
    app = " ".join(str(data.get("app") or "AI 助手").split()).strip()[:28] or "AI 助手"
    item = None
    if plox_extras is not None:
        res = plox_extras.notifications_action({"action": "add", "title": title, "app": app,
                                                "sub": text, "tone": tone})
        if not res.get("ok"):
            return res
        items = res.get("items") or []
        if items:
            item = items[0]
    else:
        return {"ok": False, "error": "通知服务不可用"}
    with WM_LOCK:
        WM_CMD_SEQ += 1
        WM_CMD_QUEUE.append({"seq": WM_CMD_SEQ, "cmd": "notify", "id": "", "title": title,
                             "text": text, "tone": tone, "app": app, "ts": time.time()})
        if len(WM_CMD_QUEUE) > 200:
            del WM_CMD_QUEUE[:len(WM_CMD_QUEUE) - 150]
    return {"ok": True, "notification": item, "seq": WM_CMD_SEQ}


def rename_path(path, name):
    if not isinstance(path, str) or not isinstance(name, str):
        return {"ok": False, "error": "参数不合法"}
    path = os.path.normpath(path)
    name = name.strip().replace("/", "_")
    if not human_ok(path) or not name or not os.path.exists(path):
        return {"ok": False, "error": "参数不合法"}
    try:
        target = os.path.join(os.path.dirname(path), name)
        os.rename(path, target)
        return {"ok": True, "path": target}
    except Exception as e:
        return {"ok": False, "error": str(e)}


ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def run_command(cmd, cwd):
    cmd = cmd.strip()
    if not cmd:
        return {"output": "", "cwd": cwd}
    if not os.path.isdir(cwd):
        for cand in (cwd, HOME, os.path.expanduser("~"), "/root", "/"):
            if os.path.isdir(cand):
                cwd = cand
                break
    if cmd == "help":
        return {"output": "可用示例：ls -al · cat /etc/os-release · df -h · free -m · uname -a · whoami · ps aux", "cwd": cwd}
    if cmd == "clear":
        return {"output": "", "cwd": cwd}
    if cmd == "cd" or cmd.startswith("cd "):
        target = cmd[2:].strip() or HOME
        target = os.path.expanduser(target)
        if not target.startswith("/"):
            target = os.path.join(cwd, target)
        target = os.path.normpath(target)
        if os.path.isdir(target):
            return {"output": "", "cwd": target}
        return {"output": f"cd: 没有那个目录: {target}", "cwd": cwd}

    try:
        proc = subprocess.run(["/bin/bash", "-lc", cmd], cwd=cwd, capture_output=True, text=True, timeout=20,
                              env={**os.environ, "TERM": "dumb", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"})
        out = (proc.stdout or "") + (proc.stderr or "")
        out = ANSI.sub("", out)
        if len(out) > 20000:
            out = out[:20000] + "\n…（输出过长已截断）"
        return {"output": out.rstrip("\n"), "cwd": cwd}
    except subprocess.TimeoutExpired:
        return {"output": "命令超时（20 秒）", "cwd": cwd}
    except Exception as e:
        return {"output": f"执行失败: {e}", "cwd": cwd}


SAFE = re.compile(r"^[0-9+\-*/(). %]+$")


def calc(expr):
    if not expr or not SAFE.match(expr):
        return {"ok": False}
    try:
        val = eval(expr.replace("%", "/100"), {"__builtins__": {}}, {})
        if isinstance(val, float) and val.is_integer():
            val = int(val)
        return {"ok": True, "value": str(val)}
    except Exception:
        return {"ok": False}


# ---------------- apps, packages, data partition ----------------
DATA_MNT = "/run/novaos-data"
PENDING_PANEL = []
WEATHER_CACHE = {"at": 0, "data": None}
WEATHER_CODES = {
    0: "晴", 1: "晴间多云", 2: "多云", 3: "阴", 45: "有雾", 48: "雾凇",
    51: "毛毛雨", 53: "小雨", 55: "中雨", 61: "小雨", 63: "中雨", 65: "大雨",
    71: "小雪", 73: "中雪", 75: "大雪", 80: "阵雨", 81: "强阵雨", 82: "暴雨",
    95: "雷阵雨", 96: "雷阵雨伴冰雹", 99: "强雷暴",
}
CITY_COORDS = {"扬州": (32.394, 119.413), "南京": (32.06, 118.80), "上海": (31.23, 121.47),
               "北京": (39.90, 116.41), "深圳": (22.54, 114.06), "杭州": (30.27, 120.16)}


def weather(city="扬州"):
    now = time.time()
    # 单飞锁：缓存过期时只让一个请求去拉取，其余请求排队后直接拿结果，避免外部接口慢时线程堆积
    with _WEATHER_LOCK:
        if WEATHER_CACHE["data"] and now - WEATHER_CACHE["at"] < 600:
            return WEATHER_CACHE["data"]
        lat, lon = CITY_COORDS.get(city, CITY_COORDS["扬州"])
        fallback = {"ok": True, "source": "sample", "city": city, "temp": 12, "cond": "多云",
                    "wind": 8, "hum": 62, "updated": "示例数据"}
        try:
            url = ("https://api.open-meteo.com/v1/forecast?latitude=%.3f&longitude=%.3f"
                   "&current=temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m"
                   "&timezone=Asia%%2FShanghai" % (lat, lon))
            with urllib.request.urlopen(url, timeout=6) as r:
                payload = json.loads(r.read().decode())
            cur = payload["current"]
            data = {"ok": True, "source": "live", "city": city,
                    "temp": cur["temperature_2m"], "cond": WEATHER_CODES.get(cur["weather_code"], "多云"),
                    "wind": cur["wind_speed_10m"], "hum": cur["relative_humidity_2m"],
                    "updated": time.strftime("%H:%M 更新")}
        except Exception:
            data = fallback
        WEATHER_CACHE.update({"at": now, "data": data})
        return data

APP_ROOT = "/opt/nova-apps"
if not os.path.isdir("/opt"):
    APP_ROOT = os.path.join(HOME, ".nova-apps")


def sh(cmd, timeout=180, shell=False, cwd=None, input_text=None):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, shell=shell,
                           cwd=cwd, input=input_text)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return 1, str(e)


def data_partition():
    code, out = sh(["blkid", "-L", "NOVAOS-DATA"], timeout=6)
    dev = ""
    if code == 0:
        dev = (out.strip().splitlines() or [""])[0].strip()
    mounted = os.path.ismount(DATA_MNT) or os.path.ismount("/data")
    path = DATA_MNT if os.path.ismount(DATA_MNT) else ("/data" if mounted else "")
    return {"device": dev, "mounted": mounted, "path": path,
            "apps": APP_ROOT, "app_count": len(desktop_apps(APP_ROOT))}


def parse_desktop(fp):
    name = exec_ = icon_name = comment = ""
    nodisplay = False
    wine_app = False
    ohos_app = False
    ind = False
    try:
        with open(fp, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.rstrip("\n")
                if line.startswith("["):
                    ind = line.strip() == "[Desktop Entry]"
                    continue
                if not ind or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                if k == "Name": name = v
                elif k == "Exec": exec_ = v
                elif k == "Icon": icon_name = v
                elif k == "Comment": comment = v
                elif k == "NoDisplay": nodisplay = v.strip().lower() == "true"
                elif k == "X-PloxOS-Wine" and v.strip().lower() == "true": wine_app = True
                elif k == "X-PloxOS-Ohos" and v.strip().lower() == "true": ohos_app = True
    except Exception:
        return None
    if not name or not exec_ or nodisplay:
        return None
    if "/wine-apps/" in fp.replace("\\", "/"):
        wine_app = True
    if "/ohos/apps/" in fp.replace("\\", "/"):
        ohos_app = True
    return {"id": os.path.basename(fp)[:-8], "name": name, "exec": exec_,
            "icon": icon_name, "desc": comment or "", "path": fp,
            "wine": wine_app, "ohos": ohos_app}


_APPS_CACHE = {}
_APPS_TTL = 8.0


def desktop_apps(root, limit=200):
    """带 8 秒缓存的桌面入口扫描：避免每次 /api/apps 都走一遍文件系统。"""
    key = (root, limit)
    now = time.time()
    hit = _APPS_CACHE.get(key)
    if hit and now - hit[0] < _APPS_TTL:
        return hit[1]
    out = _desktop_apps_uncached(root, limit)
    _APPS_CACHE[key] = (now, out)
    return out


def _desktop_apps_uncached(root, limit=200):
    out = []
    if not os.path.isdir(root):
        return out
    for dirpath, _dirs, files in os.walk(root):
        for fn in sorted(files):
            if not fn.endswith(".desktop"):
                continue
            info = parse_desktop(os.path.join(dirpath, fn))
            if info:
                out.append(info)
                if len(out) >= limit:
                    return out
    return out


_PLACE_LOCK = threading.Lock()
_PLACE_SEQ = [0]


def _wm_env():
    env = dict(os.environ)
    env.setdefault("DISPLAY", ":0")
    return env


def _screen_size(env):
    try:
        out = subprocess.run(["wmctrl", "-d"], capture_output=True, text=True,
                             timeout=5, env=env).stdout
        m = re.search(r"DG: (\d+)x(\d+)", out)
        if m:
            return int(m.group(1)), int(m.group(2))
    except Exception:
        pass
    return 1920, 1080


def _geom_of(wid, env):
    try:
        out = subprocess.run(["wmctrl", "-lG"], capture_output=True, text=True,
                             timeout=5, env=env).stdout
        for line in out.splitlines():
            p = line.split(None, 7)
            if len(p) >= 7 and p[0] == wid:
                return int(p[2]), int(p[3]), int(p[4]), int(p[5])
    except Exception:
        pass
    return None


def _place_id(wid, x, y, w, h, env, tries=5):
    """先取消最大化/全屏，再连续校正尺寸，直到窗口几何接近目标。"""
    for _ in range(tries):
        subprocess.run(["wmctrl", "-i", "-r", wid, "-b",
                        "remove,maximized_vert,maximized_horz,fullscreen"],
                       capture_output=True, timeout=5, env=env)
        subprocess.run(["wmctrl", "-i", "-r", wid, "-e",
                        "0,%d,%d,%d,%d" % (x, y, w, h)],
                       capture_output=True, timeout=5, env=env)
        time.sleep(1.0)
        g = _geom_of(wid, env)
        if g and abs(g[2] - w) <= 48 and abs(g[3] - h) <= 48:
            return True
    return False


def _place_new_window(before_ids):
    env = _wm_env()
    W, H = _screen_size(env)
    with _PLACE_LOCK:
        idx = _PLACE_SEQ[0]
        _PLACE_SEQ[0] = (idx + 1) % 6
    w = min(840, int(W * 0.47))
    h = min(580, int(H * 0.55))
    x = 80 + idx * 40
    y = 64 + idx * 36
    x = max(24, min(x, W - w - 40))
    y = max(20, min(y, H - h - 60))   # 底部给任务栏留出空间

    deadline = time.time() + 25
    target = None
    while time.time() < deadline and not target:
        time.sleep(0.5)
        try:
            out = subprocess.run(["wmctrl", "-l"], capture_output=True, text=True,
                                 timeout=5, env=env).stdout
        except Exception:
            continue
        for line in out.splitlines():
            parts = line.split(None, 3)
            if len(parts) >= 4 and parts[0] not in before_ids:
                target = parts[0]
                break
    if not target:
        return
    _place_id(target, x, y, w, h, env)
    subprocess.run(["wmctrl", "-i", "-a", target], capture_output=True, timeout=5, env=env)


def tile_windows():
    """把所有普通窗口按网格平铺；任务栏/桌面壳是 DOCK 或 keep_below 窗口，绝不参与。"""
    env = _wm_env()
    W, H = _screen_size(env)
    try:
        out = subprocess.run(["wmctrl", "-lx"], capture_output=True, text=True,
                             timeout=5, env=env).stdout
    except Exception as e:
        return {"ok": False, "error": str(e)}
    wins = []
    for line in out.splitlines():
        p = line.split(None, 8)
        if len(p) < 8:
            continue
        wid = p[0]
        cls = p[6].lower()
        title = (p[8] if len(p) > 8 else "").lower()
        key = cls + " " + title
        if any(k in key for k in ("nova-shell", "nova-taskbar", "nova-dock",
                                  "nova-session", "任务栏", "novaos 桌面")):
            continue
        if title in ("novaos", "桌面", "desktop"):
            continue
        # 双保险：DOCK 类型或 keep_below 的窗口（任务栏/桌面壳）一律不动
        try:
            xp = subprocess.run(["xprop", "-id", wid, "_NET_WM_WINDOW_TYPE", "_NET_WM_STATE"],
                                capture_output=True, text=True, timeout=2, env=env).stdout
            if "_NET_WM_WINDOW_TYPE_DOCK" in xp or "_NET_WM_STATE_BELOW" in xp:
                continue
            # v4.31：最小化窗口不进入自动铺屏队列，避免布局出现空洞/错位
            if "_NET_WM_STATE_HIDDEN" in xp:
                continue
        except Exception:
            pass
        wins.append(wid)
    n = len(wins)
    if not n:
        return {"ok": True, "count": 0}
    cols = n if n <= 3 else (2 if n <= 4 else 3)
    rows = (n + cols - 1) // cols
    pad, gap, top = 28, 16, 58
    bottom = 52 + 10              # 任务栏占位，平铺不得侵入
    avail_h = max(120, H - top - bottom)
    avail_w = max(160, W - pad * 2)
    # v4.31：按当前工作区动态铺满，不再固定 920×600 导致大屏留白/小屏溢出
    w = (avail_w - gap * (cols - 1)) // cols
    h = (avail_h - gap * (rows - 1)) // rows
    gap_x = gap
    total_w = cols * w + gap_x * (cols - 1)
    x0 = max(pad, (W - total_w) // 2)
    for i, wid in enumerate(wins):
        r, c = divmod(i, cols)
        _place_id(wid, x0 + c * (w + gap_x), top + r * (h + gap), w, h, env, tries=2)
    return {"ok": True, "count": n}


def launch_exec(cmd, app_id=""):
    """尽快拉起应用；v4.28 支持按应用沙箱权限包装（如禁止联网）。"""
    cmd = (cmd or "").strip()
    if not cmd:
        return {"ok": False, "error": "empty"}
    cmd = re.sub(r"%[fFuUdDnNickvm]", "", cmd).strip()
    if app_id and plox_extras is not None:
        try:
            cmd = plox_extras.sandbox_wrap_command(cmd, app_id)
        except Exception:
            pass
    env = dict(os.environ)
    env.setdefault("DISPLAY", ":0")
    try:
        subprocess.Popen(cmd, shell=True, start_new_session=True, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ---------------- app market ----------------
# 精选目录：只收录在 Debian 12 / bookworm 里真实存在的包，名称与源保持一致。
MARKET_CATALOG = [
    {"pkg": "firefox-esr", "name": "Firefox ESR", "cat": "网络", "icon": "globe", "cls": "g-browser",
     "desc": "完整功能的 Firefox ESR，按需安装；系统已内置 ploxOS 浏览器（Vega）与 NetSurf 轻量内核。", "size": "约 80 MB"},
    {"pkg": "thunderbird", "name": "Thunderbird", "cat": "网络", "icon": "mail", "cls": "g-mail",
     "desc": "完整的桌面邮件与日历客户端（比 Claws 更重）。", "size": "约 60 MB"},
    {"pkg": "filezilla", "name": "FileZilla", "cat": "网络", "icon": "cloud", "cls": "g-browser",
     "desc": "FTP / SFTP 文件传输客户端。", "size": "约 15 MB"},
    {"pkg": "remmina", "name": "Remmina", "cat": "网络", "icon": "grid", "cls": "g-apps",
     "desc": "远程桌面客户端，支持 RDP / VNC / SSH。", "size": "约 12 MB"},
    {"pkg": "transmission-gtk", "name": "Transmission", "cat": "网络", "icon": "up", "cls": "g-install",
     "desc": "轻量 BT 下载器，界面简洁。", "size": "约 6 MB"},

    {"pkg": "chromium", "name": "Chromium 浏览器", "cat": "网络", "icon": "globe", "cls": "g-browser",
     "desc": "开源 Chromium 桌面浏览器，兼容 Chrome 扩展。", "size": "约 95 MB"},
    {"pkg": "telegram-desktop", "name": "Telegram Desktop", "cat": "网络", "icon": "mail", "cls": "g-mail",
     "desc": "轻量跨平台即时通讯客户端，支持云同步与大文件。", "size": "约 45 MB"},
    {"pkg": "keepassxc", "name": "KeePassXC", "cat": "网络", "icon": "lock", "cls": "g-vault",
     "desc": "离线密码管理器，本地加密保存账号与密钥。", "size": "约 12 MB"},
    {"pkg": "qbittorrent", "name": "qBittorrent", "cat": "网络", "icon": "up", "cls": "g-install",
     "desc": "功能完整的 BT / 磁力下载客户端，支持 RSS 与限速。", "size": "约 10 MB"},
    {"pkg": "wireshark", "name": "Wireshark", "cat": "网络", "icon": "globe", "cls": "g-net",
     "desc": "图形化网络抓包与协议分析工具，调试网络必备。", "size": "约 30 MB"},

    {"pkg": "libreoffice-writer", "name": "LibreOffice 文字", "cat": "办公", "icon": "doc", "cls": "g-doc",
     "desc": "完整文字处理，兼容 docx / odt。", "size": "约 120 MB"},
    {"pkg": "libreoffice-calc", "name": "LibreOffice 表格", "cat": "办公", "icon": "sheet", "cls": "g-sheet",
     "desc": "电子表格，兼容 xlsx / ods。", "size": "约 30 MB"},
    {"pkg": "libreoffice-impress", "name": "LibreOffice 演示", "cat": "办公", "icon": "pdf", "cls": "g-pdf",
     "desc": "幻灯片制作，兼容 pptx / odp。", "size": "约 25 MB"},
    {"pkg": "okular", "name": "Okular", "cat": "办公", "icon": "pdf", "cls": "g-pdf",
     "desc": "KDE PDF 阅读器，支持批注与表单。", "size": "约 20 MB"},
    {"pkg": "calibre", "name": "Calibre", "cat": "办公", "icon": "note", "cls": "g-editor",
     "desc": "电子书管理与格式转换。", "size": "约 90 MB"},

    {"pkg": "libreoffice-draw", "name": "LibreOffice 绘图", "cat": "办公", "icon": "edit", "cls": "g-editor",
     "desc": "矢量图形、流程图与示意图绘制，兼容 odg / svg。", "size": "约 20 MB"},
    {"pkg": "libreoffice-math", "name": "LibreOffice 公式", "cat": "办公", "icon": "calc", "cls": "g-calc",
     "desc": "可视化数学公式编辑器，可插入 Writer / Impress。", "size": "约 15 MB"},
    {"pkg": "evolution", "name": "Evolution 邮件", "cat": "办公", "icon": "mail", "cls": "g-mail",
     "desc": "GNOME 邮件、日历、任务与联系人一体化客户端。", "size": "约 35 MB"},
    {"pkg": "gnumeric", "name": "Gnumeric 表格", "cat": "办公", "icon": "sheet", "cls": "g-sheet",
     "desc": "轻量精准的电子表格，兼容 xlsx / ods / csv。", "size": "约 12 MB"},
    {"pkg": "texstudio", "name": "TeXstudio", "cat": "办公", "icon": "doc", "cls": "g-doc",
     "desc": "LaTeX 论文写作与排版 IDE，带实时预览。", "size": "约 40 MB"},

    {"pkg": "gimp", "name": "GIMP", "cat": "图形", "icon": "image", "cls": "g-image",
     "desc": "位图编辑与修图，替代 Photoshop 的自由软件。", "size": "约 120 MB"},
    {"pkg": "inkscape", "name": "Inkscape", "cat": "图形", "icon": "edit", "cls": "g-editor",
     "desc": "矢量绘图，编辑 SVG。", "size": "约 70 MB"},
    {"pkg": "krita", "name": "Krita", "cat": "图形", "icon": "image", "cls": "g-image",
     "desc": "数字绘画与插画工具。", "size": "约 150 MB"},
    {"pkg": "imagemagick", "name": "ImageMagick", "cat": "图形", "icon": "image", "cls": "g-image",
     "desc": "命令行图像处理套件（convert / magick）。", "size": "约 8 MB"},
    {"pkg": "simple-scan", "name": "Simple Scan", "cat": "图形", "icon": "pdf", "cls": "g-pdf",
     "desc": "扫描仪前端，输出 PDF 或图片。", "size": "约 5 MB"},

    {"pkg": "blender", "name": "Blender", "cat": "图形", "icon": "video", "cls": "g-video",
     "desc": "开源 3D 建模、动画、渲染与视频合成套件。", "size": "约 210 MB"},
    {"pkg": "darktable", "name": "darktable", "cat": "图形", "icon": "image", "cls": "g-image",
     "desc": "RAW 照片管理与非破坏性后期处理软件。", "size": "约 65 MB"},
    {"pkg": "rawtherapee", "name": "RawTherapee", "cat": "图形", "icon": "image", "cls": "g-image",
     "desc": "专业 RAW 显影与高动态范围照片处理。", "size": "约 55 MB"},
    {"pkg": "shotwell", "name": "Shotwell 照片", "cat": "图形", "icon": "image", "cls": "g-image",
     "desc": "轻量照片管理、浏览、简单修图与导入相机。", "size": "约 14 MB"},
    {"pkg": "digikam", "name": "digiKam", "cat": "图形", "icon": "image", "cls": "g-image",
     "desc": "大型照片库管理，支持标签、人脸与批量处理。", "size": "约 85 MB"},
    {"pkg": "gwenview", "name": "Gwenview", "cat": "图形", "icon": "image", "cls": "g-image",
     "desc": "KDE 图片查看器，支持大图、缩放与幻灯片。", "size": "约 15 MB"},
    {"pkg": "kolourpaint", "name": "KolourPaint", "cat": "图形", "icon": "edit", "cls": "g-editor",
     "desc": "类似画图板的轻量位图绘图工具。", "size": "约 8 MB"},
    {"pkg": "xournalpp", "name": "Xournal++", "cat": "图形", "icon": "edit", "cls": "g-editor",
     "desc": "手写笔记、PDF 批注与手绘板压感绘图。", "size": "约 16 MB"},
    {"pkg": "freecad", "name": "FreeCAD", "cat": "图形", "icon": "grid", "cls": "g-apps",
     "desc": "参数化 3D CAD 建模，适合机械与结构设计。", "size": "约 180 MB"},

    {"pkg": "vlc", "name": "VLC", "cat": "影音", "icon": "video", "cls": "g-video",
     "desc": "几乎什么格式都能播的多媒体播放器。", "size": "约 50 MB"},
    {"pkg": "mpv", "name": "mpv", "cat": "影音", "icon": "video", "cls": "g-video",
     "desc": "轻量高效播放器，硬件解码友好。", "size": "约 8 MB"},
    {"pkg": "audacity", "name": "Audacity", "cat": "影音", "icon": "music", "cls": "g-music",
     "desc": "多轨录音与音频编辑。", "size": "约 25 MB"},
    {"pkg": "obs-studio", "name": "OBS Studio", "cat": "影音", "icon": "video", "cls": "g-video",
     "desc": "录屏与直播推流工作台。", "size": "约 60 MB"},
    {"pkg": "rhythmbox", "name": "Rhythmbox", "cat": "影音", "icon": "music", "cls": "g-music",
     "desc": "音乐库管理与播放。", "size": "约 12 MB"},

    {"pkg": "kdenlive", "name": "Kdenlive", "cat": "影音", "icon": "video", "cls": "g-video",
     "desc": "专业开源视频剪辑，多轨时间线与丰富特效。", "size": "约 90 MB"},
    {"pkg": "handbrake", "name": "HandBrake", "cat": "影音", "icon": "video", "cls": "g-video",
     "desc": "视频转码与压缩工具，支持批量与硬件编码。", "size": "约 25 MB"},
    {"pkg": "cheese", "name": "Cheese 相机", "cat": "影音", "icon": "camera", "cls": "g-image",
     "desc": "摄像头预览、拍照与录像，带趣味滤镜。", "size": "约 6 MB"},
    {"pkg": "pavucontrol", "name": "PulseAudio 音量", "cat": "影音", "icon": "volume", "cls": "g-music",
     "desc": "按应用精细调节输出设备、音量与音频流。", "size": "约 2 MB"},
    {"pkg": "strawberry", "name": "Strawberry", "cat": "影音", "icon": "music", "cls": "g-music",
     "desc": "音频播放与音乐库管理，支持无损与均衡器。", "size": "约 18 MB"},
    {"pkg": "smplayer", "name": "SMPlayer", "cat": "影音", "icon": "video", "cls": "g-video",
     "desc": "支持字幕、倍速与记忆播放位置的播放器。", "size": "约 12 MB"},
    {"pkg": "celluloid", "name": "Celluloid", "cat": "影音", "icon": "video", "cls": "g-video",
     "desc": "MPV 图形前端，简洁现代，支持硬件解码。", "size": "约 8 MB"},

    {"pkg": "geany", "name": "Geany", "cat": "开发", "icon": "edit", "cls": "g-editor",
     "desc": "轻量 IDE，语法高亮与编译执行。", "size": "约 12 MB"},
    {"pkg": "git", "name": "Git", "cat": "开发", "icon": "terminal", "cls": "g-term",
     "desc": "版本控制工具。", "size": "约 20 MB"},
    {"pkg": "python3-pip", "name": "pip", "cat": "开发", "icon": "terminal", "cls": "g-term",
     "desc": "Python 包管理器。", "size": "约 5 MB"},
    {"pkg": "meld", "name": "Meld", "cat": "开发", "icon": "grid", "cls": "g-apps",
     "desc": "图形化文件与目录差异比较。", "size": "约 6 MB"},
    {"pkg": "sqlitebrowser", "name": "DB Browser", "cat": "开发", "icon": "sheet", "cls": "g-sheet",
     "desc": "SQLite 数据库可视化编辑。", "size": "约 10 MB"},

    {"pkg": "neovim", "name": "Neovim", "cat": "开发", "icon": "terminal", "cls": "g-term",
     "desc": "现代 Vim 分支，异步插件与 Lua 配置。", "size": "约 12 MB"},
    {"pkg": "emacs", "name": "GNU Emacs", "cat": "开发", "icon": "edit", "cls": "g-editor",
     "desc": "可扩展文本编辑器与工作环境。", "size": "约 45 MB"},
    {"pkg": "bluefish", "name": "Bluefish", "cat": "开发", "icon": "edit", "cls": "g-editor",
     "desc": "轻量网页与代码编辑器，支持 HTML / CSS / PHP。", "size": "约 6 MB"},
    {"pkg": "codeblocks", "name": "Code::Blocks", "cat": "开发", "icon": "edit", "cls": "g-editor",
     "desc": "C / C++ 集成开发环境，轻量且支持调试。", "size": "约 25 MB"},
    {"pkg": "tilix", "name": "Tilix 终端", "cat": "开发", "icon": "terminal", "cls": "g-term",
     "desc": "支持分屏、标签与布局的现代终端模拟器。", "size": "约 6 MB"},
    {"pkg": "gitg", "name": "gitg", "cat": "开发", "icon": "grid", "cls": "g-apps",
     "desc": "图形化 Git 提交历史与分支浏览工具。", "size": "约 5 MB"},
    {"pkg": "httpie", "name": "HTTPie", "cat": "开发", "icon": "cloud", "cls": "g-net",
     "desc": "友好的命令行 HTTP / API 调试客户端。", "size": "约 2 MB"},
    {"pkg": "nodejs", "name": "Node.js", "cat": "开发", "icon": "terminal", "cls": "g-term",
     "desc": "JavaScript 服务端运行时与 npm 生态基础。", "size": "约 28 MB"},
    {"pkg": "kicad", "name": "KiCad", "cat": "开发", "icon": "cpu", "cls": "g-term",
     "desc": "开源电子设计自动化（EDA）与 PCB 绘制套件。", "size": "约 150 MB"},

    {"pkg": "htop", "name": "htop", "cat": "系统", "icon": "cpu", "cls": "g-settings",
     "desc": "交互式进程与资源查看器。", "size": "约 1 MB"},
    {"pkg": "gnome-disk-utility", "name": "磁盘工具", "cat": "系统", "icon": "disk", "cls": "g-install",
     "desc": "GNOME 磁盘与分区图形工具。", "size": "约 6 MB"},
    {"pkg": "gparted", "name": "GParted", "cat": "系统", "icon": "disk", "cls": "g-install",
     "desc": "图形化分区编辑器（与磁盘管理互补）。", "size": "约 10 MB"},
    {"pkg": "bleachbit", "name": "BleachBit", "cat": "系统", "icon": "trash", "cls": "g-settings",
     "desc": "系统清理与隐私擦除。", "size": "约 6 MB"},
    {"pkg": "synaptic", "name": "Synaptic", "cat": "系统", "icon": "apps", "cls": "g-apps",
     "desc": "经典图形包管理器，可看依赖树。", "size": "约 8 MB"},

    {"pkg": "timeshift", "name": "Timeshift 备份", "cat": "系统", "icon": "restart", "cls": "g-install",
     "desc": "系统快照与还原，误操作后可回滚。", "size": "约 10 MB"},
    {"pkg": "gnome-system-monitor", "name": "系统监视器", "cat": "系统", "icon": "cpu", "cls": "g-settings",
     "desc": "图形化查看 CPU、内存、进程与磁盘/网络曲线。", "size": "约 4 MB"},
    {"pkg": "baobab", "name": "磁盘占用分析", "cat": "系统", "icon": "disk", "cls": "g-install",
     "desc": "树状图/环形图分析目录空间占用。", "size": "约 3 MB"},
    {"pkg": "ncdu", "name": "ncdu", "cat": "系统", "icon": "disk", "cls": "g-install",
     "desc": "终端磁盘占用扫描与清理向导。", "size": "约 1 MB"},
    {"pkg": "iotop", "name": "iotop", "cat": "系统", "icon": "cpu", "cls": "g-settings",
     "desc": "实时查看各进程磁盘读写 IO。", "size": "约 1 MB"},
    {"pkg": "neofetch", "name": "Neofetch", "cat": "系统", "icon": "terminal", "cls": "g-term",
     "desc": "终端展示系统信息与 ASCII 标志。", "size": "约 1 MB"},
    {"pkg": "xfce4-terminal", "name": "Xfce 终端", "cat": "系统", "icon": "terminal", "cls": "g-term",
     "desc": "轻量经典终端，支持标签与下拉模式。", "size": "约 5 MB"},

    {"pkg": "gnome-mines", "name": "扫雷", "cat": "游戏", "icon": "grid", "cls": "g-apps",
     "desc": "GNOME 扫雷小游戏。", "size": "约 3 MB"},
    {"pkg": "gnome-sudoku", "name": "数独", "cat": "游戏", "icon": "grid", "cls": "g-calc",
     "desc": "GNOME 数独。", "size": "约 3 MB"},
    {"pkg": "aisleriot", "name": "纸牌", "cat": "游戏", "icon": "grid", "cls": "g-apps",
     "desc": "经典纸牌游戏合集。", "size": "约 4 MB"},

    {"pkg": "gnome-chess", "name": "国际象棋", "cat": "游戏", "icon": "grid", "cls": "g-apps",
     "desc": "GNOME 国际象棋，可与电脑对弈。", "size": "约 3 MB"},
    {"pkg": "gnome-mahjongg", "name": "麻将连连看", "cat": "游戏", "icon": "grid", "cls": "g-apps",
     "desc": "经典消除配对麻将牌小游戏。", "size": "约 3 MB"},
    {"pkg": "gnome-nibbles", "name": "贪吃蛇", "cat": "游戏", "icon": "grid", "cls": "g-apps",
     "desc": "经典贪吃蛇操控小游戏。", "size": "约 2 MB"},
    {"pkg": "quadrapassel", "name": "俄罗斯方块", "cat": "游戏", "icon": "grid", "cls": "g-calc",
     "desc": "GNOME 俄罗斯方块，支持键盘与手柄。", "size": "约 2 MB"},
    {"pkg": "swell-foop", "name": "彩色消除", "cat": "游戏", "icon": "grid", "cls": "g-calc",
     "desc": "轻松有趣的彩色方块消除游戏。", "size": "约 2 MB"},

    {"pkg": "stellarium", "name": "Stellarium 星空", "cat": "教育", "icon": "globe", "cls": "g-browser",
     "desc": "实时星空模拟，观察行星、星座与日食。", "size": "约 140 MB"},
    {"pkg": "kstars", "name": "KStars 天文馆", "cat": "教育", "icon": "globe", "cls": "g-browser",
     "desc": "KDE 天文模拟与望远镜控制，适合天文教学。", "size": "约 85 MB"},
    {"pkg": "gcompris-qt", "name": "GCompris 少儿学习", "cat": "教育", "icon": "grid", "cls": "g-browser",
     "desc": "面向儿童的综合互动学习套件。", "size": "约 60 MB"},
    {"pkg": "tuxpaint", "name": "Tux Paint 儿童画板", "cat": "教育", "icon": "edit", "cls": "g-editor",
     "desc": "适合孩子的趣味绘图工具与印章素材。", "size": "约 25 MB"},
    {"pkg": "tuxmath", "name": "TuxMath 算术", "cat": "教育", "icon": "calc", "cls": "g-calc",
     "desc": "以游戏方式练习四则运算与心算。", "size": "约 8 MB"},
    {"pkg": "tuxtype", "name": "TuxType 打字", "cat": "教育", "icon": "note", "cls": "g-editor",
     "desc": "趣味打字练习与指法训练。", "size": "约 10 MB"},
]

MARKET_CATS = ["全部", "办公", "网络", "图形", "影音", "开发", "系统", "游戏", "教育"]
MARKET_LOCK = threading.Lock()
MARKET_JOB = {"running": False, "ok": None, "pkg": "", "action": "", "stage": "", "pct": 0,
              "log": "", "start": 0.0, "done": 0, "total": 0}


def _market_log(line):
    MARKET_JOB["log"] = (MARKET_JOB["log"] + line + "\n")[-12000:]


def _dpkg_versions(pkgs):
    """一次 dpkg-query 批量取版本，避免每个包起一个进程。"""
    res = {}
    if not pkgs:
        return res
    code, out = sh(["dpkg-query", "-W", "-f=${Package}\t${Status}\t${Version}\n"] + list(pkgs), timeout=20)
    for line in (out or "").splitlines():
        parts = line.split("\t")
        if len(parts) >= 3 and "installed" in parts[1]:
            res[parts[0]] = parts[2]
    return res


def market_list(q="", cat="全部"):
    q = (q or "").strip().lower()
    vers = _dpkg_versions([x["pkg"] for x in MARKET_CATALOG])
    items = []
    for it in MARKET_CATALOG:
        if cat and cat not in ("全部", "all") and it["cat"] != cat:
            continue
        if q and q not in it["name"].lower() and q not in it["pkg"] and q not in it["desc"].lower():
            continue
        row = dict(it)
        row["installed"] = bool(vers.get(it["pkg"]))
        row["version"] = vers.get(it["pkg"], "")
        items.append(row)
    du = shutil.disk_usage("/")
    return {"ok": True, "items": items, "cats": MARKET_CATS, "cat": cat or "全部", "q": q,
            "total": len(MARKET_CATALOG),
            "installed": sum(1 for x in MARKET_CATALOG if vers.get(x["pkg"])),
            "free": du.free, "total_bytes": du.total,
            "job": _market_job_view()}


def _market_job_view():
    return {k: MARKET_JOB.get(k) for k in
            ("running", "ok", "pkg", "action", "stage", "pct", "done", "total", "log")}


def market_job_state():
    return {"ok": True, "job": _market_job_view()}


def _apt_lists_ready():
    d = "/var/lib/apt/lists"
    try:
        for f in os.listdir(d):
            if "Packages" in f and not f.endswith(".lock"):
                return True
    except OSError:
        pass
    return False


def _market_run(cmd, stage="", total_hint=0):
    """执行一条 apt 命令并把输出实时写进 MARKET_JOB。返回 (ok, text)。"""
    env = dict(os.environ)
    env["DEBIAN_FRONTEND"] = "noninteractive"
    env["LANG"] = "C.UTF-8"
    _market_log("$ " + " ".join(cmd))
    text = []
    total = total_hint
    done = 0
    counting = False
    gets = [0]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, bufsize=1, env=env)
        for raw in proc.stdout:
            line = raw.rstrip("\n")
            text.append(line)
            if counting:
                if line.strip() and (line.startswith(" ") or line.startswith("\t")):
                    total += len(line.split())
                    MARKET_JOB.update(total=total)
                    _market_log(line)
                    continue
                counting = False
            if not line.strip():
                continue
            _market_log(line)
            if ("The following NEW packages will be installed" in line
                    or "The following packages will be REMOVED" in line
                    or "The following packages will be upgraded" in line):
                counting = True
                total = 0
                MARKET_JOB.update(stage="解析依赖", total=0)
            elif line.startswith("Need to get"):
                MARKET_JOB.update(stage="下载软件包", pct=max(10, MARKET_JOB["pct"]))
            elif line.startswith("Unpacking "):
                done += 1
                pct = 16 + int(68 * done / max(1, total or done))
                MARKET_JOB.update(stage="解包 %d/%d" % (done, total or done), pct=min(84, pct), done=done)
            elif line.startswith("Setting up "):
                MARKET_JOB.update(stage="配置 " + line[11:][:40], pct=max(88, MARKET_JOB["pct"]))
            elif line.startswith("Processing triggers"):
                MARKET_JOB.update(stage="收尾", pct=96)
            elif line.startswith("Get:"):
                if "索引" in (MARKET_JOB.get("stage") or ""):
                    gets[0] += 1
                    MARKET_JOB.update(pct=min(34, 5 + gets[0] * 2))
                else:
                    MARKET_JOB.update(pct=max(12, MARKET_JOB["pct"]))
            elif line.startswith("Fetched "):
                MARKET_JOB.update(pct=max(12, MARKET_JOB["pct"]))
        proc.wait(timeout=120)
        return proc.returncode == 0, "\n".join(text)
    except Exception as e:
        _market_log("错误：%s" % e)
        return False, str(e)


def _market_worker(pkg, action):
    MARKET_JOB.update(stage="准备", pct=2)
    ok = False
    if action == "index":
        MARKET_JOB.update(stage="更新软件索引", pct=5)
        ok, _ = _market_run(["sudo", "-n", "apt-get", "update"], "更新软件索引")
        MARKET_JOB.update(pct=100 if ok else MARKET_JOB["pct"])
    elif action == "remove":
        MARKET_JOB.update(stage="卸载 " + pkg, pct=6)
        ok, _ = _market_run(["sudo", "-n", "apt-get", "remove", "-y", pkg])
    else:
        if not _apt_lists_ready():
            MARKET_JOB.update(stage="首次安装，先更新软件索引", pct=4)
            up_ok, _ = _market_run(["sudo", "-n", "apt-get", "update"])
            if not up_ok:
                _market_log("索引更新失败，尝试直接安装…")
        MARKET_JOB.update(stage="准备安装 " + pkg, pct=8)
        ok, out = _market_run(["sudo", "-n", "apt-get", "install", "-y",
                               "--no-install-recommends", pkg])
        if not ok and ("无法定位软件包" in out or "Unable to locate package" in out):
            _market_log("软件索引过期，更新后重试一次…")
            MARKET_JOB.update(stage="更新索引后重试", pct=6)
            _market_run(["sudo", "-n", "apt-get", "update"])
            MARKET_JOB.update(stage="重新安装 " + pkg, pct=10)
            ok, _ = _market_run(["sudo", "-n", "apt-get", "install", "-y",
                                 "--no-install-recommends", pkg])
    # 应用市场通过 apt 安装后会在 /usr/share/applications 写入 desktop 入口，
    # 必须清掉桌面入口缓存，应用中心才能立即看到新安装的应用。
    try:
        _APPS_CACHE.clear()
    except Exception:
        pass
    MARKET_JOB.update(running=False, ok=ok, pct=100 if ok else MARKET_JOB["pct"],
                      stage=("完成" if ok else "失败"))
    _market_log("完成。" if ok else "失败，请查看上面的输出。")


def market_start(pkg, action="install"):
    action = action or "install"
    if action not in ("install", "remove", "index"):
        return {"ok": False, "error": "不支持的操作"}
    if action != "index":
        pkg = (pkg or "").strip()
        if not re.fullmatch(r"[a-z0-9][a-z0-9+._-]{1,60}", pkg):
            return {"ok": False, "error": "包名不合法"}
        known = {x["pkg"] for x in MARKET_CATALOG}
        if pkg not in known:
            return {"ok": False, "error": "该软件不在应用市场目录中"}
    with MARKET_LOCK:
        if MARKET_JOB["running"]:
            return {"ok": False, "error": "已有安装任务在运行，请等它结束"}
        MARKET_JOB.update(running=True, ok=None, pkg=pkg, action=action, stage="启动", pct=1,
                          log="", start=time.time(), done=0, total=0)
        t = threading.Thread(target=_market_worker, args=(pkg, action), daemon=True)
        t.start()
    return {"ok": True, "started": True, "pkg": pkg, "action": action}


def pkg_search(q):
    q = (q or "").strip()
    if not q:
        return {"ok": True, "items": []}
    code, out = sh(["apt-cache", "search", "--names-only", q], timeout=25)
    items = []
    for line in out.splitlines():
        if " - " not in line:
            continue
        name, desc = line.split(" - ", 1)
        items.append({"name": name.strip(), "desc": desc.strip()[:110]})
        if len(items) >= 25:
            break
    has_index = os.path.isdir("/var/lib/apt/lists") and any(
        f.endswith("Packages") or "Packages" in f for f in os.listdir("/var/lib/apt/lists"))
    return {"ok": True, "items": items, "index": has_index}


def pkg_update():
    code, out = sh(["sudo", "-n", "apt-get", "update", "-qq"], timeout=300)
    return {"ok": code == 0, "log": out[-1500:]}


def pkg_install(name):
    name = (name or "").strip()
    if not re.fullmatch(r"[a-z0-9][a-z0-9+._-]{1,60}", name):
        return {"ok": False, "error": "包名不合法"}
    work = "/tmp/nova-pkg"
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work, exist_ok=True)
    code, out = sh(["apt-get", "download", name], timeout=300, cwd=work)
    debs = [f for f in os.listdir(work) if f.endswith(".deb")]
    if not debs:
        return {"ok": False, "error": "下载失败（可能没有网络或未更新索引）", "log": out[-800:]}
    target = os.path.join(APP_ROOT, name)
    sh(["sudo", "-n", "mkdir", "-p", target])
    shutil.copy(os.path.join(work, debs[0]), os.path.join(work, "pkg.deb"))
    code, out2 = sh(["sudo", "-n", "dpkg-deb", "-x", os.path.join(work, "pkg.deb"), target], timeout=180)
    if code != 0:
        return {"ok": False, "error": "解包失败", "log": out2[-800:]}
    added = _rewrite_desktops(target)
    return {"ok": True, "pkg": name, "apps": added, "root": target,
            "log": "已解包到 " + target}


def pkg_install_deb(path):
    """安装本地 .deb 到 /opt/nova-apps（离线可用）"""
    path = (path or "").strip()
    if not path or not os.path.isfile(path):
        return {"ok": False, "error": "文件不存在：%s" % path}
    code, out = sh(["dpkg-deb", "-f", path, "Package"], timeout=30)
    name = out.strip().splitlines()[0] if code == 0 and out.strip() else ""
    if not re.fullmatch(r"[a-z0-9][a-z0-9+._-]{1,60}", name or ""):
        return {"ok": False, "error": "不是有效的 deb 包"}
    target = os.path.join(APP_ROOT, name)
    sh(["sudo", "-n", "rm", "-rf", target])
    sh(["sudo", "-n", "mkdir", "-p", target])
    code, out2 = sh(["sudo", "-n", "dpkg-deb", "-x", path, target], timeout=180)
    if code != 0:
        return {"ok": False, "error": "解包失败", "log": out2[-800:]}
    sh(["sudo", "-n", "chmod", "-R", "a+rX", target])
    added = _rewrite_desktops(target)
    return {"ok": True, "pkg": name, "apps": added, "root": target,
            "log": "已从本地 deb 安装到 " + target}


def _rewrite_desktops(target):
    lib = os.path.join(target, "usr/lib/x86_64-linux-gnu")
    added = []
    for dirpath, _d, files in os.walk(target):
        for fn in files:
            if not fn.endswith(".desktop"):
                continue
            fp = os.path.join(dirpath, fn)
            info = parse_desktop(fp)
            if not info:
                continue
            exe = re.sub(r"%[fFuUdDnNickvm]", "", info["exec"].split()[0] if info["exec"].split() else "")
            if True:
                real = target + exe if exe.startswith("/") else os.path.join(target, "usr/bin", os.path.basename(exe))
                if os.path.exists(real):
                    slug = os.path.basename(fp)[:-8]
                    wrap = os.path.join(target, ".nova-run-%s.sh" % slug)
                    try:
                        wtext = ('#!/bin/sh\nexport LD_LIBRARY_PATH="%s:%s/usr/lib:${LD_LIBRARY_PATH}"\nexec "%s" "$@"\n'
                                 % (lib, target, real))
                        if os.access(os.path.dirname(wrap), os.W_OK):
                            open(wrap, "w").write(wtext)
                            os.chmod(wrap, 0o755)
                        else:
                            sh(["sudo", "-n", "sh", "-c", 'cat > "$1" && chmod 755 "$1"', "-", wrap], input_text=wtext)
                        txt = open(fp, encoding="utf-8", errors="ignore").read()
                        args = " ".join(info["exec"].split()[1:])
                        txt = re.sub(r"^Exec=.*$", "Exec=%s %s" % (wrap, args), txt, count=1, flags=re.M)
                        if os.access(fp, os.W_OK):
                            open(fp, "w", encoding="utf-8").write(txt)
                        else:
                            sh(["sudo", "-n", "sh", "-c", 'cat > "$1"', "-", fp], input_text=txt)
                    except Exception:
                        pass
            added.append(info["name"])
    return added


# ---------------- compatibility layer ----------------
WINE_JOB = {"running": False, "ok": None, "start": 0.0, "log": ""}
WINE_LOG = "/tmp/nova-wine-install.log"
WINE_RUN_LOG = "/tmp/nova-wine-run.log"
WINE_APPS_DIR = os.path.join(APP_ROOT, "wine-apps")
WINE_DLLOVERRIDES = "mscoree,mshtml=;winemenubuilder.exe=d"


def _wine_version(pw):
    try:
        code, out = sh([pw, "--version"], timeout=10)
        line = (out or "").strip().splitlines()
        if code == 0 and line:
            return True, line[-1]
    except Exception:
        pass
    return False, ""


def _compat_wine_bin():
    """返回当前实际可用的 Wine 启动器：优先持久化 /opt/nova-apps/wine，其次镜像内置 /opt/wine-staging。"""
    pw = os.path.join(APP_ROOT, "wine", "usr", "bin", "wine")
    if os.path.exists(pw):
        return pw
    return shutil.which("wine64") or shutil.which("wine") or ""


def _compat_wine_env():
    """让 Wine / winetricks 在镜像内置 Wine 与持久化 Wine 两种布局下都能找到同一套库。"""
    env = dict(os.environ)
    wb = _compat_wine_bin()
    if wb:
        real = os.path.realpath(wb)
        for d in (os.path.dirname(wb), os.path.dirname(real), "/opt/wine-staging/bin"):
            if os.path.isdir(d) and d not in env.get("PATH", "").split(":"):
                env["PATH"] = d + ":" + env.get("PATH", "")
    env.setdefault("DISPLAY", ":0")
    env["WINEDEBUG"] = env.get("WINEDEBUG") or "-all"
    # v4.39：默认禁用 Wine 自带的 mono/gecko 弹窗与 winemenubuilder 桌面污染，避免首次启动卡在安装提示。
    env.setdefault("WINEDLLOVERRIDES", WINE_DLLOVERRIDES)
    return env


def _wine_run_log_tail(lines=12):
    try:
        with open(WINE_RUN_LOG, "r", encoding="utf-8", errors="ignore") as f:
            data = f.read()[-3000:]
        return "\n".join(data.strip().splitlines()[-lines:])
    except Exception:
        return ""


def _wine_prefix_ready(path):
    return os.path.isfile(os.path.join(path, "system.reg"))


_WINE_INIT_GUARD = threading.Lock()
_WINE_INIT_LOCKS = {}


def _wine_init_lock(path):
    with _WINE_INIT_GUARD:
        return _WINE_INIT_LOCKS.setdefault(path, threading.Lock())


def _wine_kill_group(proc):
    try:
        pgid = os.getpgid(proc.pid)
        os.killpg(pgid, signal.SIGTERM)
        try:
            proc.wait(timeout=1.0)
        except Exception:
            pass
        os.killpg(pgid, signal.SIGKILL)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def _wine_prefix_init(path, timeout=120):
    """初始化或补全 Wine 前缀；返回 (ready, log)。v4.39：不经过管道，超时按进程组清理，避免子进程占用管道把请求挂死。"""
    if not _compat_ensure_dir(path):
        return False, "无法创建 Wine 前缀目录：" + path
    if _wine_prefix_ready(path):
        return True, "Wine 前缀已就绪"
    lock = _wine_init_lock(os.path.abspath(path))
    if not lock.acquire(timeout=2):
        return _wine_prefix_ready(path), "Wine 前缀正在由另一个任务初始化，请稍候"
    try:
        if _wine_prefix_ready(path):
            return True, "Wine 前缀已就绪"
        env = _compat_wine_env()
        env["WINEPREFIX"] = path
        env.pop("WINEARCH", None)
        wb = shutil.which("wineboot") or "/usr/bin/wineboot"
        fd, log_path = tempfile.mkstemp(prefix="plox-wine-init-", suffix=".log")
        out = ""
        timed_out = False
        try:
            with os.fdopen(fd, "wb") as lf:
                proc = subprocess.Popen([wb, "-u"], env=env, stdin=subprocess.DEVNULL, stdout=lf,
                                        stderr=subprocess.STDOUT, start_new_session=True, close_fds=True)
                try:
                    proc.wait(timeout=max(5, int(timeout)))
                except subprocess.TimeoutExpired:
                    timed_out = True
                    _wine_kill_group(proc)
            try:
                with open(log_path, "rb") as rf:
                    out = rf.read()[-1800:].decode("utf-8", "ignore")
            except Exception:
                out = ""
            if timed_out:
                out = ("wineboot 超时（%ss），已清理本次初始化进程组\n" % timeout + out[-800:]).strip()
        except Exception as e:
            out = "wineboot 启动失败：" + str(e)[:200]
        finally:
            try:
                os.unlink(log_path)
            except Exception:
                pass
        for _ in range(8):
            if _wine_prefix_ready(path):
                break
            time.sleep(0.25)
        return _wine_prefix_ready(path), out
    finally:
        try:
            lock.release()
        except Exception:
            pass


def compat_prefix_init(name="default"):
    pname = _compat_prefix_safe(name or "default")
    if not pname:
        return {"ok": False, "error": "前缀名称无效"}
    path = _compat_prefix_path(pname)
    ready, log = _wine_prefix_init(path, timeout=180)
    return {"ok": bool(ready), "name": pname, "path": path, "initialized": bool(ready),
            "log": (log or "")[-1800:], "prefixes": compat_prefix_list()}


def compat_status():
    apps = []
    if os.path.isdir(APP_ROOT):
        apps = sorted(x for x in os.listdir(APP_ROOT)
                      if not x.startswith(".") and x not in ("wine", "wine-prefix", "wine-apps",
                                                             "prefixes", "prefix-backups", "wine-libs"))
    pw = _compat_wine_bin()
    prefix = os.path.join(APP_ROOT, "wine-prefix")
    installed, version, detail = False, "", ""
    path = pw
    if os.path.exists(pw):
        installed, version = _wine_version(pw)
        detail = "" if installed else "启动器存在但无法运行"
    return {"ok": True, "apps": apps, "app_count": len(apps),
            "wine_installed": bool(installed), "wine_version": version,
            "wine_detail": detail, "wine_path": path or "",
            "wine_running": WINE_JOB["running"],
            "prefix": prefix, "prefix_exists": os.path.isdir(prefix),
            "prefixes": compat_prefix_list(), "arch_i386": _wine_arch_i386(),
            "wine_apps": compat_wine_apps(), "apps_dir": WINE_APPS_DIR,
            "components": [dict(c, installed=(c["id"] in set(next((p["components"] for p in compat_prefix_list() if p["default"]), []))))
                           for c in WINE_COMPONENTS],
            "persist": os.path.isdir("/run/novaos-data") or os.path.isdir("/data"),
            "display": os.environ.get("DISPLAY", ":0"),
            "run_log": _wine_run_log_tail(4),
            "apps_root": APP_ROOT}


def compat_install_wine():
    code, out = sh(["sudo", "-n", "apt-get", "install", "-y", "wine64"], timeout=1200)
    ok = code == 0 and (shutil.which("wine64") or shutil.which("wine"))
    return {"ok": bool(ok), "log": out[-2000:]}


def _wine_worker():
    code, out = sh(["sudo", "-n", "/usr/bin/nova-compat", "install-wine-persist"], timeout=2400)
    pw = os.path.join(APP_ROOT, "wine", "usr", "bin", "wine")
    ok = code == 0 and os.path.exists(pw) and _wine_version(pw)[0]
    WINE_JOB.update(running=False, ok=bool(ok), log=(out or "")[-4000:])


def compat_install_wine_persist():
    if WINE_JOB["running"]:
        return {"ok": True, "running": True, "message": "安装正在进行"}
    WINE_JOB.update(running=True, ok=None, start=time.time(), log="")
    threading.Thread(target=_wine_worker, daemon=True).start()
    return {"ok": True, "running": True, "started": True, "path": os.path.join(APP_ROOT, "wine")}


def compat_wine_progress():
    tail = ""
    try:
        with open(WINE_LOG, "r", encoding="utf-8", errors="ignore") as f:
            tail = f.read()[-3000:]
    except Exception:
        tail = (WINE_JOB.get("log") or "")[-3000:]
    return {"running": WINE_JOB["running"], "ok": WINE_JOB["ok"],
            "log": tail, "path": os.path.join(APP_ROOT, "wine")}


def compat_wine_check():
    pw = _compat_wine_bin()
    if not pw:
        return {"ok": False, "log": "未安装 Wine 启动器"}
    ok, ver = _wine_version(pw)
    prefix = os.path.join(APP_ROOT, "wine-prefix")
    prefixes = compat_prefix_list()
    comp_count = sum(len(p.get("components") or []) for p in prefixes)
    i386 = _wine_arch_i386()
    lines = ["Wine 启动器：" + pw,
             "wine --version → " + (ver or "失败"),
             "i386 32 位运行库：" + ("已启用" if i386 else "未启用（32 位程序会提示）"),
             "默认前缀：" + prefix + ("（已初始化）" if _wine_prefix_ready(prefix) else ("（目录存在，待初始化）" if os.path.isdir(prefix) else "（尚未创建）")),
             "隔离前缀：%d 个，已安装组件 %d 项" % (len(prefixes), comp_count),
             "Windows 应用入口：" + WINE_APPS_DIR + ("（%d 个）" % len(compat_wine_apps())),
             "默认 DLL 覆盖：" + WINE_DLLOVERRIDES,
             "运行日志：" + WINE_RUN_LOG]
    tail = _wine_run_log_tail(6)
    if tail:
        lines += ["最近运行日志：", tail]
    return {"ok": ok, "log": "\n".join(lines), "version": ver, "i386": i386,
            "prefixes": prefixes, "run_log": tail}


WINE_COMP_JOB = {"running": False, "ok": None, "component": "", "log": "", "prefix": ""}
WINE_COMPONENTS = [
    {"id": "corefonts", "name": "微软核心字体", "desc": "Arial / Times New Roman / Courier New / Verdana 等 11 种字体", "size": "约 5 MB"},
    {"id": "vcrun6", "name": "Visual C++ 6.0 运行库", "desc": "老程序常见的 msvcp60 / mfc42 依赖", "size": "约 3 MB"},
    {"id": "vcrun2019", "name": "VC++ 2015-2022 运行库", "desc": "现代 Windows 程序常用运行库", "size": "约 30 MB"},
    {"id": "dotnet48", "name": ".NET Framework 4.8", "desc": "部分 .NET 桌面程序需要（体积较大）", "size": "约 120 MB"},
]
WINE_COMPONENT_VERBS = {"corefonts": "corefonts", "vcrun6": "vcrun6", "vcrun2019": "vcrun2019", "dotnet48": "dotnet48"}


def _wine_arch_i386():
    try:
        code, out = sh(["dpkg", "--print-foreign-architectures"], timeout=5)
        return "i386" in (out or "")
    except Exception:
        return False


def _compat_prefixes_dir():
    return os.path.join(APP_ROOT, "prefixes")


def _compat_prefix_safe(name):
    name = str(name or "").strip()
    if name == "default":
        return name
    if not re.match(r"^[A-Za-z0-9_-]{1,32}$", name):
        return ""
    return name


def _compat_prefix_path(name):
    name = _compat_prefix_safe(name)
    if not name:
        return ""
    if name == "default":
        return os.path.join(APP_ROOT, "wine-prefix")
    return os.path.join(_compat_prefixes_dir(), name)


def _dir_size(path):
    total = 0
    try:
        for root, dirs, names in os.walk(path):
            for n in names:
                try:
                    total += os.path.getsize(os.path.join(root, n))
                except OSError:
                    pass
    except Exception:
        pass
    return total


def compat_prefix_list():
    out = []
    default = os.path.join(APP_ROOT, "wine-prefix")
    candidates = [("default", default)]
    pd = _compat_prefixes_dir()
    try:
        if os.path.isdir(pd):
            for n in sorted(os.listdir(pd)):
                if n.startswith("."):
                    continue
                pth = os.path.join(pd, n)
                if os.path.isdir(pth):
                    candidates.append((n, pth))
    except Exception:
        pass
    for name, pth in candidates:
        if os.path.isdir(pth):
            comps = []
            cdir = os.path.join(pth, ".ploxos-components")
            if os.path.isdir(cdir):
                comps = sorted(os.listdir(cdir))
            out.append({"name": name, "path": pth, "exists": True,
                        "initialized": os.path.isfile(os.path.join(pth, "system.reg")),
                        "size": _dir_size(pth), "components": comps,
                        "default": name == "default"})
    return out


def _compat_ensure_dir(path):
    try:
        os.makedirs(path, exist_ok=True)
        if os.access(path, os.W_OK):
            return True
    except Exception:
        pass
    code, _ = sh(["sudo", "-n", "mkdir", "-p", path], timeout=10)
    if code == 0:
        sh(["sudo", "-n", "chown", "-R", "%d:%d" % (os.getuid(), os.getgid()), path], timeout=15)
    return os.path.isdir(path) and os.access(path, os.W_OK)


def compat_prefix_create(name):
    name = _compat_prefix_safe(name)
    if not name:
        return {"ok": False, "error": "前缀名称只能包含字母、数字、_、-，最多 32 位"}
    path = _compat_prefix_path(name)
    if os.path.isdir(path) and os.path.isfile(os.path.join(path, "system.reg")):
        return {"ok": True, "name": name, "path": path, "message": "前缀已存在"}
    if not _compat_ensure_dir(path):
        return {"ok": False, "error": "无法创建前缀目录（检查 /opt/nova-apps 权限）"}
    # 后台初始化 wineboot；前缀首次运行也会自动初始化（v4.39：统一用 _wine_prefix_init，带就绪检测）
    def _init():
        try:
            ready, log = _wine_prefix_init(path, timeout=240)
            with open("/tmp/nova-wine-prefix-init.log", "a", encoding="utf-8") as lf:
                lf.write("[%s] prefix=%s ready=%s\n%s\n" % (time.strftime("%F %T"), name, ready, (log or "")[-600:]))
        except Exception:
            pass
    threading.Thread(target=_init, daemon=True).start()
    return {"ok": True, "name": name, "path": path, "initializing": True,
            "prefixes": compat_prefix_list()}


def compat_prefix_backup(name):
    path = _compat_prefix_path(name)
    if not path or not os.path.isdir(path):
        return {"ok": False, "error": "前缀不存在"}
    bdir = os.path.join(APP_ROOT, "prefix-backups")
    if not _compat_ensure_dir(bdir):
        return {"ok": False, "error": "无法创建备份目录"}
    stamp = time.strftime("%Y%m%d-%H%M%S")
    zname = "ploxos-wine-%s-%s.zip" % (name or "prefix", stamp)
    zpath = os.path.join(bdir, zname)
    try:
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            for root, dirs, names in os.walk(path):
                dirs[:] = [d for d in dirs if d not in ("dosdevices",)]
                for n in names:
                    fp = os.path.join(root, n)
                    rel = os.path.relpath(fp, path)
                    z.write(fp, rel)
        return {"ok": True, "name": name, "path": zpath, "file": zname,
                "size": os.path.getsize(zpath), "dir": bdir}
    except Exception as e:
        return {"ok": False, "error": "备份失败：" + str(e)[:160]}


def compat_prefix_reset(name):
    path = _compat_prefix_path(name)
    if not path:
        return {"ok": False, "error": "前缀名称无效"}
    if not _compat_ensure_dir(path):
        return {"ok": False, "error": "无法访问前缀目录"}
    try:
        for n in os.listdir(path):
            fp = os.path.join(path, n)
            if os.path.isdir(fp) and not os.path.islink(fp):
                shutil.rmtree(fp, ignore_errors=True)
            else:
                try:
                    os.remove(fp)
                except OSError:
                    pass
        return {"ok": True, "name": name, "path": path, "prefixes": compat_prefix_list(),
                "message": "前缀已清空，下次运行 Windows 程序时自动重建"}
    except Exception as e:
        return {"ok": False, "error": "重置失败：" + str(e)[:160]}


def compat_prefix_delete(name):
    name = _compat_prefix_safe(name)
    if not name or name == "default":
        return {"ok": False, "error": "不能删除默认前缀"}
    path = _compat_prefix_path(name)
    if os.path.isdir(path):
        shutil.rmtree(path, ignore_errors=True)
    return {"ok": True, "prefixes": compat_prefix_list()}


def _pe_arch(path):
    try:
        with open(path, "rb") as f:
            head = f.read(2)
            if head != b"MZ":
                return None
            f.seek(0x3c)
            off = int.from_bytes(f.read(4), "little")
            f.seek(off)
            if f.read(4) != b"PE\x00\x00":
                return None
            machine = int.from_bytes(f.read(2), "little")
        return {0x14c: "x86", 0x8664: "x64", 0xaa64: "arm64", 0x1c0: "arm"}.get(machine, "unknown")
    except Exception:
        return None


WINE_FRIENDLY_NAMES = {
    "weixin": "微信", "wechatappex": "微信小程序", "wechat": "微信",
    "qq": "QQ", "dingtalk": "钉钉", "wemeetapp": "腾讯会议", "feishu": "飞书",
    "7zfm": "7-Zip 文件管理器", "7zg": "7-Zip 图形界面",
    "gimp-2.10": "GIMP 2.10", "gimp-2.8": "GIMP 2.8",
    "notepad": "记事本", "notepad++": "Notepad++",
    "winword": "Microsoft Word", "excel": "Microsoft Excel", "powerpnt": "Microsoft PowerPoint",
    "msedge": "Microsoft Edge", "chrome": "Google Chrome", "firefox": "Firefox",
    "explorer": "Windows 资源管理器", "cmd": "命令提示符", "calc": "计算器",
    "mspaint": "画图", "mstsc": "远程桌面连接", "putty": "PuTTY", "code": "Visual Studio Code",
}
_WINE_EXE_BLOCK = ("unins", "uninst", "setup", "install", "update", "crash", "report", "reporter",
                   "helper", "service", "register", "regsvr", "repair", "bootstrap", "elevat",
                   "feedback", "bug", "vcredist", "dxsetup", "vc_redist", "createdump", "launcher")


def _wine_friendly_name(exe_path, given=""):
    given = (given or "").strip()
    if given:
        return given[:60]
    stem = os.path.splitext(os.path.basename(exe_path))[0]
    low = stem.lower()
    if low in WINE_FRIENDLY_NAMES:
        return WINE_FRIENDLY_NAMES[low]
    for key, label in WINE_FRIENDLY_NAMES.items():
        if len(key) >= 4 and (low.startswith(key + "-") or low.startswith(key + "_")):
            return label
    return stem.replace("_", " ").strip()[:48] or "Windows 应用"


def _wine_slug(text):
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text or "").strip("-").lower()
    return s[:28] or "app"


def _wine_exe_abs(exe, prefix_path):
    exe = (exe or "").strip().strip('"').strip("'")
    if not exe:
        return ""
    if re.match(r"^[A-Za-z]:[\\/]", exe):
        rel = exe[2:].replace("\\", "/").lstrip("/")
        cand = os.path.join(prefix_path, "drive_c", rel)
        return os.path.normpath(cand) if os.path.isfile(cand) else ""
    if not os.path.isabs(exe):
        for base in (os.path.join(prefix_path, "drive_c"), prefix_path, APP_ROOT):
            cand = os.path.normpath(os.path.join(base, exe))
            if os.path.isfile(cand):
                return cand
        return ""
    return os.path.normpath(exe) if os.path.isfile(exe) else ""


def compat_wine_apps():
    if not os.path.isdir(WINE_APPS_DIR):
        return []
    return sorted(desktop_apps(WINE_APPS_DIR), key=lambda a: a.get("name", "").lower())


def compat_wine_register(prefix_name="default", exe="", name=""):
    """把一个 Windows 可执行程序注册为 ploxOS 桌面应用（wrapper + .desktop）。"""
    pname = _compat_prefix_safe(prefix_name or "default") or "default"
    ppath = _compat_prefix_path(pname)
    if not ppath or not os.path.isdir(ppath):
        return {"ok": False, "error": "Wine 前缀不存在：" + pname}
    exe_abs = _wine_exe_abs(exe, ppath)
    if not exe_abs:
        return {"ok": False, "error": "找不到 Windows 程序文件"}
    if not exe_abs.lower().endswith((".exe", ".com", ".bat", ".cmd")):
        return {"ok": False, "error": "仅支持 .exe / .com / .bat / .cmd 程序"}
    if not _compat_ensure_dir(WINE_APPS_DIR):
        return {"ok": False, "error": "无法创建 Wine 应用目录：" + WINE_APPS_DIR}
    label = _wine_friendly_name(exe_abs, name)
    key = "%s-%s" % (_wine_slug(os.path.splitext(os.path.basename(exe_abs))[0]),
                     hashlib.sha1((pname + "|" + exe_abs).encode("utf-8")).hexdigest()[:6])
    app_id = "nova-wine-" + key
    wrapper = os.path.join(WINE_APPS_DIR, app_id + ".sh")
    desktop = os.path.join(WINE_APPS_DIR, app_id + ".desktop")
    q = exe_abs.replace("'", "'\\''")
    qdir = os.path.dirname(exe_abs).replace("'", "'\\''")
    script = ("#!/bin/sh\n"
              "# ploxOS Wine app launcher (auto generated by compat_wine_register v4.39)\n"
              "export WINEPREFIX='%s'\n"
              "export WINEDEBUG=\"${WINEDEBUG:--all}\"\n"
              "export WINEDLLOVERRIDES=\"${WINEDLLOVERRIDES:-%s}\"\n"
              "export DISPLAY=\"${DISPLAY:-:0}\"\n"
              "cd '%s' 2>/dev/null || true\n"
              "exec /usr/bin/nova-compat win '%s' \"$@\"\n") % (ppath, WINE_DLLOVERRIDES, qdir, q)
    try:
        tmp1 = wrapper + ".tmp"
        with open(tmp1, "w", encoding="utf-8") as f:
            f.write(script)
        os.chmod(tmp1, 0o755)
        os.replace(tmp1, wrapper)
        icon_line = "wine"
        desc = "Windows 应用 · Wine 前缀 %s" % pname
        tmp2 = desktop + ".tmp"
        with open(tmp2, "w", encoding="utf-8") as f:
            f.write("[Desktop Entry]\nType=Application\nName=%s\nComment=%s\nExec=%s\n"
                    "Icon=%s\nTerminal=false\nCategories=Wine;Utility;\nStartupNotify=true\n"
                    "X-PloxOS-Wine=true\nX-PloxOS-Prefix=%s\nX-PloxOS-Exe=%s\n"
                    % (label.replace("\n", " "), desc, wrapper, icon_line, pname, exe_abs))
        os.replace(tmp2, desktop)
        _APPS_CACHE.clear()
    except Exception as e:
        return {"ok": False, "error": "写入 Wine 应用入口失败：%s" % e}
    return {"ok": True, "app": {"id": app_id, "name": label, "exec": wrapper, "icon": "wine",
                                "desc": desc, "path": desktop, "wine": True},
            "prefix": pname, "exe": exe_abs, "apps": compat_wine_apps()}


def compat_wine_unregister(app_id):
    app_id = (app_id or "").strip()
    if not re.fullmatch(r"nova-wine-[a-z0-9-]{1,80}", app_id):
        return {"ok": False, "error": "无效的 Wine 应用 ID"}
    desktop = os.path.join(WINE_APPS_DIR, app_id + ".desktop")
    wrapper = os.path.join(WINE_APPS_DIR, app_id + ".sh")
    removed = False
    for fp in (desktop, wrapper):
        try:
            if os.path.isfile(fp):
                os.remove(fp)
                removed = True
        except Exception:
            try:
                sh(["sudo", "-n", "rm", "-f", fp], timeout=10)
                removed = True
            except Exception:
                pass
    _APPS_CACHE.clear()
    return {"ok": True, "removed": removed, "apps": compat_wine_apps()}


WINE_APPS_SCAN_CACHE = {"ts": 0.0, "items": []}


def compat_wine_scan(prefix_name=None):
    """扫描 Wine 前缀中已安装的 Windows 程序，并批量注册到应用中心。"""
    now = time.time()
    prefixes = compat_prefix_list()
    if prefix_name:
        pn = _compat_prefix_safe(prefix_name) or "default"
        prefixes = [p for p in prefixes if p["name"] == pn]
    registered, existing, items = [], [], []
    for p in prefixes:
        if not p.get("initialized"):
            continue
        ppath = p["path"]
        bases = [os.path.join(ppath, "drive_c", "Program Files"),
                 os.path.join(ppath, "drive_c", "Program Files (x86)"),
                 os.path.join(ppath, "drive_c", "users")]
        cands = []
        seen = set()
        for base in bases:
            if not os.path.isdir(base):
                continue
            for root, dirs, files in os.walk(base):
                rel = os.path.relpath(root, base)
                depth = 0 if rel == "." else rel.count(os.sep) + 1
                if depth >= 4:
                    dirs[:] = []
                    continue
                dirs[:] = [d for d in dirs if d.lower() not in
                           ("cache", "caches", "temp", "tmp", "logs", "log", "locales", "resources",
                            "plugins", "crashpad", "crashreports", "webview2", "node_modules")]
                for fn in files:
                    low = fn.lower()
                    if not low.endswith((".exe", ".com")):
                        continue
                    stem = os.path.splitext(low)[0]
                    if any(b in stem for b in _WINE_EXE_BLOCK):
                        continue
                    full = os.path.join(root, fn)
                    real = os.path.realpath(full)
                    if real in seen:
                        continue
                    seen.add(real)
                    try:
                        if os.path.getsize(full) < 32768 or os.path.getsize(full) > 800 * 1024 * 1024:
                            continue
                    except OSError:
                        continue
                    friendly = stem in WINE_FRIENDLY_NAMES or any(
                        len(k) >= 4 and (stem.startswith(k + "-") or stem.startswith(k + "_"))
                        for k in WINE_FRIENDLY_NAMES)
                    if friendly:
                        score = 10
                    elif depth <= 1:
                        score = 5
                    elif depth == 2 and ("program files" in base.lower()):
                        score = 2
                    else:
                        continue
                    cands.append((score, len(rel.split(os.sep)), full, fn))
        cands.sort(key=lambda x: (-x[0], x[1], x[2].lower()))
        for score, _dep, full, fn in cands[:10]:
            prev = next((a for a in compat_wine_apps()
                         if _desktop_exe(a.get("path", "")) == full), None)
            if prev:
                existing.append(prev["name"])
                continue
            r = compat_wine_register(p["name"], full)
            if r.get("ok"):
                registered.append(r["app"]["name"])
                items.append(r["app"])
    result = {"ok": True, "registered": registered, "existing": existing,
              "found": len(registered) + len(existing), "items": items,
              "apps": compat_wine_apps()}
    WINE_APPS_SCAN_CACHE.update(ts=now, items=items)
    return result


def _desktop_exe(fp):
    try:
        with open(fp, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if line.startswith("X-PloxOS-Exe="):
                    return line.split("=", 1)[1].strip()
    except Exception:
        pass
    return ""


def compat_pe_info(path):
    path = (path or "").strip()
    if not path or not os.path.isfile(path):
        return {"ok": False, "error": "文件不存在"}
    arch = _pe_arch(path)
    i386 = _wine_arch_i386()
    warn = ""
    if arch == "x86" and not i386:
        warn = "这是 32 位（x86）Windows 程序，但系统未启用 i386 架构库；请在终端执行：sudo dpkg --add-architecture i386 && sudo apt update && sudo apt install -y wine32:i386"
    return {"ok": True, "arch": arch or "unknown", "i386_enabled": i386,
            "need_i386": arch == "x86" and not i386, "warning": warn,
            "name": os.path.basename(path)}


def compat_install_component(cid, prefix_name="default"):
    cid = str(cid or "")
    if cid not in WINE_COMPONENT_VERBS:
        return {"ok": False, "error": "未知组件"}
    name = _compat_prefix_safe(prefix_name or "default")
    if not name:
        return {"ok": False, "error": "前缀名称无效"}
    if WINE_COMP_JOB["running"]:
        return {"ok": True, "running": True, "job": dict(WINE_COMP_JOB)}
    pw = _compat_wine_bin()
    if not pw:
        return {"ok": False, "error": "请先安装 Wine 兼容层"}
    path = _compat_prefix_path(name)
    if not _compat_ensure_dir(path):
        return {"ok": False, "error": "无法创建前缀目录"}
    WINE_COMP_JOB.update(running=True, ok=None, component=cid, prefix=name,
                         log="准备安装组件：%s → 前缀 %s\n" % (cid, name))

    def worker():
        log = WINE_COMP_JOB["log"]
        def add(t):
            nonlocal log
            log = (log + t + "\n")[-8000:]
            WINE_COMP_JOB["log"] = log
        try:
            wt = shutil.which("winetricks")
            if not wt:
                add("未找到 winetricks，正在尝试通过 apt 安装…")
                code, out = sh(["sudo", "-n", "env", "DEBIAN_FRONTEND=noninteractive",
                                "apt-get", "install", "-y", "--no-install-recommends", "winetricks"], timeout=300)
                add(out[-1000:])
                wt = shutil.which("winetricks")
            if not wt:
                add("无法安装 winetricks（可能离线）。可连接网络后重试，或使用系统字体替代。")
                WINE_COMP_JOB["ok"] = False
                return
            if not _wine_prefix_ready(path):
                add("正在初始化前缀 " + name + " …")
                ready, init_log = _wine_prefix_init(path, timeout=180)
                if init_log:
                    add(init_log[-500:])
                if not ready:
                    add("前缀初始化未完成，仍尝试安装组件…")
            env = _compat_wine_env()
            env["WINEPREFIX"] = path
            args = ["/usr/bin/nova-compat", "run", wt, "-q", WINE_COMPONENT_VERBS[cid]]
            add("执行：" + " ".join(args))
            p = subprocess.Popen(args, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, start_new_session=True)
            for line in p.stdout:
                add(line.rstrip()[-300:])
            rc = p.wait(timeout=1800)
            if rc == 0:
                cdir = os.path.join(path, ".ploxos-components")
                os.makedirs(cdir, exist_ok=True)
                open(os.path.join(cdir, cid), "w").write(str(int(time.time())))
                add("组件安装成功：" + cid)
                WINE_COMP_JOB["ok"] = True
            else:
                add("winetricks 退出码 %s，组件安装失败" % rc)
                WINE_COMP_JOB["ok"] = False
        except Exception as e:
            add("安装异常：" + str(e)[:200])
            WINE_COMP_JOB["ok"] = False
        finally:
            WINE_COMP_JOB["running"] = False

    threading.Thread(target=worker, daemon=True, name="plox-wine-component").start()
    return {"ok": True, "running": True, "job": dict(WINE_COMP_JOB)}


def compat_component_state():
    prefixes = compat_prefix_list()
    default_comps = set()
    for p in prefixes:
        if p["default"]:
            default_comps = set(p["components"])
    comps = [dict(c, installed=(c["id"] in default_comps)) for c in WINE_COMPONENTS]
    return {"ok": True, "components": comps, "prefixes": prefixes,
            "arch_i386": _wine_arch_i386(), "job": dict(WINE_COMP_JOB)}


def compat_run(kind, path, prefix_name=None, force=False, name=""):
    path = (path or "").strip().strip('"').strip("'")
    if not path or not os.path.isfile(path):
        return {"ok": False, "error": "文件不存在"}
    if kind == "run-appimage":
        sub = "appimage"
        env = dict(os.environ); env.setdefault("DISPLAY", ":0")
        try:
            subprocess.Popen(["/usr/bin/nova-compat", sub, path], start_new_session=True, env=env,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}
    path = os.path.abspath(os.path.expanduser(path))
    low = path.lower()
    if not low.endswith((".exe", ".msi", ".com", ".bat", ".cmd")):
        return {"ok": False, "error": "请选择 .exe / .msi / .com / .bat / .cmd Windows 程序"}
    info = compat_pe_info(path)
    if info.get("need_i386") and not force:
        return {"ok": False, "error": info["warning"], "pe": info, "need_i386": True}
    pname = _compat_prefix_safe(prefix_name or "default") or "default"
    ppath = _compat_prefix_path(pname)
    if not _compat_ensure_dir(ppath):
        return {"ok": False, "error": "无法访问 Wine 前缀：" + ppath}
    # v4.39：首次运行/重置后后台初始化前缀；不阻塞界面请求，准备好后再点启动。
    prefix_ready = _wine_prefix_ready(ppath)
    init_warn = ""
    init_started = False
    if not prefix_ready:
        threading.Thread(target=lambda: _wine_prefix_init(ppath, timeout=240), daemon=True).start()
        init_started = True
        for _ in range(8):
            if _wine_prefix_ready(ppath):
                prefix_ready = True
                break
            time.sleep(0.4)
        if not prefix_ready:
            init_warn = "Wine 前缀正在后台初始化（首次约需 10–60 秒，按上方“初始化/修复当前前缀”可查看进度）；完成后点击该应用旁的“启动”。"
    env = _compat_wine_env()
    env["WINEPREFIX"] = ppath
    env["WINEDLLOVERRIDES"] = WINE_DLLOVERRIDES
    env["WINEDEBUG"] = "-all"
    reg = None
    app = None
    register_error = ""
    # v4.31：启动前先注册 Wine 应用，让任务栏/应用中心能立即识别；.msi 安装包不注册为应用。
    if low.endswith((".exe", ".com", ".bat", ".cmd")):
        try:
            reg = compat_wine_register(pname, path, name)
        except Exception as e:
            reg = {"ok": False, "error": str(e)}
        if reg.get("ok"):
            app = reg.get("app")
        else:
            register_error = reg.get("error", "")
    if init_started and not prefix_ready:
        return {"ok": True, "started": False, "prefix": pname, "pe": info, "app": app, "registered": bool(app),
                "register_error": register_error, "path": path, "cwd": os.path.dirname(path),
                "prefix_initialized": False, "prefix_warning": init_warn,
                "log": WINE_RUN_LOG, "log_tail": ""}
    try:
        os.makedirs(os.path.dirname(WINE_RUN_LOG), exist_ok=True)
        lf = open(WINE_RUN_LOG, "a", encoding="utf-8", errors="ignore")
        lf.write("\n[%s] run %s | prefix=%s | cwd=%s\n" %
                 (time.strftime("%F %T"), path, pname, os.path.dirname(path)))
        lf.flush()
        cwd = os.path.dirname(path) or "/"
        proc = subprocess.Popen(["/usr/bin/nova-compat", "win", path], start_new_session=True, env=env,
                                cwd=cwd, stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT)
        # 记录 PID，并短暂观察是否立刻异常退出（很多 GUI 安装器会 fork 后父进程退出 0，不能误判失败）
        with open("/tmp/nova-wine-last.pid", "w") as pf:
            pf.write(str(proc.pid))
        exit_code = None
        try:
            exit_code = proc.wait(timeout=1.2)
        except subprocess.TimeoutExpired:
            exit_code = None
        finally:
            try:
                lf.close()
            except Exception:
                pass
        res = {"ok": True, "prefix": pname, "pe": info, "app": app, "registered": bool(app),
               "register_error": register_error, "path": path, "cwd": cwd,
               "prefix_initialized": bool(prefix_ready), "prefix_warning": init_warn,
               "log": WINE_RUN_LOG, "log_tail": _wine_run_log_tail(8),
               "pid": proc.pid, "exit_code": exit_code}
        if exit_code not in (None, 0):
            res["warning"] = "程序很快退出（退出码 %s），请查看运行日志。" % exit_code
            res["log_tail"] = _wine_run_log_tail(12)
        return res
    except Exception as e:
        return {"ok": False, "error": str(e)}



# ---------------- persistence ----------------
def persist_status():
    code, out = sh(["sudo", "-n", "/usr/bin/nova-persist", "status"], timeout=20)
    code2, devs = sh(["sudo", "-n", "/usr/bin/nova-persist", "list"], timeout=20)
    enabled = "已启用" in out
    clean = "\n".join(l for l in out.strip().splitlines() if not l.lower().startswith("sudo:"))
    return {"ok": True, "enabled": enabled, "status": clean,
            "devices": [l.strip() for l in devs.splitlines()[1:] if l.strip()],
            "raw_devices": devs.strip()}


def persist_create(device):
    device = (device or "").strip()
    if not re.fullmatch(r"/dev/[a-z]{2,8}", device):
        return {"ok": False, "error": "设备名不合法（应形如 /dev/sdb）"}
    code, out = sh(["sudo", "-n", "/usr/bin/nova-persist", "create", device], timeout=180)
    return {"ok": code == 0, "log": out[-1500:]}


class PloxHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128


def _prewarm():
    """v4.24：服务起来后后台预热首屏会用到的缓存，避免首帧时才做压缩/探测。"""
    try:
        _auth_caps()
    except Exception:
        pass
    try:
        desktop_apps(APP_ROOT)
    except Exception:
        pass
    for rel in ("app.js", "wm.js", "style.css", "index.html"):
        try:
            full = os.path.normpath(os.path.join(SHELL_DIR, rel))
            st = os.stat(full)
            key = (full, st.st_mtime_ns, st.st_size)
            with _GZIP_LOCK:
                hit = _GZIP_CACHE.get(key)
            if hit is None:
                body = None
                pre = full + ".gz"
                try:
                    pst = os.stat(pre)
                    if pst.st_size > 0 and pst.st_mtime >= st.st_mtime:
                        with open(pre, "rb") as pf:
                            body = pf.read()
                except OSError:
                    body = None
                if body is None:
                    with open(full, "rb") as f:
                        raw = f.read()
                    body = gzip.compress(raw, compresslevel=1)
                with _GZIP_LOCK:
                    _GZIP_CACHE[key] = body
        except Exception:
            pass


def _post_listen_init():
    """HTTP 端口先监听，互传/采样器/缓存预热后置，避免抢首屏与冷启动 CPU。"""
    time.sleep(0.15)
    try:
        plox_transfer.start(home=HOME)
    except Exception as e:
        print("plox transfer init failed:", e, flush=True)
    try:
        if plox_extras is not None:
            plox_extras.start_sampler()
    except Exception as e:
        print("plox extras sampler init failed:", e, flush=True)
    time.sleep(1.0)
    _prewarm()


def main():
    ensure_desktop_dir()
    _auth_gate_flag(bool(_auth_users()))
    mimetypes.add_type("application/javascript", ".js")
    mimetypes.add_type("text/css", ".css")
    mimetypes.add_type("image/svg+xml", ".svg")
    httpd = PloxHTTPServer(BIND, Handler)
    httpd.daemon_threads = True
    print(f"nova shell server on http://{BIND[0]}:{BIND[1]}", flush=True)
    boot_mark("server_listen")
    threading.Thread(target=_post_listen_init, daemon=True, name="plox-post-listen").start()
    httpd.serve_forever()


if __name__ == "__main__":
    main()
