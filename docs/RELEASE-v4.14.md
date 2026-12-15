# ploxOS v4.14 (Sentinel) 发布说明

## 镜像

- 文件：`ploxOS-v4.14-amd64.iso`
- 启动：UEFI / BIOS 双启动；Live 用户 `nova`，密码 `nova`
- 本地 AI：Qwen2.5-0.5B-Instruct Q4_0，离线 CPU 推理
- 大小：2,176,458,752 字节（约 2.03 GiB）
- SHA256：`e6060a8a3bfc969cc2fef55b61e2f926259f30ad66ab1636de5e50ecc50ab67a`

## 这一版解决了什么

- **卡死**：桌面壳和任务栏不再在 GTK 主线程里同步请求后端；AI 加载、后端繁忙时
  不再冻结桌面，关闭按钮恢复响应。
- **AI 一直“待加载”**：移除了会触发 ggml abort 的 1400MB `RLIMIT_AS`；实测模型
  启动约 1.1 秒、生成约 23.7 token/s（单线程 Q4_0）。
- **AI 进度**：加载时灵动岛显示阶段和百分比进度条。
- **输入法/键盘**：内置 fcitx5 中文输入法和 onboard 屏幕键盘，任务栏可切换。
- **永久恢复**：`Ctrl+Alt+R`、任务栏 ↻、右下角悬浮 ↻ 三条独立路径，均可重启
  整个图形会话。
- **安装**：不再要求输入 `ERASE`，一次点击开始；修复 21.5GB 磁盘误报小于 8GB。

## 使用建议

- 桌面卡住：按 `Ctrl+Alt+R`，或点任务栏红色 ↻、桌面右下角悬浮 ↻。
- 如果连键盘和任务栏都没有响应：`Ctrl+Alt+F2` 登录后运行 `ploxos-recover`。
- AI 第一次回答前会加载模型；灵动岛会显示进度，不需要反复点击。
- 输入中文：点任务栏“中”切换 fcitx5，或按 `Ctrl+Space`。
- 屏幕键盘：点任务栏“⌨”。

## 验证记录

- `server.py` 启动后 `/api/health` 返回 ok。
- `/api/ai/status` 新字段返回正常；AI 运行时在测试机上成功加载并完成一次中文回答。
- `nova-shell.py`、`nova-taskbar.py`、`ploxos-guard`、`server.py` 通过 Python 语法检查；
  `shell/app.js` 通过 `node --check`。
- `ploxos-panic`、`nova-session` 通过 `sh -n`。
- ISO 由 xorriso 生成，El Torito 目录同时包含 BIOS `isolinux.bin` 与 UEFI
  `boot/grub/efi.img`。
- 当前构建环境无 QEMU/OVMF，未重新录制桌面启动视频；此前的 v4.13 桌面已验证可进入
  1920×1080 Live 桌面。v4.14 的桌面改动为进程内行为修复，不改变启动链。

## 已知限制

- 内核完全硬锁死时用户态按钮无法工作，只能长按电源键。
- 重启所有应用会关闭未保存窗口。
- 0.5B 模型只适合轻量问答，复杂推理能力有限。
