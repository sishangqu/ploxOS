# ploxOS v4.28 更新日志

## 蓝牙支持
- rootfs 预装 BlueZ 5.66（`bluez` / `bluez-utils`：`bluetoothctl`、`bluetoothd`）与 `rfkill`。
- 启用 `bluetooth.service` 开机自启；设置中心蓝牙完整面板接入真实 BlueZ 后端：
  - 开关蓝牙、扫描附近设备、配对 / 连接 / 断开 / 信任 / 移除设备；
  - 显示适配器状态、已配对设备列表与设备详情。
- 无实体蓝牙硬件的虚拟机中，面板显示“不可用 / 没有可用的蓝牙控制器”，真实吸附/配对需在实体机或透传蓝牙硬件的虚拟机中进行。

## Wine 兼容层增强
- 预装 Debian Wine 8.0（`wine64` + `wine32:i386`）、`winetricks` 与 7zip，开箱即可运行 32/64 位 Windows 程序及一键安装微软核心字体、VC++ 运行库等组件。
- 兼容层面板支持前缀隔离、备份与重置；PE 32/64 位检测与 i386 架构库提示。

## Windows 版微信 4.2.1 真机安装测试
- 官方 Windows 版微信 4.2.1（`WeChatWin_4.2.1.exe`，248 MB，内含 64 位 `Weixin.exe`）。
- 在 ploxOS 真实 QEMU 虚拟机（2 GB RAM，Xorg 1920×1080）中完成静默安装：安装返回码 0，产物为 `C:\Program Files\Tencent\Weixin\Weixin.exe`，前缀约 2.2 GB。
- 测试发现 Live 模式默认根 overlay 为 `size=50%` 内存 tmpfs，2 GB 虚拟机仅 984 MB，不足以容纳 Wine 8 前缀（约 1.3 GB）；测试中改用 5 GB ext4 数据盘作为 Wine 前缀目录。建议低内存机器将 Wine 前缀放到持久化数据盘。
- 启动验证：`Weixin.exe` 可启动但 `crashpad_handler.exe` 在 Wine 8.0 下崩溃并弹出 Program Error，未进入登录界面；建议后续升级 WineHQ 9.x/10.x 或使用 Windows 环境。

## 版本
- 系统版本：ploxOS v4.28 (Nexus)
- 基线：Debian GNU/Linux 12 (bookworm) · x86_64
