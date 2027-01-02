"""ploxOS v4.65 Kestrel — 系统扩展模块。

提供：快速状态采样（/dev/shm 共享快路径）、电源策略、配置导出导入、
蓝牙/打印机/手绘板外设管理、ploxOS 自身增量更新检测、应用沙箱权限。
所有接口均在本机运行，不依赖云端；缺少系统工具时会返回明确状态。
"""
import base64
import hashlib
import os
import shlex
import re
import glob
import json
import time
import shutil
import threading
import subprocess
import zipfile
import tempfile
import urllib.request

HOME = os.path.expanduser("~")
CONF_DIR = os.path.join(HOME, ".config", "ploxos")
SHM_STATE = "/dev/shm/ploxos-fast.json"
APP_ID = "ploxos"

_LOCK = threading.Lock()
_STATE = {
    "cpu": None, "net": None, "disk": None,
    "boot": time.time(), "last": 0.0,
    "monitor": None,
}
_SAMPLER = {"started": False, "thread": None, "interval": 1.0}


def _conf_path(name):
    return os.path.join(CONF_DIR, name)


def _load(name, default=None):
    try:
        with open(_conf_path(name), "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, (dict, list)) else (default if default is not None else {})
    except Exception:
        return {} if default is None else default


def _save(name, data):
    try:
        os.makedirs(CONF_DIR, mode=0o700, exist_ok=True)
        p = _conf_path(name)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, p)
        try:
            os.chmod(p, 0o600)
        except OSError:
            pass
        return True
    except Exception:
        return False


def _sh(args, timeout=8, input_text=None, env=None):
    e = os.environ.copy()
    if env:
        e.update(env)
    try:
        p = subprocess.run(args, input=input_text, capture_output=True, text=True,
                           timeout=timeout, env=e)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, "timeout"
    except Exception as ex:
        return 127, str(ex)


def _read_first(path, default=""):
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.readline().strip()
    except Exception:
        return default


def _read_text(path, limit=200000):
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            data = f.read(limit)
        return data
    except Exception:
        return ""


# --------------------------------------------------------------------------
# 1. 系统监视 & 共享内存快路径
# --------------------------------------------------------------------------
def _cpu_times():
    try:
        parts = _read_first("/proc/stat").split()
        nums = [int(x) for x in parts[1:9]]
        total = sum(nums)
        idle = nums[3] + (nums[4] if len(nums) > 4 else 0)
        return total, idle
    except Exception:
        return 0, 0


def _net_bytes():
    rx = tx = 0
    try:
        with open("/proc/net/dev", "r", encoding="utf-8") as f:
            for line in f.readlines()[2:]:
                if ":" not in line:
                    continue
                name, vals = line.split(":", 1)
                name = name.strip()
                if name == "lo":
                    continue
                cols = vals.split()
                if len(cols) >= 9:
                    rx += int(cols[0])
                    tx += int(cols[8])
    except Exception:
        pass
    return rx, tx


def _disk_bytes():
    r = w = 0
    try:
        with open("/proc/diskstats", "r", encoding="utf-8") as f:
            for line in f:
                cols = line.split()
                if len(cols) < 14:
                    continue
                name = cols[2]
                if re.search(r"(loop|ram|sr\d|fd\d)", name):
                    continue
                if re.match(r"^(sd[a-z]+|vd[a-z]+|nvme\d+n\d+|mmcblk\d+)$", name) or \
                        re.match(r"^(sd[a-z]+\d+|vd[a-z]+\d+|nvme\d+n\d+p\d+|mmcblk\d+p\d+)$", name):
                    try:
                        r += int(cols[5]) * 512
                        w += int(cols[9]) * 512
                    except Exception:
                        pass
    except Exception:
        pass
    return r, w


def _meminfo():
    info = {}
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                if ":" in line:
                    k, v = line.split(":", 1)
                    info[k.strip()] = int(v.strip().split()[0]) * 1024
    except Exception:
        pass
    total = info.get("MemTotal", 0)
    avail = info.get("MemAvailable", info.get("MemFree", 0))
    used = max(0, total - avail)
    swap_total = info.get("SwapTotal", 0)
    swap_free = info.get("SwapFree", 0)
    return {
        "total": total, "used": used, "available": avail,
        "percent": round(used * 100 / max(1, total), 1),
        "swap_total": swap_total, "swap_used": max(0, swap_total - swap_free),
    }


def _top_procs(limit=8):
    out = []
    try:
        pids = [d for d in os.listdir("/proc") if d.isdigit()]
    except Exception:
        return out
    page = os.sysconf("SC_PAGE_SIZE") if hasattr(os, "sysconf") else 4096
    for pid in pids:
        try:
            with open("/proc/%s/stat" % pid, "r", encoding="utf-8", errors="ignore") as f:
                stat = f.read()
            m = re.match(r"^(\d+)\s+\((.*)\)\s+(.)\s+(.*)", stat)
            if not m:
                continue
            name = m.group(2)
            rest = m.group(4).split()
            utime, stime = int(rest[11]), int(rest[12])
            rss_pages = int(rest[21])
            # 容器/虚拟化 /proc 偶尔返回异常哨兵值（如 2^64-1），回退读取 status 的 VmRSS
            if rss_pages <= 0 or rss_pages > (1 << 40):
                rss_pages = 0
            rss = rss_pages * page
            if rss <= 0:
                try:
                    with open("/proc/%s/status" % pid, "r", encoding="utf-8", errors="ignore") as sf:
                        sm = re.search(r"^VmRSS:\s+(\d+)\s+kB", sf.read(), re.M)
                    if sm:
                        rss = int(sm.group(1)) * 1024
                except Exception:
                    rss = 0
            out.append({"pid": int(pid), "name": name[:28], "rss": rss,
                        "cpu_ticks": utime + stime})
        except Exception:
            continue
    out.sort(key=lambda x: x["rss"], reverse=True)
    return out[:limit]


def monitor_sample():
    now = time.time()
    ct, ci = _cpu_times()
    rx, tx = _net_bytes()
    dr, dw = _disk_bytes()
    with _LOCK:
        prev = _STATE.get("cpu")
        prev_net = _STATE.get("net")
        prev_disk = _STATE.get("disk")
        cpu_pct = 0.0
        if prev and ct > prev[0]:
            dt = ct - prev[0]
            di = ci - prev[1]
            cpu_pct = max(0.0, min(100.0, (dt - di) * 100.0 / dt))
        elif prev is None:
            # 首次采样用 20ms 差分，避免返回虚假的 0 或 100
            time.sleep(0.03)
            ct2, ci2 = _cpu_times()
            if ct2 > ct:
                cpu_pct = max(0.0, min(100.0, ((ct2 - ct) - (ci2 - ci)) * 100.0 / (ct2 - ct)))
        _STATE["cpu"] = (ct, ci)
        _STATE["net"] = (rx, tx, now)
        _STATE["disk"] = (dr, dw, now)
        dt = max(0.001, now - (_STATE.get("last") or now))
        net_rx_bps = net_tx_bps = disk_r_bps = disk_w_bps = 0
        if prev_net:
            pdt = max(0.02, now - prev_net[2])
            net_rx_bps = max(0, int((rx - prev_net[0]) / pdt))
            net_tx_bps = max(0, int((tx - prev_net[1]) / pdt))
        if prev_disk:
            pdt2 = max(0.02, now - prev_disk[2])
            disk_r_bps = max(0, int((dr - prev_disk[0]) / pdt2))
            disk_w_bps = max(0, int((dw - prev_disk[1]) / pdt2))
        _STATE["last"] = now
    try:
        load = [round(float(x), 2) for x in _read_first("/proc/loadavg").split()[:3]]
    except Exception:
        load = [0, 0, 0]
    try:
        uptime = float(_read_first("/proc/uptime").split()[0])
    except Exception:
        uptime = now - _STATE["boot"]
    temp = None
    for tp in glob.glob("/sys/class/thermal/thermal_zone*/temp")[:4]:
        raw = _read_first(tp)
        if raw.lstrip("-").isdigit():
            val = int(raw)
            if val > 1000:
                val = val / 1000.0
            if 0 < val < 150 and temp is None:
                temp = round(val, 1)
    try:
        proc_count = len([d for d in os.listdir("/proc") if d.isdigit()])
    except Exception:
        proc_count = 0
    sample = {
        "ok": True, "ts": now, "cpu": round(cpu_pct, 1),
        "cpu_count": os.cpu_count() or 1, "load": load,
        "mem": _meminfo(), "swap": {
            "total": 0, "used": 0,
        },
        "disk_io": {"read_bps": disk_r_bps, "write_bps": disk_w_bps},
        "net": {"rx_bps": net_rx_bps, "tx_bps": net_tx_bps},
        "uptime": int(uptime), "temp": temp, "proc_count": proc_count,
        "proc": _top_procs(8),
    }
    try:
        mi = _meminfo()
        sample["swap"] = {"total": mi["swap_total"], "used": mi["swap_used"]}
    except Exception:
        pass
    with _LOCK:
        _STATE["monitor"] = sample
    return sample


