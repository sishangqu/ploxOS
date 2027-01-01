# ploxOS v4.60 (Wisp) 自动推进进度

## 本轮目标（2027-01-01 19:35 UTC+8 开始）

按 ROADMAP-v5.md 的 v4.60 计划，完成文件管理器第二阶段：文件操作与目录搜索。

- 后端：新增/强化文件安全操作 `fs_mkdir/fs_touch/fs_rename/fs_trash/fs_trash_list/fs_trash_restore/fs_trash_delete/fs_trash_empty/fs_properties`；新增 `GET /api/fs/properties`、`GET /api/fs/trash/list`、`POST /api/fs/trash`、`POST /api/fs/trash/restore`、`POST /api/fs/trash/delete`、`POST /api/fs/trash/empty`；`/api/fs/list` 支持 `hidden/q/sort/order/recursive/limit`；统一路径校验（归一化 `/home/user`→`/home/nova`、拒绝 `..`/非法名/受保护目录、不覆盖已有目标、权限错误明确返回）。
- 前端：文件管理器搜索框（300ms 防抖、Esc 清空、当前目录/含子文件夹）、排序（名称/大小/修改时间/类型 + 升/降序）、显示隐藏文件；新建文件夹/新建文本、重命名、移入回收站；侧栏「回收站」视图（恢复、单条永久删除、清空）；复制路径/属性弹窗；右键菜单；自定义模态输入/确认（便于无原生 prompt 的 WebKitGTK/自动化环境）。
- 版本统一 4.60 / Wisp；更新既有版本断言；新增 `tests/test_v460_file_ops.py`；全量单测通过。
- 同步 rootfs，重建 zstd-12 squashfs/ISO，QEMU/OVMF 真机运行 `verify_v460.py`（含 v4.59 磁盘/轮播/AI 历史回归 + v4.60 文件操作全流程）并截图。
- 完成后按既定规则 zip 打包、分卷、SHA256、双备份、GitHub Release v4.60、官网同步与交付。

## 假设与风险

- 回收站遵循用户需求放在 `~/.local/share/ploxOS/Trash`，manifest 原子写入 0600；不覆盖原位置文件。
- AI 适配器 `/api/fs/delete` 保持原有永久删除语义（不破坏已发布 AI 行为），文件管理器 UI 删除走回收站 `/api/fs/trash`。
- 只读卷/无权限路径返回明确中文错误，不静默失败。

## 检查点

- [x] 后端 API 与单测（154 tests OK）
- [x] 前端 UI 与本地无头实测（无头 Chromium + 语义 API 全流程通过）
- [x] 版本号/rootfs 同步（含修复 `/etc/os-release` 4.56→4.60 / Wisp，caps 返回 4.60）
- [x] squashfs/ISO 构建与 BIOS+UEFI 校验（2,558,507,008 B，SHA256 `724f9716…`）
- [x] QEMU/OVMF 真机验证与截图（37/37 PASS，11 张 1920×1080 真实截图；首轮 32/37 修复 os-release、ai_bridge 刷新、复制路径回退与验证等待）
- [x] 文档/官网/打包/备份/Release/交付（GitHub Release v4.60 latest、main `21556bd` + tag、gh-pages `672c6ae`、双备份与 LATEST 完成；present_files 交付 ISO/REPORT/site.zip）


## 本轮完成摘要（2027-01-01）

- 后端新增/强化 9 个文件 API、回收站生命周期、属性与搜索排序；前端文件管理器搜索/排序/隐藏、新建/重命名、右键菜单、属性弹窗、复制路径与回收站整段实现，`ai_bridge` 增加 DOM 变化刷新；修复 rootfs `os-release`/`novaos-release` 系统版本标识遗留 4.56 的问题。
- 全量单测 **154 tests OK**（`/tmp/v460-unittest-final.log`）；真实 QEMU/OVMF **37/37 PASS**（`/tmp/v460-verify.log`、`/tmp/v460-verify/report.json`），截图 11 张在 `screenshots/v4.60/`。
- 最终产物：ISO 2,558,507,008 B SHA256 `724f9716d795eeea58a12748b8f6d8aa841341aeff87b8422667aea349acae65`；squashfs 2,449,473,536 B SHA256 `57da66ca321df5010d45448cb9c4f136ababa2e690f2f55d38562c6d22b07cca`；zip 2,545,028,829 B SHA256 `0e0572c02adc66ed67e17d2049158ba882f8d4b5bc9ad5b402fede994c22cfda`；`.001` 1,468,006,400 B、`.002` 1,077,022,429 B。
- 发布收尾记录见 `docs/REPORT-v4.60.md` 与 `docs/ROADMAP-v5.md`；下一版本 v4.61 已规划「文件管理器批量操作与拖拽复制/移动」。

## 发布完成（2027-01-01）

- GitHub Release v4.60 已发布并设为 latest：https://github.com/sishangqu/ploxOS/releases/tag/v4.60 ；资产 `.zip.001`（1,468,006,400 B，digest `sha256:3ac4ccaf…`）、`.zip.002`（1,077,022,429 B，digest `sha256:c01a89cd…`）、`ploxOS-v4.60-SHA256.txt`（456 B）；下载校验文件与本地逐字节一致。
- `main` 功能提交 `21556bd`，tag `v4.60` → `21556bd`，`gh-pages` 提交 `672c6ae`；双备份 `/home/user/Doubao/ploxOS-backup/v4.60/` 与 `/home/user/workplace_backup/ploxOS-v4.60-20270101/`，`ploxOS-v4.60.LATEST.txt` 标明最新版；`ploxos.pages.dev` 需 Dashboard 手动上传 `ploxOS-v4.60-site.zip`。
