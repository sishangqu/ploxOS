# ploxOS v4.52 AI 操作层、全应用语义接口与精细 UI 控制

> 版本：ploxOS v4.52（Vega）｜日期：2026-12-26
> 目标：把 AI 隔离工作台从 6 个内置应用扩展到 **全部 23 个内置 Web 应用**，并为每个应用补齐语义动作；同时把鼠标、键盘、焦点、拖拽、滚轮、滚动、下拉、勾选、等待等底层 UI 操作做成可被 Agent 直接调用的精细接口。原生 5 个应用继续留在隔离范围之外。

## 1. 架构总览

```
AI 模型（本地 llama-server / OpenAI 兼容 API）
        │  tool_calls 或 JSON 回退
        ▼
plox_agent.py（极简自研桌面代理，15 个工具）
        │  /api/ai/task/start → /api/ai/context → /api/ai/act → /api/ai/task/end
        ▼
server.py ── AI_DESK_APPS（23 个内置应用 + 语义动作/参数说明）
        │    ├─ 精细动作：click / hover / pointer / drag / wheel / scroll_to / key / focus / set_checked / set_value / type / wait_for
        │    ├─ app_action：调用应用级语义适配器（23 个）
        │    └─ /api/ai/apps、/api/ai/app_actions?app=
        ├─ plox_ai.py（任务生命周期、语义 UI 地图、命令队列、结果回执）
        ├─ shell/ai_bridge.js（语义目标采集、精细键鼠实现、app_cmd 转发）
        ├─ shell/ai_adapters.js（23 个应用适配器，仅在 iframe 内生效）
        └─ shell/wm.js（AI 工作台、ai:<app> 离屏窗口、23 应用白名单）
```

- AI 工作台仍是独立工作桌面（`kind=ai`，默认在末尾，最多 12 个工作桌面含 AI）；任务不切换用户桌面，空闲时销毁所有 AI 窗口。
- AI 任务进行中只能看到/操作 `ai:true` 的窗口与目标；禁止全局坐标点击、全局按键、切换用户桌面、打开原生应用与外部 URL。

## 2. 全应用语义适配器（23 个）

`GET /api/ai/apps` 返回所有可用应用、动作、参数提示与设置页白名单；`GET /api/ai/app_actions?app=<id>` 查询单个应用。每个适配器都支持 `get_state`（结构化当前界面状态）并在真实界面上执行动作，不是 mock。

