# ploxOS v4.63（Zora）更新日志

日期：2027-01-02
主题：AI 任务计划预览与执行确认、运行中任务取消

## 新增

- **AI 任务计划预览（零副作用）**：新增只读 `POST /api/ai/plan {goal}`，优先按 PloxIR 确定性规则展开步骤，未命中时返回 3 步模型动态计划（不加载模型、不启动任务）；返回 `plan_id`、`goal`、`source`（`rule`/`model`）、`steps`、`steps_count`、`write_count`、`effects`、`risk`。规则计划示例：`1. 打开文本编辑器（只读）`、`2. 打开文件：/home/user/Desktop/自我介绍.txt（只读）`、`3. 写入文本内容（写入 · 中风险）`、`4. 写入并保存文件（写入 · 中风险）`，预计影响列出目标文件路径；计划预览不创建任务、不写历史、不改文件。
- **执行确认**：AI 提问窗口操作模式新增「先预览计划」开关（持久化到 `localStorage`）；开启后发送目标先展示「执行计划预览」卡片，含来源/步数/写入数徽标、逐步应用与目标路径、只读/写入风险标签（低/中/高）、预计影响与确认/取消按钮；点击「确认执行」以一次性 `plan_id` 调用 `/api/ai/operate`，任务 `source=plan` 进入隔离 AI 工作台执行，同一 `plan_id` 不可重复使用（不存在/已消费/过期均拒绝）；「取消计划」只清空本地待确认计划并追加说明，不产生任何任务、历史或文件副作用。
- **任务取消**：新增 `POST /api/ai/operate/cancel`；对运行中任务标记取消请求、终止代理进程组、将任务收敛为 `cancelled`、写入 `cancelled` 历史并推送 `ai_task_end`；主桌面任务卡、AI 提问窗口与 AI 工作台任务卡显示「取消任务 / 取消 AI 任务」，宿主桥接 `ploxAIEndTask` 优先调用取消接口并回退 `/api/ai/task/end`；未完成任务不会落盘文件。
- **能力接口**：`/api/ai/capabilities` 端点增至 **31 项**（新增 `/api/ai/plan`、`/api/ai/operate/cancel`），`agent.plan_preview` / `agent.task_cancel` 为 `true`。

## 改进

- 前端任务状态与历史来源新增 `plan -> 计划确认` 标签；`aiWatchOperate` 增加 `cancelled` 分支显示「操作任务已取消」。
- `ai_bridge.js` 语义选择器加入 `.ai-plan-row`，计划卡片步骤可被语义目标读取；计划步骤标签不再出现「只读 · 只读」重复。
- 计划卡片携带 `role=listitem`、`aria-label` 与 `#aiPlanConfirm` / `#aiPlanCancel` 无障碍标签，适配键盘与语义操作。

## 兼容与回归

- 保留 v4.62 文件管理器多标签页与批量重命名（查找替换 / 前缀后缀 / 连续编号、实时预览、冲突阻止、两阶段落盘）、v4.61 批量操作/剪贴板/拖拽/冲突保留两者、v4.60 搜索排序/属性/回收站、v4.59 此电脑多磁盘与桌面存储卡片轮播，以及主桌面 AI 窗口、任务历史、灵动岛与 `/home/user` 路径归一化。
- 全量 **169 项单元测试通过**（新增 `tests/test_v463_plan_confirm.py` 5 项）；QEMU/OVMF 真机 `verify_v463.py` **70/70 通过**，包含计划卡片预览/取消零副作用、确认后取消历史与不落盘、确认后完成生成 496 字节 `自我介绍.txt`、直接规则任务回归与文件管理器全套回归。
