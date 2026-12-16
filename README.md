# ploxOS

ploxOS 是一个可启动的 x86_64 Linux 桌面系统，基于 Debian GNU/Linux 12 (bookworm)，带有自行编写的全屏 WebKitGTK 桌面、文件管理器、图片/视频/音乐播放器和安装器。

> 本项目由 **NovaOS** 更名为 **ploxOS**。为了兼容已有镜像、安装器和持久化数据，内部仍保留 `nova` 用户、`/usr/lib/novaos` 路径及 `NOVAOS-DATA` 分区卷标；这些是兼容命名，不影响产品名。

## 当前基线

- 产品名：**ploxOS**
- 桌面版本：**v4.24 · Zephyr**
- 冷启动加速（v4.24）：GRUB/ISOLINUX 等待 5s → 1s；精简 ModemManager、smartmontools、cron 等 7 个非必要服务；`nova-session` 去掉 7 秒固定 sleep 与关键路径冗余探测，端口探测后立即显示 Web 桌面，任务栏/贴靠/手势并行启动，输入法延后 5 秒加载；服务端预热认证探测与首屏 gzip 缓存；前端首帧优先渲染。
- 开机桌面显示顺序（v4.24）：先用壁纸同色底铺屏，桌面内容先出、顶栏与灵动岛淡入，底部任务栏等前端双 rAF 真实首帧信号（`/api/shell/ready`）后滑入，15 秒 `load-finished` 长兜底，不再先显示任务栏与空白桌面；`xsetroot` 移到 `xrandr` 后消除启动黑带。
- 流畅度（v4.24）：性能统计按阈值/120 秒节流（消除每 8 秒整页重绘尖峰）、去大半径阴影、时钟按分钟去重、隐藏登录页停止秒级重绘、`xprop -spy` 实时切换桌面、开启平滑滚动、默认精简动画取消卡片悬停位移并增加 `contain` 与合成层；同环境实测空闲 WebKit CPU 由 36%~55% 降至 0%~6%。
- 架构：x86_64
- 启动：UEFI（Live ISO），安装版写入 UEFI 引导
- 基础：Debian GNU/Linux 12 + Linux 6.1
- 桌面：WebKitGTK + Python 后端 + 原生 HTML/CSS/JS
- 本地 AI：Qwen2.5-0.5B-Instruct（Q4_0）+ llama.cpp，完全离线，AVX2 自动加速

## 功能

