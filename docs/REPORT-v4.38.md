# ploxOS v4.38 (Vega) 构建与验证报告

## 版本主题
- 版本：v4.38 Vega
- 目标：按 v4.37 审计清单完成最小闭环——安装版 swapfile 真休眠、锁屏独立壁纸、互传三项能力核实、保密箱流式加密进度、分屏布局锁、`/etc/issue` 与版本标识修正。

## 完成内容
1. **安装版 swapfile 真休眠**：`novaos-install` 自动创建 swapfile（内存 105%，2GB–24GB，保留 ≥1536MB 可用空间），写入 fstab、`/etc/initramfs-tools/conf.d/resume`，计算 `resume_offset` 并注入 GRUB linux 命令行；`ploxos-power-sleep` 在磁盘休眠前自动 `swapon /swapfile`。现有 prebuilt initrd 已含 `resume` 脚本并解析 `resume=` / `resume_offset=`，无需另行重建 initrd。Live ISO 无持久 swap 时仍按原逻辑降级锁屏息屏。
2. **锁屏独立壁纸**：`LOCK_LOOK` 启动时读取 `SET_PREFS.lockWallpaper`；设置 → 安全修改锁屏壁纸时同步写回 `SET_PREFS.lockWallpaper` 并持久化，独立于桌面壁纸。
3. **文件互传三项能力**：核实 `plox_transfer.py` 已实现固定端口/绑定网卡（`update_settings` + 前端「互传网络设置」）、断点续传（precheck offset + `.resume-<tid>.part` + `X-Plox-Offset` / `X-Plox-Total-Size`）、文件夹自动打包 zip（`send_file` + 前端「发送当前文件夹」），并完成集成回归。
4. **保密箱流式加密**：`_vault_add_file.prog()` 增加 `live_done` 与基于已加密+当前分片字节的 `pct`（运行时封顶 99），完成后同步；修复大文件进度条停在旧值/不准。废弃入口 `_vault_blob_encrypt` 改为 1MB 分块流入 openssl；`_vault_encrypt_stream` 维持分块流式 + HMAC。
5. **分屏布局锁**：`layoutSoon()` 在 `LAYOUT_LOCK` 时递归延后；`action()` 对布局动作在 `LAYOUT_LOCK || dragActive` 时直接丢弃，60ms 去重，统一包进 `withLayoutLock()`；保留 pinTop/pinBottom/close 操作。
6. **版本标识与启动菜单**：rootfs `/etc/issue`、`/etc/issue.net` 为 `ploxOS v4.38 (Vega) — x86_64`；`/etc/os-release` 更新 4.38/Vega；源码、桌面壳、浏览器、`update.json`、ISOLINUX、GRUB、`efi.img` 全部更新 v4.38 (Vega)。
7. **开机动画版本补全**：重绘 Plymouth `logo.png` / `status.png` 为 `VEGA EDITION` / `Starting up · Vega`，重建 initrd（md5 `f973449838ef4b8517b396e3fa86a2d3`，88MB）并同步到 ISO 与 rootfs；Plymouth 与 X11 动画实拍均显示 Vega。

## 构建产物
- squashfs：`NovaOS/v2/filesystem-v4.38.squashfs`，2.4G，zstd level 12。
- ISO：`NovaOS/v2/ploxOS-v4.38-amd64.iso`，2.6G，卷标 `NOVAOS_V4`，BIOS + UEFI 双启动。
- **ISO SHA256：`6d57d692692afa0ecb0d34a70bc74c4343f13ceb276c895326d27b4f94831eeb`**。
- 备份目录：`/home/user/Doubao/ploxOS-backup/v4.38/`（ISO、ZIP、源码/文档 ZIP、SHA256、截图、报告与更新日志）。

## 真机验证（QEMU VNC，非无头）
- 环境：QEMU q35 / TCG thread=multi / 2 vCPU / 2560MB / virtio-vga 1920×1080 / VNC 真实启动。
- 实拍截图（`screenshots/`）：
  - `00-plymouth-boot-vega.png`：Plymouth 开机动画，显示 `VEGA EDITION`、`Starting up · Vega`。
  - `01-x11-splash-vega.png`：X11 启动动画，显示 `VEGA EDITION`、`正在启动 ploxOS... / 正在唤醒桌面 · Preparing desktop`。
  - `02-desktop-vega.png`：进入 ploxOS v4.38 桌面（布局、小组件、Dock 正常）。
  - `03-system-update-vega.png`：设置 → 系统更新页面显示 `ploxOS 4.38`、`ploxOS v4.38 (Vega), based on Debian GNU/Linux 12 · 6.1.0-50-amd64`，当前版本 `4.38`。
- 串口证据（`boot-serial-v4.38.txt`）：ttyS0 登录提示为 `ploxOS v4.38 (Vega) — x86_64`，确认 `/etc/issue` 修复生效。

## 自动化与自测
- 语法检查通过：`bash -n novaos-install`、`sh -n ploxos-power-sleep`、`python3 -m py_compile server.py plox_extras.py plox_transfer.py`、`node --check shell/app.js`、`node --check shell/wm.js`。
- 秘密箱自测：8MB 随机文件 `_vault_encrypt_stream` 加密→`_vault_blob_decrypt_file` 解密内容一致、HMAC 一致、进度回调触发；流式 `_vault_blob_encrypt` 同样解密一致（输出 `VAULT_OK ... progress_calls 2`）。
- 互传集成测试通过：独立接收端 18799；发送端 `update_settings({'port': 18797})` 生效；含子目录文件夹打包为 `sendfolder.zip`（zip 内 2 个文件）成功接收；3MB 文件传输 1MB 后断开，precheck 返回 `offset=1048576`，续传 200 返回 `resumed_from=1048576` 且落盘字节完全一致。
- 锁屏壁纸 API 测试通过：合法图片 set/get 成功；不存在路径被拒绝；`type=default` 重置成功。
- rootfs 依赖确认：`dumpe2fs`、`mkswap`、`filefrag`、`fallocate`、`getconf` 均存在；initrd 解包确认包含 `scripts/local-premount/resume` 与 `usr/bin/resume`；宿主 `filefrag` 对测试文件取偏移成功（616960）。

## 已知限制与未纳入本轮项目
- 宿主环境无可用 loop 设备（`losetup -f: No such device`），未能执行安装器到真实磁盘的完整安装；swapfile/resume 逻辑通过语法检查、依赖核对与 initrd resume 链路核对，真休眠需在安装到磁盘后的系统验证。
- Live ISO 无持久 swap，休眠仍按设计降级为锁屏息屏。
- 审计 P1/P2/P3 中未列入最小闭环的项目（插电/电池双策略、高刷统一帧率、任务栏预览堆叠、Wine 32/64 位与重置 UI、蓝牙无硬件提示、CUPS 真机联调、应用沙箱、SSE/共享内存、Wayland 验证、官网增量更新闭环）保持原状，留待后续版本。
