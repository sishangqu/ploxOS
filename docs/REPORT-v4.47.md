# ploxOS v4.47 (Vega) 测试报告

日期：2026-12-24

## 本次功能：壁纸上传 + 多色系 + 应用重启按钮回归 + 系统通知聚合 + 时钟/通知面板 + 顶栏去网络显示

1. **桌面与壁纸（`plox_extras.py` / `server.py` / `shell/app.js` / `shell/style.css` / `nova-shell.py`）**
   - 新增 `/api/extras/wallpaper`（GET 元数据、POST `action=set|clear`）与 `/api/extras/wallpaper/image`（返回图片字节，`Cache-Control: no-store`）。
   - 上传格式 JPG/PNG/WebP，前端 Canvas 自动压缩至 ≤1920×1080、JPEG 0.88；后端校验 data URL、magic bytes、32B~12MB，保存到 `~/.config/ploxos/wallpaper.<ext>`（0600）与 `wallpaper.json`。
   - 8 种色系：极光蓝 / 海盐青 / 森野绿 / 樱花粉 / 暮光紫 / 琥珀暖阳 / 玫瑰金 / 曜石灰；CSS 变量覆盖 `--accent/--accent2/--mint/--wall-light/--wall-dark` 及背景光斑渐变。
   - 「壁纸压暗」0~55% 实时滑杆；有壁纸时隐藏 `.blob` 光斑，桌面问候语与「最近使用」标题切为白色带阴影。
   - `nova-shell.py` WebView 接入 `run-file-chooser` 原生 GTK 文件选择器（默认 `~/Pictures`，图片过滤器），解决 WebKit 中 `<input type=file>` 选图问题。
   - 镜像 `~/Pictures` 预置两张演示壁纸：`plox-demo-aurora.jpg`（极光雪山）、`plox-demo-sunset.jpg`（落日湖泊），便于直接上传测试。
2. **应用重启按钮（`nova-taskbar.py`）**
   - 右侧托盘恢复红色「↻ 应用」按钮（`.panic-btn`），点击调用 `panic_all()`，悬停提示「重启所有应用」。
3. **系统通知聚合（`plox_extras.py` / `app.js`）**
   - `islandNotify()` 先将通知写入 `/api/extras/notifications`（含 iframe 嵌入应用），再在主窗口显示灵动岛通知；按内容推断来源应用，1.1 秒同来源同内容去重，遵循「允许通知」开关。
   - 后端 `notifications.json` 最多 80 条，`GET /api/extras/notifications?limit=N` 返回 `{items,total,unread,ver}`；`POST` 支持 `add/read/clear/delete`。
   - 设置 →「通知和状态栏」新增通知总数/未读数与「清空」按钮。
4. **时钟 + 通知面板（`nova-taskbar.py` `ClockPanel`）**
   - 右下角时间/日期改为可点击按钮（悬停浅蓝圆角底），点击弹出 396×588 面板，定位在任务栏上方右侧。
   - 面板含大号 `HH:MM` + 秒、完整日期/星期、天气、通知条数、「全部清除」、滚动列表（tone 圆点/来源/时间/正文）、空状态与底部说明；Esc/× 关闭；打开即标记已读。
   - 无合成器环境下用 `Gdk.cairo_region_create_from_surface` 对窗口做圆角形状裁剪，避免四角黑三角。
   - 任务栏每 2 秒后台轮询通知，未读时时间前显示红色圆点；`tick()` 在面板可见时每秒刷新秒数。
5. **顶栏移除网络连接显示（`shell/index.html`）**
   - 删除 `#tbNet` 网络连接胶囊；顶栏保留电量、时间、窗口管理、AI 助手与控制中心按钮。
6. **版本统一 v4.47 (Vega)**：`update.json`、`server.py`、rootfs `/etc/issue` `/etc/issue.net` `/etc/os-release` `/etc/motd` `/etc/ploxos/update.json` `/usr/lib/novaos/update.json`、ISOLINUX / GRUB 菜单、前端页脚/关于/默认版本号。

## 宿主机单元测试与浏览器验证（1920×1080）

### 1. 后端单元测试（HOME=/tmp/ploxtest）
- `wallpaper_set(set)` → `wallpaper_get()` 返回 `has=True`、名称与时间戳；读取 `/api/extras/wallpaper/image` 字节和 MIME 正确；`wallpaper_set(clear)` 删除文件并回到 `has=False`。
- `notifications_action(add)` 写入、同 app+同 sub 1.2 秒内去重、`read` 置全部已读、`clear` 清空、`delete` 按 id 删除，全部通过。

