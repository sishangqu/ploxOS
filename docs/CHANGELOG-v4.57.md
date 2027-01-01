# ploxOS v4.57 (Lyra) 更新日志

日期：2027-01-01

## 概述

v4.57（Lyra）是一次针对真实镜像中 AI 任务失败的修复与交互增强版本：修复 guest 用户家目录与 `/home/user/Desktop` 写入权限问题，修复文本编辑器保存未校验、未落盘的问题；把默认工作桌面收敛为**一个普通桌面 + 一个 AI 工作台**；AI 提问窗口默认在主桌面打开，主桌面 AI 窗口新增实时任务卡，灵动岛精简显示 AI 任务阶段、百分比与当前步骤；并为截图中两个真实任务（写自我介绍、打开浏览器 B 站）补充确定性 PloxIR 规则，避免 0.8B 小模型猜错路径或误选命令。

## 核心改动

### 1. 修复真实镜像中 AI 任务保存失败

- **家目录权限**：rootfs 将 `/home/nova` 递归修正为 `1000:1000`，并创建 `/home/user -> nova` 兼容软链接，解决 guest 中不存在 `/home/user` 导致 `/api/fs/write` 创建目录时 `[Errno 13] Permission denied: '/home/user'` 的问题。
- **路径归一化**：`server.py` 新增 `canon_user_path(path)`——当 `HOME != /home/user` 且 `/home/user` 不存在或为软链接时，把 `/home/user...` 归一化到当前用户家目录；`list_dir` / `read_file` / `write_file` / `delete_path` 全部走该函数；`write_file` 返回 `{"ok": true, "bytes": ..., "path": ...}`。
- **编辑器保存**：`shell/app.js` 的 `openFileInEditor` 对不存在文件安全返回空内容；`#btnSave` 校验 `/api/fs/write` 返回值并弹出失败提示；`shell/ai_adapters.js` 的 `editor.save()` 改为直接 `POST /api/fs/write` 并校验 `r.ok`，不再只点击保存按钮后等待 180ms（旧逻辑保存失败会被吞掉，最终表现为步骤检查“文件未生成”）。

### 2. 默认一个普通桌面 + 一个 AI 工作台

- 服务端 `WS_DEFAULT_NAMES = ["桌面 1"]`，加载后由 `_ws_ensure_ai()` 追加「AI 工作台」，默认总数为 2。
- 旧版未改动的 4 桌面默认配置（`桌面 1~4`，或再加 AI 工作台）自动迁移为 `["桌面 1"] + AI 工作台`；用户自定义的多桌面配置保留。
- `workspace_add` 自动命名改为从最小未用编号开始；`shell/wm.js` 初始值改为 `WS_TOTAL=2`、`WS_NAMES=['桌面 1', 'AI 工作台']`、`WS_KINDS=['normal', 'ai']`、`AI_WS_INDEX=1`。

### 3. 主桌面 AI 窗口与任务可见性

- 删除进入 AI 工作台自动创建提问窗口、离开即销毁窗口的逻辑；新增 `openAssistantOnDesktop()`：从任意桌面打开 AI 提问窗口时切回主桌面，主桌面 AI 窗口在离开 AI 工作台后保持存在。
- 工作桌面状态加载后自动在主桌面打开 AI 提问窗口；`window.openApp`、任务栏 AI 按钮与 AI 工作台侧栏“打开提问窗口”均走该入口。
- 主桌面 AI 窗口新增 `#aiTaskCard` 任务卡（`aiRenderTaskCard` / `aiStartTaskCardWatch`）：通过 `window.parent.ploxAITaskSnapshot()` 每 500ms 刷新，显示目标、状态/百分比、进度条、当前步骤、最近 8 条步骤，以及“查看 AI 工作台”“结束任务”按钮。
- `wm.js` 轮询由条件触发改为常驻 800ms 轮询任务快照，保证主桌面任务卡与灵动岛及时同步；AI 工作台任务面板不再把“主桌面 AI 窗口 + 灵动岛可看进度”写死为只在工作台可见。

### 4. 灵动岛精简进度与当前步骤

- `plox_ai.py` 的任务快照新增 `progress`（0–100）、`phase`、`phase_total`（5）、`step_current`、`step_total`、`current_step`；`task_start` 初始化 `progress=2`、`current_step="AI 工作台已启动"`；`task_step()` 支持显式进度字段并保证单调不回退；`task_end("done")` 置 `progress=100`、`current_step="任务已完成"`。
- `server.py` 的 `/api/ai/task/step` 透传上述字段；`plox_flow.py` 在 `mark()` 中上报阶段进度（阶段 1→6、2→15、3→18~85 按步骤推进、4→88、5→97），在 `run_action_step()` 选取命令时上报 `步骤 i/n · 标题` 与阶段 3 进度。
- `shell/wm.js` 的 `syncIsland()` 新增 `taskActive` 分支：灵动岛 class `island ai expanded task`，标题 `AI 任务 · {phase}/5 · {pct}%`，副标题显示当前步骤，并显示进度条。
- `shell/style.css` 新增 `.ai-task-card` / `.aitc-*` 与 `.island.ai.task.*` 样式。

