# ploxOS

ploxOS 是一个可启动的 x86_64 Linux 桌面系统，基于 Debian GNU/Linux 12 (bookworm)，带有自行编写的全屏 WebKitGTK 桌面、文件管理器、图片/视频/音乐播放器和安装器。

> 本项目由 **NovaOS** 更名为 **ploxOS**。为了兼容已有镜像、安装器和持久化数据，内部仍保留 `nova` 用户、`/usr/lib/novaos` 路径及 `NOVAOS-DATA` 分区卷标；这些是兼容命名，不影响产品名。

## 当前基线

- 产品名：**ploxOS**
- 桌面版本：**v4.10 · Aurora**
- 架构：x86_64
- 启动：UEFI（Live ISO），安装版写入 UEFI 引导
- 基础：Debian GNU/Linux 12 + Linux 6.1
- 桌面：WebKitGTK + Python 后端 + 原生 HTML/CSS/JS

## 功能

- 自定义全屏桌面、Dock、控制中心、实时性能卡片、深浅色主题。
- 文件管理器按类型打开文件：图片、视频、音乐、文本/代码、PDF、文档、表格、压缩包分别处理；不再把所有文件都送进文档编辑器。
- 默认应用管理：可在文件管理器或设置页为每类文件选择处理器，配置保存在当前用户目录。
- 内置图片查看器、视频播放器、音乐播放器；音乐关闭面板后继续后台播放。
- 视频自定义全屏，不依赖 WebKitGTK 原生全屏，避免进入全屏后黑屏；支持 `F` 进入、`Escape` 退出。
- 顶部灵动岛：无应用时收缩；打开应用显示应用名；音乐播放后显示曲名、播放状态、上一首/播放/下一首和进度条。
- Live 运行 + 安装到磁盘；GPT 三分区（EFI、根分区、数据分区），`/home`、`/opt` 通过数据分区持久化。
- 安装器支持大容量磁盘，`blockdev` 失败时回退 `lsblk` 和 sysfs，避免把 21.5GB 磁盘误报成“小于 8GB”。

## 目录

```text
desktop-v2/       当前桌面层（WebKitGTK 外壳、后端、HTML/CSS/JS、启动脚本）
  shell/          桌面前端
  server.py       桌面后端（文件、媒体、安装 API）
  nova-shell.py   桌面窗口与会话
  nova_install.py 安装器后端
installer/        Live 安装器与 zram 脚本
source/           Debian Live 构建配置（历史 v1 builder）
docs/             版本变更记录
build.sh          历史 v1 live-build 构建脚本
```

> `build.sh` 保留用于早期 v1 live-build 流程；当前 v4.10 的桌面层源码在 `desktop-v2/`，发布 ISO 由项目构建产物提供，不提交到 Git 仓库。

## 运行与安装

Live ISO 可直接挂到 QEMU 或写入 U 盘：

```sh
qemu-system-x86_64 -machine q35 -m 2048 -smp 2 \
  -cdrom ploxOS-v4.10-amd64.iso -boot d
```

写入 U 盘会清空整个设备，请先确认设备名：

```sh
sudo dd if=ploxOS-v4.10-amd64.iso of=/dev/sdX bs=4M status=progress oflag=sync
```

Live 默认用户为 `nova`，无密码自动登录。安装器会清空目标磁盘，请先备份；安装完成后从硬盘启动。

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
- 默认用户 `nova` 配置免密 sudo，仅适合演示/测试环境，正式使用前应修改。
- 工作区中的 `tests/`、`v2/`、`v2-root/`、`v2-iso/` 和 ISO 属于构建/测试产物，不进入源码仓库。

## 链接

- GitHub：<https://github.com/sishangqu/ploxOS>
- 版本记录：[docs/CHANGELOG-v4.10.md](docs/CHANGELOG-v4.10.md)
