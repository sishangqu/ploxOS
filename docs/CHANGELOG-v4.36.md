# ploxOS v4.36 (Aurora)

基于 v4.35 (Flux) 修复真实 QEMU 浏览器 AI 实测暴露的问题，并重做开机引导与动画链。

## 浏览器 AI 网页总结
- 服务端总超时与 socket 超时由 480 秒提升到 1800 秒（`BROWSER_AI_READ_TIMEOUT` / `BROWSER_AI_TOTAL_TIMEOUT`），避免慢速 CPU / QEMU TCG 环境下生成未完成就被切断。
- `/api/browser/ai` 改为流式请求 llama.cpp（SSE，兼容完整 JSON 返回），实时累计 `delta.content`。
- 新增任务级进度：请求可携带 `job_id`，服务端维护 `preparing / loading_model / generating / done / error`、已等待秒数、已生成字数与部分结果。
- 新增 `GET /api/browser/ai/progress?job_id=...`（加入 `AUTH_OPEN_GET` 白名单），返回当前阶段、部分文本、字符数和错误信息。
- 桌面浏览器总结面板改为每秒轮询进度，实时显示：读取正文 → 加载本地模型 → 准备首字 → 生成中（显示 N 字 · N 秒和流式部分文本）；即使阶段未变化也会刷新已等待秒数，不再看起来卡死。
- 浏览器 worker 请求超时由 600 秒提升到 1920 秒；总结失败/超时后提供“快速摘要（浏览器本地提取）”，可复制，不再只有错误提示。
- 生成完成后显示总用时，并把结果写入 LRU 缓存；相同页面可瞬时命中。

## 日志接口修复
- 修复 `/api/monitor/logs` 报 `bad operand type for unary -: 'str'`：路由层先 `int()` 并限制 1..2000 行；`plox_extras.monitor_logs()` 内部同样做 `str(source)` / `int(lines)` 与范围收敛，兼容字符串和数字参数。

## 开机引导：无需选择直接启动 + F5 进入菜单
- ISOLINUX：`TIMEOUT 10`（1 秒）、`DEFAULT nova`、`MENU HIDDEN`；正常开机不显示菜单，直接进入默认 Live 启动。
- 保留 4 个入口：标准 Live、Verbose、Safe mode、Install Guide。
- 按 F5（或隐藏界面下任意按键）可唤出启动菜单；已用真实 QEMU 发送 F5 键验证菜单可显示，默认项高亮。
- GRUB (UEFI)：`timeout_style=hidden`、`timeout=1`、`default=0`，并同步更新 `efi.img` 内的 `/EFI/BOOT/grub.cfg`。
- 默认启动参数：`quiet loglevel=3 systemd.show_status=0 splash plymouth.enable=1 vt.global_cursor_default=0 fsck.mode=skip`。

## 开机动画（非阻塞、并行加载）
- 自定义 Plymouth 主题（`boot-theme/ploxos.*` + `images/*`）：深蓝渐变背景、ploxOS LOGO、旋转小圆点、渐变进度条、状态文案，已打包进 initrd 与 rootfs。
- 定位到 QEMU 下 Plymouth 不显示自定义主题的根因：内核参数带 `console=ttyS0` 时 Plymouth 判定存在串口控制台，强制切换 details 文本主题；在 initrd 的 `init-premount/plymouth` 启动参数加入 `--ignore-serial-consoles`，并为 rootfs `plymouth-start.service` 增加 drop-in，自定义图形主题正常全屏显示，不再出现 systemd 文本日志。
- 新增 X11 启动动画覆盖层 `nova-boot-splash.py`（GTK3 + cairo）：在 LightDM 启动 X 会话后、Web 桌面第一帧就绪前全屏显示同一套动画；修复窗口只显示在左上角 200×200 的问题（显式按屏幕设置默认尺寸/尺寸请求、NORMAL hint、多次重申全屏与置顶）。`/tmp/ploxos-shell-ready` 出现后 260ms 自动关闭，最长 50 秒保护；60 秒左右由 Web 桌面登录/加载页接管，不再闪现纯色桌面。
- `nova-session` 调整启动顺序：启动 X11 动画后并行启动 Openbox 与后端 `server.py`（后端提前到 Openbox 之前），任务栏/窗口贴靠保持并行；开机动画不阻塞桌面服务。
- 支持 `PLOXOS_NO_BOOT_SPLASH=1`、`nosplash`、`novaos_safe=1` 跳过 X11 动画。

## 版本与校验
- 版本统一更新为 **v4.36 (Aurora)**。
- 真实 QEMU（BIOS/TCG，1920×1080）验证：自动直启；Plymouth 动画全屏；X11 动画全屏；桌面正常进入；F5 菜单；浏览器 AI 进度实时刷新与结果返回；`/api/monitor/logs` 正常。
- 交付镜像：`NovaOS/v2/ploxOS-v4.36-amd64.iso`
- SHA256：`31bc7cfc32fc10da5dcc958c0d90d3b27520fdefea299ede66b23da5fb3c073a`

## 最终真机验证结果（最终 ISO）
- 自动直启：无启动菜单，Plymouth 全屏图形动画正常播放（无 systemd 文本日志），随后 X11 启动动画全屏，再进入桌面。
- F5 启动菜单：启动早期发送 F5 成功唤出 4 项菜单。
- 浏览器 AI 实测（2 vCPU TCG，`ai-tiny.html` 约 63 字，简明摘要）：进度依次显示 5s 加载模型 → 33s → 80s → 144s → 189s 准备首字 → 295s“已生成 27 字 · 正在生成”并展示流式部分文本 → **303.3 秒完成**，结果：“校园图书馆开放，从晚间十点开始，新增自习区和借阅自助机。目前，图书馆已为学生提供服务。”，状态栏显示“总结完成 · 已读取约 63 字正文 · 生成用时 303.3 秒”。
- `/api/monitor/logs?source=server&lines=5` 真机浏览器返回合法 JSON：`{"ok": true, "source": "server", "path": "/tmp/nova-shell-server.log", "text": "..."}`，不再出现 `bad operand type for unary -: 'str'`。
