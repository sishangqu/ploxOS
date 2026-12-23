# ploxOS v4.40 (Vega) 更新日志

## 新增：内置演示文稿查看器（PPT / PPTX）
- 在用户态新增轻量 PPTX 解析模块（纯 Python 标准库，不依赖 LibreOffice），读取 `ppt/presentation.xml` 的幻灯片顺序与页面比例（16:9 / 4:3 自动适配）。
- 支持提取：幻灯片标题、正文文本及缩进层级、表格（首行表头）、图片（`ppt/media/*`）、演讲者备注（notesSlide）。
- 新增 API：
  - `GET /api/ppt/read?path=...`：解析演示文稿并返回结构化页面数据；
  - `GET /api/ppt/media?path=...&item=...`：安全读取 PPTX 内嵌图片，仅允许 `ppt/media/` 且单文件上限 80 MB。
- 旧版二进制 `.ppt` 给出明确提示：「旧版二进制 .ppt 暂不支持内置渲染，请在电脑上用 PowerPoint / WPS / LibreOffice 另存为 .pptx 后再打开」。
- 新增内置应用「演示文稿」（应用中心可见），以及文件类型 `ppt`（`.pptx / .ppsx / .potx / .ppt`），默认应用映射到内置查看器。
- 文件管理器 / 桌面双击 `.pptx / .ppsx / .potx` 可直接打开查看器；打开 `.ppt` 显示旧格式提示卡片。
- 查看器交互：上一页 / 下一页按钮、底部页码缩略按钮点击跳转页、键盘 `←/→`、`PageUp/PageDown`、空格翻页；下方固定显示演讲者备注；窗口窄屏时排版自适应。

## 版本
- 版本号统一提升为 v4.40 (Vega)：`/etc/issue`、`/etc/issue.net`、`/etc/os-release`、`/etc/motd`、ISO 引导配置、桌面壳、浏览器、安装器与兼容层脚本同步更新。

## 构建
- squashfs：2,486,857,728 bytes（zstd -Xcompression-level 12，1M block），已清理 rootfs 内旧版残留 `v439-fs.squashfs` 与 apt 缓存。
- ISO：`ploxOS-v4.40-amd64.iso`，2.5 GB（BIOS isolinux + UEFI GRUB El Torito）。
- 源码 / 文档 / 截图见发布包与 `ploxOS-backup/v4.40/`。