# ploxOS v4.56 (Lyra) 验证与发布报告

日期：2026-12-29

## 概述

v4.56（Lyra）把内置本地模型升级为 **PloxAI-0.8B-v13F5 · Q4_K_M**（Qwen3.5-0.8B 全层微调，约 505 MB，32K 上下文），AI 提问窗口新增联网搜索三态、按需深度思考、来源卡片与引用角标；后端新增联网搜索、网页正文读取与能力发现接口；合并 `plox_guard.py` 结构化动作约束与 `plox_traj.py` 成功轨迹检索，语义接口达到 **25 个应用 / 226 个动作**，RAG 索引 **294 条文档 + 4 条种子轨迹**。同步重建 rootfs、squashfs、ISO、zip 与分卷，并完成真实 QEMU/OVMF 非无头启动验证。

## 核心改动

- **内置模型**：`PloxAI-Qwen3.5-0.8B-v13F5-Q4_K_M.gguf`（505 MB，SHA256 `c166bd50d3973ddc9e9588c1aaa717fd746e189a1e0de1fb90da94f91a5bf19c`），界面标识 `PloxAI-0.8B-v13F5 · Q4_K_M · BASE · 本机推理`；rootfs 删除旧 `PloxAI-0.5B-v7-Q4_K_M.gguf`，`ai/README.md` 同步更新。
- **联网搜索**：新增 `GET /api/ai/search?q=&limit=`（必应 RSS，中文优先、英文兜底、120 秒缓存）、`GET /api/ai/web_fetch?url=&chars=`（仅公网 http/https，拦截 localhost/私网/回环/链路本地及内网跳转）、`GET /api/ai/capabilities`。
- **搜索质量**：`_ai_clean_search_query()` 清洗“搜索一下/帮我查/是多少？”等口语壳；`_ai_search_excerpt()` 抓取首条结果正文并抽取与问题相关的关键行；`今天扬州天气怎么样` 清理为 `扬州天气` 并优先接入实时 `weather(city)`（仅 `source=live` 注入）。系统提示词强化为“只陈述搜索结果或摘录里明确出现的信息，不补日期/版本/数字”。
- **AI 配置与界面**：`web_search` / `think` 三态（`auto|on|off`，兼容布尔值，默认 `auto`）；提问窗口新增“联网·自动/开启/关闭”“思考·自动/开启/关闭”、来源卡片、`[n]` 引用角标与设置面板；输入框自适应高度；版本与关于页统一 4.56 / Lyra / 0.8B。
- **语义接口与 RAG**：`browser` 适配器新增 `web_search` / `web_fetch`，`assistant` 新增 `set_web_search` / `set_think` / `search`；动作总数 25 应用 / 226 动作；`ai/rag/tools_index.json` 重建为 294 条文档 + 4 条种子轨迹，`meta.version=4.56`。
- **AI 操作层**：新增 `plox_guard.py`（结构化动作约束、状态感知修复与计划状态机）、`plox_traj.py`（成功轨迹记录与检索）；`plox_ai.py` 动作返回详情上限 600→2400 字；保留五阶段统一流程。
- **版本统一**：`server.py`、`plox_rag.py`、`plox_extras.py`、shell 静态文件、浏览器 `home.html` / `plox_browser.py`、`update.json` 均更新为 4.56 Lyra；rootfs `/etc/novaos-release`、`/etc/os-release`、`/etc/issue*`、`/etc/motd`、`/etc/ploxos/update.json`、`/usr/lib/novaos/update.json`、GRUB、ISOLINUX、`/.disk/info` 与 EFI 镜像内 `/EFI/BOOT/GRUB.CFG` 统一为 v4.56 (Lyra)。

## 测试结果

- **单元测试**：`python3 -m unittest discover -s tests -p "test_*.py"` → **118 tests OK**。
- **新增 `tests/test_v456_web_ui.py`（8 项）**：Bing RSS 解析与缓存、网页正文读取与 SSRF 拦截、自动搜索启发式、联网注入与思考策略、配置持久化、能力发现与语义动作、前端 UI/样式/适配器标记、RAG 联网文档。
- **宿主真实网络与 0.8B 模型实测**：
  - `搜索一下 Python 最新稳定版本号是多少？`：清洗后搜索并抓取正文摘录，回答 **Python 3.15.3**，附 4 条来源。测试中发现小模型仍可能补写摘录里没有的日期，已加强系统提示词约束“不补日期/版本/数字”，后续继续观察。
  - `今天扬州天气怎么样`：经实时天气回答“今天扬州多云，气温约 10.2°C，风力 8 km/h，湿度 52%”，来源卡片 4 条，耗时约 8.5 秒。
  - 离线提问 `介绍一下 ploxOS 有哪些功能`：7.9 秒正常回答，不触发联网。

