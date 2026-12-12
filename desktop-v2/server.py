#!/usr/bin/env python3
"""ploxOS v2 shell backend.

Serves the web shell and exposes real system data / command execution
over a loopback-only HTTP API.
"""

import email
import imaplib
import json
import mimetypes
import os
import nova_install as nvi
import pwd
import re
import shutil
import shlex
import socket
import stat
import subprocess
import sys
import threading
import time
from email import policy
from email.header import decode_header, make_header
from email.parser import BytesParser
from email.utils import parseaddr
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote

SHELL_DIR = os.path.dirname(os.path.abspath(__file__)) + "/shell"
BIND = ("127.0.0.1", 8765)
HOME = "/home/nova"
if not os.path.isdir(HOME):
    for _c in (os.path.expanduser("~"), "/root", "/"):
        if os.path.isdir(_c):
            HOME = _c
            break

_last_cpu = {"idle": 0, "total": 0}


def cpu_percent():
    try:
        with open("/proc/stat") as f:
            parts = f.readline().split()[1:]
        vals = [float(x) for x in parts]
        idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
        total = sum(vals)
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
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.4)
        s.connect(("1.1.1.1", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return ""


def net_label():
    try:
        out = subprocess.run(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show", "--active"],
                             capture_output=True, text=True, timeout=4).stdout
        for line in out.splitlines():
            name, _, kind = line.partition(":")
            if kind in ("802-11-wireless", "802-3-ethernet"):
                return name
    except Exception:
        pass
    return "有線" if primary_ip() else ""


def human_ok(path):
    return isinstance(path, str) and path.startswith("/")

RAW_ROOTS = ["/home", "/tmp", "/media", "/mnt", "/opt", "/usr/share"]

def raw_file_ok(path):
    real = os.path.realpath(path)
    return any(real == os.path.realpath(r) or real.startswith(os.path.realpath(r) + os.sep) for r in RAW_ROOTS)


MEDIA_ROOTS = ["/home/nova/Music", "/home/nova/Videos", "/usr/share/novaos/media"]
MEDIA_EXT = {
    "music": (".mp3", ".m4a", ".aac", ".ogg", ".wav", ".flac"),
    "video": (".mp4", ".webm", ".mkv", ".mov", ".avi", ".m4v"),
}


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



MAIL_CONFIG_PATH = os.path.join(HOME, ".config", "novaos", "mail.json")
MAIL_DEMO_DIR = "/usr/share/novaos/mail/demo"


class _HTMLText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "p", "div", "li", "tr", "h1", "h2", "h3"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("p", "div", "li", "tr", "h1", "h2", "h3"):
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)


def _mail_cfg():
    try:
        with open(MAIL_CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        return cfg if isinstance(cfg, dict) else {}
    except Exception:
        return {}


def mail_config_public():
    cfg = _mail_cfg()
    return {
        "ok": True,
        "configured": bool(cfg.get("host") and cfg.get("username") and cfg.get("password")),
        "email": cfg.get("email", ""),
        "host": cfg.get("host", ""),
        "port": int(cfg.get("port", 993) or 993),
        "ssl": bool(cfg.get("ssl", True)),
        "username": cfg.get("username", ""),
        "demo_count": len([f for f in os.listdir(MAIL_DEMO_DIR) if f.endswith(".eml")])
        if os.path.isdir(MAIL_DEMO_DIR) else 0,
    }


def mail_config_save(data):
    host = str(data.get("host", "")).strip()
    username = str(data.get("username") or data.get("email") or "").strip()
    password = str(data.get("password", ""))
    email_addr = str(data.get("email", "")).strip() or username
    try:
        port = int(data.get("port", 993) or 993)
    except Exception:
        port = 993
    if not host or not username or not password:
        return {"ok": False, "error": "请填写邮箱、IMAP 服务器和授权码"}
    if not re.match(r"^[A-Za-z0-9.\-]+$", host):
        return {"ok": False, "error": "IMAP 服务器地址不合法"}
    if not (1 <= port <= 65535):
        return {"ok": False, "error": "端口不合法"}
    cfg = {
        "email": email_addr, "host": host, "port": port,
        "ssl": bool(data.get("ssl", True)),
        "username": username, "password": password,
    }
    os.makedirs(os.path.dirname(MAIL_CONFIG_PATH), exist_ok=True)
    tmp = MAIL_CONFIG_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False)
    os.chmod(tmp, 0o600)
    os.replace(tmp, MAIL_CONFIG_PATH)
    return {"ok": True, "config": mail_config_public()}


def _mail_error(e):
    text = str(e or "")
    low = text.lower()
    if "auth" in low or "login" in low or "password" in low:
        return "登录失败：请检查邮箱地址与授权码（QQ/163 需使用授权码）"
    if "timed out" in low or "timeout" in low:
        return "连接超时：请检查 IMAP 服务器、端口和网络"
    if "certificate" in low or "ssl" in low:
        return "SSL 连接失败：请检查加密方式和服务器端口"
    return text[:240] or "收取失败"


def _mail_connect(cfg):
    host = cfg["host"]
    port = int(cfg.get("port", 993) or 993)
    if cfg.get("ssl", True):
        conn = imaplib.IMAP4_SSL(host, port, timeout=20)
    else:
        conn = imaplib.IMAP4(host, port, timeout=20)
    conn.login(cfg["username"], cfg["password"])
    if "qq.com" in host or "163.com" in host or "126.com" in host:
        try:
            conn._simple_command("ID", '("name" "ploxOS" "version" "4.8" "vendor" "ploxOS")')
        except Exception:
            pass
    typ, _ = conn.select("INBOX", readonly=True)
    if typ != "OK":
        raise RuntimeError("无法打开收件箱")
    return conn


def _mail_header(value):
    if not value:
        return ""
    try:
        return str(make_header(decode_header(str(value))))
    except Exception:
        return str(value)


def _mail_body_text(msg):
    plain, html = [], []
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = str(part.get("Content-Disposition") or "")
            if "attachment" in disp.lower():
                continue
            try:
                payload = part.get_payload(decode=True) or b""
                charset = part.get_content_charset() or "utf-8"
                text = payload.decode(charset, errors="replace")
            except Exception:
                continue
            if ctype == "text/plain":
                plain.append(text)
            elif ctype == "text/html":
                html.append(text)
    else:
        try:
            payload = msg.get_payload(decode=True) or b""
            charset = msg.get_content_charset() or "utf-8"
            text = payload.decode(charset, errors="replace")
        except Exception:
            text = ""
        if msg.get_content_type() == "text/html":
            html.append(text)
        else:
            plain.append(text)
    if plain:
        return "\n".join(plain).strip()[:200000]
    if html:
        parser = _HTMLText()
        try:
            parser.feed(html[0])
            text = "".join(parser.parts)
            return re.sub(r"\n{3,}", "\n\n", text).strip()[:200000]
        except Exception:
            return ""
    return ""


def _demo_files():
    if not os.path.isdir(MAIL_DEMO_DIR):
        return []
    return sorted([os.path.join(MAIL_DEMO_DIR, f) for f in os.listdir(MAIL_DEMO_DIR) if f.endswith(".eml")])


def _demo_item(path, idx):
    with open(path, "rb") as f:
        msg = BytesParser(policy=policy.default).parse(f)
    sender = parseaddr(_mail_header(msg.get("From")))[1] or _mail_header(msg.get("From"))
    return {
        "uid": "demo:%d" % idx,
        "from": sender,
        "from_name": parseaddr(_mail_header(msg.get("From")))[0] or sender,
        "subject": _mail_header(msg.get("Subject")) or "(无主题)",
        "date": _mail_header(msg.get("Date")),
        "size": os.path.getsize(path),
        "demo": True,
    }


def mail_list(limit=30):
    cfg = _mail_cfg()
    if cfg.get("host") and cfg.get("username") and cfg.get("password"):
        try:
            conn = _mail_connect(cfg)
            typ, data = conn.search(None, "ALL")
            if typ != "OK":
                raise RuntimeError("搜索收件箱失败")
            nums = (data[0] or b"").split()[-int(limit):][::-1]
            items = []
            for seq in nums:
                typ, d = conn.fetch(seq, "(UID RFC822.SIZE BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
                raw, uid = b"", ""
                for part in d or []:
                    if isinstance(part, tuple):
                        raw += part[1]
                        m = re.search(rb"UID (\d+)", part[0])
                        if m:
                            uid = m.group(1).decode()
                msg = BytesParser(policy=policy.default).parsebytes(raw)
                sender = _mail_header(msg.get("From"))
                name, addr = parseaddr(sender)
                items.append({
                    "uid": uid or seq.decode(),
                    "from": addr or sender,
                    "from_name": name or addr or sender,
                    "subject": _mail_header(msg.get("Subject")) or "(无主题)",
                    "date": _mail_header(msg.get("Date")),
                    "size": len(raw),
                    "demo": False,
                })
            try:
                conn.logout()
            except Exception:
                pass
            return {"ok": True, "configured": True, "items": items, "demo": False}
        except Exception as e:
            return {"ok": False, "configured": True, "items": [], "error": _mail_error(e)}
    files = _demo_files()
    items = [_demo_item(p, i) for i, p in enumerate(files)][::-1]
    return {"ok": True, "configured": False, "items": items, "demo": True}


def mail_read(uid):
    uid = str(uid or "")
    if uid.startswith("demo:"):
        try:
            idx = int(uid.split(":", 1)[1])
            files = _demo_files()
            if idx < 0 or idx >= len(files):
                return {"ok": False, "error": "邮件不存在"}
            with open(files[idx], "rb") as f:
                msg = BytesParser(policy=policy.default).parse(f)
            name, addr = parseaddr(_mail_header(msg.get("From")))
            return {"ok": True, "uid": uid, "subject": _mail_header(msg.get("Subject")) or "(无主题)",
                    "from": addr or _mail_header(msg.get("From")), "from_name": name or addr,
                    "date": _mail_header(msg.get("Date")), "body": _mail_body_text(msg), "demo": True}
        except Exception as e:
            return {"ok": False, "error": _mail_error(e)}
    cfg = _mail_cfg()
    if not (cfg.get("host") and cfg.get("username") and cfg.get("password")):
        return {"ok": False, "error": "尚未配置邮箱"}
    try:
        conn = _mail_connect(cfg)
        typ, d = conn.uid("fetch", uid, "(RFC822)")
        raw = b""
        for part in d or []:
            if isinstance(part, tuple):
                raw += part[1]
        msg = BytesParser(policy=policy.default).parsebytes(raw)
        name, addr = parseaddr(_mail_header(msg.get("From")))
        out = {"ok": True, "uid": uid, "subject": _mail_header(msg.get("Subject")) or "(无主题)",
               "from": addr or _mail_header(msg.get("From")), "from_name": name or addr,
               "date": _mail_header(msg.get("Date")), "body": _mail_body_text(msg), "demo": False}
        try:
            conn.logout()
        except Exception:
            pass
        return out
    except Exception as e:
        return {"ok": False, "error": _mail_error(e)}


def _run_nmcli(args, timeout=40):
    try:
        return subprocess.run(["nmcli"] + args, capture_output=True, text=True, timeout=timeout)
    except Exception as e:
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
        return {"ok": False, "wifi": wifi_on, "networks": [], "error": "nmcli unavailable"}
    if r.returncode != 0:
        err = (r.stderr or "").strip().splitlines()
        return {"ok": False, "wifi": wifi_on, "networks": [], "error": err[-1] if err else "nmcli failed"}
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


def net_devices():
    r = _run_nmcli(["-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device", "status"], timeout=8)
    out = []
    if r and r.returncode == 0:
        for line in r.stdout.splitlines():
            p = _split_nmcli(line)
            if len(p) >= 4:
                out.append({"device": p[0], "type": p[1], "state": p[2], "connection": p[3]})
    return {"ok": True, "devices": out, "ip": net_ip()}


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
        return {"ok": False, "error": "nmcli unavailable"}
    if r.returncode == 0:
        return {"ok": True, "ssid": ssid}
    err = (r.stderr or r.stdout or "").strip().splitlines()
    return {"ok": False, "error": (err[-1] if err else "connect failed")[:160]}


class Handler(BaseHTTPRequestHandler):
    server_version = "NovaShell/2.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    # ---------- helpers ----------
    def _send(self, code, body, ctype="application/json; charset=utf-8", cache=False):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store" if not cache else "max-age=3600")
        self.end_headers()
        try:
            self.wfile.write(body)
        except BrokenPipeError:
            pass

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return {}

    # ---------- routes ----------
    def do_GET(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)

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
        if path == "/api/weather":
            q = parse_qs(parsed.query)
            return self._json(weather((q.get("city", ["扬州"])[0] or "扬州").strip()))
        if path == "/api/stats":
            m = mem_info()
            return self._json({
                "cpu": cpu_percent(),
                "mem": m,
                "swap": swap_info(),
                "disk": disk_info(),
                "uptime": uptime_text(),
                "kernel": kernel_version(),
                "host": socket.gethostname(),
                "ip": primary_ip(),
                "net": net_label(),
                "cores": os.cpu_count() or 1,
                "live": is_live_medium(),
            })
        if path == "/api/fs/list":
            q = parse_qs(parsed.query)
            target = q.get("path", [HOME])[0]
            return self._json(list_dir(target))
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
            return self._json({"custom": desktop_apps(APP_ROOT), "system": desktop_apps("/usr/share/applications", limit=40)})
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
        if path == "/api/persist":
            return self._json(persist_status())
        if path == "/api/net/wifi":
            q = parse_qs(parsed.query)
            scan = q.get("scan", ["1"])[0] not in ("0", "false")
            return self._json(wifi_networks(scan))
        if path == "/api/net/devices":
            return self._json(net_devices())
        if path == "/api/mail/config":
            return self._json(mail_config_public())
        if path == "/api/mail/list":
            q = parse_qs(parsed.query)
            try:
                limit = int(q.get("limit", ["30"])[0])
            except Exception:
                limit = 30
            return self._json(mail_list(limit))
        if path == "/api/mail/read":
            q = parse_qs(parsed.query)
            return self._json(mail_read(q.get("uid", [""])[0]))
        if path == "/api/media/list":
            q = parse_qs(parsed.query)
            kind = q.get("kind", ["music"])[0]
            return self._json(media_list("video" if kind == "video" else "music"))
        if path == "/api/media/stream":
            q = parse_qs(parsed.query)
            return self._stream_media(q.get("path", [""])[0])
        return self._send(404, json.dumps({"error": "not found"}), "application/json")

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        data = self._body()

        if path == "/api/term":
            return self._json(run_command(str(data.get("cmd", "")), data.get("cwd") or HOME))
        if path == "/api/desk/switch":
            return self._json(desk_switch(data.get("to"), data.get("delta")))
        if path == "/api/fs/open":
            return self._json(open_with_app(data.get("path", "")))
        if path == "/api/fs/delete":
            return self._json(delete_path(data.get("path", "")))
        if path == "/api/fs/rename":
            return self._json(rename_path(data.get("path", ""), data.get("name", "")))
        if path == "/api/fs/touch":
            p = os.path.normpath(data.get("path", ""))
            if not human_ok(p) or not p:
                return self._json({"ok": False, "error": "bad path"}, 400)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "a").close()
            return self._json({"ok": True, "path": p})
        if path == "/api/fs/write":
            return self._json(write_file(data.get("path", ""), data.get("content", "")))
        if path == "/api/fs/mkdir":
            try:
                os.makedirs(data.get("path", ""), exist_ok=True)
                return self._json({"ok": True})
            except Exception as e:
                return self._json({"ok": False, "error": str(e)}, 400)
        if path == "/api/calc":
            return self._json(calc(str(data.get("expr", ""))))
        if path == "/api/power":
            action = data.get("action")
            if action in ("reboot", "poweroff"):
                threading.Thread(target=lambda: (time.sleep(0.4), subprocess.Popen(
                    ["sudo", "-n", "systemctl", action])), daemon=True).start()
                return self._json({"ok": True})
            return self._json({"ok": False}, 400)
        if path == "/api/launch":
            app = data.get("app")
            if app == "browser":
                subprocess.Popen(["firefox-esr", "--new-instance"], start_new_session=True)
                return self._json({"ok": True})
            return self._json({"ok": False}, 400)
        if path == "/api/panel":
            pid = (data.get("id") or "").strip()
            if pid:
                PENDING_PANEL.append(pid)
            return self._json({"ok": bool(pid)})
        if path == "/api/windows/tile":
            return self._json(tile_windows())
        if path == "/api/mail/config":
            return self._json(mail_config_save(data))
        if path == "/api/net/wifi/connect":
            return self._json(wifi_connect(data.get("ssid", ""), data.get("password", "")))
        if path == "/api/net/wired/up":
            return self._json(wired_up())
        if path == "/api/app":
            return self._json(launch_exec(data.get("exec", "")))
        if path == "/api/pkg/install":
            return self._json(pkg_install(data.get("name", "")))
        if path == "/api/pkg/install-deb":
            return self._json(pkg_install_deb(data.get("path", "")))
        if path == "/api/pkg/update":
            return self._json(pkg_update())
        if path == "/api/persist":
            return self._json(persist_create(data.get("device", "")))
        if path == "/api/install/start":
            return self._json(nvi.install_start(data.get("disk", ""), data.get("confirm", "")))
        if path == "/api/install/reboot":
            return self._json(nvi.install_reboot())
        if path == "/api/stress/start":
            return self._json(nvi.stress_start(data.get("seconds", 12)))
        if path == "/api/compat":
            act = data.get("action")
            if act == "install-wine":
                return self._json(compat_install_wine())
            if act == "install-wine-persist":
                return self._json(compat_install_wine_persist())
            if act in ("run-appimage", "run-win"):
                return self._json(compat_run(act, data.get("path", "")))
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
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        with open(full, "rb") as f:
            self._send(200, f.read(), ctype, cache=False)


def list_dir(path):
    if not human_ok(path):
        path = HOME
    path = os.path.normpath(path)
    if not os.path.isdir(path):
        path = HOME
    entries = []
    try:
        for name in sorted(os.listdir(path), key=lambda n: (not os.path.isdir(os.path.join(path, n)), n.lower())):
            if name.startswith("."):
                continue
            full = os.path.join(path, name)
            try:
                st = os.stat(full)
                kind = "dir" if os.path.isdir(full) else "file"
                entries.append({"name": name, "path": full, "type": kind, "size": st.st_size})
            except OSError:
                continue
    except PermissionError:
        pass
    return {"path": path, "entries": entries[:400]}


def read_file(path):
    if not human_ok(path) or not os.path.isfile(path):
        return {"ok": False, "content": "", "error": "not a file"}
    try:
        with open(path, "rb") as f:
            raw = f.read(2 * 1024 * 1024)
        return {"ok": True, "content": raw.decode("utf-8", errors="replace")}
    except Exception as e:
        return {"ok": False, "content": "", "error": str(e)}


def write_file(path, content):
    if not human_ok(path):
        return {"ok": False, "error": "bad path"}
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return {"ok": True}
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


def desk_info():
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
    return {"current": cur, "total": total, "names": DESK_NAMES}


def desk_switch(to=None, delta=None):
    info = desk_info()
    total = info["total"]
    if to is None:
        to = info["current"] + (delta or 1)
    to = int(to) % total
    try:
        subprocess.run(["wmctrl", "-s", str(to)], timeout=4,
                       env=dict(os.environ, DISPLAY=":0"), check=False)
        return {"ok": True, "current": to, "total": total}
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
    path = os.path.normpath(path or "")
    if not human_ok(path) or path in ("/", HOME) or not os.path.exists(path):
        return {"ok": False, "error": "不能删除这个路径"}
    try:
        if os.path.isdir(path):
            os.rmdir(path)
        else:
            os.remove(path)
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def rename_path(path, name):
    path = os.path.normpath(path or "")
    name = (name or "").strip().replace("/", "_")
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
    if WEATHER_CACHE["data"] and now - WEATHER_CACHE["at"] < 600:
        return WEATHER_CACHE["data"]
    lat, lon = CITY_COORDS.get(city, CITY_COORDS["扬州"])
    fallback = {"ok": True, "source": "sample", "city": city, "temp": 12, "cond": "多云",
                "wind": 8, "hum": 62, "updated": "示例数据"}
    try:
        import urllib.request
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
    except Exception:
        return None
    if not name or not exec_ or nodisplay:
        return None
    return {"id": os.path.basename(fp)[:-8], "name": name, "exec": exec_,
            "icon": icon_name, "desc": comment or "", "path": fp}


def desktop_apps(root, limit=200):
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
        except Exception:
            pass
        wins.append(wid)
    n = len(wins)
    if not n:
        return {"ok": True, "count": 0}
    cols = n if n <= 3 else (2 if n <= 4 else 3)
    rows = (n + cols - 1) // cols
    pad, gap, top = 28, 16, 58
    bottom = 48 + 10              # 任务栏占位，平铺不得侵入
    avail_h = H - top - bottom
    avail_w = W - pad * 2
    w = min(920, (avail_w - gap * (cols - 1)) // cols)
    h = min(600, (avail_h - gap * (rows - 1)) // rows)
    total_w = cols * w + gap * (cols - 1)
    x0 = max(pad, (W - total_w) // 2)
    for i, wid in enumerate(wins):
        r, c = divmod(i, cols)
        _place_id(wid, x0 + c * (w + gap), top + r * (h + gap), w, h, env, tries=2)
    return {"ok": True, "count": n}


def launch_exec(cmd):
    """尽快拉起应用：不再在启动前同步跑 wmctrl（旧逻辑最多阻塞 5 秒），
    窗口位置交给 Openbox 的 Smart 放置，避免 2.5 秒后的轮询抖动。"""
    cmd = (cmd or "").strip()
    if not cmd:
        return {"ok": False, "error": "empty"}
    cmd = re.sub(r"%[fFuUdDnNickvm]", "", cmd).strip()
    env = dict(os.environ)
    env.setdefault("DISPLAY", ":0")
    try:
        subprocess.Popen(cmd, shell=True, start_new_session=True, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}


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
def compat_status():
    apps = []
    if os.path.isdir(APP_ROOT):
        apps = sorted(x for x in os.listdir(APP_ROOT) if not x.startswith("."))
    wine = shutil.which("wine64") or shutil.which("wine") or ""
    pw = os.path.join(APP_ROOT, "wine", "usr", "bin", "wine")
    if os.path.exists(pw):
        wine = pw + "（数据盘）"
    return {"ok": True, "apps": apps, "app_count": len(apps),
            "wine": wine, "display": os.environ.get("DISPLAY", ":0"),
            "apps_root": APP_ROOT}


def compat_install_wine():
    code, out = sh(["sudo", "-n", "apt-get", "install", "-y", "wine64"], timeout=1200)
    ok = code == 0 and (shutil.which("wine64") or shutil.which("wine"))
    return {"ok": bool(ok), "log": out[-2000:]}


def compat_install_wine_persist():
    code, out = sh(["sudo", "-n", "/usr/bin/nova-compat", "install-wine-persist"], timeout=2400)
    wine = os.path.join(APP_ROOT, "wine", "usr", "bin", "wine")
    return {"ok": code == 0 and os.path.exists(wine), "log": out[-2500:],
            "path": os.path.join(APP_ROOT, "wine")}


def compat_run(kind, path):
    path = (path or "").strip()
    if not path or not os.path.exists(path):
        return {"ok": False, "error": "文件不存在"}
    sub = "appimage" if kind == "run-appimage" else "win"
    env = dict(os.environ); env.setdefault("DISPLAY", ":0")
    try:
        subprocess.Popen(["/usr/bin/nova-compat", sub, path], start_new_session=True, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"ok": True}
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


def main():
    ensure_desktop_dir()
    mimetypes.add_type("application/javascript", ".js")
    mimetypes.add_type("text/css", ".css")
    mimetypes.add_type("image/svg+xml", ".svg")
    httpd = ThreadingHTTPServer(BIND, Handler)
    httpd.daemon_threads = True
    print(f"nova shell server on http://{BIND[0]}:{BIND[1]}", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
