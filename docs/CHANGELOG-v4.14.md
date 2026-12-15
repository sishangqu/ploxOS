# ploxOS v4.14 (Sentinel) 变更记录

## 本轮重点：卡死修复、AI 真正可用、永久恢复入口

### 1. 修复整个桌面/任务栏卡死

根因不在“应用”，而在 GTK 主线程里的同步网络请求：

- `nova-shell.py` 的 `watch_desk()` 每 1.2 秒在 GTK/WebKit 主线程调用
  `urlopen("http://127.0.0.1:8765/api/desk", timeout=2)`。只要 `server.py`
  忙、AI 正在加载或 HTTP 响应慢，整个桌面就会冻结最多 2 秒，并不断重复。
  表现就是：点任何应用都像死机，右上角关闭 ❌ 也点不动。
- `nova-taskbar.py` 在 GTK 主线程用 `urlopen(timeout=3/4/6)` 请求后端，
  还用同步 `subprocess.run(xprop, timeout=3)` 设置任务栏占位。后端一慢，
  底栏、任务视图、应用入口和关闭路径全部冻结。
- 两者现在全部改为**后台线程 + `GLib.idle_add` 回主线程更新 UI**；
  桌面壳轮询降到 2 秒一次，超时 1.2 秒，且同一时间只允许一个请求。

### 2. 修复 AI 永远“待加载”

v4.13 给 llama.cpp 设置了 `RLIMIT_AS=1400MB`。0.5B 模型常驻内存虽然只有
约 500MB，但 llama.cpp 会预留数 GB 虚拟地址空间；1.4GB 上限会在
`ggml_backend_sched_new` 处触发 `GGML_ASSERT(sched->context_buffer != NULL)`，
进程直接 abort。v4.14：

- 移除 `RLIMIT_AS`，改由 `ploxos-guard` 按 `MemAvailable` 停止 AI 兜底。
- AI 进程仍保留 `oom_score_adj=700` 和 `nice 5`，内存/CPU 紧张时先让出资源。
- 默认线程数最多 2，避免 AI 抢满 CPU 导致桌面和输入法卡顿。
- 实测：模型启动约 1.1 秒，单线程生成约 23.7 token/s（测试机，Q4_0）。

### 3. 灵动岛显示 AI 加载进度

- `/api/ai/status` 新增 `loading`、`load_progress`、`load_stage`、`load_elapsed`。
- AI 加载时顶部灵动岛展开为 AI 模式，显示“加载模型权重 · 42%”和进度条。
- 前端每 650ms 轮询一次；加载完成显示 100% 后自动收起。

### 4. 中文输入法与屏幕键盘

- 根文件系统新增 `fcitx5`、`fcitx5-chinese-addons`、`fcitx5-frontend-gtk3`、`onboard`。
- `nova-session` 自动配置 `GTK_IM_MODULE=fcitx`、`QT_IM_MODULE=fcitx`、
  `XMODIFIERS=@im=fcitx`，并生成含“键盘-英语 / 拼音”的 fcitx5 profile。
- 任务栏新增“中”按钮切换输入法，“⌨”按钮打开屏幕键盘。
- 桌面壳改为可接收键盘焦点，修复 AI 输入框、搜索框、重命名框收不到按键的问题。

### 5. 永远不失灵的“重启所有应用”

三层独立入口，任何一层都不依赖 `server.py`：

1. **Ctrl+Alt+R**：Openbox 全局快捷键直接调用 `/usr/bin/ploxos-panic`。
2. **任务栏红色 ↻**：原生 GTK 按钮直接调用 `ploxos-panic`。
3. **桌面右下角悬浮 ↻ / 顶栏 ↻**：先请求 `ploxos-guard` 的独立端口
   `127.0.0.1:8766/panic`；失败再走 `/api/panic`。

`ploxos-panic` 会先停 AI、结束挂起应用、停止桌面壳/任务栏/后端，再
`systemctl --no-block restart lightdm`，让整个图形会话干净重启；LightDM
不可用时回退到重新拉起 `nova-session`。

### 6. 安装器一次点击，不再输入 ERASE

- 前端去掉“输入 ERASE”输入框，选好分区方案后直接显示“开始安装（清空磁盘）”。
- 后端 `install_start()` 不再校验确认词；页面警告和分区方案仍然保留。
- `_disk_size_mb()` 兼容 `blockdev` / `lsblk -b` / `blockdev --getsz` / sysfs，
  并支持 `21.5G` 这类带单位输出，修复 21.5GB 磁盘被误判为“小于 8 GB”的问题。

### 7. 版本

- 版本号：v4.14 · Sentinel
- ISO 卷标：`NOVAOS_V4`
- 构建：Debian bookworm rootfs + zstd squashfs + xorriso UEFI/BIOS ISO

## 已知限制

- 如果内核完全硬锁死（例如驱动死锁、OOM 内核崩溃），任何用户态按钮都无法工作，
  只能长按电源键重启。
- “重启所有应用”会关闭未保存的窗口。
- 当前构建环境没有可用的 QEMU/OVMF，因此本轮完成了静态构建、API 级验证和
  AI 运行时实测，未重新录制完整启动视频；ISO 的 El Torito BIOS/UEFI 双启动
  目录已由 xorriso 校验。
