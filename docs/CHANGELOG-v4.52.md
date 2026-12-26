# ploxOS v4.52 (Vega) 更新日志

发布日期：2026-12-26

## 全内置应用语义接口（6 → 23 个）

- AI 隔离工作台的内置 Web 应用适配器从 6 个扩展到全部 23 个：`settings`、`files`、`editor`、`terminal`、`calc`、`about`、`market`、`apps`、`vault`、`transfer`、`image`、`ppt`、`music`、`video`、`devices`、`install`、`printer`、`devtools`、`guard`、`defaults`、`net`、`compat`、`assistant`。
- 新增 `desktop-v2/shell/ai_adapters.js`（按应用拆分的语义适配器，仅在 AI iframe 内加载）；每个应用均提供 `get_state` 与真实界面动作，覆盖设置 22 个页面、文件浏览/打开、编辑器读写、终端执行、应用市场安装/卸载、保密箱全流程、文件互传、图片/PPT/音乐/视频控制、磁盘/安装/打印/开发者/守护/默认应用/网络/兼容层/Wine/应用中心与 AI 提问窗口。
- 新增 `GET /api/ai/app_actions?app=<id>`；`/api/ai/apps` 返回 23 个 Web 应用与 5 个原生应用（浏览器/AbiWord/Gnumeric/Evince/Claws Mail，继续隔离在 AI 工作台之外）；`/api/ai/context` 增加 `app_adapters`、`open_app_actions`、`native_apps`、`input_capabilities`。
- 危险动作（保密箱删除、磁盘格式化/清空、写盘安装、应用卸载、重启桌面/释放内存、Wine 前缀重置/删除、互传发送、安装 Wine）必须提供确认参数或设备名/传输码，否则拒绝。

## 精细 UI 操作接口

- `shell/ai_bridge.js` 重写目标采集与输入实现：覆盖按钮/链接/输入框/下拉/ARIA/tabindex/应用卡片/文件行/市场卡片/PPT 缩略图/音视频轨道/互传设备/可拖拽元素，最多 240 个目标；跳过 `html/body` 根元素；上报 `role/tag/type/options/min/max/step/hint/checked/disabled/selected/expanded/editable/readonly/required/pressed` 等语义字段。
- 新增 `click` 的 `button/count/modifiers/at/hold_ms`、`hover`、`pointer`（`mouse_move/mouse_down/mouse_up`）、`drag`、`wheel`、`scroll_to`、`key`、`focus`、`set_checked` 等动作；`set_value` 支持 `select_by=value|label|index` 选择下拉框。
- `doKey` 支持真实编辑语义：`ctrl+a` 全选、`Backspace/Delete` 删除选区、方向键/Home/End 移动光标、可打印字符按光标插入、range 滑块按 step 增减。
- `.hs-switch` 识别为 `switch` 并上报勾选状态；`wait_for` 支持 `app/role/label_contains/text_contains/value_contains/absent/timeout_ms`，修复毫秒/秒解析；pointer 命令保留 `phase/button/hold_ms`。

## Agent 与上下文

- `plox_agent.py` 工具由 12 个增至 15 个：新增 `scroll_to`、`focus`、`set_checked`，并为 `click` 增加 `hold_ms`、为 `hover` 增加 `at`、为 `drag/wheel/key` 补全参数；系统提示词与 JSON 回退提示列出 23 个应用与全部工具。
- `compact_context` 仅暴露已打开应用的适配器/参数说明，并保留目标 `value/checked/disabled/expanded/placeholder/options`，便于小模型读取当前开关与下拉状态。
- 修复 `open_app` 无法识别 `guard/defaults/net/compat` 等扩展应用、`wait_for` 超时解析、全局 `key` 组合键、`app_action` 执行前未同步 AI 任务、市场搜索摘要 `q` 为空、`guard.status`/`compat.wine_check` 错误提示、保密箱删除后的预览残留等问题。

## 版本与测试

- 版本统一至 **v4.52 (Vega)**：`server.py`、`plox_extras.py`、`update.json`、前端关于/页脚、rootfs `/etc/issue*`、`/etc/os-release`、`/etc/motd`、`/etc/novaos-release`、GRUB / ISOLINUX 配置与 EFI 内嵌 `GRUB.CFG`。
- 单元测试：`tests/test_ai_interfaces_v452.py`（12 项）+ 既有 14 项共 **26 项全部通过**。
- 宿主直连 Chromium 对 23 个应用与全部精细键鼠动作逐一回归；mock LLM 端到端通过；QEMU/OVMF 真机验证见 `docs/REPORT-v4.52.md`。
