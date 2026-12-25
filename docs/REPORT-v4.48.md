# ploxOS v4.48 (Vega) 测试报告

日期：2026-12-24

## 本次修复：灵动岛居中 + 壁纸取色

1. **折叠态圆点偏上、偏左（`shell/style.css`）**
   - 根因一：隐藏的快捷面板 `#islandHub` 仍作为纵向 flex 子项占据 `margin-top:7px`，把折叠药丸内容整体上推约 3.5px。改为 `position:absolute; left:12px; right:12px; top:42px; bottom:10px`，不再参与行布局；关闭时 `pointer-events:none`，展开态 `.island.hub .island-hub` 恢复 `pointer-events:auto`。
   - 根因二：`.island-row` 的 `gap:8px` 使零宽 `.island-music` 仍占 8px 间隙，把圆点向左推约 4px。改为 `gap:0`，仅 `.island.media .island-music` 保留 `margin-left:8px`；折叠态强制 `.island.collapsed .island-row{gap:0}` 与 `.island.collapsed .island-music{display:none}`。
   - 连带修复（真机复测发现）：展开态 `.island-eq` 零宽仍作为 flex 子项多占 1 个 `gap:9px` + `margin-left:1px`，导致应用运行态（272px）内容组左偏约 5px。改为默认 `display:none`，仅 `.island.media.playing .island-eq{display:flex;width:14px;opacity:1}` 显示。
2. **灵动岛颜色随壁纸（`shell/style.css` + `shell/app.js`）**
   - 灵动岛背景、描边、阴影、圆点改为 CSS 变量：`--isl-tint-a/--isl-tint-b/--isl-line/--isl-shadow/--isl-orb-a/--isl-orb-b/--isl-orb-glow`。折叠、`.expanded`、`.ai`、`.media`、`.notice`、`.hub` 统一引用，并保留各自 fallback 与状态描边色。
   - `applyWallpaper()` 末尾调用 `refreshIslandTone()`；有壁纸时加载 `/api/extras/wallpaper/image` 到 36×20 canvas 取平均色，按壁纸压暗折减，饱和色提纯主色（最大通道归一化到 112），生成 tint-a/b、line、shadow 与 orb 渐变色，并设置 `documentElement.dataset.islandTint='1'`。
   - 灰色/低饱和壁纸与当前色系 `--accent` 混合；无壁纸时清除 tint 变量并让圆点跟随 `--accent/--accent2`；切换色系或压暗后自动重算。
3. **版本统一 v4.48 (Vega)**：`update.json`、`server.py`、rootfs `/etc/issue`、`/etc/issue.net`、`/etc/os-release`、`/etc/motd`、`/etc/ploxos/update.json`、`/usr/lib/novaos/update.json`、ISOLINUX / GRUB 与 EFI 内嵌配置、README、前端页脚/关于页。

## 宿主机验证（Chromium 1920×1080，真实后端 8877）

- 折叠态：island rect 中心 (960,19)，orb 中心 (960,19)，dx=0、dy=0。
- 展开应用运行态（272×36）：island 中心 960，内容组中心 959.99（修复 `.island-eq` 前为 954.5），上下居中 24 vs 24。
- 极光壁纸下（aurora 已上传）：`data-wall=1`、`data-island-tint=1`，`--isl-tint-a/b` 为深蓝玻璃色、描边为浅蓝、圆点为蓝紫高光；裁剪图 `/tmp/island-q48b-expanded.png` 等（最终以真机裁剪为准）。
- `node --check app.js` 通过；版本号 grep 无残留 4.47（文档历史除外）。

## 真机验证（QEMU UEFI，非无头）

- **镜像**：`NovaOS/v2/ploxOS-v4.48-amd64.iso`（2,730,973,184 字节，卷标 `NOVAOS_V4`）；QEMU `-m 1280 -smp 2`（TCG）、OVMF（`OVMF_CODE_4M.fd` + `OVMF_VARS_4M.fd`）、`virtio-vga` 1920×1080、`virtio-tablet-pci`、VNC `127.0.0.1:5904`。
- **启动**：1 秒隐藏 GRUB 自动进入 Live；串口 `boot-serial-v4.48.log` 输出 `ploxOS v4.48 (Vega) — x86_64` 与 `novaos login:`；开机动画进度条与「正在启动 ploxOS」正常，桌面约 105 秒进入（TCG 环境）。
- **默认桌面**：无壁纸、极光蓝色系；灵动岛折叠在顶栏正中。像素测量：药丸 bbox x=927..992（中心 959.5，画布中心 960）、y=6..31（中心 18.5）；圆点 bbox x=956..963、y=15..22（中心 959.5, 18.5），上下左右偏差 0px。截图 `00-island-collapsed-crop-v4.48.png`、`01-desktop-v4.48.png`。
- **设置 → 桌面与壁纸**：8 色系网格、上传/恢复默认按钮、压暗滑杆正常；展开的应用运行态灵动岛（272×36）内容组严格居中（圆点 925、文字 940..998，组中心 959.5）。截图 `02-appearance-v4.48.png`。
- **上传壁纸**：点击「上传壁纸」弹出原生 GTK 选择器（`/home/nova/Pictures`，`plox-demo-aurora.jpg` 已选中），点「选择」后上传成功，预览显示极光雪山与「自定义壁纸 / plox-demo-aurora.jpg」。截图 `03-file-chooser-v4.48.png`、`04-wallpaper-uploaded-v4.48.png`。
- **壁纸取色生效**：上传后设置页顶部灵动岛立即变为深蓝玻璃底 + 蓝色描边 + 蓝点，与极光壁纸协调；应用运行态内容居中（orb cx=925，group center 959.5）。截图 `05-island-expanded-wallpaper-crop-v4.48.png`。
- **主桌面壁纸**：关闭设置后，极光壁纸铺满桌面，卡片实色可读；灵动岛折叠后位于 (960,18.5)，药丸内部 RGB 约 (4,21,65)~(7,26,78)、描边 (46,66,119)、圆点 (60,76,205)，明显区别于默认无壁纸的近黑底。截图 `06-desktop-wallpaper-v4.48.png`、`07-island-collapsed-wallpaper-crop-v4.48.png`。
- **QEMU 复测中发现并修复**：首版 ISO 上传壁纸后展开应用态灵动岛内容组中心 954.5（左偏 5px），定位为 `.island-eq` 零宽仍占 flex gap；修改 CSS 后重建 squashfs/ISO 并重新完整验证，最终组中心 959.5。

## 产物与校验

- ISO：`NovaOS/v2/ploxOS-v4.48-amd64.iso`（2,730,973,184 字节）
- squashfs：`NovaOS/v2/filesystem-v4.48.squashfs`
- 备份目录：`/home/user/Doubao/ploxOS-backup/v4.48/`（ISO、squashfs、镜像 zip、文档 zip、源码 zip、截图、CHANGELOG/REPORT、SHA256 清单）
- 详细哈希见交付的 `ploxOS-v4.48-SHA256.txt` 与 `ploxOS-v4.48-zip-SHA256.txt`。