### 2. Xvfb GTK 隔离测试（`nova-taskbar.py`）
- `ClockPanel` 含 4 条示例通知（应用中心 / 桌面与壁纸 / 文件互传 warn / 系统通知）正常渲染：大号时钟、秒、日期、天气、条数、全部清除、卡片列表；截图 `screenshots/v4.47/host-04-clock-panel-notifications.png`。
- 清空状态正常显示铃铛空状态与引导文案；截图 `host-05-clock-panel-empty.png`。
- 修复首版圆角在无合成器 Xvfb 下出现黑角的问题（窗口形状裁剪后圆角透明）。
- 修复 `.wall-btn` 内 SVG 受全局 `.panel-body svg` 影响被放大到 59px 导致按钮竖排换行的问题（显式 17px 图标 + `white-space:nowrap`）。

### 3. Chromium 1920×1080 + 真实后端接口验证
- 以 `HOME=/tmp/ploxtest PLOXOS_SHELL_PORT=8877` 运行真实 `server.py`，Chromium 打开设置「桌面与壁纸」页：
  - 8 个色系卡片 4 列网格显示正常；点击「樱花粉」后 `documentElement.dataset.scheme='sakura'`，`--accent=#ec4899`，页面强调色变为粉紫，toast「已切换色系：樱花粉」。
  - 通过 Canvas 生成测试图片并调用 `uploadWallpaperFile()`，返回 `ok=true`，`WALLPAPER` 状态更新，预览卡背景替换为已上传图片。
- 主桌面 `/` 重新加载后自动读取已保存色系与壁纸：`data-wall=1`、`#wall.has-wallpaper` 生效，问候语文字计算颜色为 `rgb(255,255,255)`；顶栏 `#tbNet` 不存在；调用 `toast('已安装：测试应用')` 后 `/api/extras/notifications` 返回新通知（app 自动识别为「应用中心」、tone=ok、unread 递增）。
- 调用 `action=clear` 清除壁纸后 `data-wall=0`、`#wall` 内联背景清空；切回「极光蓝」后 `--accent=#3b6bff`。
- 截图：`host-01-appearance-page.png`、`host-02-wallpaper-preview.png`、`host-03-desktop-sakura-wallpaper.png`。

### 4. 设置 iframe → 主桌面实时同步（修复项）
- 真机验证发现设置以 iframe 窗口运行，首版色系/壁纸只作用于设置 iframe 自身，关闭设置后主桌面未更新。已修复：
  - `shell/app.js` 新增 `syncDesktopPrefs()`（iframe 内切换色系、拖动压暗滑杆、上传/恢复壁纸后向主窗口发送 `{plox:1,type:'prefs',...}`）；`shell/wm.js` 的 `handleMessage` 接收后调用主窗口 `window.ploxRefreshAppearance()`（重读 `nova.prefs`、重算色系与壁纸）并向所有已打开窗口广播 `appearance-refresh`；嵌入应用启动时也执行 `loadWallpaper()`。
- Chromium 真实壳层（1920×1080，主桌面 + `?embed=settings` iframe）复测：在设置 iframe 中点击「樱花粉」后主窗口 `documentElement.dataset.scheme='sakura'`；通过设置 iframe 调用 `uploadWallpaperFile()` 并同步后主窗口 `#wall` 出现 `has-wallpaper`、`data-wall=1`、内联背景包含 `/api/extras/wallpaper/image?...`，主桌面与已开窗口同步生效。

## 真机验证（QEMU，非无头渲染）

