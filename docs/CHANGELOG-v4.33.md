# ploxOS v4.33 (Breeze)

## 自编译轻量浏览器
- 在 Debian 12 根文件系统内从源码编译 NetSurf 3.10（`netsurf-all-3.10`，TARGET=gtk3），启用 libcurl + OpenSSL、PNG、JPEG、WebP、librsvg、Cairo/Pango 支持。
- 以自编译的 `/usr/bin/netsurf-gtk3` 替换 Firefox ESR，移除 `/usr/lib/firefox-esr`（原约 271 MB）；应用市场继续提供 Firefox ESR，需要完整现代网页/JavaScript 时可一键安装。
- 新增 `/usr/bin/plox-browser` 启动器与 `/usr/share/ploxos/browser/home.html` 本地起始页（搜索框 + 常用入口 + 轻量说明），默认打开起始页，也可传入 URL 或本地文件。
- `/api/launch` 的 `browser` 动作改为启动 NetSurf，支持可选 `url` 参数并返回 `browser: netsurf`。
- 应用中心浏览器卡片描述更新为 `NetSurf 3.10 · 轻量自编译`；启动面板和提示文案由 Firefox 改为 NetSurf；窗口列表、任务栏图标映射新增 `netsurf`。
- 移除 Openbox 中旧 Firefox 强制最大化、沉底、无焦点的 kiosk 规则，NetSurf 与按需安装的 Firefox 均以普通可移动、可缩放窗口显示，并进入 ploxOS 任务栏与分屏管理。
- 注册 `plox-browser.desktop` 桌面项与 `x-www-browser` 替代项，供 xdg-open / 文件管理器调用。

## 验证
见 `REPORT-v4.33.md` 与真实 QEMU 截图。
