# ploxOS v4.41 (Vega) 测试报告

日期：2026-12-22

## 修复内容
1. **运行窗口任务栏图标不再全部退化成紫色应用中心图标**
   - 根因：Web 窗口上报给原生 GTK 任务栏的 `name` 是中文应用名（如「应用市场」「演示文稿」「文件」），而 `nova-taskbar.py` 的 `kind_map` 只识别 `files / terminal / browser / settings / market / apps / editor / devtools / printer` 等英文键，其余全部落入 `else: kind = "nova"`。
   - 修复：
     - `shell/wm.js` 的 `reportWM()` 为每个窗口补充 `app_id: w.app.id || ''`；
     - `server.py` 的 `wm_report()` 清理并保留 `app_id`（最长 40 字符）；
     - `nova-taskbar.py` 新增 `assistant / spark / vault / transfer / calc / image / doc / sheet / pdf / mail / disk / music / video / info / printer` 等原生 cairo 图标及配色，并重写 `classify_window(w)`：优先用 `app_id`，旧状态无 `app_id` 时按中文 `name`、`icon`、`cls` 回退；同时保留对 Wine / Firefox / Chromium / plox-browser / pcmanfm 等原生 X11 窗口的识别。
2. **固定栏应用打开窗口后不再在分隔线右侧重复显示图标**
   - 新增 `APP_PINNED = {apps, market, files, terminal, browser, settings}` 与 `classify_window()` 返回 `(kind, pinned_key)`。
   - `rebuild_win_buttons()` 重写：固定应用窗口只更新左侧固定按钮状态（`.pin-running` 浅色运行底、`.pin-focused` 聚焦高亮与底部蓝线），不再生成右侧按钮；分隔线 `sep` 仅在有非固定窗口组时显示。
   - 固定按钮 tooltip 会显示「运行中 / 当前窗口 / N 个窗口」。
3. **版本号提升**：源码与 rootfs、ISO 引导配置统一为 v4.41 (Vega)；`update.json` 同步更新 4.41 / Vega / 2026-12-22 与更新说明。

## 真机验证（QEMU，非无头渲染）
- 启动参数：`qemu-system-x86_64 -machine q35 -accel tcg,thread=multi -cpu max,-smap,-smep -m 3072 -smp 2 -cdrom NovaOS/v2/ploxOS-v4.41-amd64.iso -boot d -vga none -device virtio-vga,xres=1920,yres=1080 -device qemu-xhci -device usb-tablet -vnc 127.0.0.1:3 -nic user,model=e1000`。
- 桌面截图（`01-desktop-v4.41.png`）：底部固定栏 6 个图标互不相同，无任何窗口时无右侧多余图标。
- 文件（固定应用）窗口（`02-files-and-ppt-dock-v4.41.png`）：左侧蓝色文件夹固定按钮显示 `pin-running` 浅色背景；分隔线右侧**没有**重复的文件夹图标。
- 演示文稿（非固定应用）窗口（`02-files-and-ppt-dock-v4.41.png`、`05-dock-doc-zoom.png`）：分隔线右侧显示独立的蓝色文档图标（标题线样式），带聚焦底色与下划线，与固定栏 6 个图标明显不同。
- 应用市场（固定应用，`03-pinned-market-dedupe-v4.41.png`、`04-dock-zoom-v4.41.png`）：固定栏橙色购物袋图标高亮并带聚焦蓝线，右侧仅显示演示文稿窗口图标，无重复的应用市场图标。
- 放大裁切 `04-dock-zoom-v4.41.png` / `05-dock-doc-zoom-v4.41.png` 清楚展示固定栏、分隔线、运行态/聚焦态和右侧非固定窗口专属图标。
- QEMU 串口日志无内核 Oops / BUG / panic / traceback；测试结束已通过 monitor `quit` 正常退出虚拟机。

## 代码级验证
- `node --check shell/wm.js` 通过；`python3 -m py_compile server.py nova-taskbar.py` 通过。
- 用 stub 的 gi/cairo 导入 `nova-taskbar.py` 验证 `classify_window`：`app_id=market → ('market','market')`、`ppt → ('doc','')`、`files → ('files','files')`；无 `app_id` 的「应用市场」「演示文稿」也能正确分类。
- `ICONS` 与 `COLORS` 键集合完全一致；chroot rootfs Python 3.11 导入 `nova-taskbar.py` 并逐个用 cairo ImageSurface 渲染全部 24 个图标无异常。
- rootfs 同步后 `cmp` 确认 `/usr/lib/novaos/nova-taskbar.py` 与源码一致；对应 shell 资源已 `gzip -9 -n` 更新。

## 构建产物
- squashfs：2,486,861,824 bytes（约 2.4 GiB，mksquashfs zstd level 12，1M block），已清理 rootfs `/tmp /run /var/tmp`、`__pycache__`、`*.pyc` 与 apt 缓存，无残留旧镜像。
- ISO：`ploxOS-v4.41-amd64.iso`，2,675,587,072 bytes（约 2.5 GiB），El Torito 保留 BIOS isolinux + UEFI GRUB 双引导。

## 校验
- ISO SHA256：`089951f0e4e09a8c8b157bd7e1c84e233349659e825f00385b1a89f787bde08c`
- squashfs SHA256：`fe4cc0550b0af8367748d9b0a70c3ec7f29dfd7349e40368db8ba7c9012a7c7a`

## 截图
- `01-desktop-v4.41.png`：v4.41 桌面与 6 个不同固定图标
- `02-files-and-ppt-dock-v4.41.png`：文件 + 演示文稿铺屏，固定文件夹图标高亮且右侧无重复
- `03-pinned-market-dedupe-v4.41.png`：应用市场（固定应用）窗口与演示文稿、文件三窗口，底部固定栏无重复市场图标
- `04-dock-zoom-v4.41.png`：底部任务栏放大（应用市场聚焦态 + 分隔线 + 演示文稿专属图标）
- `05-dock-doc-zoom-v4.41.png`：底部任务栏放大（文件夹运行态 + 演示文稿专属图标）
- `boot-serial-v4.41.log`：QEMU 启动串口日志