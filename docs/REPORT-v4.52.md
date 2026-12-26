# ploxOS v4.52 (Vega) 验证与发布报告

日期：2026-12-26

## 概述

v4.52 把隔离式 AI 工作台的语义接口从 6 个基础应用扩展到全部 **23 个内置 Web 应用**，并把鼠标、键盘、焦点、拖拽、滚轮、滚动、下拉、勾选与等待做成 Agent 可直接调用的 **15 个精细工具**。本版本同时包含 v4.51 的常驻「AI 提问窗口」、本地 GGUF 模型库与 OpenAI 兼容 API（v4.51 因随后立即进入全应用接口开发，未单独发布 Release，功能并入 v4.52 一并验证与发布）。

## 核心改动

- **23 个内置应用适配器**：`assistant, files, vault, transfer, apps, market, terminal, settings, calc, editor, image, ppt, devices, music, video, install, about, printer, devtools, guard, defaults, net, compat`。新增 `shell/ai_adapters.js`（仅 AI iframe 内加载），每个应用提供 `get_state` 与真实界面动作；新增 `GET /api/ai/app_actions?app=<id>`；`/api/ai/apps` 返回 23 个 Web 应用 + 5 个原生应用（browser/writer/sheetapp/pdf/mailapp，仍在 AI 工作台之外）。
- **精细 UI 控制**：`shell/ai_bridge.js` 重写目标采集（最多 240 个目标、跳过 html/body、`.hs-switch` 识别为 switch 并上报 checked）；`click` 支持左/右/中键、次数、修饰键、`at` 相对坐标、`hold_ms` 长按；新增 `hover`、`mouse_move/down/up`、`drag`、`wheel`、`scroll_to`、`focus`、`set_checked`、`set_value(select_by=value|label|index)`、`key` 组合键与真实文本编辑（ctrl+a、Backspace/Delete、方向键、可打印字符按光标插入、range 按 step 增减）、`wait_for`（`app/role/label_contains/text_contains/value_contains/absent/timeout_ms`）。任务态只允许 AI 目标（`ai:true`/`ai:` 窗口）并拒绝全局键鼠、切换工作桌面、`open_url`。
- **Agent**：`plox_agent.py` 工具从 12 个扩展到 15 个（新增 `scroll_to/focus/set_checked`），系统提示词与 JSON 回退提示列出 23 个应用与全部工具；`compact_context` 仅暴露已打开应用的适配器与参数说明，并保留目标 `value/checked/disabled/expanded/placeholder/options`。
- **危险动作确认**：保密箱删除、磁盘格式化/清空、写盘安装（`ERASE`）、卸载应用、重启桌面（`RESTART`）、释放内存（`FREE`）、Wine 前缀重置/删除（需前缀名）、互传发送（6 位传输码）等必须提供确认参数，否则拒绝。
- **版本统一**：源码 `server.py/plox_extras.py`、`update.json`、前端关于/页脚、rootfs `/etc/issue*`、`/etc/os-release`、`/etc/motd`、`/etc/novaos-release`、GRUB/ISOLINUX 菜单与 EFI 内嵌 `GRUB.CFG` 均为 v4.52 (Vega)。

## 测试结果

- **单元测试**：`tests/test_ai_interfaces_v452.py` 新增 12 项 + 既有 14 项，共 **26 项全部通过**（覆盖适配器清单、动作表、精细动作能力、Agent 15 工具、提示词 23 应用、危险确认规则等）。
- **宿主 Chromium 直连回归**：以 v4.52 源码在 `127.0.0.1:8771` 启动宿主 server，对 23 个应用逐一打开并执行核心动作，全部返回受控 `ok` 或明确的环境说明（宿主缺 guard daemon / Wine / CUPS / NetworkManager / 可安装盘 / 局域网地址等）；鼠标点击、右/中键、双击、悬停、按下/抬起、拖拽、滚轮、滚动、键盘组合键、文本输入、下拉选择、勾选、聚焦、`wait_for` 均在设置等页面验证成功（如界面缩放 115%、深色模式切换）。
- **mock LLM 端到端**：`iface_agent_mock_test.py` 通过，流程 `open_app settings → open_page display → click 115% → wait_for 深色模式 → finish`，实际 `fontScale` 变为 `1.15`；本轮工具列表确认为 15 个（`open_app, app_action, click, hover, drag, wheel, scroll_to, key, focus, set_checked, type, set_value, wait_for, window, finish`）；`iface_smoke.py` 通过，返回 23 个适配器。
- **v4.51 模型/API 测试**：`tests/test_ai_chat_models_v451.py` 已包含在 26 项通过范围内；QEMU 实机界面验证了本地模型库与 API 配置面板。

## QEMU/OVMF 真机验证（非无头）

