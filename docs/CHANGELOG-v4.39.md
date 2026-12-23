# ploxOS v4.39 (Vega) 更新日志

## 窗口管理（Windows 风格三键）
- 每个应用窗口右上角统一为「最小化 / 最大化 / 关闭」紧邻三键组，去掉原来的 10 键胶囊。
- 最大化按钮内嵌下拉箭头：鼠标悬停 130ms 展开「分屏与铺屏」布局面板，移出 180ms 自动收起；点击箭头也可展开/收起。
- 布局面板：左半屏、右半屏、上半屏、下半屏、四分屏、自动铺屏，底部置顶/置底/最大化还原。
- 动作执行后 420ms 内抑制面板因鼠标仍停在按钮上而重新弹出；移除原生 tooltip，避免遮挡面板；面板外点击或 Esc 关闭。

## Wine 兼容层
- `nova-compat win` 重写：支持 `.exe/.msi/.com/.bat/.cmd`，自动创建前缀、设置 DLL 覆盖（`mscoree,mshtml=;winemenubuilder.exe=d`）、记录运行日志到 `/tmp/nova-wine-run.log`，修复 AppImage 参数自引用。
- 后端：新增前缀初始化 API、前缀就绪检测、运行前自动登记到应用中心、PE 位数检测与 i386 库提示。
- 修复前缀初始化卡死：`wineboot` 改为文件日志 + 独立进程组，超时按进程组清理，不再因 wineserver 子进程占用管道导致请求永久挂起；首次运行改为后台初始化，不阻塞界面。
- 兼容层面板：显示默认前缀初始化状态并即时刷新，新增「初始化 / 修复当前前缀」按钮、Wine 组件安装面板、前缀隔离/备份/重置。

## 版本与文案修正
- `/etc/issue`、`/etc/issue.net`、`/etc/os-release`、`/etc/motd`、浏览器首页徽标、启动脚本全部统一为 v4.39 (Vega)，修正控制台登录仍显示 v4.31 (Nexus) 的问题。

## 构建
- squashfs：2,542,944,256 bytes（zstd -Xcompression-level 12，1M block）。
- ISO：ploxOS-v4.39-amd64.iso，2.6 GB。
- SHA256：见 `ploxOS-v4.39.sha256`。测试用 Windows 包位于 ISO 内 `/opt/nova-apps/wine-samples/`（PuTTY x64、7-Zip x64/x86 安装器）。
- 注意：Wine 11 默认前缀约 1.2GB，live 模式建议 4GB 及以上内存（overlay 约为内存一半）；2.5GB 内存下需先执行 `sudo mount -o remount,size=1800M /run/live/overlay`。
