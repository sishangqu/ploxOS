# ploxOS v4.28 发布说明

- 版本：ploxOS v4.28 (Nexus) · x86_64 Live / 安装版
- 基线：Debian GNU/Linux 12 (bookworm)，内核 6.1.0-50-amd64
- 构建日期：2026-12-18

## 本次新增
1. **蓝牙**：rootfs 预装 BlueZ 5.66（`bluez`：`bluetoothctl`、`bluetoothd`）与 `rfkill`，启用 `bluetooth.service` 开机自启；设置中心“蓝牙”完整面板接入真实 BlueZ 后端，可显示适配器状态、已配对设备，并提供扫描、配对、连接、断开、信任、移除与适配器电源控制。真实虚拟机内实测 `bluetoothctl: 5.66`、`/usr/sbin/bluetoothd` 存在且服务已启用；虚拟机未透传实体蓝牙硬件，面板显示“不可用”及无可用控制器提示（提示文案仍带安装 bluez 建议，但 BlueZ 5.66 实际已预装；真实硬件需透传蓝牙控制器或在实体机上使用）。
2. **Wine 兼容层**：预装 Debian Wine 8.0（`wine64` + `wine32:i386`）与 `winetricks`、`7zip`，保留设置中心「兼容层」组件安装面板（微软核心字体、VC++ 运行库等）、前缀隔离/备份/重置及 PE 32/64 位检测。

## Windows 版微信 4.2.1 真实虚拟机安装测试
- 测试包：微信官方 Windows 4.2.1 安装包 `WeChatWin_4.2.1.exe`（248 MB，PE32 NSIS，内含 64 位 `Weixin.exe`）。
- 测试环境：真实 QEMU 虚拟机（q35 / TCG / 2 GB RAM / 2 vCPU），ploxOS v4.28 Live ISO，1920×1080 真实 Xorg 桌面，Debian Wine 8.0。
- 关键发现：Live 根分区 overlay 默认是内存 tmpfs（`size=50%`），2 GB 内存的虚拟机仅 984 MB；Wine 8 新建 64 位前缀约占 1.3 GB，首次测试时被写满，Wine 报 `could not load kernel32.dll, status c0000135` 且注册表保存失败。给虚拟机挂载一块 5 GB ext4 磁盘并把 `WINEPREFIX` 指向该磁盘后问题消失。建议在 8 GB 以上内存机器使用 Live 模式，或把 Wine 前缀放在数据盘/安装后的持久化分区。
- 安装结果（`WINEPREFIX=/mnt/winedisk/wine-wechat`，`WINEARCH=win64`，`WINEDLLOVERRIDES=mscoree,mshtml=`）：
  - `wine --version` → `wine-8.0 (Debian 8.0~repack-4)`；
  - `wineboot -u` 生成前缀（system32/kernel32.dll 存在；命令因后台服务等待在 240 s 超时，但前缀已可用）；
  - `wine cmd /c echo WINE_CMD_OK` → `WINE_CMD_OK`，返回码 0；
  - `wine WeChatWin_4.2.1.exe /S` → 返回码 0，安装完成；
  - 安装产物：`/mnt/winedisk/wine-wechat/drive_c/Program Files/Tencent/Weixin/Weixin.exe`，安装后前缀约 2.2 GB。
- 启动结果：`wine Weixin.exe` 可拉起进程，但微信自带的 `crashpad_handler.exe` 在 Wine 8.0 下触发 Wine “Program Error” 崩溃对话框，未能进入登录界面；属于当前 Debian Wine 8.0 与微信 4.2.1 的兼容性限制，安装环节本身成功。若需实际使用微信，建议升级 WineHQ 9.x/10.x 或使用 Windows 虚拟机/实体机。安装与启动日志见 `screenshots/v4.28/v4.28-wechat-wine-test.log` 与截图 `v4.28-02-wechat-crashpad-wine8.png`。

## 校验值
- ZIP：`d5226ce048876f19ad08c8233cd2101a330b3d0bc501d8c1af661cd32a026a36`（3,348,402,370 bytes）
- ISO：`7e0af404d6f3f1cbb33aee3704e959aeab8d689538ba5e74dcbcf308b64795d6`（3,348,402,176 bytes）