- 自定义全屏桌面、Dock、控制中心、实时性能卡片、深浅色主题。
- 文件管理器按类型打开文件：图片、视频、音乐、文本/代码、PDF、文档、表格、压缩包分别处理；不再把所有文件都送进文档编辑器。
- 默认应用管理：可在文件管理器或设置页为每类文件选择处理器，配置保存在当前用户目录。
- 内置图片查看器、视频播放器、音乐播放器；音乐关闭面板后继续后台播放。
- 视频自定义全屏，不依赖 WebKitGTK 原生全屏，避免进入全屏后黑屏；支持 `F` 进入、`Escape` 退出。
- 顶部灵动岛：无应用时收缩；打开应用显示应用名；音乐播放后显示曲名、播放状态、上一首/播放/下一首和进度条。
- 主屏只保留最近使用的 4 个应用，其余统一进「全部应用」，不再铺满桌面。
- 所有应用面板右上角有真正的关闭 ❌：关闭应用并清空面板内容；清空对话/清屏改用垃圾桶图标。
- 控制中心点击空白、失焦、15 秒无操作都会自动收回；右下角悬浮恢复键闲置会自动缩小。
- Wine 兼容层修复：自动识别 Debian multiarch 库布局，安装过程实时显示进度，结束时用 `wine --version` 验证。
- 本地 AI 助手：顶栏星形按钮或“AI 助手”应用打开；Qwen2.5-0.5B-Instruct 在本机 CPU 推理，不联网、不上传对话。
- Live 运行 + 安装到磁盘；GPT 三分区（EFI、根分区、数据分区），`/home`、`/opt` 通过数据分区持久化。
- 安装器支持大容量磁盘，`blockdev` 失败时回退 `lsblk` 和 sysfs，避免把 21.5GB 磁盘误报成“小于 8GB”。
- 网络：NetworkManager 状态、真实错误、一键修复、重启 NM；`nova` 已加入 `netdev` 组并配置 polkit。
- 应用市场：33 个精选应用、8 个分类，真实 apt 安装并显示依赖解析/下载/解包/配置进度，支持卸载与索引更新。
- 动画预算：完整 / 精简 / 关闭三档，默认精简，只对 transform 与 opacity 做过渡；设置页可用 rAF 实测当前帧率。
- 鸿蒙风格设置中心：账户卡、搜索、五组分类、20 个真实子页（WLAN、蓝牙、电池、存储、安全、日期时间、更新等）。
- 用户管理：PBKDF2-SHA256 加盐密码、管理员/标准用户、添加/改名/改密/删除账户；支持指纹与人脸录入登录，无账户时自动以访客会话进入桌面。
- 登录与锁屏：开机显示本地账户登录页；`Ctrl+Alt+L` 或顶栏锁图标立即锁定，支持密码/指纹/人脸解锁，默认 5 分钟无操作息屏，任意键鼠唤醒。
- 时间与日期：内置 HTTP 校时服务，开机与每 6 小时校准；可选时区、24 小时制、日期格式，以及 Windows 双系统 RTC 本地时间开关。
- 系统更新：检查 `update.json` 清单与 apt 可升级包，真实执行 `apt-get upgrade` 并显示进度与日志。
- 磁盘管理：查看磁盘/分区表/分区、自动挂载；支持重建 GPT/MBR、格式化 ext4/FAT32/exFAT/NTFS/swap、改卷标、文件系统检查、擦除签名、SMART 与整盘弹出。危险操作需输入设备名确认，系统盘会被锁定。
- 声音：ALSA 音量/静音，控制中心滑条 + 设置页状态；无声卡时明确提示而不是假装可调。
- 开关机：同步返回结果并提示失败原因，控制中心电源栏固定可见。
- 邮件：内置 IMAP 客户端已移除，改为 Claws Mail 4.0.0 轻量客户端。
- 保密箱（v4.21）：文件用 AES-256-CBC + PBKDF2（20 万次）+ HMAC-SHA256 加密后从原目录移入隔离存储；支持单选/多选及整个文件夹移入、独立口令解锁、文本/图片/视频在线预览、提取到磁盘与彻底删除；锁屏或退出登录时自动锁定，可设置无操作自动锁定与修改口令。
- 文件互传（v4.22）：同一局域网内的 ploxOS 设备通过 UDP 广播自动发现（也可手动添加 IP:端口），12 位设备 ID + 6 位动态接收码；使用独立端口 8799 提供手机/电脑可直接打开的浏览器上传页（拖拽/多选、进度条、同名自动编号），点对点发送以流式 HTTP 直传至对方「下载 / 互传」，不经过云端。
- 灵动岛 AI 状态（v4.23）：模型已 100% 就绪后不再显示加载进度条；使用 AI 助手（打开 AI 面板或提问思考中）时，灵动岛圆点变为一双会眨的小眼睛。
- 全部重启保活任务栏（v4.23）：`nova-session` 常驻守护 `server.py` 与 `nova-shell.py`；「重启所有应用」原地重启 Web 桌面与所有应用（不重启 X/Openbox/原生任务栏），约 1 秒恢复；仅在守护失效时回退重启 LightDM。
- 系统优化（v4.22）：`/api/stats` 1 秒缓存、`nmcli`/本机 IP 15 秒缓存、天气接口单飞防线程堆积、账户列表按 mtime 缓存；静态 JS/CSS/HTML 启用 gzip（app.js 约 238 KB → 63 KB）与 ETag 304；HTTP 服务监听队列扩到 128、连接读写超时与请求体大小保护，所有接口最外层异常统一返回 JSON；文件接口严格类型校验。
- 文件互传安全：接收端校验 6 位接收码（常量时间比较），同一 IP 连续错 5 次锁 30 秒；文件名只保留 basename 并过滤控制字符，先写 `.part` 临时文件再原子落盘，同名自动编号不覆盖；发送前预检、中断自动清理残留。

## 目录

```text
desktop-v2/       当前桌面层（WebKitGTK 外壳、后端、HTML/CSS/JS、启动脚本）
  shell/          桌面前端
  server.py       桌面后端（文件、媒体、AI、安装、互传 API）
  plox_transfer.py 文件互传（局域网发现、浏览器上传页、点对点发送）
  ai/             本地模型说明与下载脚本（模型/运行时二进制不进入 Git）
  nova-shell.py   桌面窗口与会话
  nova_install.py 安装器后端
installer/        Live 安装器与 zram 脚本
source/           Debian Live 构建配置（历史 v1 builder）
docs/             版本变更记录
build.sh          历史 v1 live-build 构建脚本
```

> `build.sh` 保留用于早期 v1 live-build 流程；当前 v4.24 的桌面层源码在 `desktop-v2/`，发布 ISO 由项目构建产物提供，不提交到 Git 仓库。

