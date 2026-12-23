#!/usr/bin/env python3
"""ploxOS 文件互传（v4.22 Relay）.

零依赖实现，三件事：
1. 局域网发现：UDP 广播（默认端口 45899）寻找其它 ploxOS 设备，也支持手动添加 IP:端口。
2. 浏览器互传页：在 0.0.0.0:8799 提供手机/电脑可直接打开的拖拽上传页面，凭 6 位接收码上传。
3. 点对点发送：本机后台线程把文件流式 POST 给对端，对端按接收码校验后原子落入 ~/Downloads/互传。

安全：接收端每次验证 6 位接收码（常量时间比较），同一 IP 连续错 5 次锁 30 秒；
文件名只保留 basename 并过滤控制字符；先写 .part 再原子改名，不会覆盖已有文件。
"""

import hmac
import html
import http.client
import json
import os
import re
import secrets
import shutil
import socket
import threading
import time
import tempfile
import zipfile
import urllib.parse
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = "1.0"

# 可在 configure() 里覆盖
HOME = "/home/nova"
STATE_DIR = ""
INBOX = ""
PORT = 8799
DISC_PORT = 45899
DISCOVERY = True
MAX_FILE = 4 * 1024 * 1024 * 1024
CHUNK = 512 * 1024
PEER_TIMEOUT = 15.0
BIND_IP = ""
IFACE = ""

_configured = False
_state_lock = threading.RLock()
_jobs_lock = threading.Lock()
_inbox_lock = threading.Lock()
_fail_lock = threading.Lock()
_probe_lock = threading.Lock()
_probing = set()

_state = {"device_id": "", "name": "", "code": "", "manual_peers": [],
          "port": PORT, "disc_port": DISC_PORT, "bind_ip": "", "iface": ""}
_peers = {}          # remote device_id -> {id,name,ip,port,last_seen,manual}
_jobs = OrderedDict()  # job_id -> job dict
_received = []       # newest first
_fails = {}          # ip -> {"n": int, "until": float}
_service = None
_service_thread = None
_disc_thread = None
_maint_thread = None
_stop = threading.Event()


class TransferError(Exception):
    def __init__(self, message, code=400):
        super().__init__(message)
        self.message = message
        self.code = code


# --------------------------------------------------------------------------
# 配置与持久化
# --------------------------------------------------------------------------
def _atomic_write_json(path, obj):
    d = os.path.dirname(path) or "."
    tmp = os.path.join(d, ".%s.%s.tmp" % (os.path.basename(path), secrets.token_hex(4)))
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        try:
            if os.path.exists(tmp):
                os.unlink(tmp)
        except OSError:
            pass


def _sanitize_device_name(name):
    s = re.sub(r"[\x00-\x1f\x7f]", "", str(name or "")).strip()
    return s[:32]


def _new_code():
    return "%06d" % secrets.randbelow(1000000)


def _load_state_locked():
    path = os.path.join(STATE_DIR, "state.json")
    raw = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            raw = {}
    except FileNotFoundError:
        raw = {}
    except Exception:
        # 损坏的状态文件先挪走留证，再重建，避免互传整体不可用
        try:
            os.replace(path, path + ".bad.%d" % int(time.time()))
        except OSError:
            pass
        raw = {}
    did = re.sub(r"[^a-f0-9]", "", str(raw.get("device_id") or "").lower())[:12]
    if len(did) < 8:
        did = secrets.token_hex(6)
    name = _sanitize_device_name(raw.get("name")) or _sanitize_device_name(
        "ploxOS-%s" % (socket.gethostname() or "device")[:12]) or "ploxOS"
    code = str(raw.get("code") or "")
    if not re.fullmatch(r"\d{6}", code):
        code = _new_code()
    manual = []
    for item in raw.get("manual_peers") or []:
        if isinstance(item, str) and _parse_addr(item) and item not in manual:
            manual.append(item)
    bind_ip = str(raw.get("bind_ip") or "")
    if bind_ip and not re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", bind_ip):
        bind_ip = ""
    iface = str(raw.get("iface") or "")
    if iface and not re.fullmatch(r"[A-Za-z0-9_.:-]{1,20}", iface):
        iface = ""
    try:
        sport = int(raw.get("port") or PORT)
        if not (1024 <= sport <= 65535):
            sport = PORT
    except Exception:
        sport = PORT
    try:
        sdisc = int(raw.get("disc_port") or DISC_PORT)
        if not (1024 <= sdisc <= 65535):
            sdisc = DISC_PORT
    except Exception:
        sdisc = DISC_PORT
    _state.update(device_id=did, name=name, code=code, manual_peers=manual[:16],
                  bind_ip=bind_ip, iface=iface, port=sport, disc_port=sdisc)
    _ensure_state_saved_locked()


def _ensure_state_saved_locked():
    try:
        os.makedirs(STATE_DIR, mode=0o700, exist_ok=True)
        _atomic_write_json(os.path.join(STATE_DIR, "state.json"), {
            "device_id": _state["device_id"],
            "name": _state["name"],
            "code": _state["code"],
            "manual_peers": _state["manual_peers"],
            "bind_ip": _state.get("bind_ip", ""),
            "iface": _state.get("iface", ""),
            "port": _state.get("port", PORT),
            "disc_port": _state.get("disc_port", DISC_PORT),
        })
        try:
            os.chmod(os.path.join(STATE_DIR, "state.json"), 0o600)
        except OSError:
            pass
    except Exception:
        pass


