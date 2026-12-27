# ploxOS v4.55 (Orion) 更新日志

日期：2026-12-27

## 核心更新：统一五阶段 AI 操作流程

v4.55 把 AI 操作层的自然语言电脑操作统一为固定五阶段流程，覆盖简单、日常、中等自动化、复合任务、批量设置与写文章：

1. **自然语言转工程语言**：`plox_flow.compile_goal()` 优先调用 `plox_ir.nl_to_ir_rules()` 生成受限工程 IR；规则未命中时调用模型生成 **PloxIR v2**；模型仍未产出有效 IR 时进入自适应 RAG 兜底。
2. **判定步骤**：`_make_task_steps()` 把每个 IR 动作展开为可执行步骤并绑定检查条件（文件存在、内容包含、应用已打开等）。
3. **选取命令并分步执行**：`select_command()` / `resolve_dynamic_args()` 逐步映射到 `open_app`、`app_action`、`app.call` 或 Agent 工具；应用尚未打开时自动补开。
4. **分步检查、自动修复与收尾**：每步执行后校验目标，最多重试 2 次；目标级 `_goal_check()` 可补齐遗漏步骤（最多 6 步）；恢复成功的步骤覆盖旧的失败记录，不再误报成功。
5. **总结**：`_build_summary()` 生成中文结果总结并调用 `finish` / `end_task`；每个阶段通过 `/api/ai/task/step` 写入 AI 提问窗口步骤区，trace 写入 `/tmp/plox_flow_trace.json` 与 `/tmp/plox_flow_last.json`。

## PloxIR v2 与规则编译器

- `plox_ir.py` 升级为 **`plox.ir.v2`**，兼容旧 v1 输入并规范化为 v2。
- 新增/完善工程指令：`browser.search_summary`、`editor.write_status`、`files.rename_sequence`、`music.shuffle_volume`、`terminal.system_report`、`editor.create_card_html`、`files.find_large`、`screenshot.capture`、`settings.set_theme`、`settings.set_pref(s)`、`calc.evaluate`、`editor.write_text`、`app.open`、`adaptive.run`、`files.organize_desktop`、`wallpaper.create_set`、`browser.tidy_tabs`、`app.call`、`notify`。
- 修复“文件管理器”中的“浏览”误触发浏览器规则、PNG 编号前缀应为 `img_001.png`、设置页关键词长短顺序、壁纸生成规则误命中“把壁纸变暗”、写文章内容误复用旧 RAG 测试文本等问题；按主题生成文章（内置秋天/春天/夏天/冬天短文与通用模板，可按字数补齐）。

## AI 层缺陷修复

- `plox_agent.py`：`parse_json_action()` 支持仅含 `{"summary":"..."}`、代码块内 summary、带前后缀 JSON 的完成格式；`run_ir_mode` 动态接入 `plox_flow.run_flow`。
- `server.py`：`tool_fmt` 识别 `ploxai`，内置 PloxAI 默认走 JSON 工具格式。
- `plox_rag.py`：计算表达式优先使用 `plox_ir.extract_calc_expr()`；新增单应用“打开/启动/运行”通用 RAG 意图（计算器、设置、记事本、文件管理器、浏览器、音乐、终端、截图、图片等 25 个应用常用别名），未打开建议 `open_app`，已打开返回完成。
- `plox_flow.py`：修复 Phase 4 失败后误报“已自动修复”和 `checks` 为空；自适应步骤同步写入检查记录。

## 版本与验证

- 版本统一升级为 **v4.55 (Orion)**：源码、关于页/页脚、浏览器、`update.json`、rootfs `/etc/novaos-release` / `os-release` / `issue` / `motd`、GRUB、ISOLINUX 与 EFI 内嵌 GRUB 配置。
- 单元测试：`tests/test_v455_unified_flow.py` **18/18** 通过，覆盖规则编译、IR v1→v2、检查条件、文章生成、RAG 通用打开意图、rules/model/adaptive 三路流程、Phase 4 恢复成功与失败路径；`test_v454_bundle.py` 6/6、`test_ai_interfaces_v452.py` 12/12、`test_ai_chat_models_v451.py` 5/5 及其余 AI 测试全部通过。
- 宿主真实端到端：`ploxOS-hosttest/v455_flow_test.py` **14/14** 任务通过（简单主题/计算器/文件导航、日常 B 站/状态/PNG 重命名/音乐、中等报告/卡片/大文件/截图、复合清理/壁纸/标签页、批量设置、写文章），每项均包含完整五阶段且 `ok=True`。
- 宿主真实内置模型：`v455_model_host_test.py` 加载 **PloxAI-0.5B-v7 · Q4_K_M**，目标“帮我打开计算器应用”不命中规则 → 模型未产出有效 IR → 自适应 RAG 打开计算器，五阶段全部通过。
- 保留 25 个内置应用 / 219 个语义动作 / 282 条 RAG 文档索引。

## 发布产物

- 同步 rootfs，重建 `filesystem-v4.55.squashfs`、`ploxOS-v4.55-amd64.iso`、单文件 zip 与 `.zip.001/.002` 分卷。
- QEMU/OVMF 真机验证截图、REPORT-v4.55、README、官网、GitHub Release v4.55 与源码/文档/官网同步更新。