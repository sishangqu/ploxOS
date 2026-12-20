#!/usr/bin/env python3
import sys, os, json, time, urllib.request, subprocess, re, threading, socket, shutil
OUT = sys.argv[1]
QSTART = int(sys.argv[2])
BASE = "http://127.0.0.1:18765"
REPORT_PATH = os.path.join(OUT, "report.json")
REPORT = {"qemu_start_epoch_ms": QSTART, "tested_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

def save(stage=None):
    if stage is not None:
        REPORT["stage"] = stage
    REPORT["updated_epoch"] = round(time.time(), 3)
    tmp = REPORT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    os.replace(tmp, REPORT_PATH)

def http_json(path, method="GET", payload=None, timeout=5):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))

def safe(path, method="GET", payload=None, timeout=4):
    try:
        return http_json(path, method, payload, timeout)
    except Exception as e:
        return {"ok": False, "error": repr(e)[:200]}

VNCDO = shutil.which("vncdo") or os.path.expanduser("~/.local/bin/vncdo")
def vnc(*args, timeout=25):
    try:
        p = subprocess.run([VNCDO, "-s", "127.0.0.1:1"] + [str(a) for a in args],
                           capture_output=True, text=True, timeout=timeout)
        return p.returncode == 0, (p.stdout + p.stderr).strip()[-300:]
    except Exception as e:
        return False, repr(e)[:300]

def mon_screendump(path):
    ppm = "/tmp/qmon-shot.ppm"
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(6)
        s.connect("/tmp/qmon4.sock")
        time.sleep(0.2)
        try: s.recv(4096)
        except Exception: pass
        s.sendall(("screendump %s\n" % ppm).encode())
        time.sleep(1.2)
        try: s.recv(8192)
        except Exception: pass
        s.close()
        from PIL import Image
        Image.open(ppm).save(path)
        return os.path.exists(path) and os.path.getsize(path) > 5000
    except Exception as e:
        REPORT.setdefault("shot_errors", []).append("mon:" + repr(e)[:160])
        return False

def shot(name):
    path = os.path.join(OUT, name)
    ok, msg = vnc("capture", path, timeout=35)
    if ok and os.path.exists(path) and os.path.getsize(path) > 5000:
        return True
    if os.path.exists(path):
        try: os.remove(path)
        except Exception: pass
    if "shot_errors" not in REPORT: REPORT["shot_errors"] = []
    REPORT["shot_errors"].append("vnc:" + str(msg)[:160])
    return mon_screendump(path)

def click(x, y):
    ok, msg = vnc("move", x, y, "click", "1", timeout=15)
    if not ok:
        REPORT.setdefault("click_errors", []).append({"xy": [x, y], "msg": msg})
    return ok

def qpid_stats():
    try:
        pid = open("/tmp/qemu4.pid").read().strip()
        out = subprocess.run(["ps", "-p", pid, "-o", "%cpu=,rss="], capture_output=True, text=True, timeout=3).stdout.strip()
        if not out:
            return {}
        parts = out.split()
        return {"host_qemu_cpu_pct": float(parts[0]), "host_qemu_rss_mb": round(float(parts[1]) / 1024)}
    except Exception:
        return {}

def sleep_to(t0, dt):
    rem = t0 + dt - time.time()
    if rem > 0:
        time.sleep(rem)

# 1) health API
t0 = time.time()
health_ms = None
while time.time() - t0 < 420:
    try:
        h = http_json("/api/health", timeout=1.2)
        if h.get("ok"):
            health_ms = round(time.time() * 1000 - QSTART)
            break
    except Exception:
        pass
    time.sleep(0.4)
REPORT["health_api_ms_since_qemu_start"] = health_ms
save("health_api")
if health_ms is None:
    shot("00-boot-timeout.png")
    REPORT["boot_timeout"] = True
    save("health_timeout")
    print("PROBE_HEALTH_TIMEOUT", flush=True)
    sys.exit(0)

# 2) boot log / first paint
boot_text = ""
first_paint_ms = None
t1 = time.time()
while time.time() - t1 < 150:
    j = safe("/api/monitor/logs?source=boot&lines=200", timeout=4)
    boot_text = j.get("text", "") if isinstance(j, dict) else str(j)
    if "first_paint_epoch_ms=" in boot_text:
        break
    time.sleep(0.6)
REPORT["boot_log"] = boot_text[-12000:]
for label in ("server_listen", "first_paint"):
    m = re.search(label + r"_epoch_ms=(\d+)", boot_text)
    if m:
        REPORT[label + "_ms_since_qemu_start"] = int(m.group(1)) - QSTART
save("first_paint_marker")
time.sleep(2.5)
shot("01-desktop.png")
REPORT["guest_stats_after_boot"] = safe("/api/stats", timeout=8)
REPORT["ai_status_before_test"] = safe("/api/ai/status", timeout=8)
REPORT["wm_before_browser"] = safe("/api/wm/state", timeout=4)
save("desktop_ready")

# 3) API browser AI test
ARTICLE = ("星海公园位于城市东部，是市民休闲散步的好去处。公园内有一片开阔的湖面，清晨常有白鹭在水边觅食。"
           "湖边铺设了环形步道，全长约三公里，适合慢跑和骑行。周末，许多家庭会在草坪上野餐，孩子们在游乐区玩耍。"
           "公园管理处表示，今年将新增二十盏太阳能路灯，并把东门附近的旧停车场改造成雨水花园，预计十月前完工。"
           "改造期间，东门开放时间调整为早上六点至晚上八点。")
