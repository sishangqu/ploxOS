# ploxOS v4.23 (Iris) 更新日志

发布日期：2026-12-16

## 主题

灵动岛「眼睛」与全部重启保活任务栏。

## 改动

- **AI 模型就绪不再显示进度条**：AI 状态查询到 `ready=true`（模型 100% 加载完成）后，灵动岛立即隐藏加载进度条，不再短暂显示「100% 已就绪」进度条；只有模型真正处于加载中（`loading=true` 且未就绪）时才展示阶段与进度。
- **使用 AI 时圆点变一双小眼睛**：AI 面板打开（本地模型已就绪）或正在思考/回答时，灵动岛左侧圆点切换为一对带淡蓝光晕的小眼睛，带轻微眨眼动画；回答结束回到「正在使用」，关闭面板后恢复普通收缩圆点。无模型加载条。
- **修复全部重启后任务栏消失**：
  - `nova-session` 用常驻守护循环托管 `server.py` 与 `nova-shell.py`（退出 1 秒内自动拉起）。
  - `/usr/bin/ploxos-panic` 改为「软重启」：仅结束第三方应用、`nova-shell.py` 与 `server.py`，由守护循环原地拉起；**不杀 X/Openbox，不杀 `nova-taskbar.py`**，因此任务栏始终保留，重启约 1–3 秒完成。
  - 只有在守护未运行、桌面 12 秒内未恢复时，才回退到结束旧会话并重启 LightDM 的硬恢复路径（并清理陈旧 `/tmp/ploxos-gate`）。
  - `ploxos-guard` 的 `/panic` 与按钮现在调用 `/usr/bin/ploxos-panic`，与 Web 按钮行为一致。
- 外部任务栏按钮、Web 悬浮 ↻、Ctrl+Alt+R 均走同一软重启流程。

## 验证

- Playwright（宿主机 Chromium）模拟 `/api/ai/status`：
  - 模型 `ready=true` 打开 AI 面板 → 灵动岛 class 为 `island ai expanded using eyes appmode`，`.island-progress` 外层 `display:none`，显示「AI 助手 / 正在使用」。
  - 提问等待回答时 → `island ai expanded using eyes`，显示「思考中…」，无进度条。
  - 回答完成 → 回到 `appmode` 双眼状态；关闭面板 → `collapsed`。
  - 模拟 `loading=true, load_progress=37` → `island ai expanded loading`，进度条显示「加载模型权重 · 37%」；转为 `ready` 后自动隐藏进度条并切换双眼。
- QEMU 真机启动验证与截图见 `RELEASE-v4.23.md`。
