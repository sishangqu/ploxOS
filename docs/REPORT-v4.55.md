# ploxOS v4.55 (Orion) 验证与发布报告

日期：2026-12-27

## 概述

v4.55 把 AI 操作层的自然语言电脑操作统一为固定五阶段流程——**1 自然语言转工程语言、2 判定步骤、3 选取命令并分步执行、4 分步检查/自动修复/收尾、5 总结**，并把 PloxIR 升级为 **PloxIR v2**；同时修复 v4.54 暴露的工具格式识别、summary-only 完成 JSON、计算表达式、壁纸/文件管理误判与文章内容等缺陷。同步升级到 v4.55 (Orion)，重建 rootfs、squashfs、ISO、zip、分卷并完成 QEMU/OVMF 启动验证。

## 核心改动

- **`plox_flow.py` 统一五阶段流程**（新建，约 1,370 行）：
  - Phase 1 `compile_goal()`：优先规则 `plox_ir.nl_to_ir_rules()`；未命中时模型生成 PloxIR v2；仍无效时兜底 `adaptive.run`。
  - Phase 2 `_make_task_steps()`：展开动作、绑定检查条件（文件存在/内容包含/应用已打开等）。
  - Phase 3 `select_command()` / `resolve_dynamic_args()`：逐步映射到 `open_app` / `app_action` / `app.call` / Agent 工具，应用未打开自动补开。
  - Phase 4 分步检查失败重试最多 2 次；`_goal_check()` 目标级补齐最多 6 步；恢复成功后覆盖旧失败记录；失败时正确返回 `ok=False` 并保留 `checks`。
  - Phase 5 `_build_summary()` 中文总结并 `finish` / `end_task`；每阶段通过 `/api/ai/task/step` 写入 UI，trace 写入 `/tmp/plox_flow_trace.json` 与 `/tmp/plox_flow_last.json`。
- **`plox_ir.py` 升级 PloxIR v2**：`IR_VERSION="plox.ir.v2"`，兼容 v1 输入并规范化；覆盖 `browser.search_summary`、`editor.write_status`、`files.rename_sequence`、`music.shuffle_volume`、`terminal.system_report`、`editor.create_card_html`、`files.find_large`、`screenshot.capture`、`settings.set_theme`、`settings.set_pref(s)`、`calc.evaluate`、`editor.write_text`、`app.open`、`adaptive.run`、`files.organize_desktop`、`wallpaper.create_set`、`browser.tidy_tabs`、`app.call`、`notify` 等 op；修复“文件管理器”被“浏览”误触发浏览器、`img_001.png` 编号前缀、设置页关键词顺序、壁纸生成误命中“把壁纸变暗”、写文章误复用旧 RAG 长文说明，并新增按主题生成文章（秋天/春天/夏天/冬天与通用模板、按需补字）。
- **AI 层缺陷修复**：
  - `plox_agent.py`：`run_ir_mode` 动态接入 `plox_flow.run_flow`；`parse_json_action()` 支持仅含 `{"summary":"..."}`、代码块内 summary、带前后缀 JSON 的完成格式。
  - `server.py`：`tool_fmt` 识别 `"ploxai"`，内置 PloxAI 默认走 JSON 工具格式。
  - `plox_rag.py`：计算表达式改用 `plox_ir.extract_calc_expr()`；新增单应用“打开/启动/运行”通用 RAG 意图（计算器、设置、记事本、文件管理器、浏览器、音乐、终端、截图、图片等 25 个应用别名）。
- **版本统一 v4.55 (Orion)**：`server.py`、`plox_rag.py`、`plox_extras.py`、`shell/index.html`、`shell/app.js`、`shell/ai_adapters.js`、`browser/home.html`、`browser/plox_browser.py`、`desktop-v2/update.json`、`ploxOS/update.json`；rootfs `/etc/novaos-release`、`/etc/os-release`、`/etc/issue`、`/etc/issue.net`、`/etc/motd`、`/etc/ploxos/update.json`；GRUB、ISOLINUX、`/.disk/info` 与 EFI 镜像内嵌 `/EFI/BOOT/GRUB.CFG`。
- **RAG 索引**：`python3 plox_rag.py build` 重建 `ai/rag/tools_index.json`，`meta.version=4.55`，25 应用 / 219 动作 / 282 条文档。
- **测试适配**：`test_ai_chat_models_v451.py` 的旧 ReAct mock（`PLOXOS_AGENT_IR_MODE=off`）目标改为“完成一次演示任务”，避免与更严格的目标校验（未打开设置/计算器不允许 finish）冲突；流程代码保持严格校验。

## 测试结果

- **单元测试（全部通过）**：
  - `tests/test_v455_unified_flow.py`：**18/18**（规则覆盖、IR v1→v2、检查条件、文章生成、RAG 通用打开应用意图、summary-only finish、rules/model/adaptive 三路流程、Phase 4 恢复成功与失败路径、checks 完整性）。
  - `tests/test_ai_chat_models_v451.py`：5/5。
  - `tests/test_v454_bundle.py` 6/6、`tests/test_ai_interfaces_v452.py` 12/12、`tests/test_rag_v453.py` 7/7、`tests/test_agent_v453.py` 8/8、`tests/test_ai_control_layer.py` 3/3、`tests/test_ai_workspace_task.py` 6/6。
