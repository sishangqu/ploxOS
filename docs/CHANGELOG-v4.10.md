# ploxOS v4.10 更新说明

发布日期：2026-12-12（桌面增强修订版）  
版本：ploxOS v4.10 · Aurora  
基线：Debian GNU/Linux 12 amd64 Live

## 2026-12-12 桌面增强：文件默认应用、视频全屏、灵动岛

- 文件管理器不再把所有文件都交给文档编辑器。双击时按扩展名分发：图片进入内置图片查看器，视频进入视频播放器，音乐进入音乐播放器，文本/代码进入文本编辑器，PDF/文档/表格交给系统默认应用，未知类型走 `xdg-open`；桌面文件图标也使用同一套分发逻辑。
- 新增“默认应用”管理页，可从文件管理器工具栏的齿轮或设置页进入；图片、视频、音乐、文本、PDF、文档、表格、压缩包可分别选择处理器，设置保存在 `localStorage['nova.defaults']`。
- 新增内置“图片”应用和图片查看器；新增 `/api/fs/raw` 原始文件流接口，图片、音频和视频可从用户目录直接读取，接口限制在 `/home`、`/tmp`、`/media`、`/mnt`、`/opt`、`/usr/share`。
- 视频播放器改为自定义全屏（`.panel.video-fs`），不再依赖 WebKitGTK 原生视频全屏，避免进入全屏后黑屏；支持按钮、`F` 键进入，`Escape` 或“退出全屏”退出。
- 音乐播放器改为全局 `<audio>`，关闭音乐面板后继续播放；播放/暂停、上一首/下一首、进度条和播放列表保留。
- 顶部新增“灵动岛”：无应用且无音乐时收缩为小胶囊；打开应用时显示应用名和“正在使用”；音乐真正播放过后展开显示曲名、播放状态、上一首/播放/下一首和进度条，关闭音乐面板后仍留在顶部。灵动岛 `z-index:96`，高于普通面板与控制中心。

## 2026-12-12 修订：修复大容量磁盘被误报“小于 8 GB”

- 现象：安装向导能正确列出 21.5GB 的 `/dev/sda` 并显示“可安装”，但点击下一步提示“无法读取分区方案：磁盘小于 8 GB”。
- 原因：磁盘列表用 `lsblk` 从 sysfs 读取容量，普通用户可读；分区方案却用 `blockdev --getsize64 /dev/sda`，而 Live 中 `/dev/sda` 通常是 `root:disk 660`，桌面后端以 `nova` 普通用户运行，打不开设备节点，容量被当成 0。
- 修复：`_disk_size_mb()` 改为优先 `blockdev`，失败后回退 `lsblk -b -dno SIZE`，最后回退 `/sys/class/block/<name>/size`；只有三条路径都失败才报“无法读取磁盘容量”，不再把 0 误报成“小于 8 GB”。
- 单元验证：模拟 `blockdev` 权限失败、`lsblk` 返回 23068672000 字节时，21.5GB 磁盘正确得到三分区方案（约 11.8GB 根分区 + 9.2GB 数据分区）。

## 本次重点：安装链路精修

- 镜像内新增“目标系统专用”的普通 initrd，约 112MB，不再复用带 `boot=live` 逻辑的 Live initrd。
- 安装器优先复制 `/usr/lib/novaos/initrd.img`，目标系统启动不再依赖 live-boot；只有预置文件缺失时才回退到随系统复制的 initrd 或 `mkinitramfs`。
- 安装器在写入分区表前执行 `cd /`，枚举目标磁盘全部分区，先用 `fuser -km` 清理占用进程，再用 `findmnt` 找到所有挂载点逐个 `umount -R`，失败时 `umount -l`，以支持在同一块磁盘上重复安装。
- 安装界面增加阶段进度条，实时显示“写入分区表、格式化、复制系统、写入 fstab、准备 initrd、安装 UEFI 引导、收尾”等阶段。
- 磁盘列表过滤 `zram`、`loop`、`sr` 等非目标设备，避免误选。
- 安装提示改为使用镜像内置普通 initrd，通常 4–6 分钟完成。

## 磁盘结构

- GPT 三分区：`NOVAEFI` 512MB、`NOVAOS` 根分区、`NOVAOS-DATA` 数据分区。
- 根分区取磁盘容量 55%，限制 8–32GB；数据分区为剩余空间且至少 4GB。
- `/home`、`/opt` 通过 bind 挂载到 `/data/home`、`/data/opt`。
- 磁盘小于 12GB 时回退单根分区。

## 安装引导

- GRUB 菜单：`ploxOS v4.10 (Aurora)`、verbose、`Install Guide`。
- 选择 Install Guide 后，桌面自动打开安装应用；支持磁盘选择、分区方案预览、输入 `ERASE` 确认、阶段进度和实时日志。
- 安装完成后可直接重启进入已安装系统。

