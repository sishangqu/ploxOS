# ploxOS 本地 AI 运行时

这个目录在发布 ISO 中会被安装到 `/usr/lib/novaos/ai/`，由 `server.py` 懒启动。

## 选择

- 模型：**PloxAI-0.8B-v13F5，Q4_K_M GGUF**（`PloxAI-Qwen3.5-0.8B-v13F5-Q4_K_M.gguf`，约 505MB，基座 Qwen3.5-0.8B 全层 LoRA 微调）
- 定位：本地对话问答、ploxOS 系统问答与桌面操作（PloxIR 五步流程 + RAG 工具库）
- 默认上下文：32768 tokens（`PLOXOS_AI_CTX` 可调），按需深度思考，支持联网搜索（`/api/ai/search`、`/api/ai/web_fetch`）
- 许可：Apache-2.0（基座）
- 运行时：**llama.cpp `llama-server`**，CPU 推理
- 默认端口：`127.0.0.1:8788`，只允许本机访问

选择 PloxAI-0.8B-v13F5 作为内置模型：相比上一代内置 PloxAI-0.5B-v7，在自然语言理解、长任务连续执行、写作与桌面操作成功率上都有明显提升，体积只增加约 125MB，仍适合 2GB+ 内存的 Live 环境；低内存设备可在「模型 / API」中下载更轻量的 0.5B 回滚模型。

## 目录内容

发布 ISO 内：

```text
/usr/lib/novaos/ai/
  runtime/avx2/               # AVX2 CPU 使用的 llama-server 与动态库
  runtime/base/               # 通用 x86-64 CPU 回退运行时
  PloxAI-Qwen3.5-0.8B-v13F5-Q4_K_M.gguf
  rag/tools_index.json        # v4.56：25 应用 / 226 动作 / 17 工具 / 26 系统知识 / 4 种子轨迹
  rag/trajectories_seed.json
```

## 联网搜索

- `GET/POST /api/ai/search?q=关键词&limit=5`：通用网页搜索（必应 RSS，中文优先、英文兜底，2 分钟缓存），返回标题、链接、摘要、站点与抓取时间。
- `GET/POST /api/ai/web_fetch?url=公网链接&chars=3000`：提取网页标题与正文，限制 200–12000 字，仅允许公网地址。
- AI 对话 `/api/ai/chat` 接受 `web_search: auto|on|off` 与 `think: auto|on|off`；联网时把搜索结果注入系统提示并要求模型用 `[1][2]` 标注来源，响应里返回 `sources` 与 `search` 元信息。
- AI 能力发现：`GET /api/ai/capabilities` 汇总模型、语义应用接口与全部端点。

模型和二进制不进入 Git 仓库，避免仓库膨胀。

## 环境变量

- `PLOXOS_AI_DIR`：覆盖运行时目录
- `PLOXOS_AI_MODEL`：覆盖模型文件名
- `PLOXOS_AI_CTX`：覆盖上下文长度（默认 32768）
- `PLOXOS_AI_PORT`：覆盖本地 llama-server 端口（默认 8788）
