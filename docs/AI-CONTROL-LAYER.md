# ploxOS v4.50 AI 操作层与 AI 精简工作台

> 版本：ploxOS v4.50（Vega）｜日期：2026-12-26
> 目标：让 AI 不靠截图猜坐标，能稳定“看懂”并操作 ploxOS；同时只在独立、按需启动的「AI 工作台」内干活，不打扰宿主用户。

## 1. 设计概览

v4.50 在 v4.49 的语义 UI 控制层上增加了**任务态隔离 + 独立 AI 工作台 + 内置应用语义接口 + 极简自研 Agent**：

```
AI 模型（本地 llama-server / 任意 OpenAI 兼容 API）
        │
        ├── plox_agent.py（极简自研桌面代理，不依赖 OpenClaw）
        │       └── /api/ai/task/start → /api/ai/context → /api/ai/act → /api/ai/task/end
        │
        ▼
server.py  /api/ai/task/*  /api/ai/context  /api/ai/act  /api/ai/apps  /api/ai/ui  /api/ai/cmd  /api/ai/result
        │
        ├── plox_ai.py       线程安全：任务生命周期、语义 UI 地图、命令队列、执行回执
        ├── workspace 模块   工作桌面列表末尾固定保留「AI 工作台」（kind=ai）
        ├── AI_DESK_APPS     6 个内置应用的语义适配器（设置/文件/编辑器/终端/计算器/关于）
        ├── wm / xdotool     用户桌面窗口、原生窗口控制（任务态禁用）
        └── shell/ai_bridge.js + wm.js + app.js
              主桌面 JS 桥：只采集 AI 窗口；离屏保活；应用内语义命令 ploxAIAppCmd
```

## 2. AI 精简工作台

- **固定保留**：多工作桌面默认 `桌面 1 / 桌面 2 / 桌面 3 / 桌面 4 / AI 工作台`，`kind="ai"`，`ai_index` 由后端返回；最多 12 个（含 AI 工作台）。新增普通桌面插在 AI 工作台之前；禁止删除 AI 工作台、禁止参与排序、禁止把用户窗口移入 AI 工作台；至少保留一个用户普通桌面。
- **空闲零占用**：没有 AI 任务时不创建任何 AI 窗口、iframe 或应用进程；用户桌面不受影响；前端在空闲时停止轮询任务状态。
- **按需启动**：`POST /api/ai/task/start` 只在后台启动任务并把 AI 工作台标记为活动，返回 `switched:false`，**不会切走用户当前桌面**。任务中 `open_app` 只允许 `AI_DESK_APPS`，在 AI 工作台创建 `ai:<app>` 窗口。
- **后台离屏保活**：宿主停留在自己的桌面时，AI 窗口处于 `.win.ai-win.ws-hidden.ai-live`，固定在 `left:-20000px`、1920×1080 视口尺寸保持渲染与 DOM 可用，但不显示、不接收鼠标、不抢焦点。`ai_bridge.js` 把离屏窗口坐标归一化为虚拟桌面坐标（x+20000）。
- **宿主查看**：用户从底部工作桌面面板点击「AI 工作台」即可查看：左侧显示任务目标、状态、耗时、最多 24 条步骤，以及「结束任务」「返回用户桌面」按钮；右侧并排显示 AI 当前打开的应用窗口。切回自己的桌面后 AI 任务继续后台运行。
- **任务结束即释放**：`POST /api/ai/task/end`（`done/cancelled/error`）会立即销毁全部 `ai:` 窗口与 iframe；再进入 AI 工作台只剩空状态“任务已完成 · 窗口已释放”。
- **删除保护**：删除当前普通桌面时优先回到前一个普通桌面，不会自动落到 AI 工作台；删除最后一个普通桌面会被拒绝（“至少保留一个用户工作桌面”）。
- **任务栏**：原生 GTK 任务栏 `nova-taskbar.py` 同步展示 AI 工作台（紫色渐变卡片与“AI”标记），只允许重命名，不允许删除/排序/移入用户窗口。

## 3. 任务态 API

### 任务生命周期

