# ploxOS v4.54 (Vega) 更新日志

发布日期：2026-12-27

## 内置模型升级：PloxAI-0.5B-v7

- 系统内置本地模型由原版 `Qwen2.5-0.5B-Instruct · Q4_0`（约 409 MB）替换为 **`PloxAI-0.5B-v7 · Q4_K_M`**（约 380 MB）。
- PloxAI-0.5B-v7 基于 Qwen2.5-0.5B-Instruct 第 7 阶段微调，定位本地对话、ploxOS 系统问答与简单操作说明：综合测试卷 A 卷 83/100（基座 51/100）、固定 23 题问答 21/21、未见换措辞 holdout 7/16。
- 内置路径：`/usr/lib/novaos/ai/PloxAI-0.5B-v7-Q4_K_M.gguf`；AI 工作台、本地模型库、模型名称与浏览器 AI 标识同步更新；原版仅保留为“可下载回滚模型”推荐项。
- 模型随 ISO 内置，无需联网下载即可在本地推理；保留原 llama.cpp CPU 运行时与 32768 上下文默认配置。

## 全部语义接口（25 个内置应用 / 219 个语义动作）

- AI 工作台语义适配器覆盖全部 **25 个内置 Web 应用**：`about / apps / assistant / browser / calc / compat / defaults / devices / devtools / editor / files / guard / image / install / market / music / net / ppt / printer / screenshot / settings / terminal / transfer / vault / video`。
- 共登记 **219 个应用语义动作**，新增/完善：桌面整理 `files.organize`、代码主题壁纸生成与预览 `image.create_wallpapers`、AI 浏览器标签页 `browser.list_tabs / close_tabs / save_links`、系统状态报告 `terminal.system_report`、截图 `screenshot.capture`、卡片 HTML 生成 `editor.create_card_html`、大文件清单 `files.find_large`、音乐随机播放/音量 `music.shuffle / set_volume`、批量重命名 `files.rename_sequence` 等。
- 保留 15 个精细 UI 工具和 17 个 Agent 工具（含 `update_plan`、`wait_for`、`scroll_to` 等），所有动作通过真实内置应用适配器执行，不使用模拟数据。

## RAG 系统工具库

- 新增 `plox_rag.py` 与预构建索引 `ai/rag/tools_index.json`，离线、零第三方依赖。
- 索引规模：**25 个应用 + 219 个动作 + 17 个工具 + 21 条系统知识 = 282 条文档**。
- AI 操作模式默认启用 `--rag`（环境变量 `PLOXOS_AGENT_RAG` 可覆盖），Agent 按当前目标动态检索最相关的应用/动作/工具提示，控制上下文预算（默认 1200 字符，`PLOXOS_RAG_BUDGET` 可调），长复合任务不再一次性塞入全部接口。
- 新增 RAG 文档覆盖：工程语言 PloxIR、桌面整理、代码壁纸、浏览器标签页、系统报告、卡片 HTML、大文件清单、截图、音乐控制等。

## 自然语言 → 工程语言（PloxIR v1）

- 新增 `plox_ir.py`：定义受限工程语言 `{"ir":"plox.ir.v1","tasks":[{"title","op","args"}]}`，支持 `files.organize_desktop`、`wallpaper.create_set`、`browser.tidy_tabs`、`app.call`、`notify`。
- 提供严格校验、容错 JSON 解析、确定性规则编译器 `nl_to_ir_rules`、动作展开 `compile_task_actions` 与语义校对 `reconcile_ir`。
- `plox_agent.py` 新增 `--ir-mode {off,auto,model,rules}`；AI 操作模式默认 `--ir-mode auto`：先让模型输出 PloxIR，无效时规则兜底，模型 IR 合法但遗漏/重复时由规则补齐去重，并记录 `IR 来源=model+rules`；随后确定性展开为 `open_app + app_action` 执行。
- 0.5B / 2B 实测同一复合自然语言任务：旧版直接工具调用均 0/3；PloxIR 模式 0.5B 10.01 秒 3/3（model+rules）、2B 14.01 秒 3/3（model）。

## 版本与镜像

- 版本统一至 **v4.54 (Vega)**：`server.py`、`plox_extras.py`、`plox_rag.py`、`update.json`、桌面关于/页脚/登录页、浏览器版本、rootfs `/etc/novaos-release`、`/etc/issue*`、`/etc/motd`、`/etc/os-release`、GRUB、ISOLINUX 与 EFI 内嵌 GRUB 配置。
- rootfs 同步最新 `desktop-v2`、`plox_ir.py`、`plox_rag.py`、RAG 索引与全部语义适配器；重建 squashfs、ISO、zip 与分卷。
- 新增 `tests/test_v454_bundle.py`（6 项）并更新既有 v4.51/v4.52/v4.53 测试至 25 应用/17 工具/新内置模型；全部单元测试通过。
- 使用 QEMU + OVMF 非无头启动验证真实 ISO：1920×1080 桌面、任务视图（5/12 桌面 + AI 工作台卡片）、AI 提问窗口显示 `PloxAI-0.5B-v7 · Q4_K_M · BASE · 本机推理`、模型库显示内置 379.4 MB 且“使用中”、操作模式成功提交“打开设置”隔离任务；详见 `docs/REPORT-v4.54.md` 与 `screenshots/v4.54/`。

## 镜像产物

- ISO：`ploxOS-v4.54-amd64.iso`（2,128,103,424 字节，1.982 GiB），SHA256 `6cfe2f675cfbf2b8e78f6da149e71f3cc1e2987f3b36b46f759a6b6fac81f65d`
- squashfs：`filesystem-v4.54.squashfs`（2,019,069,952 字节，1.880 GiB），SHA256 `d92e6262aaccde4b576ae6e8072606a941f8f3de476885d3c3a206bb616d32b2`
- zip：`ploxOS-v4.54-amd64.zip`（2,121,005,916 字节，1.975 GiB，低于 2 GiB 上限 26,477,732 字节），SHA256 `58db6aaefa8cd0ee45e310c5cdc05593c3a1a6c0841d7700c4f713f4d112e1c6`
- 分卷：`.zip.001`（1,468,006,400 字节，1.367 GiB）+ `.zip.002`（652,999,516 字节，0.608 GiB）
- 相比 v4.52：ISO 缩小 16.9 MB，zip 缩小 17.3 MB，内置模型由 409 MB 降到 379.4 MB。