## 系统承压

- `nova-zram` 继续提供压缩交换；2GB 内存 QEMU 实测 zram0 约 900MB、Swap 979Mi。
- 设置页“系统压力测试”接口保留；12 秒测试返回峰值 CPU/内存与退出码。
- 前一轮 v4.10 安装实测结果：`{"ok": true, "running": false, "elapsed": 29, "duration": 12, "peak_cpu": 53, "peak_mem": 35, "code": 0, "done": true}`。

## 本次验证（2026-12-10）

测试环境：QEMU q35，2 vCPU，2048MB 内存，OVMF UEFI，20GB qcow2 磁盘。

- 在已安装过 ploxOS 的磁盘上重新安装成功。安装前 `/home`、`/opt` 仍占用数据分区，安装器的 `fuser -km` 与全挂载点卸载逻辑正常执行，未再出现 `/dev/vda3 is mounted` 或 `apparently in use by the system`。
- 分区：`/dev/vda1` 512MB vfat `NOVAEFI`；`/dev/vda2` 11GB ext4 `NOVAOS`；`/dev/vda3` 8.5GB ext4 `NOVAOS-DATA`。
- 安装后 `/boot/initrd.img` 指向 `/boot/initrd.img-6.1.0-50-amd64`，大小 112MB；`grep -a -c boot=live /boot/initrd.img` 返回 `0`。
- 无 ISO 冷启动成功，进入 v4.10 桌面；桌面存储显示 3.7GB/10.7GB（34%）。
- `/home`、`/opt`、`/data` 均挂载在 `/dev/vda3`，数据分区 8.3GB、已用约 4.8MB（1%）。
- `free -h`：内存 1.9Gi，Swap 979Mi；`zram0` 约 900MB。
- 在 `/home/nova/persist-test` 创建文件后重启，文件仍存在，确认 `/home` 持久化生效。

## 本次桌面验证（2026-12-12）

- 用最终 ISO 在 QEMU q35、2 vCPU、2048MB 内存、OVMF UEFI 下冷启动，正常进入 Live 桌面；顶部灵动岛以收缩态显示，应用行包含新增的“图片”应用。
- 用与镜像同源的桌面前端做自动化回归：文件管理器双击 PNG 打开内置图片查看器；默认应用页显示 8 类处理器；音乐播放后关闭面板，音频继续播放且灵动岛保持音乐展开；视频自定义全屏类生效，按 `Escape` 可退出全屏，未调用原生全屏。
- 说明：自动化回归使用 Chromium 内核验证前端交互；镜像内实际 WebKitGTK 的桌面启动已实测，视频全屏黑屏修复采用不依赖原生全屏的实现路径。

## 已知限制

- 安装版目前只写 UEFI 引导；Live ISO 支持 UEFI/BIOS 双启动。
- PDF、文档、表格仍依赖系统内的 Evince、AbiWord、Gnumeric；镜像未内置这三者的替代查看器。
- 默认用户 `nova`、密码 `nova`，并配置免密 sudo；这是演示镜像策略，正式使用前应修改。
- 压力测试为短时演示性质，不替代专业压测工具。
- 本次重复安装测试通过的是与最终 ISO 相同的 squashfs 和安装器；测试镜像额外带自动安装菜单项，最终交付 ISO 的菜单保持正式三项。

## 校验

```text
文件：ploxOS-v4.10-amd64.iso
大小：约 1.7GB（1,801,322,496 字节）
SHA256：29fa0625fa74ae00e8b52056cd591d89e6370c31562f85f2344fe87b692920bc
```

## 截图

见同目录 `preview-v4.10/`：

- `01-installed-desktop.png`：安装后首次进入桌面
- `02-reboot-desktop.png`：重启后的桌面
- `03-disk-layout.png`：`lsblk` 分区与挂载
- `04-initrd-no-live.png`：initrd 不含 `boot=live`
- `05-storage-swap.png`：`/home`、`/opt`、`/data` 与 Swap
- `06-persistence-after-reboot.png`：重启后 `persist-test` 仍在
- `07-installer-start.png`：安装器启动与分区预览
- `08-installer-progress.png`：安装复制阶段进度
- `09-initrd-size.png`：initrd 实际大小 112MB

### 桌面增强截图

见同目录 `preview-v4.10-desktop/`：

- `01-live-desktop.png`：最终 ISO 在 QEMU/OVMF 下启动的 Live 桌面，顶部灵动岛为收缩态
- `02-file-manager.png`：文件管理器按类型显示文件，工具栏带“默认应用”入口
- `03-default-apps.png`：8 类文件默认应用配置
- `04-video-fullscreen.png`：视频自定义全屏，退出按钮可见
- `05-music-island.png`：关闭音乐面板后音乐继续播放，灵动岛保持展开
