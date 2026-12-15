# ploxOS v4.16 · Harbor 变更记录

日期：2026-12-13

## 网络连接

- 网络页重写：显示 NetworkManager 运行状态、有线状态、IP、真实网络设备列表与错误原因。
- 新增「修复网络」：自动 `systemctl start NetworkManager`、打开无线射频、连接未连接的有线设备。
- 新增「重启 NetworkManager」按钮。
- `nmcli` 调用统一加超时；权限不足时自动改用 `sudo -n nmcli`。
- `nova` 用户加入 `netdev` 组；新增 polkit 规则 `49-ploxos.pkla` 允许 nova 管理 NetworkManager、udisks2 与关机/重启。
- 顶栏网络图标改为直接打开网络设置页，不再只弹控制中心。

## U 盘 / 移动硬盘

- 新增「U 盘与磁盘」应用：列出可移动分区，显示容量、文件系统、卷标、挂载点。
- 打开面板或控制中心时自动尝试挂载未挂载的可移动分区（`auto=1`）。
- 支持「挂载」「打开」「安全弹出」；优先 `udisksctl`，失败回退 `sudo mount/umount`。
- 启用 `udisks2.service`；`nova` 加入 `plugdev` 组。
- 文件管理器工具条新增 U 盘按钮；设置页新增「U 盘 / 移动硬盘」入口。

## 声音调节

- rootfs 安装 `alsa-utils`，后端新增 `/api/audio`，读取 `/proc/asound/cards` 并自动选择 `Master/Speaker/PCM/Headphone/Front/Playback` 控件。
- 控制中心新增音量滑条与静音按钮，220ms 防抖写入 `amixer`。
- 设置页显示当前音量/静音状态，并可跳转控制中心。
- 无声卡时明确提示「未检测到声卡」，滑条禁用，不再假装有 50% 音量。

## 开关机

- `/api/power` 改为同步返回结果：`{ok, via, state, error}`，前端提示具体失败原因。
- 先 `systemctl is-system-running` 判断状态，再 `systemctl reboot/poweroff`；失败回退 `reboot/poweroff` 命令。
- 控制中心底部电源按钮固定可见（sticky），不再被面板内容挤出屏幕。

## 邮件

- 删除内置 IMAP 邮件客户端（前端 `openMail` 整段、后端 `mail_config_*`/`mail_list`/`mail_read` 与相关路由）。
- 删除 `/usr/share/novaos/mail` 演示邮件数据。
- 安装轻量 GTK 邮件客户端 **Claws Mail 4.0.0**（jammy 源），应用中心入口「邮件 · Claws Mail（轻量客户端）」，启动 `claws-mail`。

## 界面

- 控制中心改为可滚动，电源栏 sticky；移除重复的 Wi-Fi 列表，网络详情统一到网络设置页。
- 网络页按钮样式修正：主按钮恢复紫色渐变。
- 「U 盘」磁贴显示「不可用」而不是「读取失败」。

## 镜像

- 基线：v4.15 → v4.16。
- rootfs 清理 apt lists 与 jammy 临时源，减小体积。