api_payload = {"url": "http://10.0.2.2:8899/", "title": "星海公园改造", "text": ARTICLE, "mode": "brief", "question": ""}
api_box = {}
def api_worker():
    st = time.time()
    try:
        res = http_json("/api/browser/ai", method="POST", payload=api_payload, timeout=590)
        api_box["result"] = res
    except Exception as e:
        api_box["error"] = repr(e)[:300]
    api_box["elapsed_s"] = round(time.time() - st, 3)

th = threading.Thread(target=api_worker, daemon=True)
t_api = time.time()
th.start()
polls = []
while th.is_alive():
    s = safe("/api/ai/status", timeout=3)
    gs = safe("/api/stats", timeout=3)
    row = {"t": round(time.time() - t_api, 1),
           "ai_ready": s.get("ready") if isinstance(s, dict) else None,
           "ai_loading": s.get("loading") if isinstance(s, dict) else None,
           "ai_progress": s.get("load_progress") if isinstance(s, dict) else None,
           "ai_stage": s.get("load_stage") if isinstance(s, dict) else None,
           "ai_elapsed": s.get("load_elapsed") if isinstance(s, dict) else None,
           "ai_error": s.get("error") if isinstance(s, dict) else None,
           "ai_threads": s.get("threads") if isinstance(s, dict) else None,
           "guest_cpu": gs.get("cpu") if isinstance(gs, dict) else None,
           "mem_pct": (gs.get("mem") or {}).get("pct") if isinstance(gs, dict) else None,
           "mem_used_mb": round((gs.get("mem") or {}).get("used", 0) / 1048576) if isinstance(gs, dict) else None}
    row.update(qpid_stats())
    polls.append(row)
    time.sleep(3)
th.join(timeout=5)
with open(os.path.join(OUT, "ai-api-poll.jsonl"), "w", encoding="utf-8") as f:
    for row in polls:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
REPORT["browser_ai_api"] = api_box
REPORT["browser_ai_api_poll_max"] = {
    "max_guest_cpu": max([p.get("guest_cpu") or 0 for p in polls], default=0),
    "max_mem_pct": max([p.get("mem_pct") or 0 for p in polls], default=0),
    "max_host_qemu_cpu_pct": max([p.get("host_qemu_cpu_pct") or 0 for p in polls], default=0),
    "max_host_qemu_rss_mb": max([p.get("host_qemu_rss_mb") or 0 for p in polls], default=0),
    "samples": len(polls),
}
save("ai_api_done")
time.sleep(2)
REPORT["guest_stats_after_ai_api"] = safe("/api/stats", timeout=8)
save("ai_api_stats")

# 4) launch browser at local test page, measure window appearance
before = REPORT.get("wm_before_browser") or {}
before_ids = set()
for w in (before.get("wins") or []):
    if isinstance(w, dict):
        before_ids.add(str(w.get("id") or w.get("wid") or ""))
t_launch = time.time()
launch_res = safe("/api/launch", method="POST", payload={"app": "browser", "url": "http://10.0.2.2:8899/"}, timeout=8)
win = None
win_ms = None
while time.time() - t_launch < 120:
    st = safe("/api/wm/state", timeout=3)
    for w in (st.get("wins") or []):
        if not isinstance(w, dict):
            continue
        wid = str(w.get("id") or w.get("wid") or "")
        txt = " ".join(str(w.get(k, "")) for k in ("name", "title", "cls", "icon", "class")).lower()
        if (wid and wid not in before_ids) or "browser" in txt or "plox-browser" in txt or w.get("cls") == "g-browser" or w.get("icon") == "globe":
            win = w
            win_ms = round((time.time() - t_launch) * 1000)
            break
    if win:
        break
    time.sleep(0.4)
REPORT["browser_launch"] = {"api_response": launch_res, "window_detect_ms": win_ms, "window": win}
save("browser_window_detected")
time.sleep(8)
shot("02-browser-page.png")
REPORT["wm_after_browser"] = safe("/api/wm/state", timeout=4)
REPORT["guest_stats_after_browser"] = safe("/api/stats", timeout=8)
save("browser_page_loaded")

# 5) UI AI panel open -> generate -> staged screenshots
ui_start = time.time()
click(1540, 151)
time.sleep(2.5)
shot("03-ai-panel.png")
click(1460, 447)
time.sleep(2.5)
shot("04-ai-loading.png")
ui_t0 = time.time()
api_ok = bool((api_box.get("result") or {}).get("ok"))
api_elapsed = float(api_box.get("elapsed_s") or 0)
final_wait = 300 if not api_ok else max(150, min(360, int(api_elapsed) + 90))
for dt, name in ((30, "05-ai-wait-30s.png"), (90, "06-ai-wait-90s.png"), (final_wait, "07-ai-final.png")):
    sleep_to(ui_t0, dt)
    shot(name)
REPORT["browser_ai_ui"] = {
    "clicked_ai_button": [1540, 151], "clicked_generate": [1460, 447],
    "api_ok": api_ok, "api_elapsed_s": api_elapsed,
    "final_shot_after_generate_s": round(time.time() - ui_t0, 1),
    "final_wait_s": final_wait,
    "screenshots": ["03-ai-panel.png", "04-ai-loading.png", "05-ai-wait-30s.png", "06-ai-wait-90s.png", "07-ai-final.png"],
}
REPORT["ai_status_after_test"] = safe("/api/ai/status", timeout=8)
REPORT["guest_stats_after_test"] = safe("/api/stats", timeout=8)
REPORT["guard_after_test"] = safe("/api/guard/status", timeout=8)
save("ui_test_done")
print("PROBE_DONE", flush=True)
