# ploxOS v4.63（Zora）自动推进进度

版本目标：AI 任务计划预览与执行确认、运行中任务取消（`POST /api/ai/plan`、`/api/ai/operate plan_only/plan_id`、`POST /api/ai/operate/cancel`）。
本轮启动：2027-01-02 12:20（+08）。上一版本：v4.62（Yuki）已验收并发布（Release latest，main `8a63d42`）。

## 检查清单

- [x] 后端计划预览 API / 取消 API / 计划确认一次消费 / 取消写入 cancelled 历史（server.py）
- [x] 前端计划卡片、操作模式「先预览计划」开关、任务卡「取消任务」与宿主取消桥接（app.js/wm.js/index.html/style.css）
- [x] 版本号 4.63 / Zora，update.json 与 rootfs `/etc/os-release`、`/etc/issue`、update.json 副本
- [x] 新增 tests/test_v463_plan_confirm.py（5 项），既有版本断言更新为 4.63 / Zora / 31 endpoints
- [x] 全量单测 169 tests OK（/tmp/v463-unittest-final.log）
- [x] 同步 rootfs（server.py/plox_extras.py/plox_guard.py/shell/*.js|css|html 与 .gz）
- [x] 重建 squashfs / ISO，BIOS+UEFI 入口校验
- [x] QEMU/OVMF verify_v463.py 真机验证与截图（计划卡片/取消不落盘/确认执行 496B/多标签/批量重命名回归）
- [x] CHANGELOG / REPORT / SITE / 官网 v4.63 资产与页面更新
- [x] zip 单文件 + .001/.002 分卷 + SHA256 清单
- [x] 双备份（ploxOS-backup/v4.63 + workplace_backup）与 LATEST
- [x] main/tag/gh-pages/Release v4.63 发布与资产核查
- [x] present_files 交付 ISO / REPORT / site.zip（已交付 3 项并回写勾选）
