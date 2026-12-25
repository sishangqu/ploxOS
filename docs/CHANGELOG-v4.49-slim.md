# ploxOS v4.49 Slim 变更记录

- 时间：2026-12-25
- 类型：体积优化重打包（功能与版本号保持 v4.49 / Vega）
- ISO：2,730,981,376 B → 2,109,396,992 B（-22.8%，1.96 GiB）
- zip：2,730,981,570 B → 2,102,717,683 B（-23.0%，1.96 GiB）
- squashfs：2,542,256,128 B（zstd）→ 2,000,363,520 B（xz，-21.3%）
- rootfs：6.5 GB → 6.0 GB（移除非 x86/树莓派/Tesla 数据中心固件、文档与 apt 缓存；保留 Wine、AI 模型、中文输入法、WebKit2 4.0 桌面壳库）
- EFI 启动镜像：64 MB → 8 MB（FAT16，重新生成 `/EFI/BOOT/BOOTX64.EFI` + `GRUB.CFG`），移除 20 MB 旧备份镜像
- 验证：QEMU + OVMF 4M 真机启动至登录界面并完整加载桌面（截图 `27-slim-desktop-v4.49.png`，串口 `boot-serial-v4.49-slim.log`）
- 发布：GitHub Release v4.49 资产与 `update.json`（`zip_bytes`、校验值）同步更新；单文件 zip 与 `.zip.001/.zip.002` 分卷均低于 2 GiB
- 备份：`/home/user/Doubao/ploxOS-backup/v4.49-slim/`（原 `v4.49` 备份保留）