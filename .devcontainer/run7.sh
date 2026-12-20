#!/usr/bin/env bash
set -u
DIR="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$DIR/codespace-output-4core"
cd "$DIR"
rm -rf "$OUT"
mkdir -p "$OUT"
echo "$$" > /tmp/ploxos-run7.pid
exec > >(tee -a "$OUT/progress.txt") 2>&1

write_status() {
python3 - "$OUT/status.json" "$1" "$2" <<'PY'
import json, os, sys, time
p, stage, detail = sys.argv[1], sys.argv[2], sys.argv[3]
tmp = p + ".tmp"
with open(tmp, "w", encoding="utf-8") as f:
    json.dump({"stage": stage, "detail": detail, "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "epoch": time.time()}, f, ensure_ascii=False, indent=2)
os.replace(tmp, p)
PY
}
step() { echo "[$(date -u +%H:%M:%S)] STAGE $1 :: $2"; write_status "$1" "$2"; }

git config user.name "Codespace Bot"
git config user.email "codespace@users.noreply.github.com"
sync_git() {
  git add -f "$OUT" .devcontainer/run7.sh .devcontainer/probe5.py .devcontainer/devcontainer.json >/dev/null 2>&1 || true
  if ! git diff --cached --quiet 2>/dev/null; then
    git commit -q -m "wip: 4-core ploxOS benchmark $(date -u +%H:%M:%S)" >/dev/null 2>&1 || true
    timeout 45 git push -q origin HEAD >/dev/null 2>&1 || echo "[$(date -u +%H:%M:%S)] git_push_failed_or_timeout"
  fi
}
( sleep 2; while [ ! -f "$OUT/DONE" ]; do sync_git; sleep 15; done ) &
SYNC_PID=$!

cleanup() {
  rc=$?
  echo "[$(date -u +%H:%M:%S)] script exiting rc=$rc"
  touch "$OUT/DONE"
  kill "$SYNC_PID" 2>/dev/null || true
  wait "$SYNC_PID" 2>/dev/null || true
  if [ -n "${PROG_PID:-}" ]; then kill "$PROG_PID" 2>/dev/null || true; fi
  if [ -n "${HTTP_PID:-}" ]; then kill "$HTTP_PID" 2>/dev/null || true; fi
  sync_git
}
trap cleanup EXIT

step "script_start" "ploxOS v4.34 4-core Codespace benchmark run7 (temp.sh mirror)"
{
  date -u
  uname -a
  echo "host_cpus=$(nproc)"
  free -h
  df -h / | tail -1
} > "$OUT/host.txt" 2>&1
cat "$OUT/host.txt"

ISO_URL="https://temp.sh/KTYdg/ploxOS-v4.34-amd64.iso"
ISO="$DIR/ploxOS-v4.34-amd64.iso"
ISO_START=$(date +%s)
step "iso_download_start" "HTTP POST download 3GB ISO from temp.sh"
( curl -fsSL --retry 3 --retry-delay 3 --connect-timeout 30 --max-time 1200 -X POST -o "$ISO.part" "$ISO_URL"; rc=$?; echo "curl_rc=$rc bytes=$(stat -c%s "$ISO.part" 2>/dev/null || echo 0)" > "$OUT/iso-result.txt"; if [ $rc -eq 0 ] && [ -s "$ISO.part" ]; then mv "$ISO.part" "$ISO"; touch "$OUT/ISO_DONE"; echo ISO_DOWNLOAD_OK; else echo ISO_DOWNLOAD_FAILED; fi ) > "$OUT/iso-download.txt" 2>&1 &
ISO_PID=$!
(
  while [ ! -f "$OUT/ISO_DONE" ] && [ ! -f "$OUT/DONE" ]; do
    if [ -f "$ISO.part" ]; then
      sz=$(stat -c%s "$ISO.part" 2>/dev/null || echo 0)
      echo "$(date -u +%T) bytes=$sz elapsed=$(($(date +%s)-ISO_START))" > "$OUT/iso-progress.txt"
    fi
    sleep 3
  done
) &
PROG_PID=$!

step "deps_install" "installing qemu-system-x86 + vncdotool"
if ! command -v qemu-system-x86_64 >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  { sudo apt-get update -qq && sudo apt-get install -y -qq qemu-system-x86 python3-pip net-tools; } > /tmp/apt7.log 2>&1 || { echo "apt_failed"; tail -30 /tmp/apt7.log; }
fi
qemu-system-x86_64 --version 2>/dev/null | head -1 || echo "qemu_missing"
python3 -m pip install -q --user vncdotool pillow > /tmp/pip7.log 2>&1 || python3 -m pip install -q --user --break-system-packages vncdotool pillow >> /tmp/pip7.log 2>&1 || { echo "pip_failed"; tail -20 /tmp/pip7.log; }
export PATH="$HOME/.local/bin:$PATH"
echo "vncdo=$(command -v vncdo || echo missing) pillow=$(python3 -c 'import PIL; print(PIL.__version__)' 2>/dev/null || echo missing)"
if [ -e /dev/kvm ]; then echo "KVM: available"; else echo "KVM: unavailable (TCG multi-thread)"; fi

if kill -0 "$ISO_PID" 2>/dev/null; then step "waiting_iso" "deps ready; waiting for ISO download"; fi
wait "$ISO_PID" 2>/dev/null || true
echo "iso_download_seconds=$(($(date +%s)-ISO_START))"
cat "$OUT/iso-download.txt" 2>/dev/null | tail -5 || true
if [ ! -s "$ISO" ] || [ ! -f "$OUT/ISO_DONE" ]; then
  step "iso_failed" "$(tail -c 400 "$OUT/iso-download.txt" 2>/dev/null)"
  exit 1
fi
ls -lh "$ISO" | tee "$OUT/iso-file.txt"
step "iso_ready" "ISO downloaded in $(($(date +%s)-ISO_START))s"

mkdir -p /tmp/plox-final-test
cat > /tmp/plox-final-test/index.html <<'HTML'
<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>星海公园改造</title></head>
<body><main><h1>星海公园改造</h1>
<p>星海公园位于城市东部，是市民休闲散步的好去处。公园内有一片开阔的湖面，清晨常有白鹭在水边觅食。湖边铺设了环形步道，全长约三公里，适合慢跑和骑行。</p>
<p>周末，许多家庭会在草坪上野餐，孩子们在游乐区玩耍。公园管理处表示，今年将新增二十盏太阳能路灯，并把东门附近的旧停车场改造成雨水花园，预计十月前完工。改造期间，东门开放时间调整为早上六点至晚上八点。</p>
</main></body></html>
HTML
( cd /tmp/plox-final-test && exec python3 -m http.server 8899 --bind 0.0.0.0 ) >/tmp/plox-http.log 2>&1 &
HTTP_PID=$!
echo $HTTP_PID > /tmp/plox-http.pid

step "qemu_start" "4 vCPU, 10240 MB RAM, TCG multi-thread, 1920x1080"
QSTART=$(python3 -c 'import time; print(int(time.time()*1000))')
echo $QSTART > /tmp/qstart4.ms
if ! qemu-system-x86_64 -machine q35 -accel tcg,thread=multi -m 10240 -smp 4 \
  -cdrom "$ISO" -boot d -vga none -device virtio-vga,xres=1920,yres=1080 \
  -device qemu-xhci -device usb-tablet \
  -vnc 127.0.0.1:1 \
  -nic user,model=e1000,hostfwd=tcp:127.0.0.1:18765-:8765 \
  -monitor unix:/tmp/qmon4.sock,server,nowait \
  -serial file:/tmp/qemu4-serial.log \
  -daemonize -pidfile /tmp/qemu4.pid 2> "$OUT/qemu-start.txt"; then
  step "qemu_failed" "$(tail -c 300 "$OUT/qemu-start.txt" 2>/dev/null)"
  exit 1
fi
QPID=$(cat /tmp/qemu4.pid)
echo "qemu_pid=$QPID start_ms=$QSTART" | tee -a "$OUT/qemu-start.txt"
echo $QPID > "$OUT/qemu.pid"

step "probe_running" "waiting for guest API, boot, AI API, browser UI"
python3 "$DIR/.devcontainer/probe5.py" "$OUT" "$QSTART" || echo PROBE_FAILED
step "probe_finished" "cleaning up qemu"
kill "$QPID" 2>/dev/null || true
kill "$HTTP_PID" 2>/dev/null || true
sleep 1
cp "$OUT/progress.txt" "$OUT/run7.txt" 2>/dev/null || true
step "done" "benchmark finished"
