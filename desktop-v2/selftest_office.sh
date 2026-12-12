#!/bin/sh
export DISPLAY=:0
echo "--- 进程概览 ---"
ps -eo pid,user,comm | head -30
echo "--- X ---"
xdpyinfo 2>&1 | head -4
echo "--- server 日志 ---"
tail -20 /tmp/nova-shell-server.log 2>&1
echo "--- firefox ---"
pgrep -a firefox | head -3
echo "--- 启动办公应用 ---"
for a in abiword gnumeric evince; do
  curl -s -X POST -H 'content-type: application/json' -d "{\"exec\":\"$a\"}" http://127.0.0.1:8765/api/app
  echo " <- $a"
  sleep 5
done
sleep 6
echo "--- 进程 ---"
pgrep -a abiword; pgrep -a gnumeric; pgrep -a evince
echo "--- 版本 ---"
abiword --version 2>&1 | head -1
gnumeric --version 2>&1 | head -1
evince --version 2>&1 | head -1
sleep 45
