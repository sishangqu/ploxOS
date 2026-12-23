# ploxOS v4.35 (Flux)

本轮在 v4.34 (Prism) 基础上继续做冷启动、桌面壳稳定性与本地 AI 响应优化；按要求本轮不运行 QEMU 实测，只做代码级校验与镜像构建。

## 冷启动与后端
- `server.py` 调整启动顺序：先绑定并监听 `127.0.0.1:8765`，互传服务、采样器、缓存预热延后到后台线程，先让桌面首屏拿到 HTML/JS/CSS。
- 缓存预热延后约 1 秒，降低双核/无 KVM 环境下与 WebKit 首帧争抢 CPU。
- 静态资源支持构建期预压缩 `.gz`：`/usr/lib/novaos/shell/*.js|*.css|*.html` 首次加载直接读取预压缩文件，不再现场 gzip（app.js 350KB → gzip 约 92KB；style.css 140KB → 约 29KB）。
- 预压缩文件缺失或过期时自动回退到运行时 gzip，不影响旧镜像/开发环境。

## 桌面壳（WebKit）稳定性与性能
- 无 `/dev/dri/renderD128`（虚拟机/TCG/无 GPU）时自动设置 `LIBGL_ALWAYS_SOFTWARE=1`，并统一设置 `WEBKIT_DISABLE_COMPOSITING_MODE=1`、`WEBKIT_DISABLE_DMABUF_RENDERER=1`，修复 QEMU 下桌面壳黑屏、只剩底部任务栏的问题。
- `nova-shell.py` 增加 Web 进程崩溃恢复（800ms 后重载）与 `load-failed` 重试。
- 首帧 20 秒未上报时自动重载 WebView（最多 2 次），不再立刻把任务栏放到黑屏上；仍失败才走兜底。
- 全局指针悬停检测仅在坐标变化时调用 `run_javascript`，静止时不再每 150ms 跨进程唤醒 WebKit，降低空闲 CPU 占用。
- 手势守护延后 3 秒启动，避开冷启动关键路径。
- 任务栏桌面页码 tooltip 轮询从 0.9 秒降为 15 秒，减少无意义的后台 HTTP 唤醒。

## 本地 AI 网页总结
- `/api/browser/ai` 增加 30 分钟总结结果 LRU 缓存（最多 24 条），相同页面+模式+问题再次总结直接返回，并在响应中标记 `cached`。
- llama.cpp 请求开启 `cache_prompt`，同一页面连续切换摘要模式/追问时可复用前缀 KV 缓存。
- `/api/ai/status` 对模型健康检查增加 350ms 短缓存，减少前端轮询产生的 loopback 连接。
- 保留原有 Qwen2.5-0.5B-Instruct · Q4_0 离线模型与三种总结模式（简明/要点/详细）。

## 版本与构建
- 版本号统一更新为 **v4.35 (Flux)**：系统关于、登录页、设置、浏览器、起始页、Openbox 主题、`/etc/os-release`、`/etc/issue`、`/etc/novaos-release`、ISOLINUX/GRUB 菜单、`update.json`。
- ISO：`NovaOS/v2/ploxOS-v4.35-amd64.iso`（构建后记录 SHA256）。