# ploxOS v4.33 (Breeze) 验证报告

## 本轮目标
尝试为 ploxOS 从源码编译并集成一个更轻量的浏览器，替代原 Firefox ESR（约 271 MB）。

## 自编译 NetSurf 3.10（GTK3）
- 源码：Debian bookworm 源码包 `netsurf_3.10.orig.tar.gz`（`netsurf-all-3.10`，完整包含 libcss、libdom、libhubbub、libnsbmp、libnsgif、libnslog、libnspsl、libnsutils、libparserutils、libutf8proc、libwapcaplet、libsvgtiny、nsgenbind 等依赖）。
- 源码包 SHA256：`495adf6b6614ce36fca6c605f7c321f9cb4a3df838043158122678ce2b3325b7`
- 编译环境：在 ploxOS 根文件系统（Debian 12 bookworm chroot）内使用 GCC 12.2.0、GNU Make、pkg-config 原生编译，`TARGET=gtk3`。
- 启用的特性（编译日志 M.CONFIG/PKG.CNFG）：GTK3、libcurl、OpenSSL、libpng、libjpeg、libwebp、librsvg、libsvgtiny、libnsbmp、libnsgif、libnspsl、libnslog、utf8proc、Duktape JavaScript、CSS（libcss）、DOM（libdom）。
- 产物：`/usr/bin/netsurf-gtk3`，strip 后 **5.1 MB**；配套资源 `/usr/share/netsurf` 约 **1.3 MB**。合计约 6.4 MB，相比 Firefox ESR 目录（移除前实测 **271 MB**）缩减约 97.6%。
- 构建脚本与源码归档保存在 `ploxOS/browser/`（`build-netsurf.sh`、`netsurf_3.10.orig.tar.gz`、`netsurf-3.10-build-config.txt`）。
- 移除 Firefox ESR 软件包与 `/usr/lib/firefox-esr`；清理所有开发包、构建目录、APT 索引与缓存。`ldd /usr/bin/netsurf-gtk3` 检查无缺失库。

## ploxOS 集成
- `/usr/bin/plox-browser`：启动器，默认打开本地起始页 `file:///usr/share/ploxos/browser/home.html`，也支持传入 URL/本地路径。
- 起始页：`/usr/share/ploxos/browser/home.html`，ploxOS 品牌化搜索框 + 常用入口（Example / Debian / 维基百科 / GitHub），纯本地 HTML/CSS，离线可打开。
- `/api/launch` 的 `browser` 动作改为启动 `plox-browser`，新增可选 `url` 参数，返回 `browser: "netsurf"`。
- 应用中心「浏览器」卡片描述更新为 `NetSurf 3.10 · 轻量自编译`；启动面板/Toast 文案改为 NetSurf；窗口列表与任务栏图标映射新增 `netsurf`。
- 移除 Openbox 旧 Firefox 强制最大化/沉底/无焦点规则，NetSurf 与按需安装的浏览器均作为普通可浮动、可缩放窗口进入 ploxOS 任务栏与窗口管理。
- 注册 `/usr/share/applications/plox-browser.desktop`，并将 `x-www-browser` 替代项指向 `/usr/bin/plox-browser`；应用市场保留 Firefox ESR，供需要完整现代网页/JavaScript 时按需安装。
- 系统版本、设置/关于/登录页、`/etc/issue`、`/etc/os-release`、`/etc/novaos-release`、GRUB/ISOLINUX 标题与 `update.json` 更新为 v4.33 (Breeze)；更新日志见 `CHANGELOG-v4.33.md`。

## 真实 QEMU 验证
- ISO：`NovaOS/v2/ploxOS-v4.33-amd64.iso`（约 3.0 GB），QEMU 以 `virtio-vga,xres=1280,yres=720` 启动，系统自动切换 1920×1080 并进入桌面。
- 从主屏「快捷 → 浏览」点击启动：NetSurf GTK3 窗口出现，打开 ploxOS 起始页；中文正常排版；窗口出现在任务栏（橙色浏览器图标高亮）与最近使用。
- 从应用中心点击「浏览器」卡片同样成功启动 NetSurf。
- 起始页点击「Example」：通过 HTTPS 成功加载 `https://example.com/`，地址栏显示锁形图标，状态栏 `Done (0.3s)`；证明 libcurl + OpenSSL 与证书链工作正常。
- 起始页本地加载状态栏 `Done (0.7s)`；NetSurf 窗口可作为普通浮动窗口关闭，无崩溃、无报错。
- 应用中心卡片显示 `NetSurf 3.10 · 轻量自编译`，未出现重复的 Netsurf 外部应用条目。

## 产物尺寸
- 浏览器二进制：5.1 MB（stripped）+ 资源 1.3 MB；Firefox ESR 移除前 271 MB。
- rootfs squashfs：2887.3 MB（v4.32 为 2897.1 MB）。
- ISO：3066.4 MB（v4.32 为 3076.2 MB）。

## 截图（真实 QEMU 抓屏）
- `v4.33-00-desktop.png`：v4.33 桌面启动（1920×1080）
- `v4.33-01-browser-home.png`：NetSurf 3.10 启动并打开本地起始页，任务栏浏览器图标亮起
- `v4.33-02-browser-https.png`：起始页跳转 `https://example.com/`，HTTPS 正常
- `v4.33-03-app-center.png`：应用中心显示「浏览器 · NetSurf 3.10 · 轻量自编译」
- `v4.33-04-browser-launch.png`：从应用中心启动 NetSurf