def _load_received_locked():
    global _received
    path = os.path.join(STATE_DIR, "received.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            _received = [x for x in data if isinstance(x, dict) and x.get("file")][:200]
            return
    except Exception:
        pass
    _received = []


def _save_received_locked():
    try:
        os.makedirs(STATE_DIR, mode=0o700, exist_ok=True)
        _atomic_write_json(os.path.join(STATE_DIR, "received.json"), _received[:200])
    except Exception:
        pass


def configure(home=None, port=None, disc_port=None, discovery=None, inbox=None, state_dir=None):
    """初始化目录并加载状态；由 server.py 的 main() 调用，也可单独用于测试。"""
    global HOME, STATE_DIR, INBOX, PORT, DISC_PORT, DISCOVERY, MAX_FILE, _configured, BIND_IP, IFACE
    HOME = home or os.environ.get("PLOXOS_HOME") or HOME
    STATE_DIR = state_dir or os.environ.get("PLOXOS_TRANSFER_DIR") or os.path.join(
        HOME, ".config", "ploxos", "transfer")
    INBOX = inbox or os.environ.get("PLOXOS_TRANSFER_INBOX") or os.path.join(
        HOME, "Downloads", "互传")
    env_bind = os.environ.get("PLOXOS_TRANSFER_BIND")
    env_iface = os.environ.get("PLOXOS_TRANSFER_IFACE")
    PORT = int(port or os.environ.get("PLOXOS_TRANSFER_PORT") or 0)
    DISC_PORT = int(disc_port or os.environ.get("PLOXOS_TRANSFER_DISC_PORT") or 0)
    if discovery is None:
        discovery = os.environ.get("PLOXOS_TRANSFER_DISC", "1") != "0"
    DISCOVERY = bool(discovery)
    try:
        MAX_FILE = int(os.environ.get("PLOXOS_TRANSFER_MAX") or MAX_FILE)
    except ValueError:
        pass
    try:
        os.makedirs(STATE_DIR, mode=0o700, exist_ok=True)
        os.makedirs(INBOX, mode=0o755, exist_ok=True)
    except Exception:
        pass
    with _state_lock:
        _load_state_locked()
        if not port:
            PORT = int(_state.get("port") or PORT)
        if not disc_port:
            DISC_PORT = int(_state.get("disc_port") or DISC_PORT)
        if not env_bind:
            BIND_IP = _state.get("bind_ip", "")
        if not env_iface:
            IFACE = _state.get("iface", "")
    with _inbox_lock:
        _load_received_locked()
    _configured = True


def _require_configured():
    if not _configured:
        configure()


# --------------------------------------------------------------------------
# 网络地址工具
# --------------------------------------------------------------------------
def _all_iface_ipv4s():
    items = []
    try:
        import fcntl
        import struct
        for _idx, name in socket.if_nameindex():
            s = None
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                ifreq = struct.pack("256s", name[:15].encode("utf-8", "ignore"))
                res = fcntl.ioctl(s.fileno(), 0x8915, ifreq)  # SIOCGIFADDR
                ip = socket.inet_ntoa(res[20:24])
                if ip and not ip.startswith("127.") and not ip.startswith("169.254."):
                    items.append((name, ip))
            except Exception:
                pass
            finally:
                try:
                    if s:
                        s.close()
                except Exception:
                    pass
    except Exception:
        pass
    if not items:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(0.3)
            s.connect(("10.255.255.255", 1))
            ip = s.getsockname()[0]
            s.close()
            if ip and not ip.startswith("127.") and not ip.startswith("169.254."):
                items.append(("default", ip))
        except Exception:
            pass
    return items


def interfaces():
    out = []
    seen = set()
    for name, ip in _all_iface_ipv4s():
        if name in seen:
            continue
        seen.add(name)
        out.append({"name": name, "ip": ip, "selected": (not IFACE or IFACE == name),
                    "bind_match": (not BIND_IP or BIND_IP == ip)})
    return out


def _iface_ipv4s():
    items = _all_iface_ipv4s()
    if IFACE:
        items = [x for x in items if x[0] == IFACE]
    ips = []
    for _n, ip in items:
        if BIND_IP and ip != BIND_IP:
            continue
        if ip not in ips:
            ips.append(ip)
    if BIND_IP and BIND_IP not in ips:
        ips.append(BIND_IP)
    return ips

def _broadcast_targets():
    out = ["255.255.255.255"]
    for ip in _iface_ipv4s():
        parts = ip.split(".")
        if len(parts) == 4 and not ip.startswith("169.254."):
            b = ".".join(parts[:3] + ["255"])
            if b not in out:
                out.append(b)
    return out


def _parse_addr(addr):
    """解析 'ip:port' / 'ip' / 'host:port' → (host, port) 或 None。"""
    a = str(addr or "").strip()
    a = re.sub(r"^https?://", "", a, flags=re.I).strip("/")
    if not a or len(a) > 80 or any(c in a for c in " /\\@?#"):
        return None
    port = PORT
    host = a
    if a.count(":") == 1:
        host, p = a.rsplit(":", 1)
        if not p.isdigit():
            return None
        port = int(p)
    if not host or not (1 <= port <= 65535):
        return None
    if not re.fullmatch(r"[A-Za-z0-9.\-]{1,64}", host):
        return None
    return host, port


def _http_json(ip, port, path, timeout=1.5):
    conn = None
    try:
        conn = http.client.HTTPConnection(ip, port, timeout=timeout)
        conn.request("GET", path, headers={"Connection": "close"})
        r = conn.getresponse()
        body = r.read(65536)
        if r.status != 200:
            return None
        data = json.loads(body.decode("utf-8", "replace"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None
    finally:
        try:
            if conn:
                conn.close()
        except Exception:
            pass


def _probe_peer(ip, port, timeout=1.8):
    data = _http_json(ip, port, "/ping", timeout)
    if not data or data.get("plox") != "transfer":
        return None
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,32}", str(data.get("id") or "")):
        return None
    try:
        pport = int(data.get("port") or port)
    except Exception:
        pport = port
    return {
        "id": str(data["id"]),
        "name": _sanitize_device_name(data.get("name")) or "ploxOS",
        "ip": ip,
        "port": pport if 1 <= pport <= 65535 else port,
    }


# --------------------------------------------------------------------------
# 状态 / 设备信息
# --------------------------------------------------------------------------
def _upsert_peer(payload, ip, manual=False):
    if not isinstance(payload, dict) or payload.get("plox") != "transfer":
        return None
    pid = str(payload.get("id") or "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,32}", pid) or pid == _state.get("device_id"):
        return None
    if not ip or ip in ("0.0.0.0", "::"):
        return None
    try:
        port = int(payload.get("port") or PORT)
    except Exception:
        port = PORT
    if not (1 <= port <= 65535):
        return None
    name = _sanitize_device_name(payload.get("name")) or "ploxOS"
    now = time.time()
    with _state_lock:
        old = _peers.get(pid) or {}
        _peers[pid] = {
            "id": pid, "name": name, "ip": ip, "port": port,
            "last_seen": now, "manual": bool(manual or old.get("manual")),
        }
        # 控制表大小：自动发现的离线设备最多保留 40 个
        if len(_peers) > 60:
            stale = sorted(_peers.values(), key=lambda p: p.get("last_seen", 0))
            for p in stale:
                if len(_peers) <= 40:
                    break
                if not p.get("manual") and now - p.get("last_seen", 0) > 60:
                    _peers.pop(p["id"], None)
        return dict(_peers[pid])


def status():
    _require_configured()
    now = time.time()
    with _state_lock:
        did, name, code = _state["device_id"], _state["name"], _state["code"]
        online = sum(1 for p in _peers.values() if now - p.get("last_seen", 0) < PEER_TIMEOUT)
        manual = list(_state["manual_peers"])
    with _inbox_lock:
        rc = len(_received)
        rb = sum(int(x.get("size") or 0) for x in _received)
    urls = ["http://%s:%d/" % (ip, PORT) for ip in _iface_ipv4s()]
    return {
        "ok": True, "version": VERSION, "id": did, "name": name, "code": code,
        "port": PORT, "disc_port": DISC_PORT, "bind_ip": BIND_IP, "iface": IFACE,
        "interfaces": interfaces(),
        "discovery": DISCOVERY,
        "urls": urls, "addresses": urls,
        "inbox": INBOX, "received_count": rc, "received_bytes": rb,
        "peer_count": online, "manual_peers": manual,
        "running": bool(_service is not None),
    }


def peers():
    _require_configured()
    now = time.time()
    with _state_lock:
        items = [dict(p) for p in _peers.values()]
    # 手动添加过但当前离线/尚未探测成功的，也在列表里保留一条占位（不显示为在线）
    with _state_lock:
        manual_addrs = list(_state["manual_peers"])
    known_addrs = {"%s:%d" % (p["ip"], p["port"]) for p in items}
    for a in manual_addrs:
        if a not in known_addrs:
            parsed = _parse_addr(a)
            if parsed:
                items.append({"id": "manual:" + a, "name": "离线设备", "ip": parsed[0],
                              "port": parsed[1], "last_seen": 0, "manual": True,
                              "placeholder": True})
    for p in items:
        p["online"] = (now - p.get("last_seen", 0)) < PEER_TIMEOUT and not p.get("placeholder")
        p["self"] = False
    items.sort(key=lambda p: (not p["online"], p.get("name", "").lower()))
    return items


def jobs():
    now = time.time()
    with _jobs_lock:
        # 清理：保留最近 40 条，超过 1 小时的旧任务移除
        while len(_jobs) > 40:
            _jobs.popitem(last=False)
        for jid in list(_jobs.keys()):
            j = _jobs[jid]
            if j.get("state") in ("done", "error") and now - j.get("ended", now) > 3600:
                _jobs.pop(jid, None)
        return [dict(j) for j in reversed(_jobs.values())]


def received():
    with _inbox_lock:
        return [dict(x) for x in _received[:200]]


def reset_code():
    with _state_lock:
        _state["code"] = _new_code()
        _ensure_state_saved_locked()
        code = _state["code"]
    with _fail_lock:
        _fails.clear()
    return {"ok": True, "code": code}


def set_name(name):
    n = _sanitize_device_name(name)
    if not n or len(n) < 2:
        raise TransferError("设备名称至少 2 个字符", 400)
    with _state_lock:
        _state["name"] = n
        _ensure_state_saved_locked()
    return {"ok": True, "name": n}


def update_settings(payload):
    """修改互传网卡 / 固定端口 / 固定监听地址；端口变更立即重绑服务。"""
    global PORT, DISC_PORT, BIND_IP, IFACE
    if not isinstance(payload, dict):
        raise TransferError("参数无效", 400)
    new_port = PORT
    new_disc = DISC_PORT
    new_bind = BIND_IP
    new_iface = IFACE
    if "port" in payload and str(payload.get("port")).strip() != "":
        try:
            new_port = int(payload.get("port"))
        except Exception:
            raise TransferError("端口必须是数字", 400)
        if not (1024 <= new_port <= 65535):
            raise TransferError("端口范围 1024–65535（避免占用系统端口）", 400)
        if new_port == 8765:
            raise TransferError("8765 是系统桌面服务端口，请换一个端口", 400)
    if "disc_port" in payload and str(payload.get("disc_port")).strip() != "":
        try:
            new_disc = int(payload.get("disc_port"))
        except Exception:
            raise TransferError("发现端口必须是数字", 400)
        if not (1024 <= new_disc <= 65535):
            raise TransferError("发现端口范围 1024–65535", 400)
    if "bind_ip" in payload:
        new_bind = str(payload.get("bind_ip") or "").strip()
        if new_bind and not re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", new_bind):
            raise TransferError("监听地址格式应为 IPv4，如 192.168.1.20，或留空自动", 400)
    if "iface" in payload:
        new_iface = str(payload.get("iface") or "").strip()
        if new_iface and not re.fullmatch(r"[A-Za-z0-9_.:-]{1,20}", new_iface):
            raise TransferError("网卡名称无效", 400)
        if new_iface:
            names = [x["name"] for x in interfaces()]
            if new_iface not in names:
                raise TransferError("找不到网卡：" + new_iface, 400)

    old = (PORT, DISC_PORT, BIND_IP, IFACE)
    port_changed = (new_port != PORT or new_bind != BIND_IP)
    if new_port != PORT and _service is not None:
        try:
            srv = _TransferHTTPServer((new_bind or "0.0.0.0", new_port), TransferHandler)
            old_srv = _service
            globals()["_service"] = srv
            threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.5},
                             daemon=True, name="plox-transfer-http").start()
            try:
                old_srv.shutdown()
                old_srv.server_close()
            except Exception:
                pass
        except Exception as e:
            raise TransferError("新端口 %d 绑定失败：%s" % (new_port, str(e)[:80]), 409)
    elif new_bind != BIND_IP and _service is not None:
        # 仅监听地址变化：同样重建服务，失败则回退
        try:
            srv = _TransferHTTPServer((new_bind or "0.0.0.0", new_port), TransferHandler)
            old_srv = _service
            globals()["_service"] = srv
            threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.5},
                             daemon=True, name="plox-transfer-http").start()
            try:
                old_srv.shutdown()
                old_srv.server_close()
            except Exception:
                pass
        except Exception as e:
            PORT, DISC_PORT, BIND_IP, IFACE = old
            raise TransferError("监听地址绑定失败：%s" % str(e)[:80], 409)

    PORT, DISC_PORT, BIND_IP, IFACE = new_port, new_disc, new_bind, new_iface
    with _state_lock:
        _state.update(port=PORT, disc_port=DISC_PORT, bind_ip=BIND_IP, iface=IFACE)
        _ensure_state_saved_locked()
    # 发现线程：发现端口/网卡变化时重启 UDP 监听
    if new_disc != old[1] or new_iface != old[3] or new_bind != old[2]:
        _restart_discovery()
    return {"ok": True, "status": status(), "restarted": bool(port_changed)}

