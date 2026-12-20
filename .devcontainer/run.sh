#!/usr/bin/env bash
set -u
LOG=/tmp/ploxos-run.log
mkdir -p codespace-output
exec > >(tee "$LOG") 2>&1
echo "== ploxOS Codespace QEMU display self-test =="
date -u
uname -a; echo "cpus=$(nproc)"; free -h; df -h / | tail -1
echo "--- GitHub connectivity (official HTTPS) ---"
curl -sS -o /dev/null -w "github.com HTTP %{http_code}, %{time_total}s\n" --max-time 20 https://github.com || true
echo "git=$(git --version 2>/dev/null) gh=$(gh --version 2>/dev/null | head -1 || echo missing)"
export DEBIAN_FRONTEND=noninteractive
echo "--- apt install qemu + novnc ---"
sudo apt-get update -qq
sudo apt-get install -y -qq qemu-system-x86 qemu-utils python3-pip imagemagick net-tools novnc websockify >/tmp/apt.log 2>&1 || { echo apt_failed; tail -30 /tmp/apt.log; }
echo "qemu: $(qemu-system-x86_64 --version | head -1)"
if [ -e /dev/kvm ]; then echo "KVM: available"; KVM="-enable-kvm"; else echo "KVM: unavailable (TCG)"; KVM=""; fi
qemu-system-x86_64 -machine q35 -m 512 -vga std $KVM -vnc 127.0.0.1:1 -monitor unix:/tmp/qmon.sock,server,nowait -serial file:/tmp/qemu-serial.log >/tmp/qemu.out 2>&1 &
QPID=$!
sleep 6
echo "qemu_pid=$QPID alive=$(kill -0 $QPID 2>/dev/null && echo yes || echo no)"
(ss -lnt 2>/dev/null || netstat -lnt 2>/dev/null) | grep -E '5901' || echo "port 5901 not found"
python3 - <<'PY'
import socket,time
try:
    s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM); s.connect('/tmp/qmon.sock'); time.sleep(.3)
    s.sendall(b'screendump /tmp/qemu-monitor.ppm\n'); time.sleep(1)
    print('monitor:',s.recv(2048).decode(errors='replace').strip()); s.close()
except Exception as e: print('monitor error',e)
PY
if [ -f /tmp/qemu-monitor.ppm ]; then convert /tmp/qemu-monitor.ppm codespace-output/qemu-monitor.png && echo "monitor screendump saved"; fi
websockify --web /usr/share/novnc 6080 127.0.0.1:5901 >/tmp/novnc.log 2>&1 &
WPID=$!
sleep 2
curl -sS -o /dev/null -w "noVNC HTTP %{http_code}\n" --max-time 10 http://127.0.0.1:6080/vnc.html || true
python3 -m pip install -q --user vncdotool pillow >/tmp/pip.log 2>&1 || true
export PATH="$HOME/.local/bin:$PATH"
if command -v vncdo >/dev/null 2>&1; then vncdo -s 127.0.0.1:1 capture codespace-output/qemu-vnc.png && echo "vnc capture saved"; else echo "vncdo missing"; fi
kill $WPID $QPID 2>/dev/null || true
sleep 1
{ echo "== qemu stderr/out =="; head -20 /tmp/qemu.out 2>/dev/null; echo "== qemu serial =="; head -20 /tmp/qemu-serial.log 2>/dev/null; echo "== apt tail =="; tail -6 /tmp/apt.log 2>/dev/null; } > codespace-output/summary.txt
cp "$LOG" codespace-output/run.log
echo "--- saving to branch ---"
git config user.name "Codespace Bot"; git config user.email "codespace@users.noreply.github.com"
git add codespace-output .devcontainer/run.sh 2>/dev/null || true
git commit -m "test: Codespace QEMU install and display screenshots" || true
git push origin HEAD && echo PUSH_OK || echo PUSH_FAILED
echo "== DONE =="
