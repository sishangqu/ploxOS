# ploxOS v4.51 (Vega) 更新日志

发布日期：2026-12-26

## AI 提问窗口（AI 工作台）

- 进入「AI 工作台」后自动创建常驻的「AI 提问」窗口（`ai:ask`），直接提问，不需要再打开 AI 助手；离开 AI 工作台或任务结束即销毁窗口与内部 iframe，空闲时不占用应用资源。
- AI 提问窗口为独立界面：左侧保留 AI 工作台任务侧栏（当前目标、状态、耗时、步骤、结束任务、返回桌面），右侧为提问区域，顶部实时显示当前对话后端/模型与模式徽标。
- **对话模式 / 操作模式**分段切换：
  - 对话模式：调用本地 GGUF 模型或 OpenAI 兼容 API 进行普通问答。
  - 操作模式：在隔离的 AI 工作台内启动 `plox_agent.py` 执行桌面任务，不切换、不操作用户当前工作桌面；任务结束自动释放窗口。
- 快捷提示：介绍系统 / 安装到硬盘 / 终端命令；输入框支持 Enter 发送、Shift+Enter 换行，历史保存在本机 `localStorage`。
- 修复操作任务/接口测试提示中的 emoji 在 QEMU 字体下显示为方框的问题，统一改为纯文字。

## 本地模型库

- 模型与 API 管理弹层（`模型 / API`）包含「本地模型」与「API 接口」两个页签。
- **本地模型页**：
  - 显示当前本地模型（名称、量化、内置/目录、大小）、模型目录（默认 `/home/nova/.local/share/ploxos/models`）与可用空间。
  - 已安装模型列表支持「使用」切换与「删除」（内置 Qwen 模型受保护，不可删除）；列表与计数实时刷新。
  - 推荐模型目录：Qwen2.5-0.5B-Instruct（409 MB）、Qwen2.5-1.5B-Instruct（1120 MB，需 4 GB 以上内存）、TinyLlama-1.1B-Chat（669 MB）。
  - 支持粘贴任意 GGUF 直链下载（后台任务、进度/速度/取消）、输入本机 `.gguf` 路径导入（校验并复制，同名去重）。
- 新增后端接口：`GET /api/ai/models`、`POST /api/ai/models/download`、`POST /api/ai/models/import`、`POST /api/ai/models/select`、`POST /api/ai/models/remove`、`GET /api/ai/models/job?id=`。
- 模型目录、当前选择与任务进度持久化/运行于本机；本地模型默认随 ISO 提供 Qwen2.5-0.5B-Instruct Q4_0，可随时切换其它 GGUF 模型。

## OpenAI 兼容 API 接口

- **API 接口页**：对话后端可在「本地模型（llama.cpp）」与「API 接口（OpenAI 兼容）」之间切换；配置 Base URL、模型名、API Key；支持保存配置、测试接口与清除已存密钥。
- **密钥安全**：API Key 仅保存在本机 `$HOME/.config/ploxos/ai.json`（0600 权限），界面不回显已保存密钥，不返回明文，不写入日志。
- 测试接口调用 `POST {base}/chat/completions`，返回延迟与响应；API 对话将系统提示与最近对话发送到配置的端点，支持云端/局域网任意 OpenAI 兼容服务。
- 新增后端接口：`GET /api/ai/config`、`POST /api/ai/config`、`POST /api/ai/config/test`、`GET /api/ai/status`、`POST /api/ai/operate`、`GET /api/ai/operate/status?job=`。

## 极简自研 Agent 与本地模型操作模式

- 操作模式复用 `plox_agent.py`，按当前对话后端自动选择驱动：
  - API 后端：使用配置的 OpenAI 兼容接口；
  - 本地后端：先懒启动本地 `llama-server`，再由 Qwen 驱动工具调用。
- 针对 0.5B 小模型优化代理稳定性：
  - 未打开任何窗口时上下文不暴露 `targets`，并强调先调用 `open_app`，避免模型在应用打开前误点控件。
  - 动作成功后模型若只返回自然语言总结，自动按已执行动作生成摘要并正常结束任务（摘要来自真实动作结果，不采信模型幻觉描述）。
  - 重复调用相同动作时自动收敛结束；第一步无工具调用时最多重试一次，避免空转耗尽步数。
- 放宽慢机（QEMU TCG / 低配 CPU）超时：本地对话单次等待 180s→300s，对话 max_tokens 640→512，本地模型加载等待 180s→240s，Agent 单次 LLM 超时 120s→300s，操作任务总时限 420s→900s。

## 版本与测试

- 版本统一至 **v4.51 (Vega)**：`server.py`、`plox_extras.py`、`update.json`、前端关于/页脚、rootfs `/etc/issue*`、`/etc/os-release`、`/etc/motd`、`/etc/novaos-release`、GRUB / ISOLINUX 配置与 EFI 内嵌 `GRUB.CFG`。
- 单元测试：`tests/test_ai_chat_models_v451.py`（5 项）、`tests/test_ai_control_layer.py`（3 项）、`tests/test_ai_workspace_task.py`（6 项）共 14 项全部通过。
- 宿主真实 Qwen2.5-0.5B 代理验证：`open settings` / `open calculator` / `open terminal` 均正确选择 `open_app` 并在 2 步内以完成摘要结束。
- QEMU/OVMF 真机闭环：开机动画 → 1920×1080 桌面 → 任务视图 → AI 提问窗口 → 真实本地模型对话 → 模型库（下载/导入/切换/删除）→ API 配置/测试/对话 → 操作模式 → 返回桌面释放（截图见 `screenshots/v4.51/`，详见 `docs/REPORT-v4.51.md`）。