# ploxOS v4.49 (Vega) 测试报告

日期：2026-12-25

## 本次改动

1. **全系统强制 24 小时制**
   - `shell/app.js`：`fmtClockByPref()` 固定输出 `HH:MM:SS`；新增 `fmtDateTime24()` 输出 `YYYY-MM-DD HH:MM:SS`，替换检查更新/配置备份里的 `toLocaleString()`；移除 `SET_PREF_DEFAULT.h24` 与 `[data-pref]` 的 h24 分支。
   - 设置 → 日期和时间：24 小时开关改为静态行「24 小时制 · 全系统统一：顶栏、锁屏、桌面时钟、灵动岛与任务栏 · 已开启」；「修改日期和时间」由原生 `<input type="datetime-local">` 改为 `#dtManualDate`（`YYYY-MM-DD`）+ `#dtManualTime`（`HH:MM:SS`）文本框，应用时校验格式、日期真实性、小时 00–23 / 分秒 00–59，再 POST `/api/time`。
2. **系统更新应用内下载、合并与 SHA256 校验**
   - `plox_extras.py`：`_release_parts()` 生成 `zip1=ploxOS-v<ver>-amd64.zip.001`、`zip2=.002`、`sha256=ploxOS-v<ver>-SHA256.txt`、`page`；`check_self_update()` 返回 `ahead`、`zip_bytes`、`downloads`，`downloads.iso` 兼容映射为 `zip1`，不再返回 404 的 `.iso`。
   - 新增 `_UpdateCancelled`、`_UPDATE_JOB`、`update_download_status()`、`update_download_cancel()`、`_update_dl_file()`（Range 断点续传、已完整分卷复用）、`_update_worker()`（依次下载两卷 → 合并 → 拉取 SHA256 文本匹配 zip 文件名 → 流式 SHA256 校验 → 成功清理分卷；失败/取消保留分卷可续传）、`update_download_start()`（检查更新、要求磁盘空间 zip_bytes×2+256MB、启动后台线程）。
   - `server.py`：新增 `GET/POST /api/extras/update/download`、`POST /api/extras/update/cancel`。
   - `shell/app.js`：`extendSetPage('update')` 重写更新面板：状态行、更新说明、分卷合计、下载按钮、进度条（分卷/速度/字节/百分比）、取消按钮、SHA256 通过提示与失败/取消提示。
   - 发布脚本 `publish-github-release.sh` 与 `~/.local/bin/ploxos-github-release` 额外上传 `ploxOS-<ver>-SHA256.txt`。
3. **应用沙箱 bubblewrap 文件系统隔离**
   - `plox_extras.py`：`_bwrap_available()` 用真实参数自检；`_bwrap_argv(files, network)` 按 `none/home/all` 生成参数；`sandbox_wrap_command()` 优先 bwrap，不可用时回退 `unshare -rn`（仅网络隔离），否则原样执行。
   - `sandbox_get()` 返回 `isolation{unshare,net_namespace,bwrap,bwrap_ok,filesystem_isolation,note}`；开发者工具「沙箱」页显示隔离状态与说明。
4. **窗口首次点击**
   - `shell/app.js`：iframe 文档 `pointerdown` 捕获阶段同步 `window.focus()` 后再 `embedPost({type:'focus'})`。
   - `shell/wm.js`：`focusWin(id, fromInside)`；打开/任务栏激活时聚焦 iframe 文档与 `contentWindow`；来自 iframe 的 `focus` 消息若已聚焦则直接返回，不重复抢焦；iframe load 时若仍为焦点窗口则聚焦。
5. **样式修复与版本统一**
   - `.store-note svg` 15px、`.dev-note svg` 14px，修复更新说明 `icon('info')` 被放大到 1854px 的问题。
   - 版本 4.48 → 4.49 同步：`app.js` 关于页、`index.html`、`style.css`、`plox_extras.py`、`server.py`、rootfs `/etc/issue`、`/etc/issue.net`、`/etc/motd`、`/etc/os-release`、`/etc/ploxos/update.json`、`/usr/lib/novaos/update.json`、GRUB / ISOLINUX 配置与 EFI 内嵌 `grub.cfg`。

## 宿主机验证（Chromium + 真实 server.py）

