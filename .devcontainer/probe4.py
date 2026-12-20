#!/usr/bin/env python3
import sys, os, json, time, urllib.request, urllib.error, subprocess, re, threading
OUT = sys.argv[1]
QSTART = int(sys.argv[2])
BASE = "http://127.0.0.1:18765"
REPORT = {"qemu_start_epoch_ms": QSTART, "tested_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

def save():
    with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)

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

def vnc(*args, timeout=35):
    try:
        p = subprocess.run(["vncdo", "-s", "127.0.0.1:1"] + [str(a) for a in args],
                           capture_output=True, text=True, timeout=timeout)
        return p.returncode == 0, (p.stdout + p.stderr).strip()[-300:]
    except Exception as e:
        return False, repr(e)[:300]

def shot(name):
    path = os.path.join(OUT, name)
    ok, msg = vnc("capture", path, timeout=45)
    return ok and os.path.exists(path)

def click(x, y):
    return vnc("move", x, y, "click", "1", timeout=15)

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

def ocr_panel(img_path, crop_out=None):
    try:
        from PIL import Image
        im = Image.open(img_path).convert("RGB")
        crop = im.crop((1240, 80, min(im.width, 1690), min(im.height, 1000)))
        if crop_out:
            crop.save(crop_out)
        crop = crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS)
        tmp = "/tmp/ai-crop-ocr.png"
        crop.save(tmp)
        r = subprocess.run(["tesseract", tmp, "stdout", "-l", "chi_sim+eng", "--psm", "6"],
                           capture_output=True, text=True, timeout=35)
        return r.stdout.strip()
    except Exception as e:
        return "OCR_ERROR:" + repr(e)[:100]

# 1) Wait for nova shell API (server listen)
t0 = time.time()
health_ms = None
while time.time() - t0 < 360:
    try:
        h = http_json("/api/health", timeout=1.2)
        if h.get("ok"):
            health_ms = round((time.time() - QSTART / 1000.0) * 1000)
            break
    except Exception:
        pass
    time.sleep(0.25)
REPORT["health_api_ms_since_qemu_start"] = health_ms
save()

# 2) Wait for frontend first paint marker (guest boot log)
boot_text = ""
first_paint_ms = None
t1 = time.time()
while time.time() - t1 < 240:
    j = safe("/api/monitor/logs?source=boot&lines=160", timeout=4)
    boot_text = j.get("text", "") if isinstance(j, dict) else ""
    if "first_paint_epoch_ms=" in boot_text:
        break
    time.sleep(0.6)
REPORT["boot_log"] = boot_text
for label in ("server_listen", "first_paint"):
    m = re.search(label + r"_epoch_ms=(\d+)", boot_text)
    if m:
        REPORT[label + "_ms_since_qemu_start"] = int(m.group(1)) - QSTART
save()
time.sleep(2.5)
shot("01-desktop.png")
REPORT["guest_stats_after_boot"] = safe("/api/stats", timeout=8)
REPORT["ai_status_before_test"] = safe("/api/ai/status", timeout=8)
REPORT["wm_before_browser"] = safe("/api/wm/state", timeout=4)
save()

# 3) Direct backend API test of browser AI (brief)
ARTICLE = ("星海公园位于城市东部，是市民休闲散步的好去处。公园内有一片开阔的湖面，清晨常有白鹭在水边觅食。"
           "湖边铺设了环形步道，全长约三公里，适合慢跑和骑行。周末，许多家庭会在草坪上野餐，孩子们在游乐区玩耍。"
           "公园管理处表示，今年将新增二十盏太阳能路灯，并把东门附近的旧停车场改造成雨水花园，预计十月前完工。"
           "改造期间，东门开放时间调整为早上六点至晚上八点。")
