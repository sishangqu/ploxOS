# ploxOS v4.47 (Vega) 更新日志

## 桌面与壁纸（设置 → 桌面与壁纸）
- 新增「桌面与壁纸」设置页（设置首页「显示与声音」分组与「显示和亮度」页均可进入），顶部实时预览当前壁纸/色系。
- 支持上传自定义背景图：JPG / PNG / WebP，前端自动压缩到最大 1920×1080 的 JPEG（质量 0.88）并以内联 data URL 提交；后端校验格式 magic bytes、32B~12MB 上限，保存到 `~/.config/ploxos/wallpaper.<ext>`（0600）并记录名称/类型/时间戳。
- 设置页提供「更换壁纸 / 恢复默认背景」按钮；恢复默认会删除本机壁纸文件与元数据，回到当前色系的渐变背景。
- 新增「壁纸压暗」滑杆（0~55%，实时生效并持久化到 localStorage），在亮色/深色图片上都能保证桌面卡片与文字可读。
- 新增 8 种色系：极光蓝（默认）、海盐青、森野绿、樱花粉、暮光紫、琥珀暖阳、玫瑰金、曜石灰；色系同时作用于桌面/锁屏背景渐变、强调色、按钮与高亮，可与深色模式自由组合。
- 使用自定义壁纸时隐藏背景光斑（`.blob`）并把桌面问候语与「最近使用」标题改为白色带阴影，保证深色壁纸上清晰可读。
- 桌面壳（`nova-shell.py`）接入 `WebKitWebView::run-file-chooser`，为 `<input type=file>` 提供原生 GTK 文件选择器（默认打开 `~/Pictures`，带图片过滤器），上传壁纸在真机可正常选图。
- 后端新增 `GET /api/extras/wallpaper`、`GET /api/extras/wallpaper/image`、`POST /api/extras/wallpaper`（`action=set|clear`）。

## 任务栏：应用重启按钮回归
- 右下角托盘在天气与时间之间恢复红色「↻ 应用」按钮，点击调用 `panic_all()`（优先 `/usr/bin/ploxos-panic`，失败回退 `POST /api/panic`）一键重启全部应用；悬停提示「重启所有应用」。

## 系统通知聚合
- 前端所有 `islandNotify()` 通知（包括嵌入应用 iframe 内的 toast，如安装完成、Wine 操作、互传结果等）都会额外写入系统通知中心；主窗口仍正常显示灵动岛通知。
- 自动按内容推断来源应用（应用中心、Wine 兼容层、文件互传、保密箱、网络、桌面与壁纸、账户与安全、AI 助手、文件管理、声音与显示、电源、系统通知）；1.1 秒内同来源同内容去重；遵循「允许通知」开关。
- 后端 `notifications.json`（`~/.config/ploxos`）最多保留 80 条，字段含 `id/title/app/sub/tone/ts/read/ver`，`tone` 仅 `info|ok|warn`；后端 1.2 秒内同 app+同内容再次去重。
- 后端新增 `GET /api/extras/notifications?limit=N` 与 `POST /api/extras/notifications`（`action=add|read|clear|delete`）。
- 设置 →「通知和状态栏」新增「系统通知」区块：显示通知总数与未读数，提供「清空」按钮。

## 右下角时钟 + 通知面板
- 任务栏右下角时间/日期改为可点击按钮（悬停浅蓝圆角底），点击在任务栏上方右侧弹出 396×588 时钟 + 通知面板（圆角窗口，无合成器环境用窗口形状裁出圆角，避免黑角）。
- 面板内容：大号 `HH:MM` + 秒、完整日期与星期、天气（扬州）；「通知」标题、条数、「全部清除」按钮；滚动通知列表（来源圆点按 tone 着色、来源名、时间、正文）；空状态（🔔 暂无系统通知 + 引导文案）；底部说明。
- 面板打开时每秒刷新秒数；支持右上角 × 与 Esc 关闭；点击任务栏时间再次收起。
- 任务栏每 2 秒后台轮询通知（线程 + `GLib.idle_add`，不阻塞 GTK 主循环）；有未读时时间前显示红色圆点 `●`；打开面板即标记全部已读并清红点；「全部清除」调用后端 clear 并刷新为空状态。

## 顶栏精简
- 移除顶栏网络连接胶囊（`#tbNet`「连接中/已连接」文字与图标），顶栏只保留电量、时间、窗口管理、AI 助手与控制中心入口；网络设置仍在控制中心与设置中。

## 版本
- 版本号升级为 v4.47 (Vega)：`update.json`、`server.py`、`/etc/issue`、`/etc/issue.net`、`/etc/os-release`、`/etc/motd`、`/etc/ploxos/update.json`、`/usr/lib/novaos/update.json`、ISO ISOLINUX / GRUB 菜单、前端页面标题/关于/页脚统一更新。
