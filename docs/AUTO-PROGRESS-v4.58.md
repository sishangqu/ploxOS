# ploxOS v4.58 自动推进日志

## 2027-01-01 15:38 UTC+8（定时任务第二轮）

### 本轮开始时间与假设
- 开始：2027-01-01 15:38（Asia/Shanghai），定时任务空闲后触发。
- 上一轮确认状态：v4.57 已验收并发布，最终 ISO 真机验证通过；下一版本 v4.58 已在 `ROADMAP-v5.md` 规划但未开工。
- 假设：`ROADMAP-v5.md` 中 v4.58「AI 任务历史记录与一键重跑」描述完整、与现有 `/api/ai/operate` 五阶段流程兼容，可作为本轮目标直接实施。

### 本轮目标
实现 **v4.58（Lyra 维护线）：AI 任务历史记录与一键重跑**：
1. `plox_ai.py` 在任务结束（done/error/cancelled）时把任务快照（目标、状态、进度、起止时间、摘要、错误、步骤等）持久化到 `~/.config/ploxos/ai-history.json`，最多保留最近 30 条，最早自动淘汰；历史文件损坏时自动重置，写入失败不影响任务主流程。
2. `server.py` 新增 `GET /api/ai/history` 与 `POST /api/ai/history/clear`，并让 `/api/ai/operate` 接受 `source`（重跑标记为 `history`）。
3. 主桌面 AI 提问窗口任务卡（`shell/app.js`）：空闲时显示最近一次任务结果摘要，任务完成后提供「再运行一次」按钮；重跑调用 `/api/ai/operate` 重新进入统一五阶段流程。
4. AI 工作台任务面板（`shell/index.html` + `shell/wm.js` + `shell/style.css`）：新增可展开/收起的「任务历史」列表，显示状态、时间、目标、摘要与「重跑」按钮，并提供「清空」按钮。
5. 新增 `tests/test_v458_ai_history.py` 覆盖历史持久化、30 条上限、清空、损坏恢复、接口路由、UI 标记与重跑调用；更新既有版本断言；全量单测通过。
6. 同步 rootfs、重建 squashfs（zstd 12 级）/ISO，QEMU/OVMF 真机验证：规则任务执行一次，随后通过历史接口/重跑再执行一次，核对历史文件落盘与任务完成文件，保存截图。
7. 真机验证通过后完成文档、zip/分卷/SHA256、双备份、GitHub Release v4.58、main/gh-pages 与官网同步，并用 present_files 交付 ISO、REPORT、site.zip。

### 当前证据
- v4.57 最终 ISO：`NovaOS/v2/ploxOS-v4.57-amd64.iso`，2,558,461,952 字节，SHA256 `b6da36c7…67ce1d`，已发布 Release v4.57。
- 现有 `/api/ai/operate` 在规则命中时走确定性五阶段流程，真机约 32 秒完成并写入 496 字节自我介绍文件。
- 现有任务状态保存在 `plox_ai._TASK`（内存），`task_end()` 仅返回快照未落盘；`server.py` 尚无历史路由；`app.js` 任务卡仅渲染当前 `/api/ai/task` 快照；`#aiDesk` 只有任务进程列表。

### 本轮计划
1. 实现 `plox_ai.py` 历史持久化与接口函数，补 `server.py` 路由与 `source` 透传。
2. 实现主桌面任务卡与 AI 工作台历史列表/重跑/清空 UI，更新 `.js/.html/.css` 及其 `.gz`。
3. 编写并运行新增单测与全量单测；核对版本号与文档。
4. 同步 rootfs，重建 squashfs/ISO（zstd），启动 QEMU/OVMF 跑 `verify_v458.py` 真机验证并截图。
5. 通过后打包/备份/Release/官网同步并交付；若失败，记录证据与下一轮最小动作，不发布。

## 2027-01-01 15:59–16:05 UTC+8（第一次真机验证发现并修复 source 保留问题）

- 第一次构建（zstd squashfs 2,449,436,672 字节 → ISO 2,558,470,144 字节）已启动 QEMU/OVMF 并用 `verify_v458.py` 跑通两条规则任务：
  - 任务 1 `status=done/100%/阶段 5/步骤 4/4`，生成 496 字节 `/home/user/Desktop/自我介绍.txt`；历史接口返回 1 条，历史文件 `/home/nova/.config/ploxos/ai-history.json`（4127 字节，0600，21 个字段）。
  - 通过 `/api/ai/operate {goal, source:"history"}` 重跑，任务 2 `done/100%`，历史 2 条；`POST /api/ai/history/clear` 返回 `cleared:2`，文件 items 清空。
  - 截图确认真实 UI：04 任务卡完成态带「再运行一次」；06 AI 工作台任务历史列表两条 + 「重跑/清空/收起」按钮。
- 发现缺陷：历史条目 `source` 均为 `plox_agent` 而非发起来源（应为 `ai_chat` / `history`），且任务 id 从 `ai-task-2`/`ai-task-4` 跳号。根因：`/api/ai/operate` 先建快照标记 source，随后 `plox_agent.py` 调用 `/api/ai/task/start {"source":"plox_agent"}` 再次执行 `plox_ai.task_start()`，重置快照并覆盖 source。
- 修复：`server.py ai_task_start()` 检测到 `source=="plox_agent"` 且已存在同 goal 的 active 快照时，直接复用该快照（保留发起来源、任务 id、起始时间与首步步骤），不重复重置；新增单测 `test_agent_start_preserves_operate_source_and_task_id`。全量单测 **140 tests OK**（`/tmp/v458-unittest.log`）。
- 已同步修复后的 `server.py` 到 rootfs 并重新启动 squashfs 构建；下一次 ISO 将再次做完整 QEMU/OVMF 验证（断言 history source 依次为 `ai_chat`、`history`）。
- 环境备注：本轮容器初始缺少 QEMU/OVMF 与 apt 索引，archive.ubuntu.com 镜像 503；使用临时阿里云源（不改系统 sources.list）安装 `qemu-system-x86` 与 `ovmf` 6.2 后成功启动真机。
