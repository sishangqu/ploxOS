# ploxOS v4.11 更新说明

版本：ploxOS v4.11 · Aurora AI  
基线：v4.10 · Aurora  
日期：2026-12-12

## 新增：本地 AI 助手

- 新增顶栏星形按钮和“AI 助手”应用入口。
- 助手面板包含对话记录、快捷问题、清空对话、模型状态。
- 对话只保存在本机 `localStorage`，不经过网络。
- 后端新增 `/api/ai/status`、`/api/ai/chat`，懒启动本地模型，避免开机占用内存。
- 模型选择 **Qwen2.5-0.5B-Instruct Q4_K_M**（约 469MB，Apache-2.0），运行时 **llama.cpp `llama-server`**。
- 只监听 `127.0.0.1:8788`，桌面后端代理请求；模型进程日志写入 `/tmp/ploxos-ai.log`。
- 2 线程 CPU 实测约 30–33 token/s，首次加载约 1 秒，回答短问题约 1–2 秒。

## 兼容与限制

- 模型和 `llama-server` 二进制不进入 Git 仓库，发布 ISO 内置于 `/usr/lib/novaos/ai/`。
- 源码运行需要执行 `desktop-v2/ai/fetch-model.sh` 并自行编译 llama.cpp；详见该目录 README。
- 0.5B 模型适合系统问答和短文本，不适合长文档分析或复杂推理。
- 产品内部仍保留 `nova` 用户、`/usr/lib/novaos`、`NOVAOS-DATA` 等兼容命名。

## 验证

- `node --check desktop-v2/shell/app.js` 通过。
- `python3 -m py_compile desktop-v2/server.py` 通过。
- 本地接口实测：`/api/ai/status` 返回 `installed=true`；`/api/ai/chat` 返回中文回答，usage `completion_tokens=34`。
- 模型服务健康检查 `GET /health` 返回 200。