def add_peer(addr):
    _require_configured()
    parsed = _parse_addr(addr)
    if not parsed:
        raise TransferError("地址格式应为 IP 或 IP:端口，例如 192.168.1.20:8799", 400)
    host, port = parsed
    payload = None
    for h in ([host] if not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", host) else [host]):
        payload = _probe_peer(h, port, timeout=2.5)
        if payload:
            break
    if not payload:
        raise TransferError("无法连接 %s:%d：请确认对方已打开「文件互传」且在同一网络" % (host, port), 502)
    if payload["id"] == _state["device_id"]:
        raise TransferError("这是本机地址，无需添加", 400)
    addr_str = "%s:%d" % (host, payload["port"])
    _upsert_peer({"plox": "transfer", "id": payload["id"], "name": payload["name"],
                  "port": payload["port"]}, host, manual=True)
    with _state_lock:
        if addr_str not in _state["manual_peers"]:
            _state["manual_peers"].append(addr_str)
            _state["manual_peers"] = _state["manual_peers"][:16]
            _ensure_state_saved_locked()
        peer = dict(_peers.get(payload["id"]) or {})
    peer["online"] = True
    return {"ok": True, "peer": peer}


def remove_peer(key):
    key = str(key or "")
    if not key:
        raise TransferError("缺少设备标识", 400)
    removed = 0
    addr = ""
    with _state_lock:
        p = _peers.get(key)
        if p:
            addr = "%s:%d" % (p["ip"], p["port"])
            _peers.pop(key, None)
            removed += 1
        elif key in _state["manual_peers"]:
            addr = key
        if addr and addr in _state["manual_peers"]:
            _state["manual_peers"].remove(addr)
            _ensure_state_saved_locked()
            removed += 1
        elif key.startswith("manual:") and key[7:] in _state["manual_peers"]:
            _state["manual_peers"].remove(key[7:])
            _ensure_state_saved_locked()
            removed += 1
    if not removed:
        raise TransferError("未找到该设备", 404)
    return {"ok": True}


# --------------------------------------------------------------------------
# 发送
# --------------------------------------------------------------------------
def _resolve_peer(key, addr=None):
    key = str(key or "")
    now = time.time()
    with _state_lock:
        if key in _peers:
            p = dict(_peers[key])
            p["manual"] = bool(p.get("manual"))
            return p
    if key.startswith("manual:"):
        key = key[7:]
    parsed = _parse_addr(addr or key)
    if parsed:
        host, port = parsed
        payload = _probe_peer(host, port, timeout=2.0)
        if payload:
            if payload["id"] == _state["device_id"]:
                raise TransferError("不能发送给自己", 400)
            p = _upsert_peer({"plox": "transfer", "id": payload["id"], "name": payload["name"],
                              "port": payload["port"]}, host)
            if p:
                return p
    raise TransferError("找不到目标设备或设备离线，请刷新设备列表后重试", 404)


def send_file(peer_key, path, code, addr=None):
    _require_configured()
    path = str(path or "")
    temp_zip = ""
    if path.startswith("/") and os.path.isdir(path):
        base_name = os.path.basename(path.rstrip("/")) or "文件夹"
        safe = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", base_name)[:80] or "folder"
        try:
            os.makedirs(STATE_DIR, mode=0o700, exist_ok=True)
            fd, temp_zip = tempfile.mkstemp(prefix=".send-", suffix=".zip", dir=STATE_DIR)
            os.close(fd)
            with zipfile.ZipFile(temp_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
                count = 0
                for root, dirs, names in os.walk(path):
                    dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(root, d))]
                    for n in names:
                        fp = os.path.join(root, n)
                        if os.path.islink(fp):
                            continue
                        rel = os.path.relpath(fp, os.path.dirname(path.rstrip("/")))
                        z.write(fp, rel)
                        count += 1
                        if count > 20000:
                            raise TransferError("文件夹内文件过多（上限 20000 个）", 400)
        except TransferError:
            _silent_unlink(temp_zip)
            raise
        except Exception as e:
            _silent_unlink(temp_zip)
            raise TransferError("打包文件夹失败：" + str(e)[:120], 500)
        path = temp_zip
        name = safe + ".zip"
    else:
        if not path.startswith("/") or not os.path.isfile(path):
            raise TransferError("要发送的文件不存在", 400)
        name = os.path.basename(path)
    if not name:
        raise TransferError("文件名不合法", 400)
    try:
        size = os.stat(path).st_size
    except OSError as e:
        _silent_unlink(temp_zip)
        raise TransferError("无法读取文件：" + str(e), 400)
    if size > MAX_FILE:
        _silent_unlink(temp_zip)
        raise TransferError("文件超过大小上限", 413)
    code = str(code or "").strip()
    if not re.fullmatch(r"\d{6}", code):
        _silent_unlink(temp_zip)
        raise TransferError("请输入对方设备显示的 6 位接收码", 400)
    try:
        peer = _resolve_peer(peer_key, addr)
    except Exception:
        _silent_unlink(temp_zip)
        raise
    jid = secrets.token_hex(8)
    job = {
        "id": jid, "name": name, "size": size, "sent": 0, "state": "sending",
        "peer_id": peer["id"], "peer_name": peer["name"], "peer_addr": "%s:%d" % (peer["ip"], peer["port"]),
        "started": time.time(), "ended": 0, "error": "", "saved_as": "", "progress": 0,
        "resumable": True, "attempt": 1, "offset": 0, "folder": bool(temp_zip),
        "temp_zip": temp_zip,
    }
    with _jobs_lock:
        _jobs[jid] = job
        while len(_jobs) > 40:
            _jobs.popitem(last=False)
    threading.Thread(target=_send_worker, args=(
        jid, peer["ip"], peer["port"], path, name, size, code, peer["id"], peer["name"], temp_zip),
        daemon=True, name="plox-transfer-send").start()
    return {"ok": True, "job": dict(job)}


