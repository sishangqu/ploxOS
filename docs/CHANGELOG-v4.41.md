# ploxOS v4.41 (Vega) 更新日志

## 修复：底部任务栏窗口图标全部相同
- 窗口状态新增 `app_id` 字段（`shell/wm.js` `reportWM()` 上报，`server.py` `wm_report()` 保留），原生任务栏据此精确识别窗口所属应用。
- `nova-taskbar.py` 新增多应用原生 cairo 图标与配色：`assistant / spark / vault / transfer / calc / image / doc / sheet / pdf / mail / disk / music / video / info / printer`，并补齐 `ICONS / COLORS`。
- 新增 `classify_window()`：优先 `app_id`，旧状态回退中文 `name`、`icon`、`cls`；原生 X11/Wine 窗口仍按 `wine / browser / files` 映射，未知类型才回退紫色应用中心图标。

## 修复：固定栏应用重复显示
- 固定栏 6 个应用（应用中心、应用市场、文件、终端、浏览器、设置）打开窗口后只更新左侧固定按钮状态，不再在分隔线右侧生成重复图标。
- 固定按钮新增 `.pin-running`（运行中浅色底）与 `.pin-focused`（当前窗口聚焦高亮 + 底部蓝线）样式，tooltip 显示「运行中 / 当前窗口 / N 个窗口」。
- 分隔线仅在存在非固定应用窗口时显示；非固定应用（如演示文稿、保密箱、表格）继续在右侧显示各自专属图标并按 `app_id/name/id` 分组。

## 版本
- 统一提升为 v4.41 (Vega)：桌面壳、浏览器、安装器、兼容层脚本、`update.json`、rootfs `/etc/issue` `/etc/issue.net` `/etc/os-release` `/etc/motd` 与 ISO 引导配置同步更新。

## 构建与验证
- rootfs 同步全部改动并清理缓存后重建 squashfs：2,486,861,824 bytes；ISO：2,675,587,072 bytes（约 2.5 GiB）。
- QEMU 真机（1920×1080）验证：固定应用文件/应用市场窗口只在左侧固定图标高亮不重复；非固定应用演示文稿在分隔线右侧显示独立蓝色文档图标；串口日志无 Oops / traceback。
- 源码 / 文档 / 截图见发布包与 `ploxOS-backup/v4.41/`。