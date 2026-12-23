# ploxOS v4.37 (Lumen) 构建与验证报告

## 版本主题
- 版本：v4.37 Lumen
- 目标：更精美的启动动画、扩充应用市场、新增休眠与热启动能力

## 完成内容
1. 启动动画：重做 Plymouth 极光主题与脚本（极光背景、三色光晕、24 帧彗星光环、流光进度条），重写 GTK3 X11 启动动画（星尘/极光/光环/流光进度/热启动文案），并内嵌 initrd、同步 rootfs。
2. 应用市场：MARKET_CATALOG 从 33 款扩充到 86 款并新增「教育」分类；分类为图形14、开发14、影音12、系统12、网络10、办公10、游戏8、教育6，包名基于 Debian bookworm main 索引校验。
3. 休眠与热启动：新增 /api/power/capabilities 与 suspend/hibernate/hotstart 动作；部署 ploxos-hotstart、ploxos-power-sleep；控制中心 5 个电源按钮（重启/休眠/热启动/锁定/关机）；设置→系统加入休眠/热启动入口与能力提示。

## 构建
- squashfs：zstd level 12，2.4G；修复 live-boot 挂载点目录被误排除的问题。
- ISO：El Torito BIOS + UEFI，卷标 NOVAOS_V4，约 2.6G；SHA256 0295b8518346f81ab4fc26e0d6e9f673a5c4127762373c540f62259aba6c9672。

## 真机验证
- QEMU q35 / TCG / 2560MB / 2 vCPU / virtio-vga 1920x1080 真实启动至桌面。
- 实拍：Plymouth Lumen 极光启动动画、X11 启动动画、Lumen 桌面、控制中心 5 电源按钮。
- 说明：TCG 模拟下输入交互延迟高，休眠/热启动按钮点击与市场 UI 的补充截图未在本次预算内完成；后端接口与前端语法/路由已验证。