| 应用 id | 名称 | 语义动作 |
|---|---|---|
| `settings` | 设置 | `open_page`、`back`、`home`、`list_pages`、`set_pref`、`set_prefs`、`get_pref`、`set_theme`、`get_state` |
| `files` | 文件 | `navigate`、`open_path`、`up`、`refresh`、`mkdir`、`write_file`、`open_selected`、`send_to_transfer`、`vault_add`、`get_state` |
| `editor` | 文本编辑 | `open_path`、`set_text`、`append_text`、`clear`、`get_text`、`save`、`save_as`、`get_state` |
| `terminal` | 终端 | `run`、`clear`、`get_state` |
| `calc` | 计算器 | `set_expression`、`clear`、`get_state` |
| `about` | 关于 | `get_state` |
| `market` | 应用市场 | `list`、`search`、`set_category`、`refresh`、`install`、`remove`、`update_index`、`job_status`、`get_state` |
| `apps` | 应用中心 | `list`、`search`、`open`、`refresh`、`open_store`、`open_compat`、`get_state` |
| `vault` | 保密箱 | `status`、`setup`、`unlock`、`lock`、`list`、`add`、`extract`、`delete`、`preview`、`rename`、`set_autolock`、`set_force_idle`、`change_password`、`audit`、`get_state` |
| `transfer` | 文件互传 | `status`、`refresh`、`rename`、`reset_code`、`add_peer`、`remove_peer`、`select_peer`、`select_path`、`send`、`save_settings`、`open_inbox`、`jobs`、`delete_received`、`get_state` |
| `image` | 图片查看器 | `open_path`、`system_open`、`get_state` |
| `ppt` | 演示文稿 | `open_path`、`next`、`prev`、`go_to`、`slide_text`、`system_open`、`get_state` |
| `music` | 音乐 | `list`、`play`、`pause`、`toggle`、`next`、`prev`、`seek`、`set_volume`、`refresh`、`get_state` |
| `video` | 视频 | `list`、`play`、`pause`、`toggle`、`next`、`prev`、`seek`、`set_volume`、`set_speed`、`fullscreen`、`pip`、`load_subtitle`、`clear_subtitle`、`refresh`、`get_state` |
| `devices` | 磁盘管理 | `list`、`refresh`、`mount`、`unmount`、`fsck`、`smart`、`eject`、`label`、`format`、`wipe`、`mklabel`、`get_state` |
| `install` | 系统安装 | `list_disks`、`plan`、`status`、`start`、`reboot`、`refresh`、`get_state` |
| `printer` | 打印 | `status`、`install_cups`、`add`、`action`、`remove`、`list_models`、`refresh`、`get_state` |
| `devtools` | 开发者 | `open_tab`、`monitor`、`logs`、`sandbox`、`set_sandbox`、`session`、`set_session`、`tablet`、`power_policy`、`set_power_policy`、`lock_wallpaper`、`clear_lock_wallpaper`、`backup_list`、`backup_export`、`backup_import`、`update_status`、`update_start`、`update_cancel`、`refresh`、`get_state` |
| `guard` | 系统保护 | `status`、`refresh`、`restart_desktop`、`free_memory`、`get_state` |
| `defaults` | 默认应用 | `list`、`set`、`set_many`、`reset`、`get_state` |
| `net` | 网络连接 | `status`、`scan`、`connect`、`wired_up`、`repair`、`restart_nm`、`wifi_power`、`refresh`、`get_state` |
| `compat` | 兼容层 | `status`、`install_wine`、`wine_progress`、`wine_check`、`prefix_init`、`prefix_create`、`prefix_backup`、`prefix_reset`、`prefix_delete`、`install_component`、`scan_apps`、`register_app`、`unregister_app`、`pe_info`、`run_win`、`run_appimage`、`refresh`、`get_state` |
| `assistant` | AI 提问 | `set_mode`、`send`、`clear`、`open_models`、`get_state` |

- **设置**共 22 个页面：account/wlan/bluetooth/mobile/more/appearance/display/sound/notify/battery/storage/security/privacy/apps/defaults/defaultdesktop/datetime/update/language/accessibility/system/about，另有 `home` 返回首页。
- **文件**支持目录浏览、打开/新建文件、送互传、移入保密箱；打开的文件按类型跳到编辑器/图片/PPT/音视频等内置应用。
- **保密箱** `delete`、**磁盘** `label/format/wipe/mklabel`、**系统安装** `start`、**系统保护** `restart_desktop/free_memory`、**兼容层** `prefix_reset/delete`、**应用市场** `remove`、**文件互传** `send` 等危险动作必须在参数中提供约定的 `confirm`/设备名/传输码，否则拒绝执行。
- 原生应用 `browser`（ploxOS 浏览器）、`writer`（AbiWord）、`sheetapp`（Gnumeric）、`pdf`（Evince）、`mailapp`（Claws Mail）不在 AI 隔离工作台，`/api/ai/apps` 的 `native_apps` 会说明原因。

## 3. 精细 UI 操作接口（/api/ai/act）

### 3.1 语义目标（`/api/ai/context` → `ui.targets`）

`shell/ai_bridge.js` 只采集 `.win.ai-win` 内的可见元素，最多 240 个目标；每个目标有稳定 `id`（`ai-...`，回写 `data-aiid`）以及：

- `role`：button/link/input/textarea/select/checkbox/radio/switch/tab/menuitem/option/slider/listitem/card/row/track 等；
- `label`/`text`/`value`/`placeholder`/`hint`/`href`；
- `checked`、`selected`、`expanded`、`pressed`、`disabled`、`editable`、`readonly`、`required`；
- 数值控件 `min`/`max`/`step`，下拉 `options`（value/label/selected/disabled）；
- `rect`、`frame`、`app`、`win_id`、`ai`、`actions`。

`roleOf` 将 `.hs-switch` 识别为 `switch`，`labelOf` 从同行的 `.hs-main b` 生成如「深色模式 [darkTheme]」标签，`checkedOf` 读取 class `on`；根元素 `html`/`body` 不再进入 targets，避免整页文本污染。

### 3.2 动作清单

