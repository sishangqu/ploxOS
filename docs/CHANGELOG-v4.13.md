# ploxOS v4.13 (Sentinel) 变更记录

## 本轮重点：系统保护与卡死恢复

- 新增 `ploxos-guard` 守护进程，由 systemd 常驻运行。
  - 每 2 秒请求一次 `127.0.0.1:8765/api/health`。
  - 连续约 16 秒无响应，自动重启 lightdm 图形会话；失败时退回终止 `nova-session`，让会话管理器重新拉起桌面。
  - 恢复动作有 75 秒冷却，避免和正在启动的桌面互相打架。
  - 恢复记录写入 `/var/log/ploxos-guard.log`，状态写入 `/run/ploxos-guard/status.json`。
- 新增内存保护：
  - 守护进程监控 `MemAvailable`；低于总内存 4%（且不少于 96MB）连续 3 次时，先停止 `llama-server` 并清理页缓存。
  - 本地 AI 进程设置 `oom_score_adj=700`，内存紧张时内核优先回收 AI，而不是桌面。
  - 本地 AI 默认 `RLIMIT_AS=1400MB`，可用 `PLOXOS_AI_MEM_MB` 覆盖，避免模型异常膨胀拖死整机。
- 新增 `ploxos-recover` 文本恢复工具：在 Ctrl+Alt+F2 的文本终端中运行，可重启桌面、停止 AI、释放内存、重启电脑。
- 设置 → 系统保护：显示桌面心跳、可用内存、AI 占用、最近恢复记录，并提供“立即体检 / 重启桌面 / 停止 AI 并释放内存”按钮。
- 新增安全模式启动项（`novaos_safe=1`）：禁用本地 AI、关闭合成动画、强制软件渲染，用于显卡/合成器导致卡死时进入系统。
- 启用 Ctrl+Alt+Backspace 重启 X 服务器（`DontZap=false`），并保留 Ctrl+Alt+F2 文本终端。
- 版本号升级为 v4.13，代号 Sentinel。

## 兼容性

- 原有 AVX2 / SSE2 自动选择不变。
- 守护进程只依赖 Python 标准库和 systemd，无新增 Python 包。
- 内存阈值针对 2GB Live 环境保守设置；16GB 机器上通常不会触发。
