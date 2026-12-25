# ploxOS v4.49 精简压缩版（Vega Slim）报告

日期：2026-12-25

## 结果

| 产物 | 重打包前 | 精简后 | 换算 |
|---|---:|---:|---:|
| ISO | 2,730,981,376 B | **2,109,396,992 B** | 1.96 GiB / 2.11 GB |
| zip | 2,730,981,570 B | **2,102,717,683 B** | 1.96 GiB / 2.10 GB |
| squashfs | 2,542,256,128 B (zstd-6) | **2,000,363,520 B** (xz) | 1.86 GiB / 2.00 GB |

- 体积减少：ISO **621.6 MB（-22.8%）**，zip **628.3 MB（-23.0%）**，squashfs **541.9 MB（-21.3%）**。
- ISO 与 zip 均低于 GitHub 单文件 **2 GiB（2,147,483,648 B）** 限制；Windows 资源管理器显示约 **1.96 GB**。若按十进制 2,000,000,000 B 严格衡量，还差约 103 MB（主要体积来自必须保留的 Wine 1.7 GB 与本地 AI 模型 409 MB）。

## 具体改动

1. **squashfs 压缩算法**：`zstd level 6` → `xz`（`-Xbcj x86 -b 1M -processors 2`），squashfs 从 2.54 GB 降至 2.00 GB；启动后需要解压首次读取的页面，QEMU TCG 下桌面加载仍正常。
2. **安全精简 rootfs**：卸载无反向依赖的非 x86 固件与文档（未压缩约 407 MB）：
   - `firmware-netronome`（141 MB）
   - `firmware-qcom-soc`（87 MB）
   - `raspi-firmware`（22 MB）
   - `firmware-nvidia-tesla-gsp`（62 MB）
   - `firmware-nvidia-tesla-535-gsp`（59 MB）
   - 删除 `/usr/share/doc`、`/usr/share/man` 文档正文与 apt 缓存。
   - **未删除** `libwebkit2gtk-4.0.so.37.74.9` / Wine / 中文输入法 / AI 模型 / 人脸识别依赖（WebKit2 4.0 为 `nova-shell.py` 桌面壳运行所需，已确认保留）。
3. **缩小 EFI 启动镜像**：用 mtools 重新制作 8 MB FAT16 的 `boot/grub/efi.img`（原 64 MB），仅包含 `/EFI/BOOT/BOOTX64.EFI`（5.5 MB）和 `/EFI/BOOT/GRUB.CFG`；删除多余的 `efi.img.bak-v2`（20 MB）。
4. 重新生成 ISO 与 zip（`zip -1`，不改变 squashfs/ISO 内部内容）；对外仍按用户偏好使用 zip 格式交付与发布。

## 真机验证（QEMU + OVMF）

- 环境：QEMU 6.2、OVMF_CODE_4M + OVMF_VARS_4M、`-m 1280 -smp 2 -vga virtio`、VNC :5，TCG 模式。
- 启动证据：串口输出 `ploxOS v4.49 (Vega) — x86_64`、`novaos login:`；随后桌面完整加载，显示问候语、时钟卡片 `23:04`（24 小时制）、日历 2026-12-25、性能/存储/快捷/天气/便签卡片与底部任务栏。
- 截图：`ploxOS/screenshots/v4.49/27-slim-desktop-v4.49.png`；串口日志：`ploxOS/screenshots/v4.49/boot-serial-v4.49-slim.log`。
- 首次测试曾误删 `libwebkit2gtk-4.0.so.37.74.9` 导致桌面壳未加载（仅剩任务栏）；已从原 v4.49 squashfs 恢复并重新构建 xz 镜像，最终镜像通过完整桌面验证。

## 校验

- ISO SHA256：`3620ad448036cb4883dc836cdfc46c78b123f1f001a82693f66548a240a778a7`
- zip SHA256：`93d1664094bc179a84438cf8207611cc93e60b977bf14bb897e8056b0471534f`
- squashfs SHA256：`4435972e8531ff6cc058a4ad651ae035381400052e1ba942056bc00882818ead`
- 分卷：`.001` 1,572,864,000 B（SHA256 `970f5f6ea86ac8107114bcee2ee85f35191a66da9246c8f4ce3bac1cf49ad2e0`）；`.002` 529,853,683 B（SHA256 `730dc73f212041e53edbadda029370e6d7c6bbf4ada5294a0ebcd89dba5ba856`）。

## 发布与备份

- 备份目录：`/home/user/Doubao/ploxOS-backup/v4.49-slim/`，同时保留原 `v4.49` 完整备份；`LATEST.txt` 更新为 `v4.49-slim`。
- GitHub Release v4.49 资产替换为精简后的单文件 `ploxOS-v4.49-amd64.zip`、分卷 `.zip.001/.zip.002` 与新的 SHA256 清单；`update.json` 的 `zip_bytes` 同步为 2,102,717,683。
- v4.49 仍为原功能版本，无版本号变更；精简版仅重打包体积，应用内更新清单继续兼容 `.zip.001/.zip.002` 分卷下载与校验。