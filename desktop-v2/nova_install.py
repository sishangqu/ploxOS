#!/usr/bin/env python3
"""ploxOS v4.15 installer + stress-test backend helpers."""

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import threading
import time

INSTALL_LOCK = threading.Lock()
INSTALL_STATE = {"running": False, "disk": "", "started": 0, "finished": 0,
                 "code": None, "log": "/tmp/novaos-install.log"}
INSTALL_PROC = None

STRESS_LOCK = threading.Lock()
STRESS_STATE = {"running": False, "started": 0, "duration": 12, "peak_cpu": 0,
                "peak_mem": 0, "code": None}
STRESS_PROC = None

STRESS_CODE = r'''
import multiprocessing, sys, time
DURATION = float(sys.argv[1])

def cpu_worker():
    end = time.time() + DURATION
    x = 1
    while time.time() < end:
        for i in range(50000):
            x = (x * 1103515245 + i) & 0xffffffff

def mem_worker():
    end = time.time() + DURATION
    blocks = []
    while time.time() < end:
        blocks.append(bytearray(8 * 1024 * 1024))
        if len(blocks) > 16:
            blocks.pop(0)
        time.sleep(0.04)

if __name__ == "__main__":
    ps = [multiprocessing.Process(target=cpu_worker) for _ in range(2)]
    ps.append(multiprocessing.Process(target=mem_worker))
    for p in ps:
        p.start()
    for p in ps:
        p.join()
'''


def _sh(cmd, timeout=10):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return 1, str(e)


def _live_medium():
    return os.path.isdir("/run/live/medium") or os.path.isdir("/lib/live/mount/medium")


def _live_disk():
    for m in ("/run/live/medium", "/lib/live/mount/medium"):
        if not os.path.isdir(m):
            continue
        code, out = _sh(["findmnt", "-no", "SOURCE", m], timeout=4)
        src = (out.strip().splitlines() or [""])[0].strip()
        if not src:
            continue
        code, parent = _sh(["lsblk", "-no", "PKNAME", src], timeout=4)
        parent = (parent.strip().splitlines() or [""])[0].strip()
        return "/dev/" + parent if parent else src
    return ""


def _disk_ok(disk):
    if not re.fullmatch(r"/dev/[A-Za-z0-9]+", disk or ""):
        return False
    try:
        return stat.S_ISBLK(os.stat(disk).st_mode)
    except Exception:
        return False


def _disk_size_mb(disk):
    # blockdev 需要能打开块设备；桌面后端以普通用户 nova 运行，部分发行版
    # 的 /dev/sdX 权限为 root:disk 660，此时 blockdev 会失败。lsblk 从 sysfs
    # 读取容量，不需要设备节点读权限，作为可靠的兜底。
    attempts = (
        ["blockdev", "--getsize64", disk],
        ["lsblk", "-b", "-dno", "SIZE", disk],
        ["blockdev", "--getsz", disk],
    )
    for idx, cmd in enumerate(attempts):
        code, out = _sh(cmd, timeout=6)
        if code != 0:
            continue
        for line in out.splitlines():
            value = line.strip().replace(",", "")
            if not value:
                continue
            # 个别 util-linux/VMware 组合即使传了 -b 仍输出 21.5G；
            # 以前只接受纯数字，导致 21.5GB 磁盘被误判成 0/<8GB。
            m = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)\s*([KMGTP]?)", value, re.I)
            if not m:
                continue
            number = float(m.group(1))
            suffix = m.group(2).upper()
            mult = {"": 1, "K": 1024, "M": 1024 ** 2, "G": 1024 ** 3,
                    "T": 1024 ** 4, "P": 1024 ** 5}[suffix]
            raw = int(number * mult)
            if idx == 2:  # blockdev --getsz 的单位是 512 字节扇区
                raw *= 512
            if raw > 0:
                return raw // 1024 // 1024
    # 最后再读 sysfs；/sys/class/block/sda/size 的单位是 512 字节扇区。
    try:
        name = os.path.basename(disk)
        with open("/sys/class/block/%s/size" % name, "r") as fh:
            sectors = int(fh.read().strip())
        if sectors > 0:
            return sectors * 512 // 1024 // 1024
    except Exception:
        pass
    return 0