def _job_update(jid, **kw):
    cleanup = ""
    with _jobs_lock:
        j = _jobs.get(jid)
        if j is not None:
            j.update(kw)
            if kw.get("state") in ("done", "error") and j.get("temp_zip"):
                cleanup = j.get("temp_zip")
    if cleanup:
        _silent_unlink(cleanup)


def _precheck_remote(ip, port, code, size, name="", transfer_id=""):
    """发送前校验接收码与可续传偏移。"""
    conn = None
    try:
        conn = http.client.HTTPConnection(ip, port, timeout=10)
        payload = json.dumps({"code": code, "size": int(size), "name": name,
                              "transfer_id": transfer_id}).encode("utf-8")
        conn.request("POST", "/precheck", body=payload, headers={
            "Content-Type": "application/json", "Content-Length": str(len(payload)),
            "Connection": "close"})
        resp = conn.getresponse()
        raw = resp.read(8192)
        try:
            data = json.loads(raw.decode("utf-8", "replace"))
        except Exception:
            data = {}
        if not isinstance(data, dict):
            data = {}
        return resp.status, data
    except socket.timeout:
        return 0, {"error": "连接对方超时"}
    except ConnectionRefusedError:
        return 0, {"error": "对方拒绝连接（设备可能已离线）"}
    except Exception as e:
        return 0, {"error": "无法连接对方：" + str(e)[:80]}
    finally:
        try:
            if conn:
                conn.close()
        except Exception:
            pass

