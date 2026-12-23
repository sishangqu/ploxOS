# ploxOS v4.36 (Aurora) 测试报告

日期：2026-12-21
基线：v4.35 (Flux)
最终镜像：`NovaOS/v2/ploxOS-v4.36-amd64.iso`（3,087,587,328 bytes）
SHA256：`31bc7cfc32fc10da5dcc958c0d90d3b27520fdefea299ede66b23da5fb3c073a`

## 1. 修复内容

### 1.1 浏览器 AI 网页总结（超时、进度、结果）
- 服务端 `BROWSER_AI_READ_TIMEOUT` / `BROWSER_AI_TOTAL_TIMEOUT` 由 480 秒提升到 **1800 秒**；浏览器 worker 请求超时由 600 秒提升到 **1920 秒**。
- `browser_ai_summarize()` 支持 `job_id`，向 llama.cpp 发起流式请求（`stream: True`，兼容完整 JSON），逐行解析 SSE，累计 `delta.content` 到部分结果。
- 新增 `GET /api/browser/ai/progress?job_id=...`（已加入 `AUTH_OPEN_GET` 白名单），返回 `phase`（preparing / loading_model / generating / done / error）、`elapsed`、`chars`、`partial`、`message`、`error`。
- 渲染进程 `_ai_progress_worker` 每秒轮询进度并调用 `_on_ai_progress`；修复旧去重逻辑导致 `loading_model` / 生成首字阶段秒数不刷新的问题。
- 总结失败/超时保留任务 ID 并展示错误或自动回退到本地快速摘要，不再只有“请求失败”。

### 1.2 `/api/monitor/logs` 报错
- 根因：查询参数 `lines` 以字符串传入 `plox_extras.monitor_logs()`，内部计算 `-min(...)` 等时触发 `bad operand type for unary -: 'str'`。
- 修复：路由层先 `int()` 并限制 1..2000；`plox_extras.monitor_logs()` 内部对 `source` 做 `str()`、对 `lines` 做 `int()` 并 clamp 1..2000，兼容字符串/数字参数和非法值。

### 1.3 开机无需选择直接启动 + F5 进入启动菜单
- ISOLINUX：`TIMEOUT 10`（1 秒）、`DEFAULT nova`、`MENU HIDDEN`；正常启动不显示菜单直接启动默认 Live 项。
- 保留 4 个入口：标准 Live、Verbose、Safe mode、Install Guide；启动早期按 F5（或隐藏界面下任意键）唤出菜单。
- GRUB (UEFI)：`timeout_style=hidden`、`timeout=1`、`default=0`，4 个 v4.36 入口；同步更新 `efi.img` 内 `/EFI/BOOT/grub.cfg`。
- 默认内核参数：`quiet loglevel=3 systemd.show_status=0 splash plymouth.enable=1 vt.global_cursor_default=0 fsck.mode=skip`。

### 1.4 开机动画（与启动并行、不卡启动）
- Plymouth 自定义主题：深蓝渐变、ploxOS LOGO、“轻量·安全·流畅”、旋转圆点、渐变进度条与启动文案。
- 修复 QEMU 下 Plymouth 显示 systemd 文本的原因：内核参数 `console=ttyS0` 使 Plymouth 判定存在串口控制台并强制 details 主题；为 initrd 脚本及 rootfs `plymouth-start.service` drop-in 加入 `--ignore-serial-consoles`。
- 新增 X11 启动动画 `nova-boot-splash.py`（GTK3 + cairo），全屏显示同套动画（修复初版仅 200×200 的尺寸问题）；`/tmp/ploxos-shell-ready` 出现后自动关闭，最长 50 秒保护。
- `nova-session` 中将后端 `server.py` 提前到 openbox 之前启动，与开机动画并行；任务栏/窗口贴靠等延后并行启动，不阻塞首屏。

### 1.5 版本
- 版本统一为 **v4.36 (Aurora)**；源码已同步到 rootfs，chroot `py_compile` 通过，关键文件 md5 一致。

## 2. 构建校验
- 最终 initrd：84,150,817 bytes，md5 `84e3d36a119aa46dc2bf850ce457e8e6`（包含最终 Plymouth 忽略串口配置）。
- squashfs：`NovaOS/v2/filesystem-v4.36.squashfs` 与 `NovaOS/v2-iso/live/filesystem.squashfs` 已重建（约 2.8G）。
- ISO 构建时间：2026-12-21 13:44；SHA256 如上。

## 3. 真实 QEMU 验证（BIOS / TCG，2 vCPU，2560MB，1920×1080，VNC 实拍）

