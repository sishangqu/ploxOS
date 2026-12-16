# ploxOS v4.23 (Iris) 发布说明

## 一句话

模型已经加载好时灵动岛不再显示进度条；用 AI 助手时灵动岛里的小圆点变成一双会眨的小眼睛；「重启所有应用」不再弄丢任务栏。

## 主要变化

1. **灵动岛 AI 状态**：模型未加载时仍显示阶段与进度条；模型 100% 就绪后进度条立刻消失。打开 AI 面板或提问思考中显示双眼动画（无进度条），回答完成回到「正在使用」，关闭面板后灵动岛收缩。
2. **全部重启保活任务栏**：`nova-session` 常驻守护 `server.py` / `nova-shell.py`；`ploxos-panic` 软重启只重启应用与 Web 壳，原生 GTK 任务栏、Openbox 与 X 不重启，1–3 秒恢复；12 秒未恢复才回退 LightDM 硬重启。
3. 版本升至 v4.23 · Iris。

## 安装与运行

- ISO：`ploxOS-v4.23-amd64.iso`
- Live 默认用户：`nova` / `nova`

## 文件校验

见同目录 `ploxOS-v4.23-SHA256.txt`。

## 真实 QEMU 验证

- `v4.23-00-desktop.png`：QEMU 真实启动进入 v4.23 桌面（任务栏完整）
- `v4.23-01-after-restart.png`：执行「重启所有应用」后桌面恢复、任务栏 PID 未变（软重启成功日志）
- `v4.23-02-ai-eyes.png`：AI 已就绪时灵动岛双眼与无进度条（Playwright 真实前端，模拟 ready 状态）
- `v4.23-03-ai-thinking.png`：AI 思考中双眼状态（Playwright 真实前端）