| 方法 | 路径 | 请求 | 说明 |
|---|---|---|---|
| GET | `/api/ai/task` | — | 返回任务快照：`status(idle/active/done/cancelled/error)`、`active`、`goal`、`source`、`workspace`、`elapsed`、`steps`（最多 80 条）、`workspace` 信息 |
| POST | `/api/ai/task/start` | `{"goal":"...", "source":"..."}` | 启动任务（goal 必填，≤240 字），后台通知前端创建 AI 工作台状态；`switched:false` |
| POST | `/api/ai/task/step` | `{"kind","text","ok","action","detail"}` | 追加任务步骤；只有任务进行中才接受 |
| POST | `/api/ai/task/end` | `{"status":"done|cancelled|error","summary","error"}` | 结束任务并推送前端销毁 AI 窗口；非进行中返回 `already_idle:true` |

### GET `/api/ai/context`

任务进行中只暴露 AI 工作台状态：`windows` 只含 `ai:` 窗口（`ai=true`），`ui.targets` 只保留 `ai=true` 的目标，`apps` 只返回 `AI_DESK_APPS` 适配器，并附带 `task`、`ai_workspace`、`app_adapters`、`capabilities`、`hint`。非任务态保持 v4.49 兼容行为（返回用户桌面窗口与全部应用），但 `hint` 会提示先启动任务。

### GET `/api/ai/apps`

返回 6 个内置应用适配器及其动作清单，供 Agent 构造工具列表。

### POST `/api/ai/act`

| action | 参数 | 任务态行为 |
|---|---|---|
| `open_app` | `app_id` | 只允许 6 个 AI 高台应用，强制在 AI 工作台后台打开；传 `workspace:"ai"` 但未启动任务会被拒绝 |
| `app_action` | `app`, `command`, `args` | 调用内置应用语义命令（`command` 可简写为 `cmd`）；必须处于任务中 |
| `click` | `target_id` | 任务中必须用 `target_id`，禁止全屏坐标点击 |
| `type` / `set_value` | `target_id`, `text`/`value`, `submit` | 任务中必须提供 `target_id`，禁止向用户桌面注入键鼠 |
| `window` | `id`, `cmd` ∈ focus/toggle/min/close/tile | 任务中只允许 `ai:` 窗口 |
| `screenshot` | — | 任务后台运行时拒绝截全屏（避免捕获用户桌面）；宿主切到 AI 工作台后可用 |
| `wait` | `ms` (50–5000) | 等待 |
| `tile` | — | 任务中跳过并提示 AI 窗口在宿主查看时自动铺放 |
| `key` / `open_url` / `switch_workspace` | — | 任务中禁止（避免全局按键、启动宿主浏览器、切走用户桌面） |
| 非任务态 | 兼容 v4.49 | `click` 坐标兜底、`key`、`open_url`、`switch_workspace`、`tile`、`screenshot`、`window` 原行为保留 |

所有队列动作都支持 `"wait":true, "timeout":1.5` 等待前端回执；`app_action` 需前端执行 `ploxAIAppCmd` 并回传结果（detail 上限 600 字）。

## 4. 内置应用语义接口

| 应用 | 动作 | 说明 |
|---|---|---|
| `settings` | `open_page(page)`, `get_state()` | 直接打开 22 个白名单设置页（如 `appearance`/`update`/`datetime`/`bluetooth`） |
| `files` | `navigate(path)`, `get_state()` | 绝对路径导航并返回当前目录条目摘要 |
| `editor` | `open_path(path)`, `set_text(path?,text)`, `get_text()`, `save(path?)`, `get_state()` | 读写并保存文本文件（AI 测试文件保存在 `~/ai-note.txt`） |
| `terminal` | `run(command)`, `get_state()` | 通过 `/api/term` 执行命令并返回输出 |
| `calc` | `set_expression(expression)`, `get_state()` | 设置表达式并返回计算结果 |
| `about` | `get_state()` | 返回系统版本/设备信息页文本 |

- 前端实现在 `shell/app.js` 的 `window.ploxAIAppCmd`；`shell/ai_bridge.js` 在 `app_cmd` 到达时等待该函数就绪后调用，并把结果回传 `/api/ai/result`。
- 应用适配器同时维护在 `server.py` 的 `AI_DESK_APPS` 与 `wm.js` 的 `AI_ALLOWED`，新增高台应用需两边同步。

## 5. 极简自研 Agent（不使用 OpenClaw）

`desktop-v2/plox_agent.py` 是零第三方依赖的单文件脚本，也是 v4.50 推荐的电脑操作驱动：

```bash
python3 plox_agent.py --goal "打开设置并进入桌面与壁纸" \
  --server http://127.0.0.1:8765 \
  --llm-url http://127.0.0.1:8788/v1/chat/completions \
  --model ploxos-local --max-steps 12
```

