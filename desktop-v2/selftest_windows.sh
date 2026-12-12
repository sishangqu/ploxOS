#!/bin/sh
# 自检 8：连续拉起三个办公应用，验证窗口尺寸/层叠/整理
TTY=/dev/ttyS0
log() { echo "$1" > "$TTY" 2>/dev/null; }
post() { curl -s -XPOST -d "$1" http://127.0.0.1:8765/api/app >/dev/null 2>&1; }

log "WIN-TEST:start"
post '{"exec":"evince"}';   sleep 10
log "WIN-TEST:1-evince"
post '{"exec":"abiword"}';  sleep 10
log "WIN-TEST:2-abiword"
post '{"exec":"gnumeric"}'; sleep 14
log "WIN-TEST:3-gnumeric"
sleep 22
log "WIN-TEST:tile"
curl -s -XPOST http://127.0.0.1:8765/api/windows/tile > "$TTY" 2>&1
sleep 3
log "WIN-TEST:done"
