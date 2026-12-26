# ploxOS v4.50 (Vega) 更新日志

发布日期：2026-12-26

## 隔离式 AI 精简工作台

- 多工作桌面末尾固定保留「AI 工作台」（`kind=ai`，`ai_index` 由后端返回），默认 5 个工作桌面：`桌面 1 / 桌面 2 / 桌面 3 / 桌面 4 / AI 工作台`；最多可创建 12 个工作桌面（含 AI 工作台）。
- **空闲零占用**：没有 AI 任务时不创建任何 AI 窗口、iframe 或应用进程；前端在空闲时停止轮询任务接口。
- **按需启动、不切走用户桌面**：`POST /api/ai/task/start` 只在后台启动任务并唤醒 AI 工作台状态，返回 `switched:false`，用户当前桌面保持不变；只有需要操作电脑的 AI 任务才会创建 AI 窗口。
- **后台离屏运行**：宿主停留在自己的桌面时，AI 窗口以 `ai:<app>` 窗口在 `left:-20000px`、1920×1080 视口下保持渲染，但不显示、不接收鼠标、不抢焦点，AI 语义层坐标自动归一化到虚拟桌面。
- **宿主可查看任务进程**：从底部任务视图或工作桌面面板切到「AI 工作台」，左侧显示任务目标、状态、耗时、最多 24 条步骤，以及「结束 AI 任务」「返回桌面」按钮；右侧显示 AI 当前打开的应用窗口；切回自己的桌面后 AI 继续后台运行。
- **任务结束即释放**：`POST /api/ai/task/end`（`done` / `cancelled` / `error`）立即销毁全部 `ai:` 窗口与 iframe；再次进入 AI 工作台时只剩空桌面与任务记录。
- **工作桌面保护**：AI 工作台禁止删除、禁止参与排序、禁止把用户窗口移入；新增桌面自动插入 AI 工作台之前；删除当前普通桌面时优先回到前一个普通桌面，且至少保留一个用户普通桌面。

## AI 操作层与任务 API

- 新增任务生命周期接口：
  - `GET /api/ai/task`：任务快照（`status` / `active` / `goal` / `source` / `workspace` / `elapsed` / `steps`）。
  - `POST /api/ai/task/start`：启动任务，`goal` 必填且 ≤240 字。
  - `POST /api/ai/task/step`：追加任务步骤（仅任务中接受）。
  - `POST /api/ai/task/end`：结束任务并推送前端销毁 AI 窗口。
- 任务进行中 `GET /api/ai/context` 只暴露 AI 工作台窗口与目标（`ai=true`），`GET /api/ai/apps` 返回 6 个内置应用适配器；非任务态保留 v4.49 兼容行为。
- 任务态 `POST /api/ai/act` 收紧权限：`open_app` 只允许 6 个内置应用并在 AI 工作台后台打开；`app_action` 调用内置应用语义命令；`click` / `type` / `set_value` 必须提供 `target_id`；`window` 只允许 `ai:` 窗口；`switch_workspace`、全局 `key`、`open_url` 被拒绝；后台运行时拒绝全屏截图，避免获取用户桌面。
- `plox_ai.cmd_push` 对非法 `ws` 参数返回 `invalid ws`，不再静默忽略。

## 6 个内置应用语义接口

| 应用 | 动作 |
|---|---|
| 设置 `settings` | `open_page(page)`（22 个白名单设置页）、`get_state()` |
| 文件 `files` | `navigate(path)`、`get_state()` |
| 编辑器 `editor` | `open_path(path)`、`set_text`、`get_text`、`save(path?)`、`get_state()` |
| 终端 `terminal` | `run(command)`、`get_state()` |
| 计算器 `calc` | `set_expression(expression)`、`get_state()` |
| 关于 `about` | `get_state()` |

- 前端语义命令入口为 `window.ploxAIAppCmd`，由 `shell/ai_bridge.js` 调用并回传 `/api/ai/result`；应用适配器同时在 `server.py` 的 `AI_DESK_APPS` 与 `shell/wm.js` 的 `AI_ALLOWED` 中维护。

## 极简自研桌面代理 plox_agent.py

- 新增零第三方依赖的单文件 Agent `desktop-v2/plox_agent.py`，不依赖 OpenClaw：读取 `/api/ai/context`，对接任意 OpenAI 兼容 `/v1/chat/completions`，执行 `open_app` / `app_action` / `click` / `type` / `set_value` / `window` / `finish`，结束时自动调用 `/api/ai/task/end`。
- rootfs 安装 `/usr/lib/novaos/plox_agent.py` 与 `/usr/local/bin/plox-agent` 启动包装脚本；默认服务端口修正为 `8765`。
- 使用本地 stub OpenAI tool-calling 服务端完成 `open_app settings → app_action settings.open_page appearance → finish` 端到端验证；真实模型闭环需接入较强模型后继续验证。

## 宿主回归与修复

- 修复删除工作桌面时的边界问题：AI 工作台禁止删除；删除当前普通桌面时优先回到前一个普通桌面，不再自动落到 AI 工作台；删除最后一个普通桌面会被拒绝。
- 宿主回归通过：设置搜索框过滤、编辑器写入/保存/读取 `ai-note.txt`、文件管理器导航 `/tmp`、工作桌面新增/排序/删除保护、任务结束后 AI 窗口归零。
- 新增 `tests/test_ai_workspace_task.py`（6 项），连同 `tests/test_ai_control_layer.py`（3 项）全部通过。
- 版本统一为 **v4.50 (Vega)**：`server.py`、`plox_extras.py`、`update.json`、前端关于/页脚、rootfs `/etc/os-release`、`/etc/issue`、`/etc/issue.net`、`/etc/motd`、`/etc/novaos-release`、`/etc/ploxos/update.json`、GRUB / ISOLINUX 启动菜单与 EFI 内嵌 `grub.cfg`。

## 文档与 QEMU 真机验证

- 重写 `docs/AI-CONTROL-LAYER.md`，更新 `README.md` 的 AI 操作层章节与版本说明。
- 真实 QEMU/OVMF 启动 v4.50 Live ISO：串口输出 `ploxOS v4.50 (Vega) — x86_64`，开机动画与 1920×1080 桌面正常；任务视图显示 5/12 个工作桌面与「AI 工作台」卡片；在 QEMU 终端通过 `/api/ai/task/start` 启动任务（`switched:false`）、`/api/ai/act` 打开设置后，切到 AI 工作台可见任务侧栏与设置窗口；点击「结束 AI 任务」后窗口全部释放、显示空闲态。截图见 `screenshots/v4.50/`。

## 已知限制

- AI 工作台目前覆盖 6 个 Web 内置应用；浏览器、原生 GTK、Wine 应用尚未纳入 AI 工作台。
- AI 工作台后台窗口使用 WebKit 离屏渲染，低配机器同时打开 3 个以上应用会占用一定内存；任务结束或空闲即释放。
- `plox_agent.py` 的真实本地 Qwen2.5-0.5B 工具调用闭环尚未在 QEMU 中验证；复杂任务建议接入更强的 OpenAI 兼容模型。
- 随镜像打包的 `/etc/ploxos/update.json` 与 `/usr/lib/novaos/update.json` 中 `zip_bytes` 仍为占位 0；应用内更新检查读取远端 `main/update.json`（已填入实际 zip 字节数 2,102,753,329），不影响更新检测。