- **镜像**：`ploxOS-v4.52-amd64.iso`（2,144,985,088 字节，卷标 `NOVAOS_V4`）。
- **环境**：QEMU 6.2.0（Ubuntu 22.04 包）、`-machine q35 -accel tcg,thread=multi -smp 2 -m 1536`、OVMF 4M（`OVMF_CODE_4M.fd` + 全新 `OVMF_VARS_4M.fd`）、`-device virtio-vga,xres=1920,yres=1080`、`-device qemu-xhci -device usb-tablet`、VNC `127.0.0.1:5`、用户态网络、串口日志文件。
- **启动**：串口输出 `ploxOS v4.52 (Vega) — x86_64` 与 `novaos login:`；开机动画显示 `VEGA EDITION`，跳过 GRUB 菜单直接启动（默认入口），TCG 软件模拟下约 3 分 20 秒进入 1920×1080 完整桌面，时钟为 24 小时制 `22:32`。
- **桌面**：`screenshots/v4.52/00-boot-v4.52.png`（开机动画）、`01-desktop-v4.52.png`（桌面：时钟/性能/存储/快捷/天气/日历/便签卡片、最近使用 AI 助手、底部任务栏与灵动岛）。
- **任务视图**：点击任务栏左下角任务视图按钮，打开 Win11 风格全屏任务视图，显示 **5/12** 个工作桌面卡片：桌面 1、桌面 2、桌面 3、桌面 4、AI 工作台（紫色渐变 + AI 标记）与新建桌面；`02-taskview-ai-card-v4.52.png`。
- **AI 工作台**：点击「AI 工作台」卡片切入隔离工作台，自动打开常驻「AI 提问窗口」；左侧为 AI 工作台任务侧栏（无任务时显示“当前 AI 任务：暂无任务”与任务进程占位、切换其他桌面即释放资源提示），右侧为提问窗口，默认对话模式、模型 `Qwen2.5-0.5B-Instruct · Q4_0 · BASE · 本机推理`；`03-ai-workspace-ask-v4.52.png`。
- **模型库 / API 面板**：点击「模型 / API」打开「模型与 API」弹窗，本地模型页显示当前模型（内置 408.9 MB）、模型目录 `/home/nova/.local/share/ploxos/models`、可用空间 708.6 MB、已安装模型 1 个、推荐下载（Qwen2.5-0.5B Q4_0 409 MB / Qwen2.5-1.5B Q4_K_M 1120 MB / TinyLlama-1.1B Q4_K_M 669 MB）、GGUF 直链下载与本地路径导入；`04-ai-model-library-v4.52.png`。切换「API 接口」页显示对话后端（本地模型 llama.cpp / OpenAI 兼容 API）、Base URL、模型名、API Key、保存与测试接口，密钥仅本机 `~/.config/ploxos/ai.json`（600）；`05-ai-api-config-v4.52.png`。
- **操作模式**：切换到「操作模式」后提示“任务在隔离的 AI 工作台执行，只会操作隔离工作台内可用的内置 Web 应用（原生应用除外），不会碰你当前工作桌面”，提供“打开设置 / 打开计算器 / 写一段文字”示例输入；`06-ai-operate-mode-v4.52.png`。
- 说明：QEMU 使用 TCG 软件模拟且仅 2 核，未在虚拟机内运行完整本地 0.5B 模型推理闭环（模型加载/推理在 TCG 下耗时过长）；真实 23 应用适配器操作与 Agent 循环改由宿主 Chromium + mock LLM 覆盖，QEMU 内验证了真实镜像的启动、桌面、任务视图、AI 工作台、模型库/API 面板与操作模式 UI。

## 产物与校验

- ISO：`ploxOS-v4.52-amd64.iso`（2,144,985,088 字节，1.998 GiB）SHA256 `b30919e8b8cb635f2edfe0a7720d8bc94a53e8780043c5d83fe11e04f506fd38`
- squashfs：`filesystem-v4.52.squashfs`（2,035,961,856 字节，1.896 GiB）SHA256 `8adb6014143e1ce36fa1e751590a476f545237c33c6d142bad954aaf2cdffeed`
- zip：`ploxOS-v4.52-amd64.zip`（2,138,320,377 字节，1.991 GiB，低于 GitHub 单文件 2 GiB 上限 9,163,271 字节）SHA256 `aa096c166d8172d13875cc9e7a91b1eb6a7204567745a2b0200d0660fdc55069`
- 分卷：`ploxOS-v4.52-amd64.zip.001`（1,468,006,400 字节，1.37 GiB）+ `.002`（670,313,977 字节，0.62 GiB）
- 备份目录：`/home/user/Doubao/ploxOS-backup/v4.52/`（ISO、squashfs、zip、分卷、CHANGELOG、REPORT、源码/文档/官网 zip、SHA256、截图）。
- 截图：`screenshots/v4.52/00-boot-v4.52.png` 至 `06-ai-operate-mode-v4.52.png`，串口日志 `boot-serial-v4.52.log`。

## 已知限制

- 原生 5 个应用（浏览器、AbiWord、Gnumeric、Evince、Claws Mail）与 Wine 应用仍未接入 AI 工作台语义接口。
- 宿主缺少 guard daemon、Wine、CUPS、NetworkManager、可安装磁盘与局域网环境，相关破坏性动作（磁盘格式化/写盘安装/保密箱删除/前缀重置等）只验证了参数校验与拒绝/受控返回，未做真实执行；`assistant.send`、`transfer` 全流程、`market install/remove`、`printer` CUPS 安装、`compat` 安装 Wine 成功路径等分支待在真机/完整 rootfs 环境中联调。
- 宿主 `devtools.backup_export` 写入真实 HOME 的 `~/Downloads`，而 `backup_list` 读取 `$PLOXOS_HOME/Downloads`，属于宿主测试环境路径差异；真机 HOME=/home/nova 时一致。
- 应用市场/文件互传等网络类动作在 QEMU 无外网/无对端环境下未验证真实下载。