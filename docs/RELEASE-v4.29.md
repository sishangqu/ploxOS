# ploxOS v4.29 (Nexus) 发布说明

发布日期：2026-12-19

## 本次变更
1. **Wine 升级**：移除 Debian Wine 8.0 与旧 winetricks，添加 WineHQ 官方仓库（bookworm）并安装 **WineHQ Staging 11.10**（amd64 + i386），重新安装 `winetricks 20230212-2` 以保持 Wine 组件面板可用。
2. **清理瘦身**：清空 APT 缓存与软件列表，删除重复 initrd/`/boot/firmware` 备份、无用 man/info/doc 与非中英 locale，保留系统中英文语言包和安装器所需的 `/usr/lib/novaos/initrd.img`。
3. **版本升级**：系统版本、桌面关于/登录页、update.json 全部更新到 v4.29。

## 真实虚拟机验证
- 环境：QEMU q35 + TCG，2048 MB 内存，2 vCPU，1920×1080，Live ISO 冷启动。
- 启动进入 v4.29 中文桌面（截图：`screenshots/v4.29/v4.29-00-desktop.png`）。
- 桌面终端执行 `wine --version` 输出：`wine-11.10 (Staging)`；执行 `winetricks --version` 输出 `20230212`（截图：`screenshots/v4.29/v4.29-01-wine-staging-11.10.png`）。
- rootfs 内 `dpkg-query` 确认包：`winehq-staging 11.10~bookworm-1`、`wine-staging 11.10~bookworm-1`、`wine-staging-amd64 11.10~bookworm-1`、`wine-staging-i386:i386 11.10~bookworm-1`、`winetricks 20230212-2`；无任何旧版 wine 8.0 包。

## 下载与校验
- `ploxOS-v4.29-amd64.zip`：3,149,897,922 bytes
  SHA256：`adaa997ccb912d3d83973710cc5d0434ba2d6ecab8d6fe5d40863b30a9b36abf`
- `ploxOS-v4.29-amd64.iso`：3,149,897,728 bytes
  SHA256：`74d9962cafe051be84ff57ce95494b8b2a8447769a5a31d6faf3c24db5797492`
- `filesystem-v4.29.squashfs`：2,962,108,416 bytes
