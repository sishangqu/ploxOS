# ploxOS v4.40 (Vega) 测试报告

日期：2026-12-22

## 已完成
1. **内置演示文稿查看器**：新增纯标准库 PPTX 解析（标题、正文层级、表格、图片、演讲者备注、页面比例），无 LibreOffice 依赖，避免镜像体积继续增大。
2. **打开入口**：
   - 文件管理器中双击桌面目录里的 `ploxOS-演示文稿示例.pptx`，直接打开内置「演示文稿」查看器（见截图 02）。
   - 桌面 / 文件管理器文件类型增加 `pptx / ppsx / potx / ppt`，默认应用加入「演示文稿」。
   - 应用中心新增「演示文稿」入口（截图 04，描述「内置 PPTX 查看器」）。
   - 旧版 `.ppt` 返回专用错误：`legacy_ppt: true`，界面提示另存为 `.pptx`；已在 rootfs 中创建临时 `.ppt` 文件验证解析返回。
3. **查看器功能实测（最终 ISO）**：
   - 2 页示例文稿正常加载：16:9 白色幻灯片、标题、三级项目符号文本、2 列表格、内嵌 PNG 图片、演讲者备注与「2 页」徽标均渲染正常（截图 02）。
   - 点击下一页按钮（`›`）翻到第 2 页（截图 03）；点击底部页码「1 / 2」缩略按钮可跳转；页码与备注随页面切换更新。
   - 文件管理器真实双击 `.pptx` 后窗口自动铺屏到左半屏，文件窗口保留在右半屏。
4. **解析与语法验证**：
   - host `node --check shell/app.js / shell/wm.js`、`py_compile server.py`、脚本 `sh -n` 全部通过（同轮修改阶段）。
   - rootfs 内 Python 3.11 `server.ppt_read('/home/nova/Desktop/ploxOS-演示文稿示例.pptx')` 返回 `ok=True, count=2`，标题、备注、1 张图片与 `/api/ppt/media` 读取正常。
5. **版本号**：`/etc/issue`、`/etc/issue.net`、`/etc/os-release`、`/etc/motd`、ISO 引导配置与桌面程序统一为 v4.40 (Vega)。
6. **构建与真机启动**：
   - 清理 rootfs 旧版残留镜像与缓存后重建 squashfs：2,486,857,728 bytes（约 2.4 GiB，zstd level 12，1M block），比 v4.39 的 2,542,944,256 bytes 小幅减小。
   - ISO：`ploxOS-v4.40-amd64.iso`，2.5 GB；El Torito 保留 BIOS isolinux + UEFI GRUB 双引导。
   - QEMU 真实启动（非无头渲染）：`-machine q35 -accel tcg,thread=multi -cpu max,-smap,-smep -m 3072 -smp 2 -device virtio-vga,xres=1920,yres=1080`；自动进入桌面，时间/日期正常显示 2026-12-22 星期二；文件管理、演示文稿、应用市场、应用中心均可正常打开。
   - QEMU 串口日志无内核 Oops / BUG / panic；测试结束已正常退出虚拟机。

## 示例文件
- ISO 内 `/home/nova/Desktop/ploxOS-演示文稿示例.pptx`（uid 1000:1000）与 `/opt/nova-apps/ppt-samples/ploxOS-演示文稿示例.pptx`。
- 示例包含 2 页：标题、层级正文、表格、内嵌图片、演讲者备注；第二页为使用说明。

## 已知说明
- `.ppt / .ppsx / .potx` 中，`.ppsx` 与 `.potx` 本质为 OOXML zip 包，可按 `.pptx` 同样解析；旧版二进制 `.ppt` 不内置解析，提示用户另存为 `.pptx`。
- 查看器为轻量提取式渲染：读取标题、正文、表格、图片、备注；不解析 SmartArt、图表、动画与精确主题母版版式（后续可按需扩展）。
- 文件管理器 / 桌面双击 `pptx` 在 QEMU TCG 下首屏解析约 2–5 秒，属测试环境性能；真机更快。

## 校验
- ISO SHA256：`88fb0f016884ab5505e108df1d6e3126e16e06455bf1799f6db85197aab8a1aa`
- squashfs SHA256：`4de7faa55f0e72c50dbe6d8f0510643cdbf155106e270a13397a0e2f5c566b79`

## 截图
- `01-desktop-v4.40.png`：真实 QEMU 启动后的桌面（v4.40）
- `02-ppt-slide1.png`：文件管理器双击示例 PPTX 打开内置查看器第 1 页（标题 / 层级正文 / 表格 / 图片 / 备注）
- `03-ppt-slide2.png`：点击下一页后的第 2 页与页码状态
- `04-app-center-ppt-entry.png`：应用中心中的「演示文稿」入口
- `05-file-manager-pptx.png`：文件管理器桌面目录中的示例 `.pptx`
- `boot-serial-v4.40.log`：QEMU 启动串口日志