# ploxOS v4.39 (Vega) 测试报告

日期：2026-12-22

## 已完成
1. 窗口右上角按钮重组为 Windows 风格三键（最小化 / 最大化 / 关闭），三键紧邻成组；原来的分屏/铺屏快捷按钮全部收进最大化按钮内的「分屏与铺屏」面板。
2. 布局面板实测（最终 ISO）：鼠标悬停最大化按钮的箭头展开，面板含左半屏 / 右半屏 / 上半屏 / 下半屏 / 四分屏、自动铺屏、窗口置顶 / 窗口置底 / 最大化；原生 title 提示已移除，动作后面板不再重复弹出。
3. 分屏实测（最终 ISO）：从面板点击「左半屏」后窗口平滑吸附到左半屏，面板自动关闭。
4. Wine 兼容层面板：显示 Wine 11.10 (Staging)、默认前缀初始化状态、组件安装面板、前缀隔离 / 备份 / 重置与「初始化 / 修复当前前缀」入口。
5. 最终 ISO 实测 PuTTY（`/opt/nova-apps/wine-samples/putty-x64.exe`）：Wine 前缀初始化完成，PuTTY Configuration 窗口正常打开并渲染（见 `screenshots/v4.39/08-wine-desktop.png`）；此前一版 v4.39 测试 ISO 通过兼容层面板运行时也已验证会登记到应用中心并提示“已加入应用中心：PuTTY”。
6. 修复并验证 Wine 启动链路中的问题：
   - QEMU 6.2 TCG 下 `-cpu max` 的 SMEP/SMAP 模拟会导致 `wineboot` 内核 Oops，测试使用 `-cpu max,-smap,-smep` 规避，真机不受影响。
   - `_wine_prefix_init` 子进程占用 stdout 管道导致接口永久挂起：改为文件日志 + 独立进程组，超时按进程组清理；`compat_run` 在前缀未就绪时改为后台初始化并快速返回，不再阻塞界面。
   - 去除原生 title、动作后 420ms 抑制面板重开、面板状态即时刷新等源码补丁已进入最终 ISO。
7. `/etc/issue`、`/etc/issue.net`、`/etc/os-release`、`/etc/motd`、浏览器首页徽标统一为 v4.39 (Vega)。
8. 最终 ISO 真实 QEMU 启动验证：登录提示、控制台版本号、桌面与窗口管理正常，串口日志无内核 Oops。

## 已知说明
- **内存与 live overlay**：Wine 11 默认前缀实测约 1.2GB。live 模式的 root overlay 默认为内存的一半：
  - 2GB 内存：overlay 约 1.0GB，无法创建完整前缀；
  - 2.5GB 内存：overlay 约 1.2GB，首次前缀初始化仍会被写满（`No space left on device`）；
  - 测试中执行 `sudo mount -o remount,size=1800M /run/live/overlay` 后，前缀创建完成，PuTTY 正常启动；
  - 因此 live 模式使用 Wine 建议至少 4GB 内存（overlay 约 2GB），或使用安装模式 / 持久化磁盘。
- QEMU 6.2 TCG 测试参数：`-cpu max,-smap,-smep -m 2560 -smp 2`；这是宿主 4GB 内存下的折中配置，仅用于验证。
- 兼容层已处理：`.exe/.msi/.com/.bat/.cmd`、自动创建前缀、DLL 覆盖（`mscoree,mshtml=;winemenubuilder.exe=d`）、运行日志 `/tmp/nova-wine-run.log`、PE 32/64 位检测与 i386 缺失提示。

## 截图
- `01-boot-login.png`：真实 QEMU 启动到登录提示（v4.39）
- `02-desktop.png`：桌面加载完成
- `03-window-buttons.png`：文件窗口右上角三键组
- `04-layout-panel.png`：最大化按钮展开「分屏与铺屏」面板
- `05-left-half-split.png`：点击左半屏后的分屏效果
- `06-console.png`：tty1 控制台 v4.39 版本与登录提示
- `07-wine-start.png`：扩大 overlay 后从终端启动 PuTTY
- `08-wine-desktop.png`：PuTTY Configuration 在 ploxOS 桌面中打开