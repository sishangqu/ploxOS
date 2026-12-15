# ploxOS v4.13 (Sentinel) 发布说明

## 镜像

- 文件：`ploxOS-v4.13-amd64.iso`
- 启动：UEFI / BIOS 双启动；Live 用户 `nova`，密码 `nova`
- 大小：2,021,296,128 字节
- SHA256：`9db3624afa0fd03233a57206aabd02c8743bb0e40462c86e3249eb29cce663fa`

## 系统保护

- `ploxos-guard` 常驻守护：桌面心跳超时自动重启图形会话。
- 内存保护：优先停止本地 AI、清理缓存，避免整机卡死。
- 本地 AI 默认内存上限 1400MB，OOM 优先级调高。
- 设置 → 系统保护：状态查看与一键恢复。
- 文本恢复工具：`ploxos-recover`（Ctrl+Alt+F2 后运行）。
- 安全模式启动项：`novaos_safe=1`，禁用 AI 与合成动画。

## 验证记录（2026-12-13）

- QEMU/OVMF 2GB 内存、`qemu64` 双核成功进入 Live 桌面。
- `ploxos-guard.service` 为 active (running)，`/api/health` 返回 ok。
- 手动杀掉 `server.py` 后，守护在约 16 秒内记录 `restart-desktop` 并重启 LightDM，桌面自动恢复。
- 设置页“系统保护”读取 `/run/ploxos-guard/status.json` 正常；`ploxos-recover --status` 可读。
- AI 运行时在 1400MB 限制下成功加载，RSS 约 536MB。

## 使用建议

- 桌面卡住时先按 Ctrl+Alt+F2，登录后运行 `ploxos-recover`，选择“重启桌面”。
- 如果反复卡死，重启并在 GRUB 选择“安全模式”，确认是否为显卡/合成器问题。
- 如果 AI 导致内存紧张，可在设置 → 系统保护中点“停止 AI 并释放内存”。

## 已知限制

- 守护进程无法在内核完全硬锁死时工作；这种情况需要重启。
- 恢复桌面会关闭未保存的窗口。
- 0.5B 模型只适合轻量问答，复杂推理能力有限。
