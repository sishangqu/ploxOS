# ploxOS v4.17 · Dock — 变更记录

发布日期：2026-12-13

## 本版重点：U 盘面板升级为完整「磁盘管理」

原来的「U 盘」只做自动挂载与弹出。本版把它升级成系统级磁盘管理，并把所有危险操作收进统一的确认与保护流程。

### 磁盘与分区总览

- 读取 `lsblk` 的 `PTTYPE / RO / VENDOR / SERIAL / TRAN / MODEL`，同时展示整盘与所有分区，未格式化的空分区也会列出。
- 识别 GPT / MBR / 无分区表，显示每个盘的型号、容量、总线（USB / SATA / NVMe）、分区数量。
- 标记「可移动 / 内置 / 系统盘·已锁定」；`/`、`/boot`、`/boot/efi`、Live 挂载所在的设备受保护，不显示破坏性按钮。

### 支持的操作

| 操作 | 说明 |
| --- | --- |
| 重建 GPT | `parted mklabel gpt` 后自动创建一个 1MiB–100% 的主分区 |
| 重建 MBR | `msdos` 分区表 + 一个 primary 分区 |
| 格式化 | ext4 / FAT32 / exFAT / NTFS / swap |
| 卷标 | 按文件系统调用 `e2label` / `fatlabel` / `exfatlabel` / `ntfslabel` |
| 检查 | `e2fsck -f -n`、`fsck.vfat -n`、`fsck.exfat`、`ntfsfix` |
| 擦除 | `wipefs -a` 清除文件系统/分区表签名 |
| SMART | `smartctl -a`，读取健康状态、温度、通电时间等 |
| 弹出整盘 | 先卸载全部子分区，再 `udisksctl power-off`，失败回退 `eject` |
| 挂载 / 卸载 | 优先 `udisksctl`（用户态、无需 root），失败回退 `sudo mount/umount` |

### 安全设计

- 危险操作必须输入设备名（`sda` / `sda1`）确认，且由后端二次校验，不能只靠前端。
- 系统盘与 Live 运行盘受保护，后端直接拒绝格式化/擦盘/重建分区表。
- 格式化前自动卸载；分区表重建前卸载整盘的所有子分区。
- 所有操作返回真实命令输出与错误，不再用“成功”掩盖失败。

### 修复

- 修复后端工具探测只查当前 `PATH`、找不到 `/usr/sbin/mkfs.vfat` 等工具的问题。现在显式检查 `sbin` 目录，格式化 FAT32 可正常完成。
- 修复整盘设备信息查询遗漏（对 `/dev/sda` 重建分区表时取不到 `mountpoint` 导致异常）。
- 原生 `prompt()` 在 WebKitGTK 中不弹窗，全部换成应用内模态框，支持 Enter 确认、Escape/遮罩取消。

## 真实虚拟机验证（非无头渲染）

在 QEMU 中挂载 256MB USB 存储，从 ISO 真实启动，通过系统内 API 与图形面板完成：

1. `mklabel gpt` 成功，生成 `/dev/sda1`（254MB）。
2. `mkfs.vfat -F 32 -n PLOXUSB` 成功，`lsblk` 显示 `vfat FAT32 PLOXUSB`。
3. `udisksctl` 挂载到 `/media/nova/PLOXUSB`，写入 `hello.txt` 成功。
4. 卸载后 `fsck.fat` 检查通过：`2 files, 2/512146 clusters`，再重新挂载成功。
5. 图形「磁盘管理」面板显示 `QEMU HARDDISK · 256MB · USB · GPT · 1 个分区`、`sda1 · vfat · PLOXUSB · 已挂载`，并可使用格式化/检查/卷标/擦除等按钮。

截图见交付包 `screenshots/`。

## 版本

- 产品名：ploxOS
- 版本：v4.17
- 代号：Dock
- 基础：Debian GNU/Linux 12 + Linux 6.1
- 架构：x86_64
- 桌面：WebKitGTK + Python 后端 + 原生 HTML/CSS/JS
- 本地 AI：Qwen2.5-0.5B-Instruct（Q4_0）+ llama.cpp，离线

## 升级说明

- 从 v4.16 升级可直接替换 ISO；持久化分区 `NOVAOS-DATA` 不受影响。
- 安装器仍会清空目标磁盘，操作前请备份。
- Live 默认用户 `nova`，密码 `nova`。