## rootfs 同步与构建校验

- 同步 `desktop-v2` 到 `NovaOS/v2-root/usr/lib/novaos/`：全部修改的 Python 文件（含新增 `plox_guard.py`、`plox_traj.py`）、`browser/plox_browser.py`、shell 6 个文件，并重新 `gzip -9 -n` 生成 `.gz`（校验 raw==gz）；`browser/home.html` → `/usr/share/ploxos/browser/home.html`；`ai/rag/tools_index.json`、`ai/README.md` 与 0.8B 模型已写入，旧 0.5B 模型已删除。
- **root 构建修复（重要）**：首次用普通用户运行 mksquashfs 时无法读取 `shadow`、`gshadow`、`opasswd`、`sudoers.d`、`/root`、`/etc/ssl/private` 等，导致 squashfs 中 `shadow/gshadow` 为空并在 QEMU 中出现 `lightdm` 启动失败与 `Authentication failure` 黑屏。改用 `sudo -n` 重新构建后，日志确认 `EXIT=0`、`failed_reads=0`、`skips=0`；最终 squashfs 与 ISO 均由该次构建产生。
- 构建命令：`cd NovaOS && sudo -n ./tools/mksquashfs v2-root /tmp/filesystem-v4.56.squashfs -comp xz -b 1M -noappend -no-xattrs -mem 512M -processors 2`。
- ISO 命令：`./tools/xorriso -as mkisofs -r -J -joliet-long -V NOVAOS_V4 -b isolinux/isolinux.bin -c isolinux/boot.cat -boot-load-size 4 -boot-info-table -no-emul-boot -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -o /tmp/ploxOS-v4.56-amd64.iso v2-iso`；`-report_el_torito` 确认 BIOS（isolinux）+ UEFI（`/boot/grub/efi.img`）双入口。

## QEMU/OVMF 真机验证（非无头）

- **镜像**：`ploxOS-v4.56-amd64.iso`（2,257,254,400 字节，2.10 GiB，卷标 `NOVAOS_V4`，SHA256 `a6c2173cdfe25220f09fb066badd5e61158827659110a0e5525a8b921ed62906`）。
- **环境**：QEMU 6.2，`-machine q35 -accel tcg,thread=multi -smp 2 -m 2048`、OVMF 4M（`OVMF_CODE_4M.fd` + 全新 `OVMF_VARS_4M.fd`）、`virtio-vga` 1920×1080、`usb-tablet`、VNC `:5`、QMP 控制；脚本 `ploxOS-hosttest/qemu_v456_start.sh`。
- **启动**：串口输出 `ploxOS v4.56 (Lyra) — x86_64` 与 `novaos login:`；约 3 分 20 秒进入 1920×1080 桌面，时钟为 24 小时制。
- **真实截图**（`screenshots/v4.56/`）：
  - `01-desktop-v4.56.png`：主屏时钟/性能/存储/快捷/天气/日历/便签卡片、最近使用与底部任务栏。
  - `02-taskview-v4.56.png`：3×4 任务视图，**5/12** 工作桌面，末尾为带 AI 标记的紫色「AI 工作台」卡片。
  - `03-ai-workspace-v4.56.png`：双击进入 AI 工作台，左侧 AI 工作台面板与右侧提问窗口，顶部显示 **v4.56 / PloxAI-0.8B-v13F5 · Q4_K_M · BASE · 本机推理**；分屏与铺屏面板可见。
  - `04-ai-workspace-clean-v4.56.png`：关闭浮层后的提问窗口，含“对话模式/操作模式”“联网·自动”“思考·自动”“本地模型对话”与“联网搜最新”快捷入口。
  - `05-ai-agent-mode-v4.56.png`：点击“操作模式”后的界面，显示“AI 操作模式”说明与示例（打开设置 / 打开计算器 / 写一段文字）。
  - `serial-boot-v4.56.log`：串口启动日志。
