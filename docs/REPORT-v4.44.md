# ploxOS v4.44 (Vega) 测试报告

日期：2026-12-24

## 本次功能：多工作桌面切换（任务栏左下角按钮）
1. **4 个工作桌面**
   - 工作桌面 1～4 各自拥有独立窗口集合；切换后非当前桌面的 Web 窗口通过 `.ws-hidden { display:none }` 完全隐藏，iframe 保持存活，不会重新加载或丢失状态。
   - 切换时重新计算当前桌面焦点窗口（按 z 序选择顶层未最小化窗口），隐藏桌面窗口移除 focused 样式，返回桌面窗口带轻量入场动画。
   - 音乐与灵动岛媒体状态跨桌面保留；切换前若旧桌面存在视频全屏窗口会自动退出全屏，避免 `video-fs-active` 残留。
   - 窗口管理菜单、窗口数量徽标、自动铺屏、四分铺屏、最小化全部、关闭全部、AI 助手识别、灵动岛窗口状态均按当前桌面隔离。
2. **任务栏左下角 WorkspaceSwitcher**
   - 胶囊外形（188×46）：左侧叠放窗口图标 + 右侧 4 个编号按钮；当前桌面使用蓝白渐变高亮。
   - 鼠标左键点击编号直接切换；点击左侧图标循环切换；任务栏使用 `post()` 异步请求，绝不阻塞 GTK 主循环。
   - 切换时顶部居中 HUD 显示“工作桌面 N”，约 1.4 秒后淡出。
3. **后端共享状态与同步**
   - `GET /api/workspaces` 返回 `current/total/names/ver`；`POST /api/workspaces/switch` 支持 `to` 或 `delta`，持久化到 `~/.config/ploxos/workspaces.json`。
   - `workspace_switch` 通过 `WM_CMD_QUEUE` 下发 `cmd: workspace, ws: N`；`shell/wm.js` 命令轮询间隔从 1200ms 调整为 400ms，切换指令在 0.4s 内送达。
4. **原生 X11 / Wine 窗口隔离**
   - `_WS_NATIVE` 记录原生窗口 wid → 工作桌面；`_ws_native_apply(old, new)` 在切换时用 ctypes `libX11.so.6` 的 `XIconifyWindow` 最小化离开桌面的原生窗口，并用 `wmctrl -i -a` 恢复目标桌面被切换隐藏的窗口。
   - 记录 `_WS_SWITCH_HIDDEN`，只恢复“由工作桌面切换隐藏”的窗口，不干扰用户自己最小化的窗口。
   - `/api/wm/state` 对原生窗口按当前工作桌面过滤；任务栏分组、悬停预览不再显示其他桌面的原生窗口。
5. **版本统一为 v4.44 (Vega)**：源码、rootfs `/etc/issue` `/etc/issue.net` `/etc/os-release` `/etc/motd`、ISO 引导配置、浏览器首页、安装器、`update.json`。

## 真机验证（QEMU，非无头渲染）
- 启动参数：`qemu-system-x86_64 -machine q35 -accel tcg,thread=multi -cpu max,-smap,-smep -m 2048 -smp 2 -cdrom NovaOS/v2/ploxOS-v4.44-amd64.iso -boot d -vga none -device virtio-vga,xres=1920,yres=1080 -device qemu-xhci -device usb-tablet -vnc 127.0.0.1:4 -nic user,model=e1000 -serial file:ploxOS/.v444-run/serial.log -monitor unix:ploxOS/.v444-run/mon.sock,server,nowait`。
- `01-desktop-v4.44.png`：正常进入 1920×1080 桌面；底部任务栏左下角显示 WorkspaceSwitcher（工作桌面图标 + 1 2 3 4），当前 1 蓝白高亮。
- `02-workspace1-hud-v4.44.png`：工作桌面 1 上打开终端与文件（左右分屏）；从工作桌面 2 切回后 HUD 显示“工作桌面 1”，1 号高亮，终端/文件窗口恢复；原生浏览器已被隔离隐藏，不覆盖 Web 窗口。
- `03-workspace2-browser-v4.44.png`：点击左下角 2 号按钮进入工作桌面 2，Web 窗口隐藏，点击浏览器启动 ploxOS 原生浏览器窗口（首页显示 v4.44），2 号高亮。
- `04-workspace3-cycle-v4.44.png`：点击左侧工作桌面图标循环切换到工作桌面 3；HUD 显示“工作桌面 3”，3 号高亮，原生浏览器自动隐藏。
- `05-workspace2-restored-v4.44.png`：重新点选工作桌面 2，原生浏览器窗口自动恢复，Web 终端/文件窗口不再出现。
- 直接点选 4 号按钮验证工作桌面 4 可独立切换；串口日志无内核 Oops / panic / traceback。
- 说明：切换瞬间（约 0.5–1s）原生窗口由最小化恢复存在正常重绘过程；稳定后窗口布局与高亮一致。

## 代码级验证
- `node --check shell/app.js shell/wm.js` 通过。
- `python3 -m py_compile server.py plox_extras.py nova-taskbar.py` 通过。
- 已确认 rootfs 与 `desktop-v2` 源文件一致，shell `.gz` 已重新生成。

## 构建产物
- squashfs：`NovaOS/v2/filesystem-v4.44.squashfs`，2,486,870,016 bytes，mksquashfs zstd level 12 / 1M block / 2 线程。
- ISO：`NovaOS/v2/ploxOS-v4.44-amd64.iso`，2,675,595,264 bytes，卷标 `PLOXOS_4.44`，BIOS isolinux + UEFI GRUB 双引导。
- 备份目录：`/home/user/Doubao/ploxOS-backup/v4.44/`。