- **宿主真实端到端（`ploxOS-hosttest/v455_flow_test.py`，Chromium + Xvfb + server.py 8781）**：**14/14 通过**，`ir_source` 全部为 `rules`，每个任务 5 个阶段全部 `ok=True`：
  - 简单：`simple_theme`（主题）、`simple_calc`（128*64）、`simple_files_nav`（文件管理器导航）。
  - 日常：`daily_bilibili`（B 站搜索摘要保存）、`daily_status`（状态记录）、`daily_png`（PNG 连续重命名）、`daily_music`（随机播放与音量 35%）。
  - 中等自动化：`med_report`（系统状态报告+通知）、`med_card`（卡片 HTML+浏览器预览）、`med_large`（>10MB 文件清单）、`med_shot`（截图带时间）。
  - 复合/批处理/写作：`combo`（桌面整理+壁纸+标签页）、`batch_prefs`（深色主题+关闭窗口动画+壁纸压暗 20%）、`write_article`（200 字秋天文章保存为 `秋天.txt`）。
  - 本轮最终复跑耗时 38.85 s（与 squashfs 构建并行）；结果与截图：`ploxOS-hosttest/v455-flow-test/v455-flow-results.json`、`v455-flow-test/shots/`。
- **宿主真实内置模型（`v455_model_host_test.py`，PloxAI-0.5B-v7 · Q4_K_M，llama.cpp b13721）**：目标“帮我打开计算器应用”不命中规则 → 模型未产出有效 IR → `ir_source=adaptive`，自适应 RAG 编译 `adaptive.run` 并完成五阶段，3.86 s，5 个阶段全部 `ok=True`，`checks=[ad1 ok]`；结果：`v455-flow-test/v455-model-result.json`。

## rootfs 同步与构建校验

- 同步 `desktop-v2` 到 `NovaOS/v2-root/usr/lib/novaos/`：`plox_flow.py`（新增）、`plox_ir.py`、`plox_agent.py`、`plox_rag.py`、`plox_extras.py`、`server.py`、`plox_browser.py`、`update.json`、`shell/index.html|app.js|ai_adapters.js` 及对应 `.gz`、`ai/rag/tools_index.json`；`browser/home.html` 同步到 `/usr/share/ploxos/browser/home.html`。
- 构建前清理 rootfs `/tmp` `/var/tmp` 与 `/usr/lib/novaos`、`/usr/share/ploxos` 下的 `__pycache__`；构建参数 `mksquashfs -comp xz -b 1M -noappend -no-xattrs -mem 512M -processors 2`（与 v4.54 同为 xz，1M 块）。
- ISO：`xorriso -as mkisofs -r -J -joliet-long -V NOVAOS_V4 -b isolinux/isolinux.bin -c isolinux/boot.cat -boot-load-size 4 -boot-info-table -no-emul-boot -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot`；`-report_el_torito` 确认 BIOS（`/isolinux/isolinux.bin`）+ UEFI（`/boot/grub/efi.img`）双入口与卷标 `NOVAOS_V4`。
- 版本校验：rootfs `/etc/novaos-release` = `ploxOS v4.55 (Orion)`，`os-release` `NOVAOS_VERSION="4.55"` / `NOVAOS_CODENAME="Orion"`；GRUB/ISOLINUX/EFI 配置均为 v4.55 (Orion)；`update.json` 为 4.55 / Orion / 2026-12-27，`zip_bytes` 打包后回填为 2,120,653,027（squashfs 内的 `update.json` 构建时仍为 0，仅本地当前版本元数据，联网更新读取 Release 最新 `update.json`，与 v4.54 相同）。

## QEMU/OVMF 真机验证（非无头）