### 5. 小模型可靠性：自我介绍与浏览器 B 站

- 截图中「在文本编辑器里写一段自我介绍」不再让小模型自由猜路径：`plox_ir.py` 在写文章规则中识别「自我介绍 / 个人介绍」，未显式指定路径时默认保存到 `/home/user/Desktop/自我介绍.txt`，正文占位 `$ARTICLE_TEXT` 由 `plox_flow.py` 的 `_ESSAYS["自我介绍"]` 确定性模板生成。
- 截图中「打开浏览器b站」不再由模型误选 `browser.save_links`：新增规则生成 `app.call` → `browser.search`（query=`b站`）；仅打开浏览器仍走 `app.open`。
- 修复 AI 提问窗口顶部模型徽章在加载完成后仍显示 `88% · 加载模型权重` 的残留：`startAiLoadWatch()` 在模型就绪时明确切回「本地就绪」或「思考中」。

### 6. 规则命中的 AI 任务不再等待本地模型加载

- `server.py` 的 AI 操作 worker 在本地模型模式下会先检查 `plox_ir.nl_to_ir_rules(goal)`；若规则编译器命中并通过 `validate_ir`，直接进入统一五阶段流程，不再先阻塞等待 `ai_start(wait=240)` 加载 0.8B 权重。
- 这解决了低内存/无硬件加速环境（如 2 GB 内存 QEMU TCG）中“规则本可确定性完成，却因模型加载慢而卡在阶段 0 直至超时”的问题，也避免纯规则任务白占模型内存与 CPU；规则未命中时才懒加载本地模型走原流程。
- **动作确认超时与桥接轮询（最终根因修复）**：`shell/ai_bridge.js` 的命令轮询间隔由 400ms 缩短到 150ms。进一步真机诊断发现：任务激活态下首个 `ai:editor` 窗口与 iframe 的首次加载在 2 核 TCG 环境中会超过确认窗口，而 `plox_ai.wait_result` 曾把等待上限截断在 5 秒，导致 `open_app` 先报“等待前端确认超时”、后续 `editor.open_path / set_text / save` 也连续超时。最终修复为：
  - `shell/ai_bridge.js`：AI 任务分支的 `open_app` 先校验允许列表，再用 `setTimeout(..., 20)` 异步执行 `window.openApp(id, opts)`，立即 `return 'opened ai app ' + id`，让 `reportResult` 先把确认回传给服务端；`runAppCmd` 的 `waitAppReady(app, 2500)` 延长到 `12000` ms，给首个编辑器 iframe 足够的就绪时间。
  - `plox_agent.py`：动作 payload 的 `timeout` 从 8 秒提升到 11 秒，主 `/api/ai/act` HTTP 调用超时从 12 秒提升到 16 秒。
  - `plox_ai.py`：`wait_result` 上限从 10 秒提升到 12 秒，不再先于 agent 动作超时截断。
  - 真机回归：`open_app editor → editor.open_path → editor.set_text → editor.save` 全链路通过，任务 `status=done`、进度 100%。

### 7. 版本统一

- 桌面端源码版本由 4.56 升至 4.57：`server.py`、`shell/app.js`、`shell/index.html`、`shell/style.css`、`shell/ai_adapters.js`、`plox_guard.py`、`plox_traj.py`、`plox_rag.py`、`plox_extras.py`、`browser/plox_browser.py`、`browser/home.html`。
- rootfs `/etc/issue`、`/etc/issue.net`、`/etc/motd` 更新为 v4.57；`update.json`、`desktop-v2/update.json` 与 rootfs `/usr/lib/novaos/update.json` 更新为 v4.57；最终打包后回填 zip 字节数与 SHA256。

## 测试结果

- 全量单元测试：`python3 -m unittest discover -s tests -p "test_*.py"` → **129 tests OK**。
- 新增 `tests/test_v457_ui_progress.py`（11 项）：进度字段与单调性、默认单桌面 + AI 工作台、旧 4 桌面配置迁移、自定义配置保留、`wm.js` 标记、主桌面任务卡标记、编辑器直写、`自我介绍` 规则与模板、`打开浏览器b站` 规则、模型就绪徽章。
- 更新 `tests/test_ai_interfaces_v452.py`、`tests/test_v454_bundle.py` 的版本与 marker 断言至 v4.57。
- QEMU/OVMF 真机验证（最终 ISO）：真实启动 v4.57 ISO，默认只显示「桌面 1 + AI 工作台」，AI 提问窗口默认位于主桌面；真实驱动统一五阶段流程完成「在文本编辑器里写一段自我介绍」，生成 496 字节的 `/home/user/Desktop/自我介绍.txt`；任务进行中主桌面任务卡与灵动岛同步显示 `AI 任务 · 阶段/5 · 百分比` 与当前步骤；`/api/fs/write` 写 `/home/user/Desktop/浏览器链接清单.txt` 成功。详细截图与结果见 `docs/REPORT-v4.57.md`。

## 产物与校验

见 `docs/REPORT-v4.57.md`（ISO / squashfs / zip / 分卷字节数、SHA256、备份目录与 Release 链接在最终构建完成后回填）。