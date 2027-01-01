# ploxOS v4.58 (Lyra) 更新日志

日期：2027-01-01

## 概述

v4.58（Lyra 维护线）新增 **AI 任务历史记录与一键重跑**：每次 AI 任务结束（完成 / 失败 / 取消）都会把目标、状态、进度、起止时间、摘要、错误与步骤快照持久化到 `~/.config/ploxos/ai-history.json`，最多保留最近 30 条并自动淘汰最早记录；AI 工作台左侧任务面板新增可展开/收起的「任务历史」列表与一键「重跑」，主桌面任务卡在空闲或任务完成后显示最近一次结果摘要与「再运行一次」按钮。重跑沿用既有 `/api/ai/operate` 重新进入统一五阶段流程，并记录来源（`ai_chat` / `history`）。

## 核心改动

### 1. 任务历史持久化（`plox_ai.py`）

- 新增历史文件路径 `history_path()`：优先 `PLOXOS_AI_HISTORY_FILE` / `PLOXOS_AI_HISTORY_PATH`，默认 `$HOME/.config/ploxos/ai-history.json`（回退 `/home/nova`）。
- `task_end()` 在任务从 active 结束时构造最终快照（含结果步骤、步骤总数、成功/失败步骤数、耗时、起止时间、来源、工作区），在锁外落盘；任务已空闲时返回 `already_idle`，不重复记录。
- 历史条目字段：`id / goal / status / source / workspace / started_at / updated_at / finished_at / recorded_at / elapsed / progress / phase / phase_total / step_current / step_total / current_step / summary / error / step_count / ok_steps / failed_steps / steps`。
- 历史文件结构 `{"version":1,"limit":30,"updated_at":...,"items":[...]}`，最新记录在最前，超过 30 条自动截断；使用同目录临时文件 + `fsync` + `os.replace` 原子写入并设权限 `0600`。
- 容错：历史写入失败只向 stderr 打印日志，不影响任务主流程；历史文件损坏或结构非法时自动重置为空历史；`ai_history_clear()` 返回清理条数并持久化空列表。
- 对外函数：`ai_history()`（`ok/limit/total/items`）与 `ai_history_clear()`。

### 2. 历史接口与来源标记（`server.py`）

- 新增 `GET /api/ai/history`：返回最近任务历史（最新在前）。
- 新增 `POST /api/ai/history/clear`：清空任务历史并落盘。
- `POST /api/ai/operate` 支持 `source` 字段（默认 `ai_chat`，历史重跑为 `history`）。
- 修复代理启动覆盖来源与任务 ID：`/api/ai/task/start` 由代理以 `source=plox_agent` 调用时，若已存在同 goal 的 active 快照，则复用 `/api/ai/operate` 创建的快照，保留发起来源、任务 ID、起始时间与首步记录。
- `/api/ai/capabilities` 增加 `agent.task_history=true` 与 `/api/ai/history`、`/api/ai/history/clear` 端点声明。

### 3. AI 工作台「任务历史」面板

- `shell/index.html`：`#aiDesk` 任务面板新增「任务历史」标题栏（清空 / 收起按钮）与 `#aiDeskHistory` 列表容器。
- `shell/wm.js`：
  - `fetchAIHistory(force)` 2.5 秒节流拉取 `/api/ai/history`，在 AI 工作台每 4 秒自动刷新；任务从 active 结束后 250ms 主动刷新历史。
  - `renderAIHistory()` 渲染历史列表：状态徽章（已完成 / 已取消 / 未完成）、时间（当天 HH:MM，跨天 MM-DD HH:MM）、目标、摘要与「重跑」按钮；任务运行中禁用重跑；空态显示「暂无任务历史」；支持展开 / 收起。
  - `rerunAIHistory(goal)` 调用 `POST /api/ai/operate {goal, source:"history"}`，刷新任务快照与历史，并弹出提示。
  - 支持清空按钮调用 `/api/ai/history/clear` 并即时重绘。
- `shell/style.css`：新增任务历史列表、状态徽章、重跑按钮与任务卡元信息/主按钮样式，并适配深色主题。

### 4. 主桌面任务卡「再运行一次」

- `shell/app.js`：
  - `aiFetchTaskHistory()` 在无实时任务时拉取 `/api/ai/history`，任务卡自动展示最近一次任务（标记「最近 · 已完成/已取消/未完成」）与时间。
  - 任务完成/取消/失败后，任务卡保留结果摘要与步骤（历史最多 3 条、实时最多 8 条），并新增「再运行一次」按钮（`data-task-act="rerun"`）。
  - `aiRerunTask(goal)` 通过 `/api/ai/operate {goal, source:"history"}` 发起重跑，写入对话记录并启动任务观察，重跑期间按钮防重复点击。
  - 任务卡轮询与 AI 工作台任务历史同步刷新。

### 5. 版本统一

- 桌面端版本标记更新为 4.58：`server.py`、`plox_ai.py`、`plox_extras.py`、`plox_guard.py`、`plox_rag.py`、`plox_traj.py`、`shell/app.js`、`shell/index.html`、`shell/style.css`、`shell/ai_adapters.js`、`browser/plox_browser.py`、`browser/home.html`。
- rootfs `/etc/issue`、`/etc/issue.net`、`/etc/motd`、`update.json` 与 `desktop-v2/update.json` 更新为 v4.58。

## 测试结果

- 全量单元测试：`python3 -m unittest discover -s tests -p "test_*.py"` → **140 tests OK**（`/tmp/v458-unittest.log`）。
- 新增 `tests/test_v458_ai_history.py`（11 项）：历史完整字段落盘、error/cancelled 最新在前、35 条截断保留 30 条、清空持久化、损坏自动重置、不可写路径不影响 `task_end`、已空闲不重复记录、代理启动保留来源与任务 ID、server 路由/能力/source 源码断言、UI 标记（任务卡/历史面板/重跑/清空）与 gzip 配对一致。
- 更新 `tests/test_ai_interfaces_v452.py`、`tests/test_v454_bundle.py` 版本断言到 v4.58。
- QEMU/OVMF 真机验证（最终 ISO）：真实启动后经 `/api/ai/operate` 执行「在文本编辑器里写一段自我介绍」完成并生成 496 字节文件；历史接口与 `~/.config/ploxos/ai-history.json` 落盘，来源 `ai_chat`；通过 `source=history` 历史重跑第二次任务完成，历史累计 2 条且来源 `history`；随后验证 `POST /api/ai/history/clear` 清空并落盘。详见 `docs/REPORT-v4.58.md`。

## 产物与校验

见 `docs/REPORT-v4.58.md`（ISO / squashfs / zip / 分卷字节数、SHA256、备份目录与 Release 链接在最终构建完成后回填）。
