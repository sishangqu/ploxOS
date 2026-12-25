# ploxOS v4.49 (Vega) 更新日志

发布日期：2026-12-25

## 全系统 24 小时制

- 顶栏、锁屏、桌面大时钟、灵动岛、任务栏与通知面板统一固定为 24 小时制（`HH:MM` / `HH:MM:SS`），不再输出 AM / PM，也不再受旧 `h24` 偏好影响。
- 设置 → 日期和时间：移除 12 小时开关，改为静态说明「24 小时制 · 全系统统一」；「修改日期和时间」由原生 `datetime-local` 改为 `YYYY-MM-DD` 与 `HH:MM:SS` 两个 24 小时制文本框，并校验小时 00–23、日期真实存在，避免 WebKitGTK 在英文 locale 下回落到 PM 显示。
- 检查更新、配置备份等时间戳统一用 `fmtDateTime24()` 输出 `YYYY-MM-DD HH:MM:SS`，不再使用 `toLocaleString()` 的 12 小时格式。

## 系统更新：应用内分卷下载、合并与校验

- 修复更新清单与 Release 资产不匹配的问题：`downloads` 改为返回 `.zip.001` / `.zip.002` / `SHA256.txt` 与发布页地址，旧的 `.iso` 直链映射为 `zip1`，不再出现 404。
- 设置 → 系统更新 → 「检查 ploxOS 新版本」：显示当前版本 / 最新版本 / 发布日期 / 分卷大小 / 更新说明，状态区分「有更新 / 当前为预览版 / 已是最新」。
- 「应用内下载并校验」：后台线程依次下载 `ploxOS-v<ver>-amd64.zip.001`、`.002`，支持 Range 断点续传与完整分卷复用；下载完成后合并为 `.zip`，拉取 Release 的 `ploxOS-v<ver>-SHA256.txt` 并流式校验 SHA256；页面显示进度条、分卷、速度、保存路径与取消按钮，失败/取消后保留分卷可续传。
- 新增接口：`GET/POST /api/extras/update/download`、`POST /api/extras/update/cancel`。
- 发布脚本 `publish-github-release.sh` / `ploxos-github-release`：额外上传 `ploxOS-<ver>-SHA256.txt` 资产（包含 zip 校验行，供应用内校验）。

## 应用沙箱：bubblewrap 真实文件系统隔离

- 新增 bubblewrap 运行时自检 `_bwrap_available()` 与参数构造 `_bwrap_argv()`；「禁止文件（空主目录）」以只读根挂载 + 空 `$HOME` + 必要 X11/XDG 运行目录运行；「仅主目录（~ 可写）」额外只绑定 `$HOME`；「全部文件（不隔离）」仅按需隔离网络命名空间。
- `sandbox_get()` 返回 `isolation` 状态（unshare / net namespace / bubblewrap / 文件系统隔离），开发者工具「沙箱」页显示实际隔离能力与说明。
- 没有 bubblewrap 或内核限制时自动回退到 `unshare -rn`（网络隔离），再回退为普通运行，不阻断应用启动。

## 窗口首次点击

- iframe 窗口在 `pointerdown` 捕获阶段同步 `window.focus()`，父窗口在打开窗口 / 任务栏激活时显式聚焦 iframe 文档；来自 iframe 内部的 `focus` 消息不再重复抢焦（已聚焦直接返回），避免首次点击只激活框架或打断输入框。

## 修复与打磨

- `.store-note` / `.dev-note` 内联 SVG 统一 15px / 14px，不再出现更新说明里图标被放大到整屏的问题。
- 版本号统一为 v4.49 (Vega)：`update.json`、`server.py`、rootfs `/etc/issue`、`/etc/issue.net`、`/etc/os-release`、`/etc/motd`、`/etc/ploxos/update.json`、`/usr/lib/novaos/update.json`、ISOLINUX / GRUB 启动菜单与 EFI 内嵌 `grub.cfg`、前端页脚与关于页。

## 仍需真机验证的硬件项

- 蓝牙：BlueZ / bluetoothctl / 服务 / btusb 已预装；QEMU 没有蓝牙控制器，设置页正确显示「不可用 · 没有可用的蓝牙控制器」，真机适配器需在实体设备验证。
- 真休眠（swap 分区/文件）、插电/电池双策略、HP LaserJet Pro M132a 打印机与 CUPS 队列向导：代码与能力探测已就绪，需在真机外设环境联调。