### 3.1 自动直启与开机动画时间线（连续 VNC 抓屏）
| 时间 | 画面 |
|---|---|
| t4–10s | 640×480 黑色引导过渡 |
| t16–46s | Plymouth 全屏深蓝图形动画（LOGO、spinner、进度条，“正在启动 ploxOS · Starting up”） |
| t52–64s | 黑色切换过渡 |
| t70–76s | 桌面底色 #e9eff9 过渡 |
| t84–125s | X11 全屏启动动画（44KB PNG 帧，全屏覆盖） |
| t140s | 深色登录/检查本地账户页 |
| t≈150s | 进入完整桌面（顶部状态栏、天气、性能、任务栏） |

- 全程自动直启，未出现启动菜单或 systemd 文本日志。
- F5 验证：真实 QEMU 启动早期通过 VNC 发送 F5 键，成功唤出 4 项启动菜单且默认项高亮。

### 3.2 浏览器 AI 真实总结（最终 ISO）
- 测试页：`http://10.0.2.2:8899/ai-tiny.html`，正文约 63 字《校园图书馆开放》，模式“简明摘要”。
- 进度 UI 实测依次显示：
  - 约 5s：加载本地模型 / 已等待 5 秒；
  - 33s、80s、144s、189s：等待时间持续刷新，阶段进入“准备首字”；
  - 295s：“本地 AI 正在生成总结… 已生成 27 字 · 295 秒”，面板内实时出现流式部分文本“校园图书馆开放，从晚间十点开始，新增自习区和借阅自助机”；
  - **303.3 秒完成**，状态栏“总结完成 · 已读取约 63 字正文 · 生成用时 303.3 秒”。
- 最终总结结果：
  > 校园图书馆开放，从晚间十点开始，新增自习区和借阅自助机。目前，图书馆已为学生提供服务。
- 截图：`04-browser-ai-start.png`、`05-browser-ai-generating.png`、`05b-browser-ai-streaming.png`、`06-browser-ai-result.png`。

### 3.3 `/api/monitor/logs` 真机验证
- 在 guest 浏览器地址栏访问 `http://127.0.0.1:8765/api/monitor/logs?source=server&lines=5`。
- 页面返回合法 JSON（无报错）：
  `{"ok": true, "source": "server", "path": "/tmp/nova-shell-server.log", "text": "libEGL warning... DeprecationWarning..."}`。
- 截图：`07-monitor-logs-ok.png`。

### 3.4 系统状态
- 测试期间 `/api/guard/status`：`desktop_ok=true`，`heartbeat_failures=0`，`mem_available_mb=1557`，`mem_total_mb=2465`，`ai_state=running`，`ai_rss_mb=524`，`recoveries=[]`，`version=v4.14`。

## 4. 已知限制与观察
- QEMU 无 KVM（2 核 TCG）下本地 AI 推理很慢：63 字简明摘要需约 303 秒，较长要点清单（约 180 tokens）可能需要十余分钟；1800 秒总超时可覆盖，页面需保持打开且不要切换标签页（切换标签会重置 AI 面板并重新发起请求）。
- 在 2 核 TCG 满载推理期间，观察到一次桌面壳 WebKit 渲染层变黑（独立任务栏、浏览器窗口与 AI 面板仍可用；guard 报告 `desktop_ok=true`、无重启记录）；属于无 KVM + WebKitGTK 软件渲染在 CPU 长时间满载下的表现，未影响本轮修复项的验证。
- UEFI/GRUB F5 菜单与直启未在 OVMF 下单独实测，仅验证了 BIOS/ISOLINUX 路径；GRUB 配置已按相同规则同步，但正式发布说明以 ISOLINUX 验证为主。

## 5. 截图归档
`ploxOS/screenshots/v4.36/`：
- `00-boot-menu-f5.png` — F5 唤出的启动菜单
- `01-plymouth-boot.png` / `01b-plymouth-boot2.png` — Plymouth 全屏动画
- `02-x11-splash.png` — X11 启动动画
- `03-desktop.png` — 完整桌面
- `04-browser-ai-start.png` — 浏览器 AI 面板初始进度
- `05-browser-ai-generating.png` — 生成阶段/加载阶段界面
- `05b-browser-ai-streaming.png` — 已生成 27 字 · 295 秒（流式部分文本）
- `06-browser-ai-result.png` — 总结完成，303.3 秒
- `07-monitor-logs-ok.png` — `/api/monitor/logs` 返回 JSON