def _send_worker(jid, ip, port, path, name, size, code, peer_id, peer_name, temp_zip=""):
    last_err = ""
    max_attempts = 4
    for attempt in range(1, max_attempts + 1):
        conn = None
        try:
            st, pre = _precheck_remote(ip, port, code, size, name, jid)
            if st != 200 or not pre.get("ok"):
                err = pre.get("error") or ("对方拒绝接收 (%d)" % st)
                if st in (401, 403, 429, 413) or attempt >= max_attempts:
                    _job_update(jid, state="error", error=err, ended=time.time())
                    return
                last_err = err
                _job_update(jid, state="retrying", error=err, attempt=attempt, ended=0)
                time.sleep(1.2)
                continue
            offset = int(pre.get("offset") or 0)
            if offset < 0 or offset > size:
                offset = 0
            sent = offset
            _job_update(jid, state="sending", attempt=attempt, offset=offset,
                        sent=sent, error="",
                        progress=min(99, int(sent * 100 / max(1, size))) if sent < size else 99)
            with open(path, "rb") as f:
                f.seek(offset)
                conn = http.client.HTTPConnection(ip, port, timeout=30)
                conn.connect()
                try:
                    conn.sock.settimeout(60)
                except Exception:
                    pass
                headers = {
                    "Content-Length": str(size - offset),
                    "Content-Type": "application/octet-stream",
                    "X-Plox-Code": code,
                    "X-Plox-File": urllib.parse.quote(name, safe=""),
                    "X-Plox-From-Id": _state.get("device_id", ""),
                    "X-Plox-From-Name": urllib.parse.quote(_state.get("name", "ploxOS"), safe=""),
                    "X-Plox-Transfer-Id": jid,
                    "X-Plox-Offset": str(offset),
                    "X-Plox-Total-Size": str(size),
                    "Connection": "close",
                }
                conn.putrequest("POST", "/recv", skip_accept_encoding=True)
                for k, v in headers.items():
                    conn.putheader(k, v)
                conn.endheaders()
                last_push = 0.0
                while sent < size:
                    buf = f.read(min(CHUNK, size - sent))
                    if not buf:
                        raise IOError("读取本地文件时提前结束")
                    conn.send(buf)
                    sent += len(buf)
                    now = time.time()
                    if now - last_push > 0.08 or sent >= size:
                        _job_update(jid, sent=sent, offset=offset,
                                    progress=min(99, int(sent * 100 / max(1, size))) if sent < size else 99)
                        last_push = now
                resp = conn.getresponse()
                raw = resp.read(65536)
                data = {}
                try:
                    data = json.loads(raw.decode("utf-8", "replace"))
                except Exception:
                    data = {}
                if resp.status == 200 and data.get("ok"):
                    _job_update(jid, state="done", sent=size, progress=100, ended=time.time(),
                                saved_as=str(data.get("name") or data.get("saved_as") or name))
                    return
                err = data.get("error") or ("对方返回错误 (%d)" % resp.status)
                if resp.status in (401, 403):
                    err = "对方接收码不正确"
                if resp.status in (400, 401, 403, 413, 507) or attempt >= max_attempts:
                    _job_update(jid, state="error", error=err, ended=time.time())
                    return
                last_err = err
                _job_update(jid, state="retrying", error=err, attempt=attempt, ended=0,
                            sent=sent, progress=min(99, int(sent * 100 / max(1, size))))
        except (socket.timeout, ConnectionError, OSError, IOError, http.client.HTTPException) as e:
            last_err = "连接中断：" + str(e)[:100]
            if attempt >= max_attempts:
                _job_update(jid, state="error", error="传输多次中断：" + last_err, ended=time.time())
                return
            _job_update(jid, state="retrying", error=last_err + "，正在断点续传…",
                        attempt=attempt, ended=0)
        except FileNotFoundError:
            _job_update(jid, state="error", error="本地文件已不存在", ended=time.time())
            return
        except Exception as e:
            last_err = str(e)[:120]
            if attempt >= max_attempts:
                _job_update(jid, state="error", error="发送失败：" + last_err, ended=time.time())
                return
            _job_update(jid, state="retrying", error=last_err, attempt=attempt, ended=0)
        finally:
            try:
                if conn:
                    conn.close()
            except Exception:
                pass
        time.sleep(1.2)
    _job_update(jid, state="error", error=last_err or "发送失败", ended=time.time())

# --------------------------------------------------------------------------
# 接收（校验、落盘）
# --------------------------------------------------------------------------
def _fail_check(ip):
    now = time.time()
    with _fail_lock:
        if len(_fails) > 256:
            for k in [k for k, v in _fails.items() if now > v.get("until", 0) and v.get("n", 0) < 5]:
                _fails.pop(k, None)
        rec = _fails.get(ip)
        if rec and rec.get("n", 0) >= 5:
            if now < rec.get("until", 0):
                return int(rec["until"] - now) + 1
            rec["n"] = 0
            rec["until"] = 0
    return 0


def _fail_record(ip):
    now = time.time()
    with _fail_lock:
        rec = _fails.setdefault(ip, {"n": 0, "until": 0})
        rec["n"] = rec.get("n", 0) + 1
        if rec["n"] >= 5:
            rec["until"] = now + 30
        return max(0, 5 - rec["n"]) if rec["n"] < 5 else 0


def _fail_reset(ip):
    with _fail_lock:
        _fails.pop(ip, None)


def _sanitize_name(raw):
    try:
        s = urllib.parse.unquote(str(raw or ""), errors="replace")
    except Exception:
        s = str(raw or "")
    s = s.replace("\\", "/")
    s = s.split("/")[-1]
    s = re.sub(r"[\x00-\x1f\x7f]", "", s).strip().strip(".")
    s = re.sub(r"\s+", " ", s)
    if not s or s in (".", ".."):
        s = "未命名文件"
    if len(s) > 180:
        stem, ext = os.path.splitext(s)
        ext = ext[:20]
        s = stem[:180 - len(ext)] + ext
    return s


def _receive_into_inbox(rfile, length, from_name, from_id, ip):
    """把 rfile 中的 length 字节写入 INBOX，返回最终文件名。失败抛 TransferError(code=400/507)。"""
    try:
        os.makedirs(INBOX, exist_ok=True)
    except Exception as e:
        raise TransferError("无法创建接收目录：" + str(e), 500)
    try:
        free = shutil.disk_usage(INBOX).free
    except Exception:
        free = 0
    if free and free < length + 32 * 1024 * 1024:
        raise TransferError("接收方磁盘空间不足", 507)
    part = os.path.join(INBOX, ".part-%s" % secrets.token_hex(8))
    written = 0
    try:
        with open(part, "xb") as out:
            while written < length:
                chunk = rfile.read(min(CHUNK, length - written))
                if not chunk:
                    raise TransferError("上传中断：收到的数据不完整", 400)
                out.write(chunk)
                written += len(chunk)
            out.flush()
        return part
    except TransferError:
        _silent_unlink(part)
        raise
    except (socket.timeout, TimeoutError):
        _silent_unlink(part)
        raise TransferError("接收超时", 408)
    except OSError as e:
        _silent_unlink(part)
        raise TransferError("写入失败：" + str(e)[:100], 507)


def _silent_unlink(path):
    try:
        if path and os.path.exists(path):
            os.unlink(path)
    except OSError:
        pass


def _place_in_inbox(part, raw_name, size, from_name, from_id, ip=""):
    base = _sanitize_name(raw_name)
    stem, ext = os.path.splitext(base)
    if len(ext) > 20:
        stem, ext = base, ""
    with _inbox_lock:
        final = None
        final_name = base
        for i in range(0, 10000):
            cand = base if i == 0 else "%s (%d)%s" % (stem, i, ext)
            target = os.path.join(INBOX, cand)
            try:
                os.link(part, target)   # 原子且不覆盖已有文件
                _silent_unlink(part)
                final = target
                final_name = cand
                break
            except FileExistsError:
                continue
            except OSError:
                # 文件系统不支持硬链接时回退到 exists + rename
                if os.path.exists(target):
                    continue
                os.replace(part, target)
                final = target
                final_name = cand
                break
        if not final:
            _silent_unlink(part)
            raise TransferError("同名文件过多，无法保存", 409)
        rec = {
            "name": final_name, "file": final_name, "size": int(size),
            "from": _sanitize_device_name(from_name) or "未知设备",
            "from_id": str(from_id or "")[:32], "from_ip": ip, "ts": time.time(),
        }
        _received.insert(0, rec)
        del _received[200:]
        _save_received_locked()
        try:
            os.chmod(final, 0o644)
        except OSError:
            pass
        return final_name