| 动作 | 参数 | 说明 |
|---|---|---|
| `click` | `target_id`、`button`（left/right/middle）、`count`（1..3）、`modifiers`（ctrl/shift/alt/meta）、`at`（控件内相对位置 0..1）、`hold_ms` | 鼠标点击，可右键/双击/三击/组合键/长按；`right_click`、`double_click`、`middle_click` 为兼容别名 |
| `hover` | `target_id`、`duration_ms`、`at`、`leave`、`modifiers` | 悬停显示菜单/提示；`leave=true` 移出恢复 |
| `mouse_move` / `mouse_down` / `mouse_up` | `target_id`、`at`、`button`、`modifiers`、`phase` | 底层指针动作，可组合自绘拖拽/长按（`pointer` 命令） |
| `drag` | `target_id`、`to_target_id` 或 `to`（x,y）或 `dx/dy`、`at`、`steps`、`duration_ms`、`button`、`modifiers` | 拖拽排序/移动窗口/滑块；目标可落在另一控件上 |
| `wheel` | `target_id`、`dy`、`dx`、`times` | 在其最近的可滚动容器内滚动滚轮（`dy>0` 向下） |
| `scroll_to` | `target_id`、`to`（top/bottom/left/right）或 `x`/`y` | 滚动到指定位置 |
| `key` | `target_id`、`key`（如 Enter/Escape/Tab/ArrowDown/ctrl+a）、`modifiers`、`count` | 向控件发送按键；文本输入支持 `ctrl+a` 全选、`Backspace/Delete`、方向键/Home/End 与可打印字符按光标编辑，range 滑块按 `step` 增减 |
| `type` | `target_id`、`text`、`submit` | 追加输入文本并可回车提交 |
| `set_value` | `target_id`、`value`、`select_by`（value/label/index） | 设置输入框/文本域/滑块/下拉框；下拉可按显示文字选择 |
| `set_checked` | `target_id`、`checked`（true/false） | 设置 checkbox/radio/switch 的勾选状态并触发 change |
| `focus` | `target_id`、`select` | 聚焦控件；`select=true` 同时全选可编辑文本 |
| `wait_for` | `app`、`role`、`label_contains`、`text_contains`、`value_contains`、`absent`、`timeout_ms`（≤5000） | 轮询等待目标出现或消失（默认 3 秒，支持 `timeout` 秒 / `timeout_ms` 毫秒）；任务态只匹配 AI 目标 |
| `app_action` | `app`、`command`、`args` | 调用 23 个应用适配器中的语义动作 |
| `open_app` | `app_id`、`arg` | 在 AI 工作台打开内置应用（23 个白名单） |
| `window` | `id`、`cmd`（focus/min/close） | 操作 AI 窗口（任务态要求 `id` 以 `ai:` 开头） |

其他宿主/任务接口：`/api/ai/context`（任务、窗口、目标、适配器、能力清单）、`/api/ai/apps`、`/api/ai/app_actions`、`/api/ai/act`、`/api/ai/task*`；非任务态仍保留 `open_url`、`switch_workspace`、`tile`、`screenshot` 等宿主操作。

### 3.3 执行链路

1. 前端周期性（约 0.35 秒）及命令/窗口变化时采集 AI 目标 → `POST /api/ai/ui` → `plox_ai.ui_report` 清洗并保存。
2. `/api/ai/act` 校验参数与任务态权限 → 入队 `plox_ai.cmd_push` → `ai_bridge.js` 轮询 `/api/ai/cmd/poll` 执行 → 回报 `/api/ai/cmd/result`。
3. `app_action` 先调用 `ploxAISyncTask()` 再调用 iframe 内的 `ploxAIAppCmd(action, args)`；适配器通过真实的 `api()` 后端读写与 DOM 事件完成操作，返回 `{ok, ...}`。
4. 任务步骤由 `plox_ai.task_step` 记录到 AI 工作台侧栏。

## 4. 极简自研 Agent（plox_agent.py）

`plox_agent.py` 零第三方依赖，不依赖 OpenClaw，支持任意 OpenAI 兼容 `/v1/chat/completions`；系统提示词显式列出 23 个可用应用与 15 个工具，`open_app` / `app_action` 的枚举只包含这 23 个应用。

