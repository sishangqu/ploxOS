# ploxOS v4.42 (Vega) 测试报告

日期：2026-12-22

## 本次优化：任务栏高亮更明显、图标向上“跳出来”
1. **重新实现任务栏图标按钮（`DockButton`，cairo 自绘）**
   - 所有底部栏图标固定 48×52 点击区，切换运行/聚焦状态时不会推动相邻图标。
   - **聚焦应用**：图标从 40px 放大到 46px，并向上顶到任务栏顶部；增加蓝白渐变高亮底板、1.8px 蓝色描边和 26×3.4px 加粗下划线。
   - **运行中应用**：图标从 40px 放大到 43px 并上浮，显示浅蓝色圆角底板和短指示条。
   - 悬停普通图标时显示浅色底；任务视图图标（desk）修正为在按钮中居中绘制（此前偏在左上角）。
   - 固定栏（应用中心、应用市场、文件、终端、浏览器、设置）与右侧非固定窗口按钮使用同一套高亮绘制，颜色、描边、下划线一致。
   - 多窗口计数徽标保留在图标右上角。
2. **任务栏高度与布局适配**
   - 底部任务栏高度由 48px 调整为 52px，为放大/上浮图标和下划线留出空间。
   - 同步修改 `ploxOS/desktop-v2/openbox-rc.xml`（工作区底部让位 52px，rootfs `/usr/lib/novaos/openbox-rc.xml`）与 `server.py` 铺屏底部保留 52+10px。
3. **修复底部原生气泡提示被屏幕裁切的问题**
   - 底部任务栏按钮不再使用 GTK 原生 tooltip（在 52px 高度下会出现在屏幕外，只露出黑色矩形）。
   - 移除任务栏按钮的 tooltip 文案以及仅为 tooltip 服务的 15 秒 `/api/desk` 轮询；窗口按钮仍保留悬停缩略预览弹窗。
4. **版本号**：源码、rootfs 与 ISO 引导配置统一提升为 v4.42 (Vega)；`update.json` 写入 4.42 更新说明。

## 真机验证（QEMU，非无头渲染）
- 启动参数：`qemu-system-x86_64 -machine q35 -accel tcg,thread=multi -cpu max,-smap,-smep -m 3072 -smp 2 -cdrom NovaOS/v2/ploxOS-v4.42-amd64.iso -boot d -vga none -device virtio-vga,xres=1920,yres=1080 -device qemu-xhci -device usb-tablet -vnc 127.0.0.1:4 -nic user,model=e1000`。
- 桌面（`01-desktop-v4.42.png`）：7 个底部图标居中对齐，互不相同，无窗口时均为普通态。
- 打开应用市场（`02-market-focused-v4.42.png`、`05-dock-focused-solo-zoom-v4.42.png`）：橙色市场图标明显放大、上浮到任务栏顶部，蓝白高亮底板、蓝色描边和加粗下划线清晰可见；其余图标保持原尺寸，位置无移动。
- 再打开文件（`03-file-focused-market-running-v4.42.png`、`04-dock-run-focus-zoom-v4.42.png`）：文件/应用市场左右铺屏；文件图标聚焦弹起并带蓝色描边与下划线；应用市场图标回落到“运行中”态（轻微上浮、浅蓝底板、短指示条）；右侧无重复固定应用图标。
- 鼠标悬停/点击后移开无黑色裁切 tooltip 残留。
- QEMU 串口日志无内核 Oops / BUG / panic / traceback；测试结束已通过 monitor `quit` 正常退出虚拟机。

## 代码级验证
- `python3 -m py_compile server.py nova-taskbar.py plox_extras.py browser/plox_browser.py` 通过。
- `node --check shell/app.js shell/wm.js` 通过。
- `nova-taskbar.py` 已同步 rootfs，`cmp` 确认一致；shell 资源已重新 `gzip -9 -n` 并校验 gzip 完整性。
- 用 chroot Python 3.11 导入新版 `nova-taskbar.py` 并渲染 8 个图标状态（普通 / 运行中 / 聚焦）预览，确认图标缩放、描边、下划线绘制正常。

## 构建产物
- squashfs：2,487,771,136 bytes（mksquashfs zstd level 12，1M block），已清理 rootfs `/tmp /run /var/tmp`、`__pycache__`、`*.pyc` 与 apt 缓存。
- ISO：`ploxOS-v4.42-amd64.iso`，2,676,496,384 bytes（约 2.5 GiB）；El Torito 保留 BIOS isolinux + UEFI GRUB 双引导。

## 校验
- ISO SHA256：`a6a817562e61dfddf67d2727ffb4620064126d2c033a6fdfbe32c8c2841e419c`
- squashfs SHA256：`d8c44bf0ab60495aec23b67618fb6ff10a20bf79531b16a4fa0e25b746cb158d`

## 截图
- `01-desktop-v4.42.png`：v4.42 桌面与普通态图标
- `02-market-focused-v4.42.png`：应用市场聚焦弹起（全屏窗口）
- `03-file-focused-market-running-v4.42.png`：文件聚焦 + 应用市场运行中并排铺屏
- `04-dock-run-focus-zoom-v4.42.png`：底部任务栏放大（运行中 / 聚焦对比）
- `05-dock-focused-solo-zoom-v4.42.png`：单应用聚焦放大细节
- `boot-serial-v4.42.log`：QEMU 启动串口日志