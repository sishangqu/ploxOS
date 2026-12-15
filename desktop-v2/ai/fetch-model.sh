#!/bin/sh
# 下载 ploxOS 本地助手使用的 Qwen2.5-0.5B-Instruct Q4_0 GGUF。
set -eu
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
FILE="$DIR/qwen2.5-0.5b-instruct-q4_0.gguf"
URL="https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_0.gguf"
if [ -f "$FILE" ]; then
  echo "already exists: $FILE"
  exit 0
fi
command -v curl >/dev/null 2>&1 || { echo "需要 curl" >&2; exit 1; }
echo "下载 Qwen2.5-0.5B-Instruct Q4_0（约 409MB）..."
curl -L --fail --retry 3 -o "$FILE.part" "$URL"
mv "$FILE.part" "$FILE"
echo "完成：$FILE"
