# ploxOS v4.38 (Vega)

基于 v4.37 (Lumen)，按源码与 rootfs 审计清单完成 v4.38 最小闭环：真休眠、锁屏壁纸、互传能力核实、保密箱流式加密进度、分屏布局锁与版本标识修正。

## 1. 安装版 swapfile 与磁盘真休眠
- `novaos-install` 在目标系统写入 fstab 后自动创建 swapfile：容量按内存的 105% 计算（下限 2GB、上限 24GB，并保留至少 1536MB 目标分区可用空间）。
- `fallocate` / `dd` 创建、`chmod 600`、`mkswap`，追加 `/swapfile none swap sw 0 0`；通过 `filefrag -v` 取首个 extent 物理偏移，按 ext4 block size 与系统页大小换算 `resume_offset`，写入 `/etc/initramfs-tools/conf.d/resume`，并把 `resume=UUID=<root> resume_offset=<offset>` 注入 3 个 GRUB 启动项的 linux 命令行。
- `ploxos-power-sleep` 在磁盘休眠前若发现 `/swapfile` 存在但未激活，会自动 `swapon /swapfile`，随后优先 `systemctl hibernate`，失败回退 `/sys/power/state`。
- 已核实现有 prebuilt initrd 含 `scripts/local-premount/resume` 与 `usr/bin/resume`，能解析命令行 `resume=*` / `resume_offset=*`；安装后无需另行重建 initrd。Live ISO 无持久 swap 时仍按原逻辑降级为锁屏息屏。

## 2. 锁屏独立壁纸与设置同步
- 启动时 `LOCK_LOOK` 读取 `SET_PREFS.lockWallpaper`，独立于桌面壁纸渲染锁屏。
- 设置 → 安全中更换锁屏壁纸时调用 `refreshLockLook()` 并同步写回 `SET_PREFS.lockWallpaper` 与持久化配置，重启后保持。

## 3. 文件互传三项能力
- 源码核对确认 `plox_transfer.py` 已支持：固定端口 / 绑定指定网卡（`update_settings`，前端「互传网络设置」）、大文件断点续传（`precheck` 返回 offset、`.resume-<tid>.part`、`X-Plox-Offset` / `X-Plox-Total-Size`）、发送文件夹自动打包 zip（`send_file`，前端「发送当前文件夹」）。
- 本轮完成集成回归：独立接收端监听 18799，发送端 `update_settings({'port': 18797})` 生效；含子目录文件夹打包为 `sendfolder.zip` 并完整接收；3MB 文件传输 1MB 后断开，`precheck` 返回 `offset=1048576`，续传响应 `resumed_from=1048576` 且落盘 SHA/字节完全一致。

## 4. 保密箱流式加密与进度回传
- `_vault_add_file.prog()` 增加 `live_done` 与基于已加密+当前分片字节计算的 `pct`（运行时封顶 99），完成后同步 `live_done` 与 `pct`，修复大文件进度条停在旧值/不准的问题。
- 废弃入口 `_vault_blob_encrypt` 由整文件 `openssl` 管道 `communicate(input=...)` 改为 1MB 分块写入的流式实现。
- `_vault_encrypt_stream` 维持 1MB 分块写 openssl 管道并计算 HMAC，异步任务轮询回传进度；自测 8MB 随机文件加解密内容一致、HMAC 一致、进度回调触发。

## 5. 分屏布局锁与拖拽防抖
- `wm.js` 的 `layoutSoon()` 在 `LAYOUT_LOCK` 期间递归延后；`action()` 对 pinTop/pinBottom/close 之外的布局动作，在 `LAYOUT_LOCK || dragActive` 时直接丢弃，60ms 内重复动作去重，并统一包在 `withLayoutLock()` 中。
- 拖拽结束后的自动铺屏与快捷键/按钮分屏不再发生竞争算错尺寸。

## 6. 版本标识与启动菜单
- rootfs `/etc/issue`、`/etc/issue.net` 修正为 `ploxOS v4.38 (Vega) — x86_64`；`/etc/os-release` 更新 `NOVAOS_VERSION="4.38"`、`NOVAOS_CODENAME="Vega"`。
- 源码、桌面壳、浏览器、更新清单、`update.json`、ISOLINUX、GRUB 及 `efi.img` 内菜单文案统一为 v4.38 (Vega)。
- 重新生成 rootfs squashfs 与 BIOS/UEFI 双启动 ISO。


## 7. 开机动画版本标识同步（构建时补全）
- 重绘 Plymouth 开机主题 `logo.png` 与 `status.png` 中的版本标识：`LUMEN EDITION` → `VEGA EDITION`，`Starting up · Lumen` → `Starting up · Vega`，与 X11 启动动画（`Starting up · Vega`）保持一致。
- 用更新后的主题文件、`/etc/os-release` 与 `/etc/issue` 重建 initrd（prefix + zstd main cpio），并同步更新 `NovaOS/v2-iso/live/initrd.img`、rootfs `/boot/initrd.img-6.1.0-50-amd64`、`/usr/lib/novaos/initrd.img`；随后重新生成 squashfs 与最终 ISO。
