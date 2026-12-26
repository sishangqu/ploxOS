# ploxOS v4.44 (Vega) 更新日志

## 新增：多工作桌面（4 个独立虚拟工作区）
- 新增 4 个工作桌面：`工作桌面 1` ～ `工作桌面 4`。每个工作桌面拥有独立的窗口集合与焦点记忆，切换时只显示当前工作桌面的窗口，其余窗口隐藏但保持运行状态。
- Web 窗口管理器（`shell/wm.js`）新增 `CURRENT_WS` / `WS_NAMES` / `wsWins()`，窗口创建时记录 `ws` 属性；`layout()`、`reportWM()`、`updateChrome()`、`renderWinMenu()`、自动铺屏 / 四分铺屏、最小化全部 / 关闭全部、AI 识别与灵动岛窗口判断均按当前工作桌面隔离。
- 音乐播放与灵动岛媒体状态跨工作桌面保持；切换工作桌面时自动退出旧桌面视频全屏，避免视频全屏遮罩残留。
- 切换工作桌面时显示顶部居中 HUD 提示（`工作桌面 N`，约 1.4 秒淡出），新进入桌面的窗口带 0.22 秒轻量入场动画（精简/关闭动画档位自动降级）。
- 同一应用已打开在其他工作桌面时，再次打开会自动切换到该工作桌面并聚焦已有窗口。

## 新增：任务栏左下角多工作桌面切换器
- 原生 GTK 任务栏 `nova-taskbar.py` 新增 `WorkspaceSwitcher` 自绘胶囊：
  - 左侧为叠放窗口图标，点击循环切换到下一个工作桌面；
  - 右侧 4 个编号按钮（1 / 2 / 3 / 4）可直接点选指定工作桌面；
  - 当前工作桌面使用蓝白渐变高亮，未选中为浅色圆角按钮；整条胶囊悬停提亮；
  - 固定 188×46 点击区，状态切换不挤动任务栏其他按钮。
- 后端 `server.py` 新增工作桌面共享状态：`GET /api/workspaces`、`POST /api/workspaces/switch`；当前工作桌面持久化到 `~/.config/ploxos/workspaces.json`。
- `/api/wm/state` 返回 `workspace` 信息，任务栏每 700ms 同步；切换命令通过 `/api/wm/cmd` 队列下发，Web 窗口管理器每 400ms 消费并切换，连续点击按最新状态收敛。
- 支持快捷键 `Alt+Shift+PageUp / PageDown` 切换工作桌面。

## 原生 X11 / Wine 窗口隔离
- `server.py` 新增原生窗口工作桌面映射 `_WS_NATIVE`：原生窗口首次出现时归属当前工作桌面；离开桌面的原生窗口通过 `XIconifyWindow`（ctypes 调用 libX11，无需 xdotool）最小化隐藏，回到所属桌面时用 `wmctrl -i -a` 恢复。
- 用户手动最小化的原生窗口不会被误恢复；`/api/wm/state` 只向任务栏返回当前工作桌面的原生窗口，任务栏分组与缩略预览不再串桌面。
- 已用 ploxOS 原生浏览器窗口验证：工作桌面 2 打开浏览器，切回工作桌面 1 后浏览器自动隐藏，再切回工作桌面 2 自动恢复。

## 版本与元数据
- 版本号统一提升为 v4.44 (Vega)：桌面源码、`/etc/issue`、`/etc/issue.net`、`/etc/os-release`、`/etc/motd`、ISO 引导配置、浏览器首页、安装器与 `update.json`。

## 构建与验证
- rootfs 同步 shell、server.py、nova-taskbar.py、浏览器与版本文件后重建 squashfs：2,486,870,016 bytes。
- ISO：`ploxOS-v4.44-amd64.iso`，2,675,595,264 bytes（约 2.5 GiB），BIOS isolinux + UEFI GRUB 双引导。
- QEMU 真机（1920×1080，VNC 实时画面）验证：4 个工作桌面切换、左下角切换器点选与循环、HUD、Web 窗口隔离、原生浏览器隔离与恢复均通过；串口日志无 Oops / panic。
- 说明：工作桌面属于 ploxOS 桌面层虚拟工作区；Openbox 原有 2 个桌面仍用于「主页 / 桌面」页面切换，互不冲突。
