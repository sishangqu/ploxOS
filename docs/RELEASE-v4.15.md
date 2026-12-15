# ploxOS v4.15 (Beacon) 发布说明

## 版本定位

v4.15 是 v4.14 之后的桌面体验修复版，重点解决四个实际使用中的问题：
浮层不收、❌ 关不掉应用、主屏应用太多、Wine 装不上。

## 镜像信息

- 文件：`ploxOS-v4.15-amd64.iso`
- 大小：2,175,807,488 字节（约 2.03 GiB）
- SHA256：`e761522365b70c0823780157397a2c73e63f53dfa872f08acc763b51ffa4584a`
- 根文件系统：`filesystem-v4.15.squashfs`（1,988,018,176 字节）
- squashfs SHA256：`eb74ae8e4d1123eb4f7643b06561d5c66f35d207c85cfd869240d9d417492f47`
- 启动：El Torito BIOS（`isolinux/isolinux.bin`）+ UEFI（`boot/grub/efi.img`）
- 卷标：`NOVAOS_V4`

## 本轮修复清单

1. 控制中心点击空白、失焦、15 秒空闲自动收回；悬浮恢复键闲置自动缩小。
2. 所有应用面板右上角新增真正的关闭 ❌；清空对话/清屏改用垃圾桶图标。
3. 主屏应用区只显示最近使用的 4 个应用，其余在「全部应用」。
4. Wine 兼容层安装修复：正确的 Debian multiarch 库路径、镜像回退、
   后台安装 + 实时进度、安装后自动验证版本。

## 验证记录

- `nova-compat install-wine-persist`：下载 12 个 deb（99MB），解包后
  `wine-8.0 (Debian 8.0~repack-4)` 验证通过。
- 后端异步接口：POST → `running:true` → 轮询到解包 → `ok:true`。
- `node --check shell/app.js`、`python3 -m py_compile server.py` 通过。
- 无头 Chromium 渲染：主屏 4 个最近应用、红色关闭 ❌、兼容层面板显示 Wine 8.0。
- rootfs 关键文件 `etc/shadow` 748 字节、`etc/passwd` 1243 字节，未损坏。
- ISO El Torito 目录同时包含 BIOS 与 UEFI 引导项。

## 已知限制

- Wine 8.0 为 64 位包，32 位 Windows 程序还需要 i386 运行库，当前镜像未内置。
- 若未创建持久化数据盘，Wine 与已装应用在重启后会消失（界面已明确提示）。
- 当前构建环境没有可用的 QEMU/OVMF，未重新录制完整开机视频；启动链与
  v4.13/v4.14 相同，未改动内核、initrd 与引导器。
