# ploxOS v4.30 (Nexus) 发布说明

发布日期：2026-12-19

## 本次变更
1. **修复应用中心不显示应用市场安装的应用**：应用中心现合并系统 `/usr/share/applications` 桌面入口与 `/opt/nova-apps` 解包应用，后端 `/api/apps?fresh=1` 支持强制刷新，应用市场安装/卸载后自动失效缓存；新增“已安装应用”分组、“系统/已安装”标签和“刷新应用列表”按钮，应用中心打开期间每 4 秒检查更新。
2. **WineHQ Staging 11.10 实测**：使用独立 Wine 数据盘与前缀成功安装并启动 **7-Zip 25.01 x64**，验证 Windows 应用安装链路可用。
3. **版本升级**：系统版本、桌面关于/登录页、`update.json` 全部更新到 v4.30。

## 真实虚拟机验证
- 环境：QEMU q35 + TCG，2048 MB 内存，2 vCPU，1920×1080，`ploxOS-v4.30-amd64.iso` 冷启动。
- 桌面启动正常：`screenshots/v4.30/v4.30-00-desktop.png`。
- 应用市场 API 安装 `gnome-mines`（action=install，started=true）后，应用中心“已安装应用 · 来自应用市场与系统 · 5 个”显示：Htop、Onboard、Mines、Vim、Winetricks；Mines 带“系统”标签（截图：`screenshots/v4.30/v4.30-00-app-center-mines.png`）。
- tty1 控制台执行独立前缀脚本：`wine --version` → `wine-11.10 (Staging)`；`wine /mnt/share/7ZINST.EXE /S` → `INSTALL_RC=0`；`drive_c/Program Files/7-Zip/` 存在 `7zFM.exe`、`7zG.exe`、`7z.dll` 等；启动 `7zFM.exe`（PID 6701）后桌面显示 7-Zip 图形窗口（截图：`screenshots/v4.30/v4.30-01-win7z-fm.png`、安装日志 `screenshots/v4.30/v4.30-02-win7z-install-log.png`）。

## 下载与校验
- `ploxOS-v4.30-amd64.zip`：3,149,902,018 bytes
  SHA256：`2e2393b75cf28b99b5929fcfe33eeb7f335b44981450363bd926e5d35b06898d`
- `ploxOS-v4.30-amd64.iso`：3,149,901,824 bytes
  SHA256：`c2747cf1337dd54335974a99f2cb9f88a44e520d120a589e220b6322054bf9d4`
- `filesystem-v4.30.squashfs`：2,962,112,512 bytes