def delete_received(filename):
    name = str(filename or "")
    if not name or "/" in name or "\\" in name or name in (".", "..") or "\x00" in name:
        raise TransferError("文件名不合法", 400)
    inbox_real = os.path.realpath(INBOX)
    target = os.path.realpath(os.path.join(INBOX, name))
    if not target.startswith(inbox_real + os.sep):
        raise TransferError("路径不合法", 400)
    removed = False
    with _inbox_lock:
        if os.path.isfile(target):
            try:
                os.unlink(target)
                removed = True
            except OSError as e:
                raise TransferError("删除失败：" + str(e)[:80], 500)
        before = len(_received)
        _received[:] = [x for x in _received if x.get("file") != name]
        if removed or len(_received) != before:
            _save_received_locked()
    if not removed:
        raise TransferError("文件不存在", 404)
    return {"ok": True}


# --------------------------------------------------------------------------
# 浏览器上传页
# --------------------------------------------------------------------------
_UPLOAD_PAGE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ploxOS 文件互传</title>
<style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;font-family:-apple-system,"Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif;
background:linear-gradient(155deg,#eef2ff 0%,#f7f4ff 45%,#eaf7ff 100%);color:#1d2433;display:flex;align-items:flex-start;justify-content:center;padding:28px 14px}
.wrap{width:100%;max-width:560px;display:flex;flex-direction:column;gap:14px}
.hero{display:flex;align-items:center;gap:12px;padding:4px 6px}
.logo{width:52px;height:52px;border-radius:16px;background:linear-gradient(150deg,#7c8cff,#4b47e0);display:grid;place-items:center;box-shadow:0 10px 24px rgba(75,71,224,.3);flex:none}
.logo svg{width:26px;height:26px;stroke:#fff;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
h1{font-size:19px;margin:0}.sub{font-size:12.5px;color:#5b6579;margin-top:3px;line-height:1.5}
.card{background:rgba(255,255,255,.82);border:1px solid rgba(120,140,175,.22);border-radius:20px;padding:16px;box-shadow:0 10px 30px rgba(70,90,150,.08);display:flex;flex-direction:column;gap:11px}
label{font-size:12.5px;color:#4d5870}
.code{width:100%;padding:12px 14px;border-radius:13px;border:1px solid rgba(120,140,175,.32);background:#fff;font-size:22px;letter-spacing:8px;text-align:center;font-weight:700;outline:none;font-family:ui-monospace,Menlo,Consolas,monospace}
.code:focus{border-color:#5b62ff;box-shadow:0 0 0 3px rgba(91,98,255,.16)}
.drop{border:1.5px dashed rgba(91,98,255,.45);border-radius:16px;padding:22px 12px;text-align:center;cursor:pointer;background:rgba(91,98,255,.045);transition:.15s}
.drop:hover,.drop.over{background:rgba(91,98,255,.11);border-color:#5b62ff}
.drop b{display:block;font-size:14px;margin-bottom:4px}.drop span{font-size:12px;color:#66718a}
.btn{border:0;border-radius:13px;padding:11px 16px;font-size:14px;font-family:inherit;cursor:pointer;background:linear-gradient(135deg,#5b62ff,#4b47e0);color:#fff;font-weight:600;box-shadow:0 8px 20px rgba(75,71,224,.26)}
.btn:disabled{opacity:.55;cursor:default}
.files{display:flex;flex-direction:column;gap:8px}
.file{background:rgba(255,255,255,.9);border:1px solid rgba(120,140,175,.2);border-radius:14px;padding:10px 12px}
.file .top{display:flex;justify-content:space-between;gap:8px;font-size:13px}.file .name{font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.bar{height:6px;border-radius:99px;background:rgba(91,98,255,.12);overflow:hidden;margin-top:8px}
.bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#5b62ff,#49b7ff);border-radius:99px;transition:width .15s}
.st{font-size:12px;margin-top:6px;color:#5b6579}.st.ok{color:#148a57}.st.err{color:#c0392b}
.foot{font-size:11.5px;color:#7a859c;text-align:center;line-height:1.6;padding:0 6px}
</style></head><body><div class="wrap">
<div class="hero"><div class="logo"><svg viewBox="0 0 24 24"><path d="M4 8h15"/><path d="M15 4l4 4-4 4"/><path d="M20 16H5"/><path d="M9 12l-4 4 4 4"/></svg></div>
<div><h1>给「__DEVICE__」传文件</h1><div class="sub">ploxOS 文件互传 · 请在下方输入对方设备上显示的 6 位接收码</div></div></div>
<div class="card">
<label for="code">接收码</label>
<input id="code" class="code" inputmode="numeric" maxlength="6" placeholder="······" autocomplete="off">
<div class="drop" id="drop"><b>点击选择文件，或把文件拖到这里</b><span>支持一次选择多个文件，逐个上传并显示进度</span></div>
<input type="file" id="picker" multiple hidden>
<button class="btn" id="go" disabled>开始上传</button>
<div class="files" id="list"></div>
</div>
<div class="foot">文件会保存到对方设备的「下载 / 互传」文件夹，不会经过互联网。<br>ploxOS v4.22 · 文件互传</div>
</div><script>
const $=s=>document.querySelector(s);
const codeEl=$('#code'),pick=$('#picker'),drop=$('#drop'),go=$('#go'),list=$('#list');
let picked=[];
try{codeEl.value=localStorage.getItem('plox.transfer.code')||''}catch(e){}
function refresh(){go.disabled=!picked.length;go.textContent=picked.length?('开始上传 ('+picked.length+')'):'开始上传'}
drop.onclick=()=>pick.click();
pick.onchange=()=>{picked=[...pick.files];refresh()};
['dragenter','dragover'].forEach(ev=>drop.addEventListener(ev,e=>{e.preventDefault();drop.classList.add('over')}));
['dragleave','drop'].forEach(ev=>drop.addEventListener(ev,e=>{e.preventDefault();drop.classList.remove('over')}));
drop.addEventListener('drop',e=>{if(e.dataTransfer&&e.dataTransfer.files.length){picked=[...e.dataTransfer.files];refresh()}});
function fmt(n){if(n<1024)return n+' B';if(n<1048576)return (n/1024).toFixed(1)+' KB';return (n/1048576).toFixed(1)+' MB'}
async function upload(file){
  const row=document.createElement('div');row.className='file';
  row.innerHTML='<div class="top"><span class="name"></span><span>'+fmt(file.size)+'</span></div><div class="bar"><i></i></div><div class="st">等待上传…</div>';
  row.querySelector('.name').textContent=file.name;list.prepend(row);
  const bar=row.querySelector('.bar i'),st=row.querySelector('.st');
  return new Promise(res=>{
    const x=new XMLHttpRequest();x.open('POST','/recv');x.timeout=0;
    x.setRequestHeader('X-Plox-Code',codeEl.value.trim());
    x.setRequestHeader('X-Plox-File',encodeURIComponent(file.name));
    x.setRequestHeader('X-Plox-From-Name',encodeURIComponent('浏览器'));
    x.setRequestHeader('Content-Type','application/octet-stream');
    x.upload.onprogress=e=>{if(e.lengthComputable){const p=e.loaded/e.total*100;bar.style.width=p.toFixed(1)+'%';st.textContent='上传中 '+p.toFixed(0)+'%';}};
    x.onload=()=>{let j={};try{j=JSON.parse(x.responseText)}catch(e){}
      if(x.status===200&&j.ok){bar.style.width='100%';st.className='st ok';st.textContent='已保存为 '+j.name;try{localStorage.setItem('plox.transfer.code',codeEl.value.trim())}catch(e){}}
      else{st.className='st err';st.textContent=(j&&j.error)||('上传失败 ('+x.status+')');bar.style.background='#e57373'}
      res()};
    x.onerror=()=>{st.className='st err';st.textContent='网络错误，请确认仍连接同一局域网';res()};
    x.ontimeout=()=>{st.className='st err';st.textContent='上传超时';res()};
    x.send(file);
  });
}
go.onclick=async()=>{
  const c=codeEl.value.trim();
  if(!/^[0-9]{6}$/.test(c)){alert('请输入 6 位数字接收码');codeEl.focus();return}
  go.disabled=true;
  for(const f of picked){go.textContent='正在上传 '+f.name+'…';await upload(f)}
  go.disabled=false;picked=[];pick.value='';refresh();go.textContent='全部完成 ✓';
};
refresh();
</script></body></html>
"""


class _TransferHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128


class TransferHandler(BaseHTTPRequestHandler):
    server_version = "ploxOS-Transfer/1.0"
    protocol_version = "HTTP/1.1"
    timeout = 120

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8", close=True):
        if isinstance(body, str):
            body = body.encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            if close:
                self.send_header("Connection", "close")
                self.close_connection = True
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, OSError):
            self.close_connection = True

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/ping":
            st = status()
            return self._json(200, {"ok": True, "plox": "transfer", "v": 1, "id": st["id"],
                                    "name": st["name"], "port": st["port"]})
        if path in ("/", "/index.html"):
            with _state_lock:
                dev = html.escape(_state.get("name") or "ploxOS")
            return self._send(200, _UPLOAD_PAGE.replace("__DEVICE__", dev), "text/html; charset=utf-8")
        if path == "/favicon.ico":
            return self._send(204, b"", "image/x-icon")
        return self._json(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/precheck":
            try:
                return self._precheck()
            except TransferError as e:
                return self._json(e.code, {"ok": False, "error": e.message})
        if path not in ("/recv", "/upload"):
            return self._json(404, {"ok": False, "error": "not found"})
        try:
            self._recv()
        except TransferError as e:
            try:
                self._json(e.code, {"ok": False, "error": e.message})
            except Exception:
                pass
            self.close_connection = True
        except (ConnectionError, socket.timeout, TimeoutError):
            self.close_connection = True
        except Exception as e:
            try:
                self._json(500, {"ok": False, "error": "接收失败：" + str(e)[:100]})
            except Exception:
                pass
            self.close_connection = True

    def _precheck(self):
        ip = self.client_address[0] if self.client_address else "?"
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            raise TransferError("Content-Length 不合法", 400)
        if length < 0 or length > 4096:
            raise TransferError("请求过大", 413)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            raise TransferError("请求格式错误", 400)
        if not isinstance(data, dict):
            raise TransferError("请求格式错误", 400)
        wait = _fail_check(ip)
        if wait:
            raise TransferError("尝试次数过多，请 %d 秒后再试" % wait, 429)
        code = str(data.get("code") or "").strip()
        with _state_lock:
            expect = _state.get("code") or ""
        if not expect or not hmac.compare_digest(code, expect):
            left = _fail_record(ip)
            msg = "接收码不正确" if left else "接收码不正确，已锁定 30 秒"
            raise TransferError(msg, 403)
        _fail_reset(ip)
        try:
            size = int(data.get("size") or 0)
        except Exception:
            size = 0
        if size > MAX_FILE:
            raise TransferError("文件超过接收大小上限", 413)
        tid = str(data.get("transfer_id") or "")
        offset = 0
        if re.fullmatch(r"[a-f0-9]{8,32}", tid) and size:
            pp = os.path.join(INBOX, ".resume-%s.part" % tid)
            try:
                if os.path.isfile(pp):
                    offset = os.path.getsize(pp)
                    if offset > size:
                        offset = 0
            except OSError:
                offset = 0
        return self._json(200, {"ok": True, "name": _sanitize_name(data.get("name") or ""),
                                "offset": offset, "resume_supported": True})

    def _recv(self):
        ip = self.client_address[0] if self.client_address else "?"
        try:
            self.connection.settimeout(60)
        except Exception:
            pass
        code = str(self.headers.get("X-Plox-Code") or "").strip()
        wait = _fail_check(ip)
        if wait:
            raise TransferError("尝试次数过多，请 %d 秒后再试" % wait, 429)
        with _state_lock:
            expect = _state.get("code") or ""
        if not expect or not hmac.compare_digest(code, expect):
            left = _fail_record(ip)
            msg = "接收码不正确" if left else "接收码不正确，已锁定 30 秒"
            raise TransferError(msg, 403)
        _fail_reset(ip)
        raw_len = self.headers.get("Content-Length")
        if raw_len is None:
            raise TransferError("缺少 Content-Length", 411)
        try:
            length = int(raw_len)
        except ValueError:
            raise TransferError("Content-Length 不合法", 400)
        if length < 0:
            raise TransferError("Content-Length 不合法", 400)
        if length > MAX_FILE:
            raise TransferError("文件超过接收大小上限", 413)
        raw_name = self.headers.get("X-Plox-File") or self.headers.get("X-Filename") or "未命名文件"
        from_name = self.headers.get("X-Plox-From-Name") or ""
        try:
            from_name = urllib.parse.unquote(from_name)
        except Exception:
            pass
        from_id = self.headers.get("X-Plox-From-Id") or ""
        tid = str(self.headers.get("X-Plox-Transfer-Id") or "")
        if re.fullmatch(r"[a-f0-9]{8,32}", tid):
            return self._recv_resume_resp(raw_name, length, from_name, from_id, ip, tid)
        part = _receive_into_inbox(self.rfile, length, from_name, from_id, ip)
        final_name = _place_in_inbox(part, raw_name, length, from_name, from_id, ip)
        return self._json(200, {"ok": True, "name": final_name, "saved_as": final_name,
                                "size": length, "from": _sanitize_device_name(from_name) or ip})

    def _recv_resume_resp(self, raw_name, length, from_name, from_id, ip, tid):
        try:
            offset = int(self.headers.get("X-Plox-Offset") or 0)
            total = int(self.headers.get("X-Plox-Total-Size") or (offset + length))
        except ValueError:
            raise TransferError("续传参数不合法", 400)
        if offset < 0 or total < 0 or total > MAX_FILE or length != total - offset:
            raise TransferError("续传长度不匹配", 400)
        try:
            os.makedirs(INBOX, exist_ok=True)
        except Exception as e:
            raise TransferError("无法创建接收目录：" + str(e), 500)
        try:
            free = shutil.disk_usage(INBOX).free
        except Exception:
            free = 0
        if free and free < length + 32 * 1024 * 1024:
            raise TransferError("接收方磁盘空间不足", 507)
        part = os.path.join(INBOX, ".resume-%s.part" % tid)
        # 若本端已有进度与对方不同（对方重试但本地 .part 更长/更短），以本地文件大小为准要求重传
        try:
            have = os.path.getsize(part) if os.path.isfile(part) else 0
        except OSError:
            have = 0
        if have != offset:
            # 偏移不一致：返回 409 让发送端重新 precheck 对齐
            raise TransferError("续传偏移不一致（本端 %d，对方 %d），请重试" % (have, offset), 409)
        written = offset
        try:
            mode = "ab" if offset > 0 else "wb"
            with open(part, mode) as out:
                while written < total:
                    chunk = self.rfile.read(min(CHUNK, total - written))
                    if not chunk:
                        raise TransferError("上传中断：已保留 %d 字节，可断点续传" % written, 400)
                    out.write(chunk)
                    written += len(chunk)
                out.flush()
        except TransferError:
            raise
        except (socket.timeout, TimeoutError):
            raise TransferError("接收超时，已保留 %d 字节可续传" % written, 408)
        except OSError as e:
            raise TransferError("写入失败：" + str(e)[:100], 507)
        final_name = _place_in_inbox(part, raw_name, total, from_name, from_id, ip)
        return self._json(200, {"ok": True, "name": final_name, "saved_as": final_name,
                                "size": total, "from": _sanitize_device_name(from_name) or ip,
                                "resumed_from": offset})


# --------------------------------------------------------------------------
# 发现与维护线程
# --------------------------------------------------------------------------
def _probe_manual_once(addr, manual=True):
    parsed = _parse_addr(addr)
    if not parsed:
        return
    host, port = parsed
    with _probe_lock:
        if addr in _probing:
            return
        _probing.add(addr)
    try:
        payload = _probe_peer(host, port, timeout=1.5)
        if payload and payload["id"] != _state.get("device_id"):
            _upsert_peer({"plox": "transfer", "id": payload["id"], "name": payload["name"],
                          "port": payload["port"]}, host, manual=manual)
    finally:
        with _probe_lock:
            _probing.discard(addr)


def _maintenance_loop():
    while not _stop.is_set():
        try:
            with _state_lock:
                manual = list(_state["manual_peers"])
                # 自动发现的对端也低频刷新，避免对方关掉后一直显示在线
                now = time.time()
                autos = ["%s:%d" % (p["ip"], p["port"]) for p in _peers.values()
                         if not p.get("manual") and now - p.get("last_seen", 0) < 30][:12]
            for addr in manual:
                _probe_manual_once(addr, manual=True)
            for addr in autos:
                _probe_manual_once(addr, manual=False)
            # 清理超过 48 小时未完成的断点临时文件
            try:
                cutoff = time.time() - 48 * 3600
                if os.path.isdir(INBOX):
                    for fn in os.listdir(INBOX):
                        if fn.startswith(".resume-") and fn.endswith(".part"):
                            fp = os.path.join(INBOX, fn)
                            if os.path.getmtime(fp) < cutoff:
                                os.unlink(fp)
            except Exception:
                pass
        except Exception:
            pass
        _stop.wait(4.0)


def _discovery_loop(stop_ev=None):
    stop_ev = stop_ev or _stop
    sock = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        except Exception:
            pass
        if IFACE:
            try:
                sock.setsockopt(socket.SOL_SOCKET, 25, (IFACE + "\0").encode()[:16])  # SO_BINDTODEVICE
            except Exception:
                pass
        sock.bind((BIND_IP or "", DISC_PORT))
        sock.settimeout(1.0)
    except Exception:
        try:
            if sock:
                sock.close()
        except Exception:
            pass
        return
    last_announce = 0.0
    while not _stop.is_set() and not stop_ev.is_set():
        now = time.time()
        if now - last_announce > 5.0:
            last_announce = now
            try:
                for target in _broadcast_targets():
                    sock.sendto(b"PLOXDISCOVER1", (target, DISC_PORT))
            except Exception:
                pass
        try:
            data, addr = sock.recvfrom(4096)
        except socket.timeout:
            continue
        except Exception:
            break
        try:
            if data == b"PLOXDISCOVER1":
                with _state_lock:
                    info = {"plox": "transfer", "v": 1, "id": _state["device_id"],
                            "name": _state["name"], "port": PORT}
                try:
                    sock.sendto(("PLOXANNOUNCE1 " + json.dumps(info, ensure_ascii=False)).encode("utf-8"),
                                (addr[0], DISC_PORT))
                except Exception:
                    pass
            elif data.startswith(b"PLOXANNOUNCE1 "):
                info = json.loads(data[len(b"PLOXANNOUNCE1 "):].decode("utf-8", "replace"))
                if isinstance(info, dict) and info.get("port") == PORT:
                    _upsert_peer(info, addr[0], manual=False)
        except Exception:
            continue
    try:
        sock.close()
    except Exception:
        pass


_disc_stop = threading.Event()
_disc_thread = None


def _restart_discovery():
    global _disc_thread
    _disc_stop.set()
    time.sleep(0.05)
    _disc_stop = threading.Event()
    if DISCOVERY:
        _disc_thread = threading.Thread(target=_discovery_loop, args=(_disc_stop,), daemon=True,
                                        name="plox-transfer-disc")
        _disc_thread.start()


def refresh(now=False):
    """立即广播一次发现请求，并异步探测手动设备。"""
    _require_configured()
    with _state_lock:
        manual = list(_state["manual_peers"])
    for addr in manual:
        threading.Thread(target=_probe_manual_once, args=(addr,), daemon=True,
                         name="plox-transfer-probe").start()
    if DISCOVERY:
        threading.Thread(target=_announce_once, daemon=True, name="plox-transfer-ann").start()
    return {"ok": True}


def _announce_once():
    sock = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for target in _broadcast_targets():
            try:
                sock.sendto(b"PLOXDISCOVER1", (target, DISC_PORT))
            except Exception:
                pass
    except Exception:
        pass
    finally:
        try:
            if sock:
                sock.close()
        except Exception:
            pass


def start(home=None, port=None, disc_port=None, discovery=None):
    """启动接收 HTTP 服务、UDP 发现（可选）与手动设备维护线程。"""
    global _service, _service_thread, _disc_thread, _maint_thread
    configure(home=home, port=port, disc_port=disc_port, discovery=discovery)
    if _service is not None:
        return _service
    _stop.clear()
    try:
        srv = _TransferHTTPServer((BIND_IP or "0.0.0.0", PORT), TransferHandler)
        _service = srv
    except Exception as e:
        # 端口被占用等情况：不拖垮主服务，status 里 running=False；错误留在 stderr
        print("plox transfer server failed to bind %d: %s" % (PORT, e), flush=True)
        return None
    _service_thread = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.5},
                                       daemon=True, name="plox-transfer-http")
    _service_thread.start()
    _maint_thread = threading.Thread(target=_maintenance_loop, daemon=True,
                                     name="plox-transfer-maint")
    _maint_thread.start()
    if DISCOVERY:
        _disc_thread = threading.Thread(target=_discovery_loop, daemon=True,
                                        name="plox-transfer-disc")
        _disc_thread.start()
    return srv


def stop():
    global _service
    _stop.set()
    try:
        if _service is not None:
            _service.shutdown()
            _service.server_close()
    except Exception:
        pass
    _service = None