# ploxOS v4.35 (Flux) 启动验证报告

## 环境
- 本机：2 vCPU / 4GB cgroup / 无 KVM（TCG 软件模拟）
- QEMU：6.2.0，`-machine q35 -accel tcg,thread=multi -cpu max -m 2560 -smp 2`
- 显示：`virtio-vga,xres=1920,yres=1080`，VNC 真实抓屏
- ISO：`NovaOS/v2/ploxOS-v4.35-amd64.iso`（SHA256 `35ab0bda9daea514a99d2616b8791914798846ef201f2a295d44d45d7a6633e5`）

## 结果
- systemd 正常启动，约 40 秒进入多用户服务阶段（`00-boot-32s.png`）。
- 约 1 分 32 秒 X/壁纸显示；约 2 分 19 秒 Web 桌面完整渲染（`02-desktop-2m.png`）：顶栏、灵动岛、时钟/天气/性能/存储/日历卡片、底部任务栏全部显示，无黑屏。
- 点击桌面快捷方式可打开设置（`03-settings.png`）；点击底部浏览器图标可启动 ploxOS Browser Flux v4.35 起始页（`04-browser-open.png`）。
- 桌面状态卡片显示内存 620MB / 2.4GB，与未加载本地 AI 模型时一致；运行时无模型加载进度。

## AI 是否自启
- 没有自启。`server.py` 中 `ai_start()` 仅有两处调用：`ai_chat()` 和 `browser_ai_summarize()`，均为用户请求触发。
- `nova-session`、`nova-shell.py`、`nova-taskbar.py` 与系统 autostart/systemd 中均没有启动 llama-server 或访问 8788 的逻辑。
- 灵动岛仅在用户进入 AI 助手/发起请求后显示模型加载状态。

## 之前测试失败原因
1. 测试环境根文件系统会重置，QEMU 未预装（本轮重新安装了 `qemu-system-x86`）。
2. v4.34 桌面壳未禁用 WebKit DMABUF 渲染；在 virtio-vga + TCG 下 WebView 黑屏，75 秒兜底后只剩底部任务栏。v4.35 增加 `WEBKIT_DISABLE_DMABUF_RENDERER=1` 与无渲染节点时的 `LIBGL_ALWAYS_SOFTWARE=1`，已修复。
3. 后端只监听 guest 的 `127.0.0.1:8765`，QEMU user-mode `hostfwd` 无法从宿主机访问 guest 回环，导致之前的 `/api/health` 探针误判为“后端没起来”；实际桌面已经正常。