def install_disks():
    code, out = _sh(["lsblk", "-J", "-b", "-d", "-o", "NAME,SIZE,MODEL,TYPE,TRAN,ROTA"], timeout=8)
    live = _live_disk()
    disks = []
    if code == 0:
        try:
            obj = json.loads(out)
        except Exception:
            obj = {}
        for item in obj.get("blockdevices", []):
            typ = str(item.get("type") or item.get("TYPE") or "")
            if typ != "disk":
                continue
            name = str(item.get("name") or item.get("NAME") or "")
            if not name or name.startswith(("zram", "loop", "sr", "ram")):
                continue
            path = "/dev/" + name
            if not os.path.exists(path):
                continue
            try:
                size = int(item.get("size") or item.get("SIZE") or 0)
            except Exception:
                size = 0
            size_mb = size // 1024 // 1024
            if size_mb <= 0:
                size_mb = _disk_size_mb(path)
                size = size_mb * 1024 * 1024
            is_live = path == live
            installable = size_mb >= 8192 and not is_live
            reason = "Live 启动介质" if is_live else ("小于 8 GB" if size_mb < 8192 else "")
            disks.append({
                "path": path, "name": name, "size": size,
                "size_gb": round(size / 1000 / 1000 / 1000, 1) if size else 0,
                "model": (str(item.get("model") or item.get("MODEL") or "").strip() or "磁盘"),
                "tran": str(item.get("tran") or item.get("TRAN") or ""),
                "rota": bool(item.get("rota") or item.get("ROTA")),
                "live": is_live, "installable": installable, "reason": reason,
            })
    return {"ok": True, "disks": disks, "live_disk": live, "live": _live_medium()}