- `node --check shell/app.js`、`node --check shell/wm.js`、`python3 -m py_compile plox_extras.py server.py` 均通过。
- 后端单测（临时 HOME）：`check_self_update('4.48')` 正确推导 `.zip.001/.002/SHA256.txt`；`_update_worker` 5MB 双分卷下载→合并→SHA 校验成功；Range 断点续传（预置 `.part1.part` 发起 `bytes=1000000-`）成功；完整分卷复用 0 请求成功；错误 SHA 报「SHA256 校验失败」；取消标志生效。
- Chromium 打开真实 `server.py`（8878）：桌面首屏 24h（`19:57`）；设置 → 系统更新页面无 JS 错误、无超大 SVG；点击「检查 ploxOS 新版本」显示当前 v4.49 / 最新 4.48「当前为预览版」/ 更新说明。
- 模拟远端 v4.50 清单（8879/8880 临时服务器）：更新页显示「4.50 · 有更新」、升级包 2.54 GB · 2 个分卷、更新说明与三个按钮（「应用内下载并校验」/「打开发布页」/「查看 SHA256 文件」）；点击下载后进度卡显示「下载失败 / 0% / — / 2.54 GB / 可重新点击…断点续传」，无 JS 崩溃。截图 `host-update-available-v4.49.png`、`host-update-progress-v4.49.png`。
- Chromium 日期和时间页：显示 24h 大时钟 `19:59:47`、静态行「24 小时制 · 已开启」、文本框 `2026-12-25` / `19:59:46`；输入 `25:00:00` 提示「日期或时间超出范围（小时 00–23）」。截图 `host-datetime-24h-v4.49.png`。
- 沙箱参数单测：宿主容器内 `bwrap` 自检因缺少权限返回不可用，`sandbox_wrap_command` 正确回退 `unshare -rn`（仅断网时）或原样执行；`_bwrap_argv` 对 `none/home/all` + 网络开关输出预期参数。

## QEMU UEFI 真机验证（非无头）

- **镜像**：`NovaOS/v2/ploxOS-v4.49-amd64.iso`（2,730,981,376 字节，卷标 `NOVAOS_V4`）；QEMU `-m 1280 -smp 2`（TCG）、OVMF（`OVMF_CODE_4M.fd` + 全新 `OVMF_VARS_4M.fd`）、`virtio-vga` 1920×1080、`virtio-tablet-pci`、VNC `127.0.0.1:5904`。
- **启动**：串口输出 `ploxOS v4.49 (Vega) — x86_64` 与 `novaos login:`；开机动画「VEGA EDITION / 正在启动 ploxOS…」正常；约 2.5 分钟进入桌面。
- **桌面 24h**：顶栏 `20:12`、桌面大时钟 `20:12`、任务栏 `20:12`、日期 `2026年12月25日 星期五` / `2026/12/25 周五`，无 AM/PM。截图 `25-desktop-final-v4.49.png`。
- **设置首次点击**：任务栏齿轮单击打开设置；滚轮滚到「系统与更新」；**单击一次**「日期和时间」行即进入页面（v4.48 复测中首次点击常只 hover，本次单击生效）。截图 `26-datetime-24h-v4.49.png`。
- **日期和时间页**：大时钟 `20:14:15` 24h；静态行「24 小时制 · 已开启」；手动输入文本框显示 `2026-12-25` 与 `20:14:13`（24h 无 PM）；时区「中国标准时间 · 北京/上海/广州 · UTC+8」。截图 `26-datetime-24h-v4.49.png`。
- **蓝牙**：设置 → 蓝牙显示「不可用 · 没有可用的蓝牙控制器（可在终端执行 sudo apt install bluez 安装工具）」（QEMU 无蓝牙硬件；BlueZ 工具已预装）。截图 `08b-bluetooth-page-v4.49.png`（首版同源验证）。
- **bubblewrap 限制**：在 QEMU 桌面打开终端试图输入 `bwrap --ro-bind / / /bin/echo BWRAP_OK`，VNC 键盘在此 TCG 负载下严重丢字（仅录入 `bw`），随后终端输入测试中断，未能取得 Live 内 bwrap 输出；bwrap 自检/参数/回退由宿主机单测覆盖，Live 内真实隔离需在正常键盘环境复验。
- 说明：QEMU 运行极慢（CPU 常 90%+），设置页滚动与窗口加载存在数秒延迟，非系统卡死。

## 产物与校验

- ISO：`ploxOS-v4.49-amd64.iso`（2,730,981,376 bytes）SHA256 `34c122a47532372a5e57f8c98292096af410d7a3ff89b2b816cfe2454400d101`
- squashfs：`filesystem-v4.49.squashfs` SHA256 `02f0434c0dc5bfb3c5eb3caf32db17ce423ae4ec21f331ab5852a74a19af1332`
- zip：`ploxOS-v4.49-amd64.zip`（2,730,981,570 bytes）SHA256 `21dc7fff3777ef08307f7c97d484e0957f9bbe9105d98f76888afd10aa4f3c87`
- 分卷：`ploxOS-v4.49-amd64.zip.001`（1,468,006,400 bytes）+ `.002`（1,262,975,170 bytes）
- 备份目录：`/home/user/Doubao/ploxOS-backup/v4.49/`（ISO、squashfs、zip、分卷、文档 zip、源码 zip、截图、CHANGELOG/REPORT、SHA256）

## 待真机验证

- 蓝牙适配器扫描/配对（BlueZ 已就绪，QEMU 无控制器）。
- 真休眠 swap 分区/文件、插电/电池双策略、HP LaserJet Pro M132a 打印机 CUPS 队列向导。
- Live 内 bubblewrap 实际挂载隔离（正常键盘/SSH 终端执行一次 `bwrap --ro-bind / / --dev-bind /dev /dev --proc /proc --tmpfs /tmp /bin/echo OK` 即可确认）。