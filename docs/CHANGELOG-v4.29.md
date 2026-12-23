# ploxOS v4.29 更新日志

发布日期：2026-12-19
基线：v4.28 (Nexus) / Debian GNU/Linux 12 (bookworm) x86_64

## Wine 升级
- 移除旧版 Debian Wine 8.0 全套包：wine、wine64、wine32:i386、libwine、libwine:i386（原约 1.28 GB 安装体积）。
- 添加 WineHQ 官方 APT 密钥 `/etc/apt/keyrings/winehq-archive.key` 与软件源 `/etc/apt/sources.list.d/winehq.list`。
- 安装 **WineHQ Staging 11.10**（`winehq-staging 11.10~bookworm-1`，amd64 + i386 双架构），保留 `winetricks 20230212-2` 供 Wine 组件面板使用。
- 真实 QEMU 虚拟机桌面终端验证：`wine --version` 输出 `wine-11.10 (Staging)`，`winetricks --version` 正常。

## 系统瘦身
- 清理 APT 归档缓存（安装前 444 MB，装后峰值约 650 MB）与 `/var/lib/apt/lists` 软件索引。
- 清理 `/boot/initrd.img-6.1.0-50-amd64.dpkg-bak` 备份与未登记的 `/boot/firmware` 重复固件/initrd。
- 去除 `/usr/share/doc` 中的非版权文档、`/usr/share/man`、`/usr/share/info`。
- 仅保留英文与中文 locale（en*/zh*/C/POSIX），删除其他语言翻译文件。
- 保留 `/usr/lib/novaos/initrd.img`，确保安装器引导安装流程不受影响。

## 版本与界面
- 版本标识升级为 v4.29 (Nexus)；桌面关于页/登录页/系统更新检测同步更新。

## 体积结果
| 项目 | v4.28 | v4.29 | 变化 |
| --- | ---: | ---: | ---: |
| rootfs.squashfs | 3,160,612,864 B (2.94 GiB) | 2,962,108,416 B (2.76 GiB) | -198,504,448 B |
| ISO | 3,348,402,176 B (3.12 GiB) | 3,149,897,728 B (2.93 GiB) | -198,504,448 B (~-5.9%) |
| zip | 3,348,402,370 B | 3,149,897,922 B | -198,504,448 B |
