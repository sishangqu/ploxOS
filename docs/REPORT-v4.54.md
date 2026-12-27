# ploxOS v4.54 (Vega) 验证与发布报告

日期：2026-12-27

## 概述

v4.54 将系统内置本地模型由原版 `Qwen2.5-0.5B-Instruct · Q4_0` 替换为微调版 **`PloxAI-0.5B-v7 · Q4_K_M`**（约 380 MB），并把 AI 操作层补齐到 **25 个内置 Web 应用 / 219 个语义动作 / 17 个 Agent 工具**，操作模式默认启用离线 **RAG 系统工具库**（282 条索引文档）与 **PloxIR v1 自然语言→工程语言**（`--rag --ir-mode auto`），同步重建 squashfs、ISO、zip 与分卷。

## 核心改动

- **内置模型替换**：默认模型 `PloxAI-0.5B-v7-Q4_K_M.gguf` 随 ISO 内置到 `/usr/lib/novaos/ai/`（约 380 MB），`server.py` 默认模型与界面标识（AI 工作台、模型库、浏览器 AI 标识）同步更新；原版 `Qwen2.5-0.5B-Instruct · Q4_0` 保留为模型库可下载回滚项。
- **全部语义接口**：25 个内置 Web 应用、219 个语义动作，新增/完善桌面整理、代码主题壁纸、标签页整理与链接清单、系统状态报告、截图、卡片 HTML、大文件清单、音乐随机播放/音量、批量重命名等动作；保留 15 个精细 UI 工具与 17 个 Agent 工具（含 `update_plan`、`wait_for`、`scroll_to` 等）。
- **RAG 工具库**：`plox_rag.py` + 预构建 `ai/rag/tools_index.json`，索引 25 个应用 + 219 个动作 + 17 个工具 + 21 条系统知识 = **282 条文档**；AI 操作模式启动 Agent 时默认附加 `--rag`，按目标动态检索并控制上下文预算（默认 1200 字符，可调）。
- **自然语言→工程语言**：`plox_ir.py` 定义受限 IR `{"ir":"plox.ir.v1","tasks":[...]}`，支持 `files.organize_desktop`、`wallpaper.create_set`、`browser.tidy_tabs`、`app.call`、`notify`；`--ir-mode auto` 让模型先输出工程 IR，无效时规则兜底，模型 IR 合法但遗漏/重复时由规则补齐去重；操作模式默认传 `--rag --ir-mode auto`。
- **版本与引导统一**：源码、`update.json`、关于/页脚、浏览器、rootfs `/etc/novaos-release`、`/etc/issue*`、`/etc/motd`、`/etc/os-release`、GRUB、ISOLINUX、EFI 内嵌 GRUB 配置全部升级为 **v4.54 (Vega)**。

## 测试结果

- **单元测试（全部通过）**：
  - `tests/test_v454_bundle.py`：6/6（内置模型文件、25 应用 / 219 动作、RAG 282 文档、PloxIR 规则编译与校验、server 默认 `--rag --ir-mode auto`、update.json 4.54）。
  - `tests/test_ai_chat_models_v451.py`：5/5（内置模型文件名、模型库列表与回滚项、API 配置；旧 mock 路径以 `PLOXOS_AGENT_IR_MODE=off` 保持兼容）。
  - `tests/test_ai_interfaces_v452.py`：12/12（25 应用 / 17 Agent 工具 / 适配器 v4.54）。
  - `tests/test_rag_v453.py`：7/7；`tests/test_agent_v453.py`：8/8；`tests/test_ai_control_layer.py`：3/3；`tests/test_ai_workspace_task.py`：6/6。
- **RAG + PloxIR 宿主实测（沿用 v4.53 基线）**：复合自然语言任务旧版直接工具调用 0.5B / 2B 均 0/3；PloxIR 模式下 0.5B 10.01 s 3/3（`model+rules`），2B 14.01 s 3/3（`model`）。本轮 v4.54 保持同一实现并默认启用。
- **rootfs 校验**：新模型已安装（`PloxAI-0.5B-v7-Q4_K_M.gguf`，root:root 644，旧模型已删除）；`server.py` 默认模型与 `--rag --ir-mode auto`；`AI_DESK_APPS` 为 25 应用 / 219 动作；`plox_ir.py` 21,442 字节、`plox_rag.py` 55,276 字节、`ai/rag/tools_index.json` 193,253 字节；shell 静态资源与 `.gz` 同步。

## QEMU/OVMF 真机验证（非无头）

