# ploxOS v4.48 (Vega) 更新日志

发布日期：2026-12-24

## 灵动岛

- 修正灵动岛折叠态圆点偏上、偏左的问题：隐藏的快捷面板（`#islandHub`）改为绝对定位，不再作为纵向 flex 子项占用 7px 上边距；`.island-row` 取消 8px 固定间距，媒体控制仅在媒体态占用间距，折叠态严格隐藏。实测折叠药丸 68×26，圆点 8×8，中心偏差 0px。
- 灵动岛随壁纸取色：有自定义壁纸时，前端从 `/api/extras/wallpaper/image` 采样壁纸平均色，提纯主色并生成玻璃底色（`--isl-tint-a/b`）、描边（`--isl-line`）、辉光（`--isl-shadow`）与圆点强调色（`--isl-orb-a/b`），折叠、展开、AI、媒体、通知、快捷面板统一引用，不再使用与壁纸割裂的固定深色。
- 无壁纸时清除壁纸取色，灵动岛恢复跟随当前色系（极光蓝 / 海盐青 / 森野绿 / 樱花粉 / 暮光紫 / 琥珀暖阳 / 玫瑰金 / 曜石灰）；切换色系或壁纸压暗后自动重算。
- 保留 v4.47 全部功能：壁纸上传（JPG/PNG/WebP，自动压缩 ≤1920×1080）、壁纸压暗、应用重启按钮、系统通知聚合、时钟 + 通知面板、顶栏去网络显示。

## 版本

- 版本号统一为 v4.48 (Vega)：`update.json`、`server.py`、rootfs `/etc/issue`、`/etc/issue.net`、`/etc/os-release`、`/etc/motd`、`/etc/ploxos/update.json`、`/usr/lib/novaos/update.json`、ISOLINUX / GRUB 启动菜单与 EFI 内嵌 `grub.cfg`、前端页脚与关于页。
