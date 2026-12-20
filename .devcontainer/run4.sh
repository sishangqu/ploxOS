#!/usr/bin/env bash
set -u
DIR="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$DIR/codespace-output-4core"
LOG=/tmp/ploxos-run4.log
mkdir -p "$OUT" "$OUT/polls"
cd "$DIR"
exec > >(tee "$LOG") 2>&1
echo "== ploxOS v4.34 4-core Codespace ISO boot + browser AI benchmark =="
date -u
uname -a
echo "host_cpus=$(nproc)"; free -h; df -h / | tail -1
ISO_URL="https://aka.doubaocdn.com/s/v2aVQ2fuul"
ISO="$DIR/ploxOS-v4.34-amd64.iso"
ISO_START=$(date +%s)
echo "--- downloading ISO (background while installing deps) ---"
( curl -fL --retry 4 --retry-delay 2 --connect-timeout 25 --max-time 900 -o "$ISO.part" "$ISO_URL" && mv "$ISO.part" "$ISO" && echo ISO_DOWNLOAD_OK ) > "$OUT/iso-download.log" 2>&1 &
ISO_PID=$!
export DEBIAN_FRONTEND=noninteractive
sudo apt-get update -qq
sudo apt-get install -y -qq qemu-system-x86 qemu-utils python3-pip imagemagick net-tools tesseract-ocr tesseract-ocr-chi-sim >/tmp/apt4.log 2>&1 || { echo apt_failed; tail -30 /tmp/apt4.log; }
echo "qemu: $(qemu-system-x86_64 --version | head -1)"
python3 -m pip install -q --user vncdotool pillow >/tmp/pip4.log 2>&1 || true
export PATH="$HOME/.local/bin:$PATH"
echo "vncdo=$(command -v vncdo || echo missing) tesseract=$(command -v tesseract || echo missing)"
if [ -e /dev/kvm ]; then echo "KVM: available"; KVM="-enable-kvm"; else echo "KVM: unavailable (TCG multi-thread)"; KVM=""; fi
wait $ISO_PID || true
echo "iso_download_seconds=$(($(date +%s)-ISO_START))"
ls -lh "$ISO"
tail -4 "$OUT/iso-download.log"
sha256sum "$ISO" > "$OUT/iso.sha256" 2>/dev/null || true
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
echo $HTTP_PID >/tmp/plox-http.pid
echo "--- starting QEMU (4 vCPU, 10240 MB RAM, 1920x1080) ---"
QSTART=$(python3 -c 'import time; print(int(time.time()*1000))')
echo $QSTART >/tmp/qstart4.ms
qemu-system-x86_64 -machine q35 -accel tcg,thread=multi -m 10240 -smp 4 \
  -cdrom "$ISO" -boot d -vga none -device virtio-vga,xres=1920,yres=1080 \
  -device qemu-xhci -device usb-tablet \
  -vnc 127.0.0.1:1 \
  -nic user,model=e1000,hostfwd=tcp:127.0.0.1:18765-:8765 \
  -monitor unix:/tmp/qmon4.sock,server,nowait \
  -serial file:/tmp/qemu4-serial.log \
  -daemonize -pidfile /tmp/qemu4.pid
QPID=$(cat /tmp/qemu4.pid)
echo "qemu_pid=$QPID start_ms=$QSTART"
echo $QPID > "$OUT/qemu.pid"
python3 "$DIR/.devcontainer/probe4.py" "$OUT" "$QSTART" || echo PROBE_FAILED
echo "--- cleanup qemu ---"
kill "$QPID" 2>/dev/null || true
kill "$HTTP_PID" 2>/dev/null || true
sleep 1
cp "$LOG" "$OUT/run4.txt"
echo "--- saving to branch ---"
git config user.name "Codespace Bot"
git config user.email "codespace@users.noreply.github.com"
git add "$OUT" .devcontainer/run4.sh .devcontainer/probe4.py 2>/dev/null || true
git commit -m "test: 4-core Codespace ploxOS ISO boot + browser AI benchmark" || true
git push origin HEAD && echo PUSH_OK || echo PUSH_FAILED
echo "== DONE =="