## 运行与安装

Live ISO 可直接挂到 QEMU 或写入 U 盘：

```sh
qemu-system-x86_64 -machine q35 -m 2048 -smp 2 \
  -cdrom ploxOS-v4.24-amd64.iso -boot d
```

写入 U 盘会清空整个设备，请先确认设备名：

```sh
sudo dd if=ploxOS-v4.24-amd64.iso of=/dev/sdX bs=4M status=progress oflag=sync
```

Live 默认用户为 `nova`，密码 `nova`（自动登录）。安装器会清空目标磁盘，请先备份；安装完成后从硬盘启动。

## 系统保护（v4.14 Sentinel）

- `ploxos-guard` 常驻守护：每 2 秒探测桌面心跳，连续 16 秒无响应自动重启图形会话。
- 内存压力保护：可用内存过低时先停止本地 AI 并清理缓存；AI 进程有较高 OOM 优先级。
  v4.14 起不再给 llama.cpp 设置 `RLIMIT_AS`（旧的 1400MB 虚拟地址上限会让 0.5B 模型在 `ggml_backend_sched_new` 处 abort，表现为 AI 永远“待加载”）。
- 设置 → 系统保护：查看桌面心跳、内存、AI 状态，并执行“立即体检 / 重启桌面 / 停止 AI 并释放内存”。
- 文本恢复：Ctrl+Alt+F2 登录后运行 `ploxos-recover`；也可用 Ctrl+Alt+Backspace 重启 X。
- 安全模式：GRUB 选择“安全模式（禁用 AI 与动画）”，内核参数 `novaos_safe=1`。

> v4.14 新增：`Ctrl+Alt+R`、任务栏红色 ↻、桌面右下角悬浮 ↻ 都调用独立的 `ploxos-panic`；即使 `server.py` 或 WebKit 主线程卡死也能重启图形会话。

> 构建提示：`mksquashfs` 必须用 root 运行。普通用户打包会读不到 `/etc/shadow`，把它打成 0 字节，导致 LightDM/PAM 无法登录。

## 本地 AI 助手

AI 助手默认随 ISO 一起提供，模型和推理运行时位于系统内 `/usr/lib/novaos/ai/`：

- 模型：`qwen2.5-0.5b-instruct-q4_0.gguf`，约 409MB，Apache-2.0。
- 运行时：`llama.cpp` 的 `llama-server`（CPU，x86_64）。
- 接口：桌面后端 `server.py` 提供 `/api/ai/status` 与 `/api/ai/chat`，懒启动本地 `llama-server`，只监听 `127.0.0.1:8788`。
- 使用：顶栏星形按钮，或应用列表中的“AI 助手”。对话保存在本机 `localStorage`，不会上传。

源码仓库不提交模型和二进制；需要从源码运行桌面时，执行：

```sh
cd desktop-v2/ai
./fetch-model.sh
# 再把 llama-server 及其 lib*.so 放到同一目录
```

`fetch-model.sh` 只下载模型，不包含 llama.cpp 运行时。发布 ISO 已内置两者，最终用户无需联网。

## 兼容命名说明

产品已更名为 ploxOS，但以下内部名称暂未改动，以免破坏已有镜像和安装数据：

- 用户：`nova`
- 系统路径：`/usr/lib/novaos`、`/etc/novaos-release`
- 分区卷标：`NOVAOS`、`NOVAOS-DATA`
- systemd 服务/脚本：`nova-*`

如果要从源码构建一个完全去除旧命名的新镜像，需要同步修改安装器、GRUB、持久化挂载和升级逻辑，不能只替换显示文字。

## 已知限制

- 安装版目前只写 UEFI 引导；Live ISO 支持 UEFI/BIOS。
- PDF、文档、表格分别依赖系统内的 Evince、AbiWord、Gnumeric。
- AI 助手使用 CPU 推理；首次打开需加载约 469MB 模型，低配机器可能等待十几秒到几十秒。
- 默认用户 `nova` 配置免密 sudo，仅适合演示/测试环境，正式使用前应修改。
- 工作区中的 `tests/`、`v2/`、`v2-root/`、`v2-iso/` 和 ISO 属于构建/测试产物，不进入源码仓库。

## 链接

- GitHub：<https://github.com/sishangqu/ploxOS>
- 版本记录：[docs/CHANGELOG-v4.14.md](docs/CHANGELOG-v4.14.md)
- 上一版：[docs/CHANGELOG-v4.10.md](docs/CHANGELOG-v4.10.md)