- 流程：`/api/ai/task/start` → 循环（`/api/ai/context` 压缩 → LLM 选工具 → `/api/ai/act` 执行 → 结果回报）→ 完成/失败 `/api/ai/task/end` 释放 AI 窗口。
- **15 个工具**：`open_app`、`app_action`、`click`（button/count/modifiers/at/hold_ms）、`hover`（duration_ms/at/leave）、`drag`（to_target_id/to/dx/dy/at/steps/duration_ms/button/modifiers）、`wheel`（dy/dx/times）、`scroll_to`（to/x/y）、`key`（key/modifiers/count）、`focus`（select）、`set_checked`（checked）、`type`（text/submit）、`set_value`（value/select_by）、`wait_for`（app/role/label_contains/text_contains/value_contains/absent/timeout_ms）、`window`（focus/min/close）、`finish`。
- 上下文压缩：`windows` 最多 12 个；无窗口时清空 targets，先让模型 `open_app`；只保留 `ai:true` 目标，优先当前窗口，最多 `max_targets`（默认 80）；目标字段含 `id/label/role/app/value/checked/disabled/expanded/placeholder/options`；只向模型提供已打开应用的适配器与参数提示，并附 `app_catalog`（23 项）。
- 小模型稳定性：原生 `tool_calls` 优先，不支持 tools 的接口自动切 JSON 回退（提示词列出同样的 15 个工具）；已有成功动作后模型只返回自然语言即按真实动作摘要收尾；重复动作自动收敛；第一步无工具调用最多重试 1 次。
- 超时适配：本地对话 300s、`max_tokens=512`；本地模型加载等待 240s；Agent 单次 LLM 超时 300s；操作任务总时限 900s。

## 5. 版本与验证

- 版本统一至 **v4.52 (Vega)**；新增 `tests/test_ai_interfaces_v452.py`（12 项），连同 `test_ai_chat_models_v451.py`（5 项）、`test_ai_control_layer.py`（3 项）、`test_ai_workspace_task.py`（6 项）共 **26 项全部通过**。
- 宿主直连 Chromium（1440×900，server 8771）真实回归：
  - 精细输入：click/hover/mouse_move/wheel/scroll_to/focus/drag/mouse_down/mouse_up/right_click/double_click 全部执行成功；下拉 `select_by=label` 选中 60 Hz；滑块 `set_value 32`、`ArrowLeft` step 1；文本输入、`ctrl+a` + `Backspace` 清空；`wait_for` 正确匹配/等待消失。
  - 23 个应用逐一打开并执行核心动作：settings、files、editor、terminal、calc、about、market、apps、vault、transfer、image、ppt、music、video、devices、install、printer、devtools、guard、defaults、net、compat、assistant 均返回 `ok:true`（宿主缺少守护进程/Wine/CUPS/NetworkManager/安装盘等环境时返回受控说明，不崩溃）。
  - 修复项：`wait_for` 毫秒/秒解析、`key` 组合键、pointer 动作 phase 丢失、market 搜索摘要 `q` 为空、`MEDIA_ROOTS` 测试目录覆盖、开关 role/checked 上报、`open_app` 识别 `EXTRA_APPS` 4 个应用、`doKey` 真实编辑/滑块语义、guard/compat 错误信息、vault 删除后预览状态重置。
  - mock LLM 端到端：Agent 自动 `open_app settings → app_action open_page display → 从 context 找到 115% 按钮 click → wait_for 深色模式 → finish`，`fontScale` 实测变为 1.15。
- QEMU/OVMF 真机验证与截图见 `docs/REPORT-v4.52.md`。

## 6. 已知限制

- 原生 5 应用（浏览器/AbiWord/Gnumeric/Evince/Claws Mail）与 Wine 应用仍不在 AI 工作台隔离范围，只能由宿主手动操作。
- 宿主没有守护进程、Wine、CUPS、NetworkManager 或可安装磁盘时，对应适配器返回环境说明；这些功能需在真机/完整 rootfs 验证。
- `assistant.send`、应用市场安装/卸载、磁盘高危操作、安装器写盘、兼容层安装 Wine、互传真实发送等耗时或破坏性分支未在宿主逐条触发，仅验证了参数校验与安全确认逻辑。
- API Key 仍以 0600 文件保存在本机配置目录，依赖系统账户隔离。
