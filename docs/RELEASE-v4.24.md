# ploxOS v4.24 (Zephyr) 发布说明

主题：**更快冷启动、正确的开机显示顺序、更丝滑的桌面**

## 主要变化
1. GRUB/ISOLINUX 默认等待 5s → 1s，精简 7 个非必要开机服务，内核参数静默启动。
2. `nova-session` 去掉 7 秒固定 sleep 与关键路径冗余探测/sudo 调用，端口就绪立即启动桌面壳，输入法延后 5 秒启动。
3. 开机显示顺序：壁纸/桌面内容 → 顶栏与灵动岛 → 底部任务栏滑入。任务栏等待前端双 rAF 真实首帧信号；15 秒 `load-finished` 长兜底替代原 80ms 兜底，修复低配/TCG 下任务栏提前出现。
4. `xsetroot` 移到 `xrandr` 之后，消除启动早期顶部黑带；窗口/WebView 同色背景。
5. 服务端首屏缓存预热（gzip 级别 1）；前端首帧优先渲染，外部应用/统计/天气移入首帧后空闲帧。
6. 流畅度专项：性能统计按阈值/120 秒节流（消除 8 秒一次整页重绘尖峰）、去掉大半径阴影、时钟/登录页/任务栏去重、开启平滑滚动、`contain` 与合成层优化；桌面切换改用 `xprop -spy` 实时同步。

## 真机实测（QEMU q35 / 2 核 TCG / VNC，非无头）
- 启动基线 v4.23：约 128 秒先出现任务栏+空白桌面，完整桌面约 214~224 秒。
- v4.24：QEMU 启动 154.6 秒真实首帧，155.4 秒任务栏滑入；VNC 采样 155.96 秒桌面（无任务栏）、158.69 秒任务栏，顺序正确；完整桌面较 v4.23 提前约 60~70 秒（约 30%）。
- 空闲 CPU：WebKitWebProcess 由 36%~55%（每 8 秒 98% 尖峰）降至 0%~6%；访客空闲率 83.7%~87.9%。
- 启动里程碑：`/tmp/ploxos-boot.log`（`t0_epoch_ms`、`server_ready_ms`、`shell_launch_ms`、`first_paint_epoch_ms`、`taskbar_reveal_epoch_ms`）。

## 截图
- `v4.24-00-first-desktop-no-taskbar.png`：首帧阶段完整桌面（任务栏尚未出现）
- `v4.24-01-final-desktop.png`：任务栏滑入后的最终桌面
- `v4.24-02-desktop-switch.png`：`xprop -spy` 实时切换第二桌面