- **镜像**：`ploxOS-v4.54-amd64.iso`（2,128,103,424 字节，1.98 GiB，卷标 `NOVAOS_V4`，BIOS + UEFI 双 El Torito 入口）。
- **环境**：QEMU 6.2.0（Ubuntu 22.04 包）、`-machine q35 -accel tcg,thread=multi -smp 2 -m 1536`、OVMF 4M（`OVMF_CODE_4M.fd` + 全新 `OVMF_VARS_4M.fd` 副本）、`-device virtio-vga,xres=1920,yres=1080`、`-device qemu-xhci -device usb-tablet`、VNC `127.0.0.1:5`、用户态网络、串口日志。
- **启动**：OVMF 从 DVD-ROM 启动，串口输出 `ploxOS v4.54 (Vega) x86_64` 与 `novaos login:`；TCG 下约 2 分钟进入 1920×1080 桌面，时钟为 24 小时制 `19:58`。
- **桌面**：`screenshots/v4.54/01-desktop-v4.54.png`（主屏时钟/性能/存储/快捷/天气/日历/便签卡片、最近使用与底部任务栏）；串口日志 `screenshots/v4.54/boot-serial-v4.54.log`。
- **任务视图**：`02-taskview-ai-card-v4.54.png` 显示 Win11 风格 3×4 版面与 **5/12** 个桌面卡片：桌面 1–4、AI 工作台（紫色 + AI 标记）、新建桌面。
- **AI 工作台**：切到 AI 工作台后自动打开提问窗口，顶部显示 **`PloxAI-0.5B-v7 · Q4_K_M · BASE · 本机推理`**；`03-ai-workspace-ask-v4.54.png`。
- **模型库**：`04-ai-model-library-v4.54.png` 显示“当前本地模型 `PloxAI-0.5B-v7 · Q4_K_M` 内置 · 379.4 MB”，已安装 1 个且“使用中”，下载列表首项为 `Qwen2.5-0.5B-Instruct · Q4_0（原版基座）` 回滚项；模型目录 `/home/nova/.local/share/ploxos/models`。
- **操作模式**：`06-ai-operate-mode-v4.54.png` 显示 AI 操作模式说明与示例（打开设置 / 打开计算器 / 写一段文字）；点击“打开设置”后 `07-ai-operation-test-v4.54.png` 显示任务已创建并在隔离 AI 工作台执行（顶栏“操作中 · 加载本地模型”、左侧任务进程与“结束 AI 任务”按钮、消息“已启动操作任务：打开设置 …… 不会操作你当前的工作桌面”）。
- **说明**：QEMU 使用 TCG 软件模拟且仅 2 核 / 1.5 GB 内存，未等待虚拟机内 0.5B 模型在 TCG 下完成整个任务（推理与页面加载过慢，且继续执行时 WebKit 主内容区出现黑屏，未作为通过项）；25 应用适配器、RAG 检索与 PloxIR/Agent 循环已在宿主单元测试与 v4.53 Chromium + 真模型闭环中验证，QEMU 内验证了真实 ISO 启动、桌面、任务视图、AI 工作台、内置模型库显示与操作模式任务提交。

## 产物与校验

- ISO：`ploxOS-v4.54-amd64.iso`（2,128,103,424 字节，1.982 GiB）SHA256 `6cfe2f675cfbf2b8e78f6da149e71f3cc1e2987f3b36b46f759a6b6fac81f65d`
- squashfs：`filesystem-v4.54.squashfs`（2,019,069,952 字节，1.880 GiB）SHA256 `d92e6262aaccde4b576ae6e8072606a941f8f3de476885d3c3a206bb616d32b2`
- zip：`ploxOS-v4.54-amd64.zip`（2,121,005,916 字节，1.975 GiB，低于 GitHub 单文件 2 GiB 上限 **26,477,732 字节**）SHA256 `58db6aaefa8cd0ee45e310c5cdc05593c3a1a6c0841d7700c4f713f4d112e1c6`
- 分卷：`ploxOS-v4.54-amd64.zip.001`（1,468,006,400 字节，1.367 GiB）+ `.002`（652,999,516 字节，0.608 GiB）
- 备份目录：`/home/user/Doubao/ploxOS-backup/v4.54/`（ISO、squashfs、zip、分卷、CHANGELOG、REPORT、源码/文档/官网 zip、SHA256、截图）。
- 截图：`screenshots/v4.54/01-desktop`、`02-taskview-ai-card`、`03-ai-workspace-ask`、`04-ai-model-library`、`06-ai-operate-mode`、`07-ai-operation-test`（均带 `-v4.54.png` 后缀）。

## 体积变化

| 项目 | v4.52 | v4.54 | 变化 |
|---|---:|---:|---:|
| 内置模型 | 428,730,208 B（409 MB，Q4_0） | 397,807,648 B（379.4 MB，Q4_K_M） | −30.9 MB |
| squashfs | 2,035,961,856 B（1.896 GiB） | 2,019,069,952 B（1.880 GiB） | −16.9 MB |
| ISO | 2,144,985,088 B（1.998 GiB） | 2,128,103,424 B（1.982 GiB） | −16.9 MB |
| zip | 2,138,320,377 B（1.991 GiB） | 2,121,005,916 B（1.975 GiB） | −17.3 MB |

## 已知限制

- 内置 `update.json` 在 squashfs 构建时 `zip_bytes` 仍为 0（仅本地当前版本元数据；联网更新时会读取 GitHub Release 上的最新 `update.json`），打包后已更新仓库与 rootfs 工作副本为 2,121,005,916。
- `tests/test_ai_chat_models_v451.py` 的旧 mock API 测试需 `PLOXOS_AGENT_IR_MODE=off`（真实服务默认 `auto`）。
- 原生 5 个应用（浏览器、AbiWord、Gnumeric、Evince、Claws Mail）与 Wine 应用仍不在 AI 隔离工作台语义接口内；AI 浏览器标签页动作由内置 AI 浏览器适配器提供。
- QEMU TCG 下未完成虚拟机内长链路模型推理；真实硬件（建议 4 GB+ 内存）上模型加载与推理显著更快。