def _write_shm(payload):
    try:
        tmp = SHM_STATE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        os.replace(tmp, SHM_STATE)
        os.chmod(SHM_STATE, 0o600)
    except Exception:
        pass


def _sampler_loop():
    last_shm = 0.0
    while True:
        try:
            now = time.time()
            iv = _SAMPLER.get("interval", 1.0)
            # 空闲降频：无用户活动超过 60 秒时，采样周期从 1s 降到 3s
            idle = 0
            try:
                for f in glob.glob("/dev/shm/ploxos-activity*"):
                    idle = max(idle, now - os.path.getmtime(f))
            except Exception:
                pass
            if idle > 60:
                iv = 3.0
            _SAMPLER["interval"] = 1.0 if idle <= 60 else 3.0
            sample = monitor_sample()
            if now - last_shm >= 1.0:
                _write_shm({"ts": now, "monitor": sample, "power": power_status_cached()})
                last_shm = now
            time.sleep(max(0.5, iv))
        except Exception:
            time.sleep(2.0)


def start_sampler():
    with _LOCK:
        if _SAMPLER["started"]:
            return
        _SAMPLER["started"] = True
        t = threading.Thread(target=_sampler_loop, daemon=True, name="ploxos-sampler")
        _SAMPLER["thread"] = t
        t.start()