- **说明**：QEMU TCG 2 核 / 2 GB 下不等待虚拟机内 0.8B 模型完整推理，模型网络与问答结果由宿主真实测试验证（见上）。QEMU 内验证了真实 ISO 启动、桌面、任务视图、AI 工作台与模型标识、联网/思考开关与操作模式切换。

## 产物与校验

- ISO：`ploxOS-v4.56-amd64.iso`（2,257,254,400 字节，2.10 GiB）SHA256 `a6c2173cdfe25220f09fb066badd5e61158827659110a0e5525a8b921ed62906`
- squashfs：`filesystem-v4.56.squashfs`（2,148,220,928 字节，2.00 GiB）SHA256 `23504740c81d9edcbeaac0eded9a3c7d7ec625a92ee5d958e4a37f916d0efb4e`
- zip：`ploxOS-v4.56-amd64.zip`（2,249,664,339 字节，2.10 GiB，超过 GitHub 单文件 2 GiB 上限 98,368,515 字节，`unzip -t` 通过）SHA256 `f8dc6a3f773dd5aad9c444fd1ff543f9722987276369bd3348d11aec5d4791f5`
- 分卷：`.zip.001`（1,468,006,400 字节，1.37 GiB，SHA256 `bd3f17b9196ce76e73a237d87786d51c805ecf51d4c04eb9e8f09ed3de0384bd`）+ `.zip.002`（781,657,939 字节，0.73 GiB，SHA256 `d5469b599074c95c32c48b4e0c095785b1d6e6f5a6b13b43118928c835a82022`）；两卷合并后与完整 zip 字节一致。
- 备份目录：`/home/user/Doubao/ploxOS-backup/v4.56/`（ISO、squashfs、zip、分卷、SHA256、docs、screenshots、docs.zip、src.zip、site.zip）。
- workplace 持久备份：`/home/user/workplace_backup/ploxOS-v4.56-20261229/`，标记文件 `/home/user/workplace_backup/ploxOS-v4.56.LATEST.txt`。
- 发布：GitHub Release `v4.56`（`https://github.com/sishangqu/ploxOS/releases/tag/v4.56`），上传 `.zip.001` / `.zip.002` 与 `ploxOS-v4.56-SHA256.txt`；`update.json` 的 `zip_bytes` 回填为 2,249,664,339，下载字段使用 `zip1` / `zip2` / `sha256` / `page`。
- 官网：`site/index.html` 更新为 v4.56 Lyra / 0.8B / 联网搜索 / 226 动作 / 294 RAG，替换 `v456-*.webp` 真实 QEMU 截图与分卷下载链接，`_redirects` 指向 v4.56 Release；`ploxOS-v4.56-site.zip` 与 `ploxOS-v4.56-docs.zip`、`ploxOS-v4.56-src.zip` 已生成。

## 体积变化

| 项目 | v4.55 | v4.56 | 变化 |
|---|---:|---:|---:|
| squashfs | 2,019,090,432 B（1.880 GiB） | 2,148,220,928 B（2.0007 GiB） | +129,130,496 B |
| ISO | 2,128,123,904 B（1.982 GiB） | 2,257,254,400 B（2.102 GiB） | +129,130,496 B |
| zip | 2,120,653,027 B（1.975 GiB） | 2,249,664,339 B（2.095 GiB） | +129,011,312 B |

体积增加主要来自 0.8B 模型（约 505 MB）替换 0.5B 模型（约 380 MB），新增约 125 MB 权重及少量联网语义/前端资产。

## 已知限制

- QEMU TCG 下 0.8B 模型推理很慢，虚拟机内未等待完整生成；模型联网/问答结果由宿主真实测试验证。
- 0.8B 小模型在联网回答中仍可能生成摘录中不存在的日期/数字，已加强系统提示词限制为“只陈述搜索结果或摘录明确出现的信息”，后续可继续用更多联网样本微调。
- 完整 zip 2.25 GB 超过 GitHub Release 单资产 2 GiB 上限，官网与更新器统一使用 `.zip.001` / `.zip.002` 分卷；本地保留完整 zip 与原始 ISO。
- 官网 `ploxos.pages.dev` 无 Cloudflare API 凭据，需在 Dashboard 手动上传 `ploxOS-v4.56-site.zip`；GitHub Pages 的 `gh-pages` 同步按既有发布流程执行。