- 启动时 `POST /api/ai/task/start`；每步读取 `/api/ai/context`，把压缩后的任务/窗口/targets/应用适配器发给任意 OpenAI 兼容 `/v1/chat/completions`，解析原生 `tool_calls` 或 JSON 回退（无 tools 的小模型），一次执行一个动作；结束时 `POST /api/ai/task/end` 释放窗口。
- 工具集：`open_app`、`app_action`、`click`、`type`、`set_value`、`window`、`finish`。
- 内置系统提示强调“只操作 AI 工作台、只打开适配器应用、点击输入必须用 target_id、优先 app_action、完成后 finish”；带步数上限（默认 12）、超时、重复动作保护、每步日志。
- 已用本地 stub OpenAI tool-calling 服务端到端验证：`open_app settings` → `app_action settings.open_page appearance` → `finish`，约 1 秒完成，任务记录 4 条步骤；真实本地 Qwen 模型尚未在 QEMU 中跑完整闭环（模型能力有限，建议接较强本地/云端 OpenAI 兼容模型）。

## 6. 宿主回归与 QEMU 验证

宿主 Linux + Chromium（Playwright，1920×1080）回归通过：

| 项目 | 结果 |
|---|---|
| 工作桌面 | 默认 5 个：`桌面 1/2/3/4/AI 工作台`，`ai_index=4`；空闲 `.win.ai-win` = 0 |
| 任务启动 | `task/start` 返回 `switched:false`；用户当前桌面保持 0；空闲不轮询任务 |
| 隔离窗口 | `open_app settings` → `ai:settings` 为 `win ai-win ws-hidden ai-live`，rect `[-20000,0,1920,1080]`；context 的 26 个目标全部 `ai=true` |
| 内置应用 | `settings.open_page appearance` 标题“桌面与壁纸”；`settings` 搜索框 `set_value` 过滤；`calc 6*7=42`；`terminal.run` 输出 `plox-ai-ok`；`editor` 写/存/读 `ai-note.txt`；`files.navigate /tmp` 返回目录摘要 |
| 安全拒绝 | 任务中 `switch_workspace`、无 target 坐标点击、`open_url`、打开 `music`、操作非 `ai:` 窗口均返回明确错误 |
| 宿主查看 | 切到 AI 工作台后侧栏出现、3 个 AI 窗口并排显示；切回桌面 0 后全部 `ws-hidden`、`left=-20000` |
| 结束释放 | `task/end` 后 AI 窗口 = 0、iframe = 0；再进 AI 工作台显示“任务已完成 · 窗口已释放” |
| 工作桌面保护 | 禁止删除 AI 工作台；新增桌面插入到 AI 前；删除后 AI 保持末尾；`reorder from/to` 对 AI 被拒绝；删除当前最后一个普通桌面回到前一个普通桌面 |
| 单元测试 | `tests/test_ai_control_layer.py`（3 项）+ `tests/test_ai_workspace_task.py`（6 项）全部通过 |
| 极简 Agent | stub LLM 端到端 3 步完成任务，返回码 0，`task/end` 状态 done |

QEMU/OVMF 与截图见 `REPORT-v4.50.md` 和 `screenshots/v4.50/`。

## 7. 已知限制

- AI 高台目前只覆盖 6 个 Web 内置应用；浏览器、原生 GTK、Wine 应用尚未纳入 AI 工作台，原生应用仍只支持窗口级控制 + 键鼠坐标兜底（且任务态禁止坐标兜底，避免误操作宿主桌面）。
- AI 工作台后台窗口使用 WebKit 离屏渲染（`left:-20000px`），低配机器同时开 3 个以上应用会占用一定内存；任务结束/空闲即释放。
- `plox_agent.py` 真实模型闭环尚未在 QEMU 内验证；本地 Qwen2.5-0.5B 工具调用能力有限，复杂任务建议在设置里接入更强 OpenAI 兼容端点。
- 设置等页面中纯 `div` 且无 `role`/`data-*` 的可点击项不会进入语义地图；优先使用 `app_action`。
- 任务态浏览器/原生 X11 应用的深度接口、UI 中的“一键自然语言启动 AI 任务”入口尚未加入；当前由 CLI/API 启动任务，宿主在 AI 工作台查看进度。
- 若用户未启用账户（自动登录），本机 API 无认证限制；公网暴露前需依赖 loopback 绑定与系统账户。