- **镜像与启动环境**：`NovaOS/v2/ploxOS-v4.47-amd64.iso`（2,730,969,088 字节，卷标 `NOVAOS_V4`），QEMU `-m 1280 -smp 2`（TCG）、UEFI OVMF（`OVMF_CODE_4M.fd` + `OVMF_VARS_4M.fd`）、`virtio-vga` 1920×1080、`virtio-tablet-pci`、VNC `127.0.0.1:5904`。
- **启动**：1 秒隐藏 GRUB 菜单自动进入 Live；串口日志 `screenshots/v4.47/boot-serial-v4.47.log` 输出 `ploxOS v4.47 (Vega) — x86_64` 与 `novaos login:`。
- **启动首屏**：顶栏无网络连接胶囊（仅电量、时间、窗口管理、AI 助手、控制中心）；任务栏左侧工作桌面按钮、中间应用、右侧 中/键盘/12°C 多云/红色「↻ 应用」/可点击时间日期。截图 `01-desktop-v4.47.png`。
- **设置 → 桌面与壁纸**：8 色系 4 列网格、上传壁纸/恢复默认按钮、壁纸压暗滑杆正常；切「樱花粉」后预览、按钮、选中卡变粉。截图 `02-appearance-v4.47.png`、`03-scheme-sakura-v4.47.png`。
- **上传壁纸**：点击「上传壁纸」弹出原生 GTK 文件选择器「选择图片」，位于 `/home/nova/Pictures`，列出 `plox-demo-aurora.jpg` / `plox-demo-sunset.jpg`，筛选器「图片 (JPG / PNG / WebP)」；选中 aurora 并点「选择」后上传成功，预览显示极光雪山，标签「自定义壁纸」「plox-demo-aurora.jpg」，按钮变「更换壁纸」，恢复默认可用。截图 `04-file-chooser-v4.47.png`、`05-wallpaper-uploaded-v4.47.png`。
- **主桌面生效**：关闭设置后，极光雪山壁纸应用到主桌面（`#wall.has-wallpaper`），樱花粉色系生效（日历选中、强调色），顶栏品牌/时间/桌面应用标签为白色带阴影，自定义壁纸下桌面卡片改为实色底（亮色 `#fbfcff`，深色 `#1b2440`；时钟卡渐变 `#ffffff→#eef4ff` / `#26324f→#1a2340`），避免壁纸中的月亮等亮部透过卡片造成干扰。截图 `09-desktop-wallpaper-v4.47.png`。
- **时钟与通知面板**：点击任务栏右下角时间弹出 396×588 面板，显示大号 `HH:MM` + 秒、日期星期、扬州天气、通知条数与列表：
  - 初始 0 条：蓝色圆形 `i` 图标 +「暂无系统通知」空状态，圆角裁剪无黑角，无缺字形。截图 `06-clock-panel-empty-v4.47.png`。
  - 完成切色系与上传壁纸后：聚合 2 条通知——「桌面与壁纸 / 桌面壁纸已更新」「桌面与壁纸 / 已切换色系：樱花粉」。截图 `07-clock-panel-notifications-v4.47.png`。
  - 点击「全部清除」后回到 0 条空状态。截图 `08-clock-panel-cleared-v4.47.png`。Esc 可关闭面板。
- **任务栏应用重启按钮**：右侧红色「↻ 应用」按钮可见，调用 `panic_all()` 重启全部应用（悬停提示「重启所有应用」）。

### QEMU 验证中发现并修复的问题
1. **设置 iframe 主题不同步**：设置窗口以 iframe 运行，首版色系/壁纸仅作用于设置自身，关闭后主桌面不更新。修复：`syncDesktopPrefs()` 将色系、压暗、壁纸状态经 `{plox:1,type:'prefs'}` 发给主窗口；`wm.js` 调用 `window.ploxRefreshAppearance()` 重读 `nova.prefs` 并重算主题/壁纸，同时向全部已打开窗口广播 `appearance-refresh`；嵌入应用启动时加载壁纸。
2. **自定义壁纸可读性**：新增 `html[data-wall="1"]` 样式，顶栏品牌/时间与桌面应用标签改为白色带阴影，电量胶囊/顶栏按钮改为白色高不透明，自定义壁纸下卡片改为实色底（亮色 `#fbfcff`、深色 `#1b2440`，时钟卡渐变相应适配）。
3. **EFI 启动项旧配置与卷标不匹配**：原 `boot/grub/efi.img` 内嵌旧版 grub.cfg（v4.13），且 ISO 卷标 `PLOXOS_4.47` 与 `search --label NOVAOS_V4` 不一致导致 `/live/vmlinuz not found`。修复：用 `grub-mkstandalone` 重新生成内嵌 v4.47 `grub.cfg` 的 `BOOTX64.EFI` 并写回 `efi.img`，ISO 采用 `-V 'NOVAOS_V4'` 重新生成。
4. **QEMU 验证鼠标**：无 tablet 设备时 VNC 绝对坐标点击会偏移，验证命令加入 `-device virtio-tablet-pci`（仅 QEMU 验证环境配置，不影响镜像）。