api_payload = {"url": "http://10.0.2.2:8899/", "title": "星海公园改造", "text": ARTICLE, "mode": "brief", "question": ""}
api_box = {}
def api_worker():
    st = time.time()
    try:
        res = http_json("/api/browser/ai", method="POST", payload=api_payload, timeout=620)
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
           "ai_ready": s.get("ready"), "ai_loading": s.get("loading"),
           "ai_progress": s.get("load_progress"), "ai_stage": s.get("load_stage"),
           "ai_elapsed": s.get("load_elapsed"), "ai_error": s.get("error"),
           "ai_threads": s.get("threads"), "guest_cpu": gs.get("cpu") if isinstance(gs, dict) else None,
           "mem_pct": (gs.get("mem") or {}).get("pct") if isinstance(gs, dict) else None,
           "mem_used_mb": round((gs.get("mem") or {}).get("used", 0) / 1048576) if isinstance(gs, dict) else None}
    row.update(qpid_stats())
    polls.append(row)
    time.sleep(4)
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
save()
time.sleep(2)
REPORT["guest_stats_after_ai_api"] = safe("/api/stats", timeout=8)
save()

# 4) Launch browser directly at local test page and time window appearance
t_launch = time.time()
launch_res = safe("/api/launch", method="POST", payload={"app": "browser", "url": "http://10.0.2.2:8899/"}, timeout=8)
win = None
win_ms = None
while time.time() - t_launch < 120:
    st = safe("/api/wm/state", timeout=3)
    for w in (st.get("wins") or []):
        txt = " ".join(str(w.get(k, "")) for k in ("name", "title", "cls", "icon")).lower()
        if ("browser" in txt or "plox" in txt or "星海" in txt or w.get("icon") == "globe" or w.get("cls") == "g-browser"):
            win = w
            win_ms = round((time.time() - t_launch) * 1000)
            break
    if win:
        break
    time.sleep(0.5)
REPORT["browser_launch"] = {"api_response": launch_res, "window_detect_ms": win_ms, "window": win}
save()
time.sleep(6)
shot("02-browser-page.png")
REPORT["wm_after_browser"] = safe("/api/wm/state", timeout=4)
REPORT["guest_stats_after_browser"] = safe("/api/stats", timeout=8)
save()

# 5) Open AI panel and click Generate (1920x1080 layout, v4.34)
click(1540, 151)
time.sleep(2.5)
shot("03-ai-panel.png")
click(1460, 447)
time.sleep(2.5)
shot("04-ai-loading.png")
ui_t0 = time.time()
api_elapsed = float(api_box.get("elapsed_s") or 0)
max_wait = max(100, min(560, int(api_elapsed) + 90)) if api_box.get("result", {}).get("ok") else 560
ocr_text = ""
reason = "max_wait"
mid_saved = False
while time.time() - ui_t0 < max_wait:
    if shot("/tmp/ui-check.png"):
        ocr_text = ocr_panel("/tmp/ui-check.png")
        if any(k in ocr_text for k in ("总结完成", "生成失败", "未能生成", "本地 AI 暂时不可用", "timed out", "无法连接")):
            reason = "ocr_detected"
            break
    if not mid_saved and time.time() - ui_t0 > 45:
        shot("05-ai-wait-45s.png")
        mid_saved = True
    time.sleep(16)
ui_elapsed = round(time.time() - ui_t0, 1)
time.sleep(2)
shot("05-ai-final.png")
ocr_final = ocr_panel(os.path.join(OUT, "05-ai-final.png"), os.path.join(OUT, "06-ai-panel-zoom.png"))
if len(ocr_final) > len(ocr_text):
    ocr_text = ocr_final
with open(os.path.join(OUT, "ai-ui-ocr.txt"), "w", encoding="utf-8") as f:
    f.write(ocr_text)
REPORT["browser_ai_ui"] = {"clicked_ai_button": [1540, 151], "clicked_generate": [1460, 447],
                           "wait_max_s": max_wait, "elapsed_to_final_shot_s": ui_elapsed,
                           "stop_reason": reason, "ocr_text": ocr_text}
REPORT["ai_status_after_test"] = safe("/api/ai/status", timeout=8)
REPORT["guest_stats_after_test"] = safe("/api/stats", timeout=8)
REPORT["guard_after_test"] = safe("/api/guard/status", timeout=8)
save()
print("PROBE_DONE")
