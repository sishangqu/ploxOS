# ploxOS v4.31 修复报告

## 版本与产物
- ISO: `NovaOS/v2/ploxOS-v4.31-amd64.iso` (3,149,914,112 bytes)
- SHA256: `abfbccd93bd9ab345590abc580e3144f98444ab4fc4fed2e8904966c37b384fc`
- ZIP: `ploxOS-backup/v4.31/ploxOS-v4.31-amd64.zip`
- ZIP SHA256: `e34aabea1a8e5e27a628334796de298adcd749dd57737ac59bd3a78b09f50061`

## 修复内容
1. Wine 兼容层融合
   - Wine 应用自动登记为 ploxOS 应用（生成 wrapper + .desktop，标记 `X-PloxOS-Wine=true`），应用中心与任务栏使用 Wine 图标。
   - 支持扫描、登记、移除 Wine 应用；应用中心与任务栏正确显示 Wine 应用。
   - 原生 X11/Wine 窗口纳入窗口管理（聚焦/最小化/关闭），支持 `x11:<wid>` 窗口与自动铺屏。
2. 窗口分屏与吸附
   - 重写 layoutRegion：左右/上下组合不再二次减半、不越界，支持单窗口显式分屏和剩余半区自动排布。
   - 最小化窗口不参与自动铺屏；加入布局锁与拖拽/快捷键防抖。
   - 原生拖拽吸附按指针位移判定，贴合工作区。
3. 鸿蒙风格控制中心
   - 新布局：WLAN、蓝牙、深色模式、锁屏、媒体卡、亮度/音量、磁盘与设备、文件管理、电源按钮。
   - 点击展开/12s 自动收回；鼠标悬停展开、移出收回。
   - 修复 WebKitGTK 下 fixed 定位偏移；通过 nova-shell.py 定时读取 X11 全局指针并调用 `window.ploxHoverAt`，解决 VNC/无焦点下 WebKit 不派发鼠标移动事件的问题。

## 真机验证（QEMU TCG，真实启动 ISO，VNC 截图）
- 启动到桌面：通过（`v4.31-03-desktop.png`）。
- 鼠标悬停控制中心按钮：控制中心展开（`v4.31-00-control-center-hover.png`）。
- 鼠标移出后：控制中心自动收回（`v4.31-01-desktop-after-leave.png`）。
- 点击控制中心按钮：展开完整面板（`v4.31-02-control-center-click.png`）。
- Wine 登记 API 实测：登记系统自带 notepad.exe 到 default 前缀返回
  `{"ok":true,"app":{"id":"nova-wine-notepad-08e651","name":"Notepad","wine":true,...}}`，
  `/api/apps` 返回结果已包含该 Wine 应用。
- 分屏组合逻辑已通过 Node 单元测试；原生窗口融合接口与自动铺屏在源码中完成，未在最终镜像逐项截屏验证。

## 备份
- `/home/user/Doubao/ploxOS-backup/v4.31/`：ISO、ZIP、SHA256、LATEST.txt、截图与文档。
- `/home/user/Doubao/ploxOS-backup/LATEST.txt` 已更新为 v4.31。
