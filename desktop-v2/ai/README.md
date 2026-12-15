# ploxOS 本地 AI 运行时

这个目录在发布 ISO 中会被安装到 `/usr/lib/novaos/ai/`，由 `server.py` 懒启动。

## 选择

- 模型：**Qwen2.5-0.5B-Instruct，Q4_0 GGUF**
- 体积：约 409MB
- 许可：Apache-2.0
- 运行时：**llama.cpp `llama-server`**，CPU 推理
- 默认端口：`127.0.0.1:8788`，只允许本机访问

选择 0.5B 而不是 1.5B/3B 的原因：ploxOS 的 Live 环境通常只有 2GB 内存，0.5B Q4 在 2 线程下实测约 30 token/s，能留出足够内存给 WebKit 桌面。

## 目录内容

发布 ISO 内：

```text
/usr/lib/novaos/ai/
  llama-server
  libggml*.so*
  libllama*.so*
  libmtmd.so*
  qwen2.5-0.5b-instruct-q4_0.gguf
```

模型和二进制不进入 Git 仓库，避免仓库膨胀。

## 从源码运行

```sh
cd desktop-v2/ai
./fetch-model.sh
```

`fetch-model.sh` 只下载模型。`llama-server` 可用 llama.cpp 源码在本机编译：

```sh
git clone --depth 1 https://github.com/ggml-org/llama.cpp
cd llama.cpp
cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=OFF -DGGML_OPENMP=OFF -DLLAMA_CURL=OFF
cmake --build build --target llama-server -j2
cp build/bin/llama-server build/bin/lib*.so* desktop-v2/ai/
```

## 环境变量

- `PLOXOS_AI_DIR`：覆盖运行时目录
- `PLOXOS_AI_MODEL`：覆盖模型文件名
- `PLOXOS_AI_PORT`：覆盖端口，默认 8788
- `PLOXOS_AI_CTX`：覆盖上下文长度，默认 2048

## 日志

`/tmp/ploxos-ai.log`。首次使用或启动失败时先看这里。
