# ploxOS v4.30 更新日志

发布日期：2026-12-19
基线：v4.29 (Nexus) / Debian GNU/Linux 12 (bookworm) x86_64

## 应用中心修复
- 根因：应用市场通过 APT 安装的软件入口写入 `/usr/share/applications/*.desktop`，后端 `/api/apps` 虽返回 `system` 列表，但桌面前端 `loadExternal()` 只读取 `custom`（`/opt/nova-apps`），忽略了 `system`；并且桌面入口扫描有 8 秒缓存，应用中心打开后也不会主动刷新。
- 后端：`/api/apps` 支持 `?fresh=1` 清空应用扫描缓存；`custom` 与 `system` 上限均提升到 200；应用市场安装/卸载任务开始和结束时主动刷新缓存。
- 前端：`loadExternal(force=false)` 合并系统入口并按名称/可执行文件去重，过滤已由内置应用覆盖或内部辅助入口；应用中心新增“已安装应用 · 来自应用市场与系统”分组、“系统/已安装”来源标签与“刷新应用列表”按钮；打开应用中心、市场任务完成时强制刷新，保持打开时每 4 秒同步一次。
- 验证：真实 QEMU v4.30 中通过 `/api/market/install` 安装 `gnome-mines`，应用中心立即显示 Mines（以及 Htop、Onboard、Vim、Winetricks），截图 `screenshots/v4.30/v4.30-00-app-center-mines.png`。

## Wine 11.10 实测 Windows 应用
- 环境：QEMU q35 + TCG，2048 MB 内存，2 vCPU，1920×1080，Live ISO 冷启动；独立 ext4 Wine 数据盘 `WINEDISK` 挂载 `/mnt/win`。
- 版本：`wine --version` 输出 `wine-11.10 (Staging)`（WineHQ Staging，amd64 + i386）。
- 应用：**7-Zip 25.01 x64** (`7z2501-x64.exe`)。
- 独立前缀：`WINEPREFIX=/mnt/win/wine-7zip`，`WINEARCH=win64`，`WINEDLLOVERRIDES=mscoree,mshtml=`，静默安装 `wine /mnt/share/7ZINST.EXE /S`，返回码 `INSTALL_RC=0`；`drive_c/Program Files/7-Zip/` 生成完整文件（`7zFM.exe`、`7zG.exe`、`7z.dll` 等）。
- 启动验证：`wine .../7zFM.exe` 成功打开真实 7-Zip 图形主窗口（截图 `screenshots/v4.30/v4.30-01-win7z-fm.png`，安装日志截图 `screenshots/v4.30/v4.30-02-win7z-install-log.png`）。
- 说明：7-Zip 与 Wine 前缀位于测试用独立数据盘，不写入系统镜像；镜像内保留 WineHQ Staging 11.10 与 Winetricks 组件安装能力。

## 版本与体积
- 版本标识升级为 **v4.30 (Nexus)**：系统版本、PLOX Update 配置、桌面关于/登录页同步更新。
- rootfs.squashfs：2,962,112,512 bytes；ISO：3,149,901,824 bytes；zip：3,149,902,018 bytes。