- **镜像**：`ploxOS-v4.55-amd64.iso`（2,128,123,904 字节，1.98 GiB，卷标 `NOVAOS_V4`，SHA256 `f48370a2aa06fc61e2d871284e57f1508d3d54c2656f536036cc34f7a157122a`）。
- **环境**：QEMU 6.2.0，`-machine q35 -accel tcg,thread=multi -smp 2 -m 1536`、OVMF 4M（`OVMF_CODE_4M.fd` + 全新 `OVMF_VARS_4M.fd`）、`-device virtio-vga,xres=1920,yres=1080`、`qemu-xhci + usb-tablet`、VNC `127.0.0.1:5`、串口日志；启动脚本 `ploxOS-hosttest/qemu_v455_start.sh`（新增 hostfwd 18765→8765，供后续宿主 API 调试，但 guest 服务绑 127.0.0.1 未从宿主直连成功，未作为验证路径）。
- **启动**：OVMF 从 DVD-ROM 启动，串口输出 **`ploxOS v4.55 (Orion) — x86_64`** 与 `novaos login:`；TCG 下约 2 分钟进入 1920×1080 桌面，时钟为 24 小时制 `21:58`。串口日志 `screenshots/v4.55/boot-serial-v4.55.log`。
- **桌面**：`screenshots/v4.55/01-desktop-v4.55.png`（主屏时钟/性能/存储/快捷/天气/日历/便签卡片、最近使用与底部任务栏）。
- **任务视图**：`02-taskview-v4.55.png` 显示 Win11 风格 3×4 版面与 **5/12** 个工作桌面：桌面 1–4、AI 工作台（紫色 + AI 标记）、新建桌面。
- **AI 工作台**：切到 AI 工作台后自动打开提问窗口，顶部显示 **`PloxAI-0.5B-v7 · Q4_K_M · BASE · 本机推理`**：`03-ai-workspace-v4.55.png`。
- **操作模式**：`04-ai-operate-mode-v4.55.png` 显示操作模式说明与示例（打开设置 / 打开计算器 / 写一段文字）；在输入框输入 `128*64` 提交后，`05-ai-operation-flow2-v4.55.png` / `06-ai-operation-result-v4.55.png` 显示隔离 AI 工作台任务已创建（“AI 工作台已启动：128*64”“已创建 AI 操作任务，将在隔离的 AI 工作台中执行；不会操作你当前的工作桌面”），任务运行中状态为 `操作中 · 加载本地模型`。
- **说明**：QEMU 使用 TCG 软件模拟且仅 2 核 / 1.5 GB 内存，等待约 153 s 仍处于“加载本地模型”（未等到虚拟机内 0.5B 模型加载完成并输出五阶段步骤），因此 QEMU 内验证了真实 ISO 启动、桌面、任务视图、AI 工作台/模型标识、操作模式与隔离任务创建；五阶段流程的完整执行由宿主真实端到端 14/14 与内置 0.5B 模型宿主测试（adaptive 成功）验证，与 v4.54 的 TCG 内模型加载限制一致。

## 产物与校验

- ISO：`ploxOS-v4.55-amd64.iso`（2,128,123,904 字节，1.982 GiB）SHA256 `f48370a2aa06fc61e2d871284e57f1508d3d54c2656f536036cc34f7a157122a`
- squashfs：`filesystem-v4.55.squashfs`（2,019,090,432 字节，1.880 GiB）SHA256 `58e62087c6eea3a1423df1ed59038933f16da626fa51360761b52374256718c6`
- zip：`ploxOS-v4.55-amd64.zip`（2,120,653,027 字节，1.975 GiB，低于 GitHub 单文件 2 GiB 上限 **26,830,621 字节**，`unzip -t` 通过）SHA256 `4714f0e47b4d6ba00f0cecb995267068cf66bb6fe5098e1edb817cf82f355de0`
- 分卷：`ploxOS-v4.55-amd64.zip.001`（1,468,006,400 字节，1.367 GiB，SHA256 `5292f46591b85b91848419256afbc2d3a700716a3f543fc42b33212cc789686e`）+ `.002`（652,646,627 字节，0.608 GiB，SHA256 `58a8fe4c79b8a097a60445bfcd02960043f700ef5ff6ab855bcb814eceb1f3df`）；合并后与完整 zip 校验一致。
- 备份目录：`/home/user/Doubao/ploxOS-backup/v4.55/`（ISO、squashfs、zip、分卷、CHANGELOG、REPORT、README/SITE、源码/文档/官网 zip、SHA256、QEMU 截图）。
- 截图：`screenshots/v4.55/01-desktop`、`02-taskview`、`03-ai-workspace`、`04-ai-operate-mode`、`05-ai-operation-flow1`、`05-ai-operation-flow2`、`06-ai-operation-result`（均带 `-v4.55.png` 后缀）与 `boot-serial-v4.55.log`。

## 体积变化

| 项目 | v4.54 | v4.55 | 变化 |
|---|---:|---:|---:|
| squashfs | 2,019,069,952 B（1.880 GiB） | 2,019,090,432 B（1.880 GiB） | +20,480 B |
| ISO | 2,128,103,424 B（1.982 GiB） | 2,128,123,904 B（1.982 GiB） | +20,480 B |
| zip | 2,121,005,916 B（1.975 GiB） | 2,120,653,027 B（1.975 GiB） | −352,889 B |

## 已知限制

- QEMU TCG 下 0.5B 模型加载极慢，未在虚拟机内等待完整五阶段执行；宿主真实端到端 14/14 与内置模型 adaptive 测试覆盖完整流程。
- 旧 `tests/test_ai_chat_models_v451.py` 的 mock API 路径需 `PLOXOS_AGENT_IR_MODE=off`，且目标使用“完成一次演示任务”以避开更严格的目标级 finish 校验。
- 原生 5 个应用（浏览器、AbiWord、Gnumeric、Evince、Claws Mail）与 Wine 应用仍不在 AI 隔离工作台语义接口内；AI 浏览器标签页动作由内置 AI 浏览器适配器提供。
- 官网 `ploxos.pages.dev` 仍缺 Cloudflare API 凭据，需要用户上传 `ploxOS-v4.55-site.zip`；GitHub Pages 随 `gh-pages` 同步更新。