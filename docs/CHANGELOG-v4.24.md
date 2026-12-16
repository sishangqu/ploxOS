# ploxOS v4.24 · Zephyr

日期：2026-12-16

主题：**更快冷启动、正确的开机显示顺序、更丝滑的桌面**

## 冷启动加速
- **GRUB / ISOLINUX 等待时间**：GRUB 5 秒 → 1 秒，ISOLINUX 5 秒 → 1 秒；所有启动项增加 `quiet loglevel=3 systemd.show_status=0 fsck.mode=skip`，减少启动输出与无用检查。
- **精简开机服务**：禁用 ModemManager、smartmontools/smartd、cron、e2scrub_reap、旧 networking、wpa_supplicant、live-tools 的开机自启；只保留 NetworkManager、udisks2 等必需服务。
- **会话启动去固定等待**：`nova-session` 移除 `sleep 2 / sleep 1 / sleep 3 / sleep 5`；后端启动用单进程 50ms 端口探测，就绪后立即拉起 Web 桌面壳，任务栏/贴靠/手势并行启动；输入法延后 5 秒，避免与首帧渲染抢 CPU。
- **去掉关键路径冗余调用**：删除第二次端口探测循环、`curl` 首页探测、启动时多余的 `sudo chown $HOME` 与 `sudo rm -rf`；selftest 专用 `chmod /dev/ttyS0` 移入 selftest 分支。
- **服务端首屏预热**：`server.py` 启动后后台预热认证能力、应用列表与静态资源 gzip 缓存（gzip 级别 6 → 1，首次压缩更快）。
- **前端首帧优先**：脚本启动先同步渲染主页 + 时钟，再用双 `requestAnimationFrame` 汇报真实首帧；外部应用扫描、性能统计、天气等非关键请求全部推迟到首帧之后（1.6 秒空闲帧）。

## 开机桌面显示顺序
- **固定顺序**：壁纸/桌面内容 → 顶栏与灵动岛淡入 → 底部任务栏最后滑入（6 步 × 16ms）。
- **真实首帧门禁**：`nova-shell.py` 在加载 GTK/WebKit 前写入存活标记 `/tmp/ploxos-shell-alive`；任务栏等待前端双 rAF 后写入的 `/tmp/ploxos-shell-ready`。`load-finished` 兜底从 80ms 放宽到 15 秒，修复 TCG/低配机器上兜底比真实首帧早 8~10 秒放行任务栏的问题；仅当桌面壳 8 秒内未存活或总等待超过 75 秒时才兜底显示。
- **消除启动黑带**：`xsetroot` 与 Web 首帧背景色 `#e9eff9` 移到 `xrandr` 切换分辨率之后执行，避免分辨率切换后顶部残留黑带；GTK 窗口与 WebView 同步设置同色背景，无白屏/灰屏闪烁。
- **桌面切换零等待**：`nova-shell.py` 使用 `xprop -root -spy _NET_CURRENT_DESKTOP` 监听桌面切换并即时通知前端；轮询降为 15 秒兜底。

## 流畅度优化
- **修复周期性卡顿根源**：软件渲染（`WEBKIT_DISABLE_COMPOSITING_MODE=1`）下，每 8 秒刷新性能统计会触发整页重绘，TCG 实测 WebKit 进程每 8 秒冲满 100% CPU 持续约 3 秒。现改为：
  - 统计轮询 8 秒 → 15 秒，CPU 变化 ≥8%、内存 ≥2%、磁盘 ≥1% 才更新对应卡片，完整刷新最长 120 秒一次；
  - 顶栏网络/主机/IP、电池与网络状态只在变化时写 DOM；开机统计刷新推迟到 1.7 秒空闲帧；
  - 去掉首页大卡片、顶栏胶囊、应用图标与右键菜单的大半径阴影，改用半透明描边区分层次，显著降低每次重绘成本。
- **减少无效重绘**：时钟按分钟去重、登录页隐藏时停止每秒重写、任务栏时钟去重；虚拟桌面轮询 8 秒 → 15 秒由 xprop 实时监听替代；任务栏就绪检测 35ms → 150ms。
- **动效与合成层**：开启 WebKit 平滑滚动；默认「精简」动画下取消卡片悬停位移；面板/控制中心使用独立合成层，卡片增加 `contain: layout style paint`；开机入场动画只改 `transform / opacity`，结束帧与常态一致。

## 实测（QEMU q35 / 2 核 TCG，无 KVM，VNC 非无头）
- 基线 v4.23：启动后约 128 秒出现「任务栏 + 空白桌面」，完整桌面约 214~224 秒（串口里程碑 `NOVA-HTTP 102.29s`、`NOVA-SHELL 111.76s`）。
- v4.24 最终版（QEMU 启动 → 会话起点 87.7 秒）：
  - `server_ready` 96.5 秒（比 v4.23 的 `NOVA-HTTP` 102.29 秒早约 5.8 秒）
  - `shell_launch` 99.4 秒（比 v4.23 的 `NOVA-SHELL` 111.76 秒早约 12.4 秒）
  - JS 真实首帧 `first_paint` 154.6 秒，任务栏 `taskbar_reveal` 155.4 秒
  - VNC 采样：155.96 秒检测到完整桌面（无任务栏），158.69 秒检测到任务栏 → **显示顺序正确**
  - 完整桌面比 v4.23 提前约 60~70 秒（约快 28%~31%）
- 空闲流畅度（同一 TCG 环境，`top` 6×2 秒采样）：修复前 WebKitWebProcess 空闲 36%~55%，每 8 秒出现一次 98%~100% CPU 尖峰；修复后 WebKitWebProcess 0%~6%，访客整体空闲率 83.7%~87.9%。
- 桌面切换：`wmctrl -s 1` 后 2 秒内前端切到第二桌面（`xprop -spy` 生效），任务栏保持置顶。
- 截图证据：`v4.24-00-first-desktop-no-taskbar.png`、`v4.24-01-final-desktop.png`、`v4.24-02-desktop-switch.png`。
