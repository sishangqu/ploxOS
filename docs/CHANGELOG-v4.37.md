# ploxOS v4.37 (Lumen)

基于 v4.36 (Aurora)，重做开机视觉、扩充应用市场，并加入休眠/睡眠与热启动能力。

## 全新极光开机动画（Plymouth + X11 双主题）
- 重做 Plymouth 主题 `ploxOS Lumen Boot`：1920×1080 深蓝极光星尘背景、渐变 ploxOS Logo（“轻量·安全·流畅 · LUMEN EDITION”）、24 帧彗星光环 spinner、流光圆角进度条、漂移的三色极光光晕，接入 Plymouth 启动进度回调平滑推进。
- 重写 X11 全屏覆盖动画 `nova-boot-splash.py`（GTK3 + Cairo + Pango）：缩放缓存的背景、漂移渐变极光、72 颗闪烁星点、Logo 淡入上移、实时 Cairo 彗星光环、流光进度条、随启动阶段/进度变化的状态文字。
- 启动动画读取 `/tmp/ploxos-boot.log` 中的 `server_ready_ms` 与 `shell_launch_ms`，显示“正在启动桌面服务 / 正在准备桌面”等阶段；检测 `/tmp/ploxos-hotstart` 时切换为“正在热启动 ploxOS · Warm start”。
- 保持与系统/后端/桌面并行加载，不阻塞启动；默认跳过串口主题，Plymouth 图形主题正常全屏。
- 清理旧版 `spin_*.png` 静态帧，仅保留新主题素材（33 个文件）；initrd 与 rootfs 主题同步重建。

## 应用市场扩充（33 → 86 款，新增「教育」分类）
- Debian 12 (bookworm) 可用软件目录从 33 款扩充至 **86 款**，全部包名通过 Debian bookworm main Packages 索引校验。
- 新增「教育」分类；各分类数量：办公 10、网络 10、图形 14、影音 12、开发 14、系统 12、游戏 8、教育 6。
- 新增软件示例：Chromium、Telegram Desktop、KeePassXC、qBittorrent、Wireshark；LibreOffice Draw/Math、Evolution、Gnumeric、TeXstudio；Blender、Darktable、RawTherapee、Shotwell、DigiKam、Gwenview、KolourPaint、Xournal++、FreeCAD；Kdenlive、HandBrake、Cheese、Pavucontrol、Strawberry、SMPlayer、Celluloid；Neovim、Emacs、Bluefish、Code::Blocks、Tilix、Gitg、HTTPie、Node.js、KiCad；Timeshift、GNOME System Monitor、Baobab、ncdu、iotop、Neofetch、Xfce4 Terminal；GNOME Chess/Mahjongg/Nibbles、Quadrapassel、Swell Foop；Stellarium、KStars、GCompris、Tux Paint、TuxMath、TuxType。

## 休眠 / 睡眠与热启动
- 后端新增 `GET /api/power/capabilities`（加入开放 GET 白名单）：读取 `/sys/power/state` 与 `/proc/swaps`，检测 ACPI 挂起（mem/freeze）、真实磁盘交换区容量（≥ 内存 60% 才判定休眠可用）与热启动支持。
- `POST /api/power` 扩展支持 `suspend` / `sleep` / `hibernate` / `hotstart`：
  - **磁盘休眠**：有足够磁盘 swap 且内核支持 `disk` 时，调用 `/usr/bin/ploxos-power-sleep disk`（优先 `systemctl hibernate`，失败回退 `/sys/power/state`）。
  - **内存挂起**：支持 `mem/freeze` 时调用 `/usr/bin/ploxos-power-sleep mem`（优先 `systemctl suspend`，失败回退 `/sys/power/state`）。
  - **软件深度休眠**：Live 环境无磁盘交换且 ACPI 挂起不可用时自动降级——前端先锁屏再熄灭屏幕（`screenOff`），点击/按键唤醒回到锁屏/访客页，不直接暴露桌面。
  - **热启动**：`/usr/bin/ploxos-hotstart` 只重启桌面壳 `nova-shell.py`、任务栏 `nova-taskbar.py` 与后端 `server.py`（由 `nova-session` 的守护循环自动拉起），保留内核、X 会话、Openbox、已打开的浏览器/应用窗口及本地 AI 进程；期间显示 Lumen 热启动动画，待桌面恢复后自动关闭。
  - 锁定逻辑：休眠前尽量锁定会话并锁定保密箱；提供 `/usr/bin/ploxos-power-sleep` 与 `/usr/bin/ploxos-hotstart` 两个辅助脚本。
- 控制中心电源区改为 5 按钮布局：重启 / 休眠 / 热启动 / 锁定 / 关机（关机为宽按钮），适配鸿蒙风格控制中心网格。
- 设置 → 系统新增「休眠」「热启动」项，并动态显示当前设备的休眠能力（ACPI 挂起 / 磁盘休眠 / 自动降级说明）。
- 修复启动画面字体：英文使用 Quicksand、中文使用 Noto Sans CJK SC 并通过 Pango 字重设置粗体，避免字体族名带字重导致不生效。

## 版本与构建
- 版本统一更新为 **v4.37 (Lumen)**：`server.py`、`plox_extras.py`、浏览器、桌面壳、`update.json`、ISO 菜单（ISOLINUX/GRUB 及 `efi.img` 内 GRUB 配置）、rootfs `/etc/os-release`、initrd Plymouth 主题。
- 清理 rootfs apt lists / 缓存；恢复清华 TUNA Debian 源；重新压缩生成 v4.37 squashfs、initrd 与 ISO。


## 最终构建记录
- squashfs 采用 zstd level 12（2.4G），修复 live-boot 挂载点目录保留。
- ISO 最终 SHA256：0295b8518346f81ab4fc26e0d6e9f673a5c4127762373c540f62259aba6c9672。
- QEMU BIOS/VNC 真实启动至桌面，已实拍 Plymouth/X11 启动动画、Lumen 桌面与控制中心 5 电源按钮。