def fast_state():
    """共享内存快路径：一次请求返回监控 + 电源 + 采样时间，降低前端 HTTP 轮询数。"""
    data = None
    try:
        with open(SHM_STATE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = None
    if not data or time.time() - float(data.get("ts") or 0) > 6:
        if _STATE.get("monitor"):
            data = {"ts": time.time(), "monitor": _STATE["monitor"], "power": power_status_cached()}
        else:
            data = {"ts": time.time(), "monitor": monitor_sample(), "power": power_status_cached()}
    data["ok"] = True
    data["shm"] = os.path.exists(SHM_STATE)
    data["interval"] = _SAMPLER.get("interval", 1.0)
    return data


def monitor_logs(source="server", lines=180):
    source = str(source or "server").lower()
    try:
        lines = int(lines)
    except Exception:
        lines = 180
    lines = max(1, min(lines, 2000))
    paths = {
        "server": "/tmp/nova-shell-server.log",
        "xorg": "/var/log/Xorg.0.log",
        "syslog": "/var/log/syslog",
        "kern": "/var/log/kern.log",
        "boot": "/tmp/ploxos-boot.log",
        "guard": "/tmp/ploxos-guard.log",
        "session": "/tmp/ploxos-session.log",
    }
    if source == "dmesg":
        code, out = _sh(["dmesg", "--color=never"], timeout=6)
        if code != 0:
            code, out = _sh(["sudo", "-n", "dmesg", "--color=never"], timeout=6)
        return {"ok": code == 0, "source": source, "text": "\n".join(out.splitlines()[-lines:]),
                "error": "" if code == 0 else "需要 root 权限读取 dmesg"}
    if source == "journal":
        code, out = _sh(["journalctl", "-n", str(lines), "--no-pager", "-q"], timeout=7)
        return {"ok": code == 0, "source": source, "text": out[-60000:],
                "error": "" if code == 0 else "journalctl 不可用"}
    p = paths.get(source, paths["server"])
    if not os.path.exists(p):
        return {"ok": False, "source": source, "text": "", "error": "日志文件不存在：" + p}
    txt = _read_text(p, 400000)
    out = "\n".join(txt.splitlines()[-lines:])
    return {"ok": True, "source": source, "path": p, "text": out}


# --------------------------------------------------------------------------
# 2. 电源策略（插电 / 电池分开设置）
# --------------------------------------------------------------------------
POWER_DEFAULT = {
    "plugged": {"screenOff": 10, "sleep": 30, "performance": "balanced"},
    "battery": {"screenOff": 3, "sleep": 15, "performance": "power-saver"},
    "lockNotifications": False,
}


def _battery_raw():
    out = {"present": False, "capacity": None, "status": "", "ac_online": None}
    for d in glob.glob("/sys/class/power_supply/*"):
        typ = _read_first(os.path.join(d, "type"))
        if typ == "Mains" or typ == "USB":
            val = _read_first(os.path.join(d, "online"))
            if val in ("0", "1"):
                out["ac_online"] = (val == "1")
        elif typ == "Battery":
            out["present"] = True
            cap = _read_first(os.path.join(d, "capacity"))
            if cap.isdigit():
                out["capacity"] = int(cap)
            out["status"] = _read_first(os.path.join(d, "status"))
            out["model"] = _read_first(os.path.join(d, "model_name")) or _read_first(os.path.join(d, "model"))
    return out


def power_policy():
    d = _load("power.json", {})
    out = json.loads(json.dumps(POWER_DEFAULT))
    for k in ("plugged", "battery"):
        if isinstance(d.get(k), dict):
            for kk in ("screenOff", "sleep"):
                try:
                    out[k][kk] = max(0, min(720, int(d[k].get(kk, out[k][kk]))))
                except Exception:
                    pass
            perf = d[k].get("performance")
            if perf in ("powersave", "power-saver", "balanced", "performance"):
                out[k]["performance"] = perf
    out["lockNotifications"] = bool(d.get("lockNotifications", out["lockNotifications"]))
    return out


def power_policy_set(payload):
    cur = power_policy()
    if not isinstance(payload, dict):
        return {"ok": False, "error": "参数无效"}
    for k in ("plugged", "battery"):
        if isinstance(payload.get(k), dict):
            for kk in ("screenOff", "sleep"):
                if kk in payload[k]:
                    try:
                        cur[k][kk] = max(0, min(720, int(payload[k][kk])))
                    except Exception:
                        pass
            perf = payload[k].get("performance")
            if perf in ("powersave", "power-saver", "balanced", "performance"):
                cur[k]["performance"] = perf
    if "lockNotifications" in payload:
        cur["lockNotifications"] = bool(payload["lockNotifications"])
    _save("power.json", cur)
    # 尝试应用 CPU governor；无权限/虚拟机不支持时静默降级
    b = _battery_raw()
    active = "plugged" if (b.get("ac_online") is not False and not b.get("present")) else (
        "plugged" if b.get("ac_online") else "battery")
    gov = cur[active].get("performance", "balanced").replace("power-saver", "powersave")
    gov = {"balanced": "schedutil", "powersave": "powersave", "performance": "performance"}.get(gov, "schedutil")
    applied = False
    try:
        for p in glob.glob("/sys/devices/system/cpu/cpu*/cpufreq/scaling_governor"):
            with open(p, "w") as f:
                f.write(gov + "\n")
            applied = True
    except Exception:
        applied = False
    r = power_status()
    r.update({"ok": True, "policy": cur, "active": active, "governor_applied": applied})
    return r


def power_status_cached():
    try:
        return {"battery": _battery_raw(), "policy": power_policy()}
    except Exception:
        return {}


def power_status():
    b = _battery_raw()
    p = power_policy()
    if b.get("ac_online") is None:
        active = "plugged"
    else:
        active = "plugged" if (b.get("ac_online") or not b.get("present")) else "battery"
    gov = ""
    for pth in ("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor",):
        gov = _read_first(pth, "")
        break
    return {"ok": True, "battery": b, "ac_online": b.get("ac_online"),
            "policy": p, "active": active, "governor": gov}


# --------------------------------------------------------------------------
# 3. 配置导出 / 导入（系统设置、账户、保密箱口令配置、桌面布局）
# --------------------------------------------------------------------------
BACKUP_SAFE_FILES = [
    "users.json", "power.json", "session.json", "permissions.json",
    "sandbox.json", "desktop.json", "network.json",
]
BACKUP_SAFE_DIRS = ["faces", "vault"]
VAULT_BACKUP_FILES = ["vault.json", "master.enc", "index.enc", "salt", "meta.json"]


def backup_export(ui_state=None):
    try:
        os.makedirs(os.path.join(HOME, "Downloads"), exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        name = "ploxOS-config-%s.zip" % stamp
        path = os.path.join(HOME, "Downloads", name)
        os.makedirs(CONF_DIR, mode=0o700, exist_ok=True)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for fn in BACKUP_SAFE_FILES:
                fp = os.path.join(CONF_DIR, fn)
                if os.path.isfile(fp):
                    z.write(fp, "config/" + fn)
            for d in BACKUP_SAFE_DIRS:
                base = os.path.join(CONF_DIR, d)
                if not os.path.isdir(base):
                    continue
                if d == "vault":
                    for fn in os.listdir(base):
                        if fn in VAULT_BACKUP_FILES or fn == "audit.log":
                            fp = os.path.join(base, fn)
                            if os.path.isfile(fp):
                                z.write(fp, "config/vault/" + fn)
                else:
                    for fn in os.listdir(base):
                        fp = os.path.join(base, fn)
                        if os.path.isfile(fp) and os.path.getsize(fp) < 16 * 1024 * 1024:
                            z.write(fp, "config/" + d + "/" + fn)
            if isinstance(ui_state, dict):
                z.writestr("config/ui-state.json", json.dumps(ui_state, ensure_ascii=False, indent=2))
            manifest = {
                "format": 1, "created": stamp, "app": "ploxOS", "version": "4.45",
                "sections": ["system-settings", "desktop-layout", "vault-key-config",
                             "account-config", "power-policy", "permissions"],
            }
            z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        sz = os.path.getsize(path)
        return {"ok": True, "path": path, "name": name, "size": sz}
    except Exception as e:
        return {"ok": False, "error": "导出失败：" + str(e)[:160]}


def backup_import(path):
    if not path or not os.path.isfile(path):
        return {"ok": False, "error": "备份文件不存在"}
    try:
        if os.path.getsize(path) > 200 * 1024 * 1024:
            return {"ok": False, "error": "备份文件过大"}
        ui = None
        restored = []
        with zipfile.ZipFile(path, "r") as z:
            names = z.namelist()
            for name in names:
                if name.startswith("config/") and ".." not in name:
                    rel = name[len("config/"):]
                    if rel == "ui-state.json":
                        try:
                            ui = json.loads(z.read(name).decode("utf-8"))
                        except Exception:
                            ui = None
                        continue
                    ok = rel in BACKUP_SAFE_FILES or rel.startswith("faces/") or (
                        rel.startswith("vault/") and rel.split("/")[-1] in VAULT_BACKUP_FILES + ["audit.log"])
                    if not ok:
                        continue
                    dest = os.path.normpath(os.path.join(CONF_DIR, rel))
                    if not dest.startswith(CONF_DIR + os.sep):
                        continue
                    os.makedirs(os.path.dirname(dest), mode=0o700, exist_ok=True)
                    with open(dest, "wb") as f:
                        f.write(z.read(name))
                    try:
                        os.chmod(dest, 0o600)
                    except OSError:
                        pass
                    restored.append(rel)
        return {"ok": True, "ui": ui, "restored": restored,
                "note": "账户与保密箱配置已恢复，涉及口令的变更请重新登录/解锁验证"}
    except Exception as e:
        return {"ok": False, "error": "导入失败：" + str(e)[:160]}


# --------------------------------------------------------------------------
# 4. ploxOS 自身版本更新检测（配合官网 update.json）
# --------------------------------------------------------------------------
UPDATE_MANIFEST = "https://raw.githubusercontent.com/sishangqu/ploxOS/main/update.json"
UPDATE_DL_DIR = os.path.join(HOME, ".cache", "ploxos-updates")
_UPDATE_UA = "ploxOS/4.65"
_UPDATE_LOCK = threading.Lock()
_UPDATE_CANCEL = {"flag": False}
_UPDATE_JOB = {
    "state": "idle", "message": "", "version": "", "done": 0, "total": 0, "percent": 0,
    "speed": 0, "label": "", "path": "", "sha256": "", "verified": False, "error": "",
    "started": 0, "updated": 0,
}


def _ver_tuple(v):
    try:
        return tuple(int(x) for x in re.findall(r"\d+", str(v))[:4])
    except Exception:
        return (0,)


def _release_parts(latest):
    """v4.49：Release 实际资产是 .zip.001 / .zip.002 分卷 + SHA256 清单，不再拼不存在的 .iso 直链。"""
    if not latest:
        return {}
    base = "https://github.com/sishangqu/ploxOS/releases/download/v%s/" % latest
    name = "ploxOS-v%s-amd64.zip" % latest
    return {
        "base": base,
        "zip1": base + name + ".001",
        "zip2": base + name + ".002",
        "sha256": base + ("ploxOS-v%s-SHA256.txt" % latest),
        "page": "https://github.com/sishangqu/ploxOS/releases/tag/v%s" % latest,
    }


def check_self_update(current_version):
    try:
        req = urllib.request.Request(UPDATE_MANIFEST, headers={"User-Agent": _UPDATE_UA})
        with urllib.request.urlopen(req, timeout=6) as r:
            data = json.loads(r.read().decode("utf-8", errors="ignore"))
        latest = str(data.get("version") or "")
        avail = _ver_tuple(latest) > _ver_tuple(current_version)
        ahead = _ver_tuple(current_version) > _ver_tuple(latest)
        derived = _release_parts(latest)
        raw_dl = data.get("downloads") if isinstance(data.get("downloads"), dict) else {}
        downloads = dict(derived)
        # 官网清单可显式覆盖；旧清单缺字段时回退到按 Release 资产规则推导
        for key in ("zip1", "zip2", "sha256", "page", "release_notes", "docs"):
            if raw_dl.get(key):
                downloads[key] = raw_dl[key]
        downloads["iso"] = downloads.get("zip1") or ""   # 兼容旧字段名，绝不再返回 404 的 .iso
        return {
            "ok": True, "current": current_version, "latest": latest,
            "update_available": avail, "ahead": ahead,
            "notes": data.get("notes") or "",
            "date": data.get("date") or "",
            "url": data.get("url") or ("https://github.com/sishangqu/ploxOS/releases/tag/v%s" % latest if latest else "https://github.com/sishangqu/ploxOS"),
            "downloads": downloads,
            "zip_bytes": int(data.get("zip_bytes") or 0),
        }
    except Exception as e:
        return {"ok": False, "current": current_version,
                "error": "无法连接更新服务（可能离线）：" + str(e)[:120]}


# ---------------- 应用内下载升级包：分卷下载 → 合并 → SHA256 校验 ----------------
class _UpdateCancelled(Exception):
    pass


def _ujob(**kw):
    with _UPDATE_LOCK:
        _UPDATE_JOB.update(kw)
        _UPDATE_JOB["updated"] = time.time()


def update_download_status():
    with _UPDATE_LOCK:
        j = dict(_UPDATE_JOB)
    if j.get("state") == "downloading" and j.get("started"):
        j["elapsed"] = max(0, int(time.time() - j["started"]))
    return {"ok": True, "job": j}


def update_download_cancel():
    _UPDATE_CANCEL["flag"] = True
    with _UPDATE_LOCK:
        st = _UPDATE_JOB.get("state")
    return {"ok": True, "state": st, "message": "已请求取消，正在停止…" if st in ("downloading", "merging", "verifying") else "当前没有进行中的下载"}


def _update_dl_file(url, target, counters, label):
    """支持断点续传的单文件下载；counters = {base, total, t0, tbytes}。"""
    # 上次已完整下载好的分卷直接复用（仅完整下载后才会 rename 到 target）
    if os.path.exists(target) and os.path.getsize(target) > 0:
        sz = os.path.getsize(target)
        counters["base"] += sz
        _ujob(done=counters["base"], total=max(counters.get("total", 0), counters["base"]),
              percent=min(99, int(counters["base"] * 100 / counters["total"])) if counters.get("total") else 0)
        return counters["base"]
    part = target + ".part"
    have = 0
    if os.path.exists(part):
        try:
            have = os.path.getsize(part)
        except OSError:
            have = 0
    headers = {"User-Agent": _UPDATE_UA}
    if have > 0:
        headers["Range"] = "bytes=%d-" % have
    req = urllib.request.Request(url, headers=headers)
    try:
        r = urllib.request.urlopen(req, timeout=30)
    except Exception:
        if have > 0:
            # 续传请求被拒绝时从头下载
            try:
                os.remove(part)
            except OSError:
                pass
            have = 0
            req = urllib.request.Request(url, headers={"User-Agent": _UPDATE_UA})
            r = urllib.request.urlopen(req, timeout=30)
        else:
            raise
    with r:
        status = getattr(r, "status", 200) or 200
        if have > 0 and status != 206:
            have = 0
        clen = int(r.headers.get("Content-Length") or 0)
        crange = r.headers.get("Content-Range") or ""
        m = re.search(r"/(\d+)$", crange)
        part_total = int(m.group(1)) if m else (have + clen if clen else 0)
        if part_total and counters.get("total", 0) < counters["base"] + part_total:
            counters["total"] = counters["base"] + part_total
        _ujob(label=label, message="正在下载 %s" % label)
        mode = "ab" if have > 0 else "wb"
        last = time.time()
        with open(part, mode) as f:
            while True:
                if _UPDATE_CANCEL["flag"]:
                    raise _UpdateCancelled()
                chunk = r.read(1024 * 256)
                if not chunk:
                    break
                f.write(chunk)
                have += len(chunk)
                now = time.time()
                if now - last >= 0.4:
                    done = counters["base"] + have
                    total = max(counters.get("total", 0), done)
                    dt = now - counters["t0"]
                    _ujob(done=done, total=total,
                          percent=min(99, int(done * 100 / total)) if total else 0,
                          speed=int(done / dt) if dt > 0.2 else 0, updated=now)
                    last = now
        if part_total and have < part_total:
            raise IOError("分卷下载不完整：已下载 %d / %d 字节，可重试继续断点续传" % (have, part_total))
    os.replace(part, target)
    counters["base"] += os.path.getsize(target)
    return counters["base"]


def _update_worker(latest, downloads, outdir, zip_bytes):
    try:
        _ujob(state="downloading", version=latest, verified=False, sha256="", path="", error="", percent=0, done=0, total=int(zip_bytes or 0))
        os.makedirs(outdir, mode=0o755, exist_ok=True)
        zip_name = "ploxOS-v%s-amd64.zip" % latest
        out_path = os.path.join(outdir, zip_name)
        parts = []
        for u in (downloads.get("zip1"), downloads.get("zip2")):
            if u:
                parts.append(u)
        if not parts:
            raise IOError("更新清单缺少分卷下载地址")
        counters = {"base": 0, "total": int(zip_bytes or 0), "t0": time.time(), "t_last": time.time(), "tbytes": 0}
        _UPDATE_CANCEL["flag"] = False
        part_paths = []
        for i, u in enumerate(parts, 1):
            target = os.path.join(outdir, ".%s.part%d" % (zip_name, i))
            label = "分卷 %d/%d" % (i, len(parts))
            _update_dl_file(u, target, counters, label)
            part_paths.append(target)
        # 合并
        _ujob(state="merging", label="合并分卷", message="正在合并 %d 个分卷…" % len(part_paths), speed=0)
        tmp_out = out_path + ".merging"
        total_bytes = sum(os.path.getsize(p) for p in part_paths)
        done = 0
        with open(tmp_out, "wb") as fo:
            for p in part_paths:
                with open(p, "rb") as fi:
                    while True:
                        if _UPDATE_CANCEL["flag"]:
                            raise _UpdateCancelled()
                        b = fi.read(1024 * 1024)
                        if not b:
                            break
                        fo.write(b)
                        done += len(b)
                        _ujob(done=done, total=total_bytes, percent=min(99, int(done * 100 / total_bytes)) if total_bytes else 0)
        os.replace(tmp_out, out_path)
        # 校验
        _ujob(state="verifying", label="校验 SHA256", message="正在校验升级包完整性…", speed=0, done=0, total=total_bytes, percent=0)
        sha_url = downloads.get("sha256") or ""
        expected = ""
        if sha_url:
            sha_path = os.path.join(outdir, "ploxOS-v%s-SHA256.txt" % latest)
            try:
                _update_dl_file(sha_url, sha_path, {"base": 0, "total": 0, "t0": time.time(), "t_last": time.time(), "tbytes": 0}, "SHA256 校验文件")
                with open(sha_path, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        m = re.match(r"^([0-9a-fA-F]{64})\s+\*?([^\s]+)\s*$", line.strip())
                        if m and os.path.basename(m.group(2)) == zip_name:
                            expected = m.group(1).lower()
                            break
            except Exception:
                expected = ""
        h = hashlib.sha256()
        done = 0
        with open(out_path, "rb") as f:
            while True:
                if _UPDATE_CANCEL["flag"]:
                    raise _UpdateCancelled()
                b = f.read(1024 * 1024)
                if not b:
                    break
                h.update(b)
                done += len(b)
                _ujob(done=done, percent=min(99, int(done * 100 / total_bytes)) if total_bytes else 0)
        actual = h.hexdigest()
        if not expected:
            raise IOError("未能在 Release 找到该版本的 SHA256 校验值，已保留合并文件但未通过校验：" + actual)
        if actual != expected:
            raise IOError("SHA256 校验失败：期望 %s… 实际 %s…" % (expected[:12], actual[:12]))
        for p in part_paths:
            try:
                os.remove(p)
            except OSError:
                pass
        _ujob(state="done", verified=True, sha256=actual, path=out_path, percent=100, done=total_bytes, total=total_bytes,
              message="升级包下载并校验完成（%s）" % zip_name, label="已完成", error="")
    except _UpdateCancelled:
        _ujob(state="cancelled", message="已取消下载，已下载的分卷会保留以支持断点续传", error="")
    except Exception as e:
        _ujob(state="error", error=str(e)[:240], message="升级包下载失败")
    finally:
        _UPDATE_CANCEL["flag"] = False


def update_download_start(current_version):
    with _UPDATE_LOCK:
        st = _UPDATE_JOB.get("state")
        busy = st in ("downloading", "merging", "verifying")
        if busy:
            return {"ok": False, "error": "已有下载任务进行中", "job": dict(_UPDATE_JOB)}
    info = check_self_update(current_version)
    if not info.get("ok"):
        return info
    if not info.get("update_available"):
        return {"ok": False, "error": ("已是最新版本，无需下载" if not info.get("ahead") else "当前版本高于线上版本，无需下载"), "info": info}
    latest = info.get("latest") or ""
    downloads = info.get("downloads") or {}
    if not downloads.get("zip1"):
        return {"ok": False, "error": "更新清单缺少分卷下载地址"}
    zip_bytes = int(info.get("zip_bytes") or 0)
    need = (zip_bytes * 2 + 256 * 1024 * 1024) if zip_bytes else (3 * 1024 * 1024 * 1024)
    try:
        free = shutil.disk_usage(HOME).free
    except Exception:
        free = need
    if free < need:
        return {"ok": False, "error": "磁盘可用空间不足：下载并合并约需 %.1f GB，当前剩余 %.1f GB" % (need / 1073741824.0, free / 1073741824.0)}
    outdir = os.path.join(UPDATE_DL_DIR, "v" + latest)
    _UPDATE_CANCEL["flag"] = False
    _ujob(state="downloading", version=latest, done=0, total=zip_bytes, percent=0, speed=0, path="",
          sha256="", verified=False, error="", label="准备下载", message="正在连接 GitHub Release…",
          started=time.time(), updated=time.time())
    t = threading.Thread(target=_update_worker, args=(latest, downloads, outdir, zip_bytes), daemon=True, name="ploxos-selfupdate")
    t.start()
    return {"ok": True, "job": update_download_status()["job"], "latest": latest}


# --------------------------------------------------------------------------
# 5. 外设：蓝牙完整面板 / CUPS 打印机 / 手绘板
# --------------------------------------------------------------------------
def _bt_missing():
    return not shutil.which("bluetoothctl")


def _bt_devices(paired_only=False):
    if _bt_missing():
        return []
    args = ["bluetoothctl", "devices"]
    if paired_only:
        args = ["bluetoothctl", "devices", "Paired"]
    code, out = _sh(args, timeout=6)
    devs = []
    if code != 0:
        return devs
    for line in out.splitlines():
        m = re.search(r"Device\s+([0-9A-F:]{17})\s+(.*)", line.strip())
        if m:
            mac, name = m.group(1), m.group(2).strip()
            if not name or name == mac:
                name = "未知设备"
            devs.append({"mac": mac, "name": name})
    return devs


def _bt_info(mac):
    code, out = _sh(["bluetoothctl", "info", mac], timeout=5)
    info = {"connected": False, "paired": False, "trusted": False, "audio": False, "type": "unknown"}
    for line in out.splitlines():
        s = line.strip()
        if s.startswith("Connected:"):
            info["connected"] = "yes" in s
        elif s.startswith("Paired:"):
            info["paired"] = "yes" in s
        elif s.startswith("Trusted:"):
            info["trusted"] = "yes" in s
        elif s.startswith("Class:"):
            cls = s.split(":", 1)[1].strip().lower()
            if "headset" in cls or "audio" in cls or "headphone" in cls or "1a05" in cls or "2404" in cls or "2408" in cls:
                info["audio"] = True
        elif s.startswith("Icon:"):
            ic = s.split(":", 1)[1].strip()
            if any(k in ic for k in ("audio", "headset", "headphone", "speaker")):
                info["audio"] = True
            if "input" in ic or "mouse" in ic or "keyboard" in ic or "gamepad" in ic:
                info["type"] = "input"
            elif "audio" in ic or "headset" in ic:
                info["type"] = "audio"
    return info


def bluetooth_full():
    if _bt_missing():
        return {"ok": True, "available": False, "powered": False,
                "error": "未安装 BlueZ 工具（bluetoothctl）",
                "devices": [], "audio": [], "inputs": []}
    code, out = _sh(["bluetoothctl", "show"], timeout=6)
    if code != 0:
        return {"ok": True, "available": False, "powered": False,
                "error": "没有可用的蓝牙控制器", "devices": [], "audio": [], "inputs": []}
    powered = "Powered: yes" in out
    ctrl = ""
    addr = ""
    for line in out.splitlines():
        if line.startswith("Controller "):
            parts = line.split()
            if len(parts) >= 2:
                addr = parts[1]
            ctrl = line.strip()
            break
    devices = []
    for dv in _bt_devices(False):
        inf = _bt_info(dv["mac"])
        dv.update(inf)
        if dv["paired"] or dv["connected"]:
            devices.append(dv)
    audio = [d for d in devices if d.get("audio")]
    inputs = [d for d in devices if d.get("type") == "input"]
    return {"ok": True, "available": bool(addr), "powered": powered, "controller": addr,
            "controller_name": ctrl, "devices": devices, "audio": audio, "inputs": inputs,
            "discovering": "Discovering: yes" in out}


def bluetooth_scan(seconds=5):
    if _bt_missing():
        return {"ok": False, "error": "未安装 BlueZ 工具（bluetoothctl）", "devices": []}
    st = bluetooth_full()
    if not st.get("available"):
        return {"ok": False, "error": "没有可用的蓝牙控制器", "devices": []}
    try:
        sec = max(3, min(12, int(seconds)))
    except Exception:
        sec = 5
    _sh(["bluetoothctl", "--timeout", str(sec), "scan", "on"], timeout=sec + 4)
    known = {d["mac"]: d for d in st.get("devices", [])}
    found = []
    for dv in _bt_devices(False):
        if dv["mac"] not in known:
            inf = _bt_info(dv["mac"])
            dv.update(inf)
            found.append(dv)
    return {"ok": True, "devices": found, "known": list(known.values())}


def bluetooth_action(action, mac, value=None):
    if _bt_missing():
        return {"ok": False, "error": "未安装 BlueZ 工具（bluetoothctl）"}
    if not re.match(r"^[0-9A-Fa-f:]{17}$", str(mac or "")):
        return {"ok": False, "error": "蓝牙地址格式无效"}
    if action not in ("pair", "connect", "disconnect", "trust", "untrust", "remove", "block"):
        return {"ok": False, "error": "未知操作"}
    if action == "pair":
        _sh(["bluetoothctl", "agent", "on"], timeout=4)
        _sh(["bluetoothctl", "default-agent"], timeout=4)
    code, out = _sh(["bluetoothctl", action, mac], timeout=14)
    ok = code == 0 and ("failed" not in out.lower() or "successful" in out.lower())
    if action == "pair" and ok:
        _sh(["bluetoothctl", "trust", mac], timeout=5)
    return {"ok": ok, "log": out.strip()[-800:], "action": action, "mac": mac,
            "error": "" if ok else (out.strip()[-200:] or "蓝牙操作失败")}


# ---- CUPS 打印机 ----
PRINT_MODELS = [
    {"id": "hp-m132a", "name": "HP LaserJet Pro M132a", "model": "drv:///hpcups.drv/hp-laserjet_pro_m132a.ppd"},
    {"id": "everywhere", "name": "无驱动（IPP Everywhere）", "model": "everywhere"},
    {"id": "generic-pcl", "name": "通用 PCL 激光打印机", "model": "drv:///genericpcl.ppd/genericpcl.ppd"},
    {"id": "generic-postscript", "name": "通用 PostScript", "model": "drv:///sample.drv/generic.ppd"},
]
PRINT_JOB = {"running": False, "ok": None, "log": "", "action": ""}
_PRINT_LOCK = threading.Lock()


def _cups_installed():
    return bool(shutil.which("lpstat") and shutil.which("lpadmin"))


def printer_status():
    available = _cups_installed()
    st = {"ok": True, "available": available, "installed_pkg": available,
          "models": PRINT_MODELS, "printers": [], "jobs": [], "default": "",
          "job": dict(PRINT_JOB)}
    if not available:
        st["detail"] = "CUPS 未安装，点击「安装 CUPS + HPLIP」后即可添加打印机"
        return st
    code, out = _sh(["lpstat", "-p", "-d"], timeout=8)
    if code != 0 and "no system default destination" not in (out or "").lower() and not out.strip():
        st["available"] = False
        st["detail"] = "CUPS 服务未运行：" + (out.strip()[:160] or "cupsd 未启动")
        return st
    printers = []
    for line in out.splitlines():
        s = line.strip()
        m = re.match(r"printer\s+(\S+)\s+is\s+(.*)", s)
        if m:
            status = m.group(2)
            printers.append({"name": m.group(1), "state": status,
                             "accepting": "accepting" in status,
                             "enabled": "disabled" not in status})
        if s.startswith("system default destination:"):
            st["default"] = s.split(":", 1)[1].strip()
    # 设备 URI
    _c, uris = _sh(["lpstat", "-v"], timeout=6)
    uri_map = {}
    for line in uris.splitlines():
        m = re.search(r"device for (\S+):\s*(.*)", line.strip())
        if m:
            uri_map[m.group(1)] = m.group(2).strip()
    for p in printers:
        p["uri"] = uri_map.get(p["name"], "")
    jobs = []
    _c, jout = _sh(["lpstat", "-o"], timeout=6)
    for line in jout.splitlines():
        if line.strip():
            parts = line.strip().split()
            jobs.append({"id": parts[0], "text": line.strip()})
    st["printers"] = printers
    st["jobs"] = jobs
    st["detail"] = "CUPS 就绪" if printers else "CUPS 已安装，还没有配置打印机"
    return st


def printer_install():
    with _PRINT_LOCK:
        if PRINT_JOB["running"]:
            return {"ok": True, "running": True, "job": dict(PRINT_JOB)}
        PRINT_JOB.update({"running": True, "ok": None, "action": "install", "log": "开始安装 CUPS 与 HPLIP…\n"})

    def run():
        try:
            cmds = [
                ["sudo", "-n", "env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "update", "-qq"],
                ["sudo", "-n", "env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "install",
                 "-y", "--no-install-recommends", "cups", "cups-client", "cups-bsd",
                 "printer-driver-all", "hplip", "printer-driver-hpcups"],
            ]
            okall = True
            for cmd in cmds:
                code, out = _sh(cmd, timeout=300)
                PRINT_JOB["log"] = (PRINT_JOB["log"] + out[-4000:] + "\n")[-12000:]
                if code != 0:
                    okall = False
                    PRINT_JOB["log"] += "命令失败（%s）：%s\n" % (code, " ".join(cmd[:5]))
                    break
            if okall:
                _sh(["sudo", "-n", "systemctl", "enable", "--now", "cups"], timeout=20)
                PRINT_JOB["log"] += "\nCUPS 安装完成，可以添加打印机了。\n"
            PRINT_JOB["ok"] = okall
        except Exception as e:
            PRINT_JOB["log"] += "安装异常：" + str(e)[:160]
            PRINT_JOB["ok"] = False
        finally:
            PRINT_JOB["running"] = False

    threading.Thread(target=run, daemon=True, name="ploxos-printer-install").start()
    return {"ok": True, "running": True, "job": dict(PRINT_JOB)}


def _printer_run(args, timeout=20):
    return _sh(["sudo", "-n"] + args, timeout=timeout)


def printer_add(payload):
    if not _cups_installed():
        return {"ok": False, "error": "CUPS 尚未安装，请先点击安装 CUPS"}
    name = re.sub(r"[^A-Za-z0-9_-]", "-", str(payload.get("name") or "printer")).strip("-")[:40] or "printer"
    uri = str(payload.get("uri") or "").strip()
    if not uri or not re.match(r"^(ipp|ipps|usb|hp|socket|parallel|lpd)://", uri):
        return {"ok": False, "error": "连接地址无效，应类似 ipp://192.168.1.50/ipp/print 或 hp:/usb/...（请用 lpinfo -v 查看）"}
    model = str(payload.get("model") or "").strip()
    valid_models = {m["model"] for m in PRINT_MODELS}
    if model not in valid_models:
        if not model or not re.match(r"^[A-Za-z0-9_./:-]+$", model) or ".." in model:
            return {"ok": False, "error": "驱动型号无效"}
    code, out = _printer_run(["lpadmin", "-p", name, "-E", "-v", uri, "-m", model], timeout=25)
    if code != 0:
        return {"ok": False, "error": "添加打印机失败：" + out.strip()[-240:]}
    if payload.get("default"):
        _printer_run(["lpadmin", "-d", name], timeout=15)
    _printer_run(["cupsenable", name], timeout=15)
    _printer_run(["cupsaccept", name], timeout=15)
    return {"ok": True, "name": name, "status": printer_status()}


def printer_remove(name):
    name = re.sub(r"[^A-Za-z0-9_-]", "", str(name or ""))
    if not name:
        return {"ok": False, "error": "打印机名称无效"}
    code, out = _printer_run(["lpadmin", "-x", name], timeout=18)
    return {"ok": code == 0, "error": "" if code == 0 else out.strip()[-200:], "status": printer_status()}


def printer_action(action, name):
    name = re.sub(r"[^A-Za-z0-9_-]", "", str(name or ""))
    if action == "default":
        code, out = _printer_run(["lpadmin", "-d", name], timeout=15)
    elif action == "cancel":
        code, out = _sh(["cancel", "-a", name] if name else ["cancel", "-a"], timeout=15)
    elif action == "enable":
        code, out = _sh(["sudo", "-n", "cupsenable", name], timeout=15)
    elif action == "disable":
        code, out = _sh(["sudo", "-n", "cupsdisable", name], timeout=15)
    elif action == "test":
        tmp = os.path.join(tempfile.gettempdir(), "ploxos-print-test.txt")
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                f.write("ploxOS v4.45 打印测试页\n\n如果你看到这页，说明打印机与 CUPS 工作正常。\n")
        except Exception as e:
            return {"ok": False, "error": "无法生成测试页：" + str(e)[:100]}
        args = ["lp", "-d", name, tmp] if name else ["lp", tmp]
        code, out = _sh(args, timeout=20)
    elif action == "queue":
        code, out = _sh(["lpstat", "-o", "-p"], timeout=10)
        return {"ok": code == 0, "log": out.strip()[:2000], "status": printer_status()}
    else:
        return {"ok": False, "error": "未知打印机操作"}
    return {"ok": code == 0, "log": out.strip()[-500:],
            "error": "" if code == 0 else out.strip()[-200:], "status": printer_status()}


def tablet_status():
    devices = []
    try:
        blocks = _read_text("/proc/bus/input/devices", 200000).split("\n\n")
        for b in blocks:
            m = re.search(r"^N:\s+Name=\"(.*?)\"", b, re.M)
            if not m:
                continue
            name = m.group(1)
            if not re.search(r"(wacom|tablet|pen|stylus|touch|elan|synaptics|绘|手写|汉王|高漫|gaomon|huion|xp-pen)", name, re.I):
                continue
            ev = re.search(r"^H:\s+Handlers=(.*)$", b, re.M)
            handler = ev.group(1).strip() if ev else ""
            if "event" not in handler and "mouse" not in handler:
                continue
            devices.append({"name": name, "handlers": handler})
    except Exception:
        pass
    xset = shutil.which("xsetwacom")
    pressure_supported = bool(devices)
    return {"ok": True, "devices": devices, "count": len(devices),
            "xsetwacom": bool(xset), "pressure_supported": pressure_supported,
            "detail": ("已检测到 %d 个手写/触控设备，内核 evdev 会提供笔压事件" % len(devices))
                      if devices else "未检测到手绘板或触控笔（连接后无需驱动，USB HID 即插即用）"}


# --------------------------------------------------------------------------
# 6. 应用沙箱权限（每应用独立：文件 / 网络 / 后台）
# --------------------------------------------------------------------------
PERM_DEFAULT = {"files": "home", "network": True, "background": True}
PERM_FILE = "permissions.json"


def _permissions():
    d = _load(PERM_FILE, {})
    if not isinstance(d, dict):
        d = {}
    return d


_BWRAP_CHK = {"bin": "", "ok": False, "t": 0.0}


def _bwrap_available():
    b = shutil.which("bwrap")
    if not b:
        return False
    now = time.time()
    if _BWRAP_CHK["bin"] == b and now - _BWRAP_CHK["t"] < 60:
        return _BWRAP_CHK["ok"]
    ok = False
    try:
        # 用与真实沙箱一致的挂载/命名空间参数自检，失败的环境（例如受限容器）自动回退而不会让应用启动失败
        code, _ = _sh([b, "--die-with-parent", "--unshare-pid", "--new-session",
                       "--ro-bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc",
                       "--tmpfs", "/tmp", "/bin/true"], timeout=4)
        ok = (code == 0)
    except Exception:
        ok = False
    _BWRAP_CHK.update(bin=b, ok=ok, t=now)
    return ok


def sandbox_get():
    perms = _permissions()
    data = {k: dict(PERM_DEFAULT, **v) if isinstance(v, dict) else dict(PERM_DEFAULT)
            for k, v in perms.items() if isinstance(v, dict)}
    unshare = bool(shutil.which("unshare"))
    ns_ok = False
    if unshare:
        code, _ = _sh(["unshare", "-rn", "true"], timeout=4)
        ns_ok = (code == 0)
    bwrap_bin = shutil.which("bwrap") or ""
    bwrap_ok = _bwrap_available()
    if bwrap_ok:
        note = ("v4.49：已启用 bubblewrap 内核级文件系统隔离 —— 禁止文件=临时空主目录；仅主目录=仅 ~ 可写、其他目录只读且隐藏 /home 其他用户；"
                "全部文件=不做文件系统隔离。关闭网络时通过独立 network namespace 断网。")
    elif ns_ok:
        note = "未检测到可用的 bubblewrap，文件权限退回应用层门禁；网络隔离通过 network namespace 生效。"
    else:
        note = "当前环境不支持 Linux 命名空间隔离，文件与网络权限退回应用层门禁。"
    return {"ok": True, "permissions": data, "default": PERM_DEFAULT,
            "isolation": {"unshare": unshare, "net_namespace": ns_ok,
                          "bwrap": bool(bwrap_bin), "bwrap_ok": bwrap_ok,
                          "filesystem_isolation": bwrap_ok, "note": note}}


def sandbox_set(payload):
    perms = _permissions()
    if not isinstance(payload, dict):
        return {"ok": False, "error": "参数无效"}
    for app, cfg in payload.items():
        if not isinstance(cfg, dict):
            continue
        cur = dict(PERM_DEFAULT, **(perms.get(app) if isinstance(perms.get(app), dict) else {}))
        if "files" in cfg and cfg["files"] in ("none", "home", "all"):
            cur["files"] = cfg["files"]
        for key in ("network", "background"):
            if key in cfg:
                cur[key] = bool(cfg[key])
        perms[str(app)] = cur
    _save(PERM_FILE, perms)
    return sandbox_get()


def sandbox_for(app_id):
    perms = _permissions()
    cfg = dict(PERM_DEFAULT, **(perms.get(app_id) if isinstance(perms.get(app_id), dict) else {}))
    return cfg


def _bwrap_argv(files, network):
    """构造 bubblewrap 参数（不含最终命令）；不可用时返回 None。"""
    b = shutil.which("bwrap")
    if not b or not _bwrap_available():
        return None
    argv = [b]
    if files in ("none", "home"):
        argv += ["--die-with-parent", "--unshare-pid", "--new-session",
                 "--ro-bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp"]
        if os.path.isdir("/tmp/.X11-unix"):
            argv += ["--bind", "/tmp/.X11-unix", "/tmp/.X11-unix"]
        rt = os.environ.get("XDG_RUNTIME_DIR") or ("/run/user/%d" % os.getuid())
        if rt and os.path.isdir(rt):
            argv += ["--bind", rt, rt]
        if files == "home":
            argv += ["--tmpfs", "/home", "--bind", HOME, HOME]
        else:
            argv += ["--tmpfs", HOME]
            xa = os.path.join(HOME, ".Xauthority")
            if os.path.isfile(xa):
                argv += ["--ro-bind", xa, xa]
        if not network:
            argv += ["--unshare-net"]
        if os.path.isdir(HOME):
            argv += ["--chdir", HOME]
    else:
        # 全部文件 + 断网：保持整个文件系统可读写，仅隔离 network namespace
        argv += ["--die-with-parent", "--dev-bind", "/", "/", "--unshare-net"]
    return argv


def sandbox_wrap_command(exec_cmd, app_id):
    """v4.49：用 bubblewrap 实现真实文件系统挂载隔离，并保留 GUI / Wine / 浏览器运行所需设备与显示套接字。"""
    cfg = sandbox_for(app_id)
    files = cfg.get("files", "home")
    network = bool(cfg.get("network", True))
    if files == "all" and network:
        return exec_cmd
    argv = _bwrap_argv(files, network)
    if argv is not None:
        return shlex.join(argv + ["/bin/sh", "-c", exec_cmd])
    # 回退：没有 bubblewrap 时至少保留 network namespace 断网
    if not network and shutil.which("unshare"):
        code, _ = _sh(["unshare", "-rn", "true"], timeout=4)
        if code == 0:
            return "unshare -rn sh -c " + _sh_quote(exec_cmd)
    return exec_cmd


def _sh_quote(s):
    return "'" + str(s).replace("'", "'\\''") + "'"


# --------------------------------------------------------------------------
# 7. 会话协议配置（X11 / 可选 Wayland）
# --------------------------------------------------------------------------
SESSION_DEFAULT = {"protocol": "x11", "wayland_compositor": "weston"}


def session_get():
    d = _load("session.json", {})
    proto = d.get("protocol") if d.get("protocol") in ("x11", "wayland") else "x11"
    comp = d.get("wayland_compositor") if d.get("wayland_compositor") in ("weston", "labwc") else "weston"
    avail = {c: bool(shutil.which(c)) for c in ("weston", "labwc", "Xwayland")}
    return {"ok": True, "protocol": proto, "wayland_compositor": comp,
            "available": avail, "default": "x11", "config": _conf_path("session.json")}


def session_set(payload):
    if not isinstance(payload, dict):
        return {"ok": False, "error": "参数无效"}
    proto = payload.get("protocol")
    if proto not in ("x11", "wayland"):
        return {"ok": False, "error": "协议只能是 x11 或 wayland"}
    comp = payload.get("wayland_compositor") or "weston"
    if comp not in ("weston", "labwc"):
        comp = "weston"
    if proto == "wayland" and not (shutil.which("weston") or shutil.which("labwc")):
        return {"ok": False, "error": "未安装 Wayland 合成器（weston/labwc），当前继续使用 X11；可在终端 sudo apt install weston"}
    _save("session.json", {"protocol": proto, "wayland_compositor": comp})
    return {"ok": True, "protocol": proto, "wayland_compositor": comp, "reboot_required": True}


# --------------------------------------------------------------------------
# 8. 锁屏独立壁纸配置
# --------------------------------------------------------------------------
def lock_wallpaper_get():
    d = _load("lock.json", {})
    return {"ok": True, "wallpaper": d.get("wallpaper") or "", "type": d.get("type") or "default"}


def lock_wallpaper_set(payload):
    if not isinstance(payload, dict):
        return {"ok": False, "error": "参数无效"}
    wp = str(payload.get("wallpaper") or "").strip()
    typ = str(payload.get("type") or "image")
    if typ == "image":
        if wp and (not os.path.isfile(wp) or not os.access(wp, os.R_OK)):
            return {"ok": False, "error": "图片文件不存在或不可读"}
        if wp and os.path.getsize(wp) > 40 * 1024 * 1024:
            return {"ok": False, "error": "图片过大（上限 40MB）"}
    _save("lock.json", {"wallpaper": wp, "type": typ})
    return {"ok": True, "wallpaper": wp, "type": typ}

# --------------------------------------------------------------------------
# 9. 轻量内存回收（供前端定时调用；不关闭任何用户窗口）
# --------------------------------------------------------------------------
def _rss_bytes():
    try:
        for line in open("/proc/self/status", encoding="utf-8"):
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) * 1024
    except Exception:
        pass
    return 0


def memory_reclaim():
    before = _rss_bytes()
    try:
        import gc
        gc.collect()
    except Exception:
        pass
    try:
        import ctypes
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:
        pass
    # 清理共享内存快路径之外的长生命周期缓存，保留当前监控样本
    try:
        with _LOCK:
            for k in ("hist", "cache"):
                _STATE.pop(k, None)
    except Exception:
        pass
    after = _rss_bytes()
    return {"ok": True, "before_mb": round(before / 1048576, 1), "after_mb": round(after / 1048576, 1),
            "freed_mb": round(max(0, before - after) / 1048576, 2), "ts": time.time(), "windows_closed": 0}

# --------------------------------------------------------------------------
# 10. 桌面壁纸上传（v4.47）
# --------------------------------------------------------------------------
WALL_MAX_BYTES = 12 * 1024 * 1024
WALL_TYPES = {
    "image/jpeg": ("jpg", (b"\xff\xd8\xff",)),
    "image/png": ("png", (b"\x89PNG\r\n\x1a\n",)),
    "image/webp": ("webp", (b"RIFF",)),
}


def wallpaper_get():
    d = _load("wallpaper.json", {})
    if not isinstance(d, dict):
        d = {}
    fn = os.path.basename(str(d.get("file") or ""))
    has = bool(fn) and os.path.isfile(_conf_path(fn))
    ts = int(d.get("ts") or 0) if has else 0
    return {"ok": True, "has": has, "name": str(d.get("name") or "") if has else "",
            "ts": ts, "url": ("/api/extras/wallpaper/image?v=%d" % ts) if has else ""}


def wallpaper_image():
    d = _load("wallpaper.json", {})
    if not isinstance(d, dict):
        return None, None
    fn = os.path.basename(str(d.get("file") or ""))
    if not fn:
        return None, None
    p = _conf_path(fn)
    if not os.path.isfile(p):
        return None, None
    ctype = str(d.get("ctype") or "image/jpeg")
    if ctype not in WALL_TYPES:
        ctype = "image/jpeg"
    try:
        if os.path.getsize(p) > WALL_MAX_BYTES:
            return None, None
        with open(p, "rb") as f:
            return f.read(), ctype
    except Exception:
        return None, None


def wallpaper_set(payload):
    if not isinstance(payload, dict):
        return {"ok": False, "error": "参数无效"}
    action = str(payload.get("action") or "set")
    if action == "clear":
        with _LOCK:
            for ext in ("jpg", "png", "webp"):
                try:
                    os.remove(_conf_path("wallpaper." + ext))
                except OSError:
                    pass
            _save("wallpaper.json", {})
        return wallpaper_get()
    if action != "set":
        return {"ok": False, "error": "未知操作"}
    data_url = str(payload.get("data_url") or "").strip()
    m = re.match(r"^data:(image/(?:jpeg|jpg|png|webp));base64,([A-Za-z0-9+/=\s]+)$", data_url, re.S)
    if not m:
        return {"ok": False, "error": "仅支持 JPG / PNG / WebP 图片"}
    ctype = m.group(1).strip().lower()
    if ctype == "image/jpg":
        ctype = "image/jpeg"
    try:
        raw = base64.b64decode(re.sub(r"\s+", "", m.group(2)), validate=True)
    except Exception:
        return {"ok": False, "error": "图片数据损坏，无法解析"}
    if len(raw) < 32:
        return {"ok": False, "error": "图片内容为空"}
    if len(raw) > WALL_MAX_BYTES:
        return {"ok": False, "error": "图片过大（上限 12MB），请压缩后重试"}
    ext, magics = WALL_TYPES[ctype]
    if not any(raw.startswith(x) for x in magics):
        return {"ok": False, "error": "图片格式与内容不匹配"}
    if ctype == "image/webp" and (len(raw) < 12 or raw[8:12] != b"WEBP"):
        return {"ok": False, "error": "WebP 图片数据无效"}
    name = os.path.basename(str(payload.get("name") or "wallpaper"))[:80]
    with _LOCK:
        try:
            os.makedirs(CONF_DIR, mode=0o700, exist_ok=True)
            for old in ("jpg", "png", "webp"):
                try:
                    os.remove(_conf_path("wallpaper." + old))
                except OSError:
                    pass
            target = _conf_path("wallpaper." + ext)
            tmp = target + ".tmp"
            with open(tmp, "wb") as f:
                f.write(raw)
            os.replace(tmp, target)
            try:
                os.chmod(target, 0o600)
            except OSError:
                pass
            ts = int(time.time())
            _save("wallpaper.json", {"file": "wallpaper." + ext, "ctype": ctype,
                                     "name": name, "ts": ts})
        except Exception as ex:
            return {"ok": False, "error": "保存壁纸失败：%s" % str(ex)[:80]}
    return wallpaper_get()


# --------------------------------------------------------------------------
# 11. 系统通知聚合（v4.47）
# --------------------------------------------------------------------------
NOTIF_MAX = 80
NOTIF_TONES = ("info", "ok", "warn")


def _notif_doc():
    d = _load("notifications.json", {"items": [], "ver": 0})
    if not isinstance(d, dict):
        d = {"items": [], "ver": 0}
    items = d.get("items")
    if not isinstance(items, list):
        items = []
    clean = []
    for x in items:
        if not isinstance(x, dict) or not x.get("sub"):
            continue
        clean.append({
            "id": str(x.get("id") or ""),
            "title": str(x.get("title") or "系统通知")[:48],
            "app": str(x.get("app") or "系统")[:28],
            "sub": str(x.get("sub") or "")[:600],
            "tone": x.get("tone") if x.get("tone") in NOTIF_TONES else "info",
            "ts": float(x.get("ts") or 0),
            "read": bool(x.get("read")),
        })
    return {"items": clean[:NOTIF_MAX], "ver": int(d.get("ver") or 0)}


def _notif_payload(doc, limit=40):
    items = doc.get("items") or []
    unread = sum(1 for x in items if not x.get("read"))
    try:
        lim = max(1, min(int(limit or 40), NOTIF_MAX))
    except Exception:
        lim = 40
    return {"ok": True, "items": items[:lim], "total": len(items), "unread": unread,
            "ver": doc.get("ver", 0)}


def notifications_get(limit=40):
    with _LOCK:
        return _notif_payload(_notif_doc(), limit)


def notifications_action(payload):
    if not isinstance(payload, dict):
        return {"ok": False, "error": "参数无效"}
    action = str(payload.get("action") or "add")
    with _LOCK:
        doc = _notif_doc()
        items = list(doc.get("items") or [])
        ver = int(doc.get("ver") or 0) + 1
        if action == "add":
            sub = " ".join(str(payload.get("sub") or "").split()).strip()[:600]
            if not sub:
                return {"ok": False, "error": "通知内容为空"}
            title = " ".join(str(payload.get("title") or "系统通知").split()).strip()[:48] or "系统通知"
            app = " ".join(str(payload.get("app") or "系统").split()).strip()[:28] or "系统"
            tone = payload.get("tone") if payload.get("tone") in NOTIF_TONES else "info"
            now = time.time()
            # 1.2 秒内同来源同内容去重，避免一次操作重复入队
            if items and items[0].get("sub") == sub and items[0].get("app") == app and \
                    now - float(items[0].get("ts") or 0) < 1.2:
                return _notif_payload({"items": items, "ver": doc.get("ver", 0)})
            item = {"id": "%d-%d" % (int(now * 1000), len(items) + 1), "title": title,
                    "app": app, "sub": sub, "tone": tone, "ts": round(now, 3), "read": False}
            items = [item] + items
            items = items[:NOTIF_MAX]
            _save("notifications.json", {"items": items, "ver": ver})
        elif action == "read":
            for x in items:
                x["read"] = True
            _save("notifications.json", {"items": items, "ver": ver})
        elif action == "clear":
            items = []
            _save("notifications.json", {"items": [], "ver": ver})
        elif action == "delete":
            nid = str(payload.get("id") or "")
            items = [x for x in items if str(x.get("id")) != nid]
            _save("notifications.json", {"items": items, "ver": ver})
        else:
            return {"ok": False, "error": "未知操作"}
        return _notif_payload({"items": items, "ver": ver})