def install_plan(disk):
    disk = (disk or "").strip()
    if not _disk_ok(disk):
        return {"ok": False, "error": "目标不是整块磁盘"}
    code, out = _sh(["lsblk", "-dno", "TYPE", disk], timeout=4)
    if (out.strip().splitlines() or [""])[0].strip() != "disk":
        return {"ok": False, "error": "目标不是整块磁盘"}
    live = _live_disk()
    if disk == live:
        return {"ok": False, "error": "不能安装到当前 Live 启动介质"}
    size_mb = _disk_size_mb(disk)
    if size_mb <= 0:
        return {"ok": False, "error": "无法读取磁盘容量"}
    if size_mb < 8192:
        return {"ok": False, "error": "磁盘小于 8 GB"}
    esp_mb = 512
    if size_mb < 12288:
        root_mb = size_mb - esp_mb - 8
        data_mb = 0
        layout = "single"
    else:
        root_mb = max(8192, min(32768, size_mb * 55 // 100))
        data_mb = size_mb - esp_mb - root_mb - 8
        if data_mb < 4096:
            data_mb = 4096
            root_mb = size_mb - esp_mb - data_mb - 8
        layout = "three"
    parts = [
        {"name": "NOVAEFI", "size_mb": esp_mb, "size_gb": round(esp_mb / 1024, 1), "fs": "vfat", "role": "UEFI 启动分区"},
        {"name": "NOVAOS", "size_mb": root_mb, "size_gb": round(root_mb / 1024, 1), "fs": "ext4", "role": "系统根分区"},
    ]
    if data_mb > 0:
        parts.append({"name": "NOVAOS-DATA", "size_mb": data_mb, "size_gb": round(data_mb / 1024, 1),
                      "fs": "ext4", "role": "数据分区（/home 与 /opt）"})
    return {"ok": True, "disk": disk, "size_gb": round(size_mb / 1024, 1),
            "layout": layout, "parts": parts,
            "warning": "" if data_mb else "磁盘小于 12 GB，将使用单根分区布局，不创建独立数据分区。"}


def install_start(disk, confirm):
    global INSTALL_PROC
    disk = (disk or "").strip()
    # v4.14：确认改为一次点击 + 页面警告，不再要求输入 ERASE。
    # 仍保留该接口兼容旧前端；传入任意旧确认词不会阻止安装。
    plan = install_plan(disk)
    if not plan.get("ok"):
        return {"ok": False, "error": plan.get("error", "磁盘不可用")}
    with INSTALL_LOCK:
        if INSTALL_STATE.get("running"):
            return {"ok": False, "error": "已有安装任务在运行"}
        logpath = INSTALL_STATE["log"]
        try:
            fh = open(logpath, "w", encoding="utf-8", errors="replace")
        except Exception as e:
            return {"ok": False, "error": "无法创建安装日志：" + str(e)}
        cmd = ["sudo", "-n"]
        stdbuf = shutil.which("stdbuf")
        if stdbuf:
            cmd += [stdbuf, "-oL", "-eL"]
        cmd += ["/usr/bin/novaos-install", "--auto", "--no-poweroff", disk]
        try:
            proc = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT,
                                    text=True, bufsize=1, start_new_session=True)
        except Exception as e:
            fh.close()
            return {"ok": False, "error": "启动安装器失败：" + str(e)}
        INSTALL_PROC = proc
        INSTALL_STATE.update({"running": True, "disk": disk, "started": time.time(),
                              "finished": 0, "code": None})
    threading.Thread(target=_install_monitor, args=(proc, fh), daemon=True).start()
    return {"ok": True, "disk": disk, "plan": plan, "log": logpath}


def _install_monitor(proc, fh):
    code = proc.wait()
    try:
        fh.close()
    except Exception:
        pass
    with INSTALL_LOCK:
        INSTALL_STATE.update({"running": False, "finished": time.time(), "code": code})


def install_status():
    with INSTALL_LOCK:
        st = dict(INSTALL_STATE)
    if INSTALL_PROC is not None and st.get("running") and INSTALL_PROC.poll() is not None:
        with INSTALL_LOCK:
            INSTALL_STATE.update({"running": False, "finished": time.time(), "code": INSTALL_PROC.returncode})
            st = dict(INSTALL_STATE)
    log = ""
    phase = 0
    phase_label = ""
    try:
        with open(st["log"], "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        log = "".join(lines[-160:])
        for line in reversed(lines):
            m = re.match(r"PHASE:(\d+):(.*)", line.strip())
            if m:
                phase = int(m.group(1))
                phase_label = m.group(2).strip()
                break
    except Exception:
        pass
    started = st.get("started") or 0
    elapsed = int(time.time() - started) if started else 0
    code = st.get("code")
    if st.get("running"):
        message = "正在安装，请勿关闭电源"
    elif code == 0:
        message = "安装完成，可以重启进入已安装系统"
    elif code is not None:
        message = "安装失败，请检查日志"
    else:
        message = "未开始"
    return {"ok": True, "running": bool(st.get("running")), "disk": st.get("disk", ""),
            "code": code, "elapsed": elapsed, "log": log, "message": message,
            "phase": phase, "phase_label": phase_label, "done": code is not None}


def install_reboot():
    threading.Thread(target=lambda: (time.sleep(0.6), subprocess.Popen(
        ["sudo", "-n", "systemctl", "reboot"])), daemon=True).start()
    return {"ok": True}


def _cpu_percent():
    try:
        with open("/proc/stat") as f:
            vals = [float(x) for x in f.readline().split()[1:]]
        # 用 1 秒差值；stress 监控线程每 0.4 秒调用一次，这里做简单累计平均
        idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
        total = sum(vals)
        return max(0, min(100, round((1 - idle / total) * 100))) if total else 0
    except Exception:
        return 0


def _mem_pct():
    try:
        info = {}
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":", 1)
                info[k] = int(v.strip().split()[0])
        total = info.get("MemTotal", 0)
        avail = info.get("MemAvailable", info.get("MemFree", 0))
        return round((1 - avail / total) * 100) if total else 0
    except Exception:
        return 0


def stress_start(seconds=12):
    global STRESS_PROC
    try:
        seconds = max(5, min(30, int(seconds)))
    except Exception:
        seconds = 12
    with STRESS_LOCK:
        if STRESS_STATE.get("running"):
            return {"ok": False, "error": "压力测试正在运行"}
        try:
            proc = subprocess.Popen([sys.executable, "-c", STRESS_CODE, str(seconds)],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    start_new_session=True)
        except Exception as e:
            return {"ok": False, "error": str(e)}
        STRESS_PROC = proc
        STRESS_STATE.update({"running": True, "started": time.time(), "duration": seconds,
                             "peak_cpu": 0, "peak_mem": 0, "code": None})
    threading.Thread(target=_stress_monitor, args=(proc,), daemon=True).start()
    return {"ok": True, "duration": seconds}


def _stress_monitor(proc):
    peak_cpu = 0
    peak_mem = 0
    while proc.poll() is None:
        peak_cpu = max(peak_cpu, int(_cpu_percent()))
        peak_mem = max(peak_mem, int(_mem_pct()))
        time.sleep(0.4)
    with STRESS_LOCK:
        STRESS_STATE.update({"running": False, "peak_cpu": peak_cpu,
                             "peak_mem": peak_mem, "code": proc.returncode})


def stress_status():
    with STRESS_LOCK:
        st = dict(STRESS_STATE)
    if STRESS_PROC is not None and st.get("running") and STRESS_PROC.poll() is not None:
        with STRESS_LOCK:
            STRESS_STATE.update({"running": False, "code": STRESS_PROC.returncode})
            st = dict(STRESS_STATE)
    started = st.get("started") or 0
    elapsed = int(time.time() - started) if started else 0
    return {"ok": True, "running": bool(st.get("running")), "elapsed": elapsed,
            "duration": st.get("duration", 12), "peak_cpu": st.get("peak_cpu", 0),
            "peak_mem": st.get("peak_mem", 0), "code": st.get("code"),
            "done": st.get("code") is not None,
            "message": "测试中" if st.get("running") else ("完成" if st.get("code") == 0 else "未运行")}
