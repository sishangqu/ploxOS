# ploxOS v4.59 (Vela) 自动推进进度

## 本轮用户要求

> 在下一项新增文件管理器优化，像Windows一样磁盘显示，层层深入，桌面的存储卡片不要一直卡着一个磁盘

并入 v4.59（Vela），与 ROADMAP 原有「AI 任务历史管理升级」一起交付。

## 2027-01-01 本轮记录（开始约 16:35 UTC+8）

### 目标与假设

- 文件管理器默认进入 Windows 风格「此电脑」：左侧快速访问 + 磁盘卷列表，右侧设备和驱动器卡片（真实容量/已用/剩余/文件系统/只读/未挂载状态），双击文件夹或点箭头逐层进入，支持后退/前进/上一级/此电脑/刷新与可点击面包屑；未挂载卷一键挂载后自动进入。
- 桌面存储卡片轮播全部磁盘卷（6 秒自动切换 + 圆点/←→ 手动切换），不再固定根盘；点击卡片打开当前卷或挂载未挂载卷。
- AI 任务历史管理升级：搜索（目标/摘要）、状态筛选、统计行、详情展开、单条删除（唯一 history_id 兼容旧版重复任务 id）、主桌面任务卡来源标签。
- 版本统一 4.59 / Vela；所有打包用 zip；每个版本完成 rootfs 同步、zstd-12 squashfs、xorriso BIOS+UEFI ISO、QEMU/OVMF 真机验证、截图、官网与双备份、GitHub Release。

### 已完成（本地实现与测试）

- 后端：`plox_ai.py` 历史筛选/统计/单条删除/唯一 `history_id`；`server.py` 新增 `storage_volumes()`、`GET /api/storage/volumes`、`/api/fs/volumes`、`list_dir` 导航元数据、`ai_capabilities.storage`、`GET /api/ai/history` 参数化、`POST /api/ai/history/delete`。
- 前端：`shell/app.js` 文件管理器「此电脑」重写（侧栏/工具栏/面包屑/驱动器卡片/挂载打开/历史栈）、桌面存储卡片轮播、任务卡来源标签、`openApp` 深链 arg；`shell/wm.js` AI 历史搜索/筛选/统计/详情/重跑/删除与竞态保护；`shell/index.html`、`shell/style.css`；`shell/ai_bridge.js` 非 AI 工作台支持 open_app arg。
- 本地实测（Playwright + 本地 server）：文件管理器 此电脑→系统盘→home→返回/上一级 通过；桌面存储卡片 6.8s 内由「系统盘」切换到「数据盘 pmem2」；AI 工作台历史搜索/状态筛选/详情展开正常。
- 发现并修复真实缺陷：① 历史重启后任务 id 复用导致详情/删除串条，新增唯一 `history_id` 并单条删除；② 面包屑对 `/home/nova` 特判导致深入时丢失 系统盘→home→nova 路径，已移除特判，严格按磁盘/目录层级展示；③ 文件管理器动态 HTML 图标尺寸问题已追加 CSS 约束。
- 单元测试：新增 `tests/test_v459_storage_files.py`（8 项），更新 v4.58 过时断言与版本断言；全量 `python3 -m unittest discover -s tests -p "test_*.py"` → **148 tests OK**（`/tmp/v459-unittest.log`）。
- rootfs 同步：server.py/plox_ai.py/plox_extras.py/plox_guard.py/update.json/plox_browser.py/browser home.html/shell 全部文件（含 .gz）逐文件 SHA256 校验一致；`/etc/issue*`、`/etc/motd` 更新为 v4.59 (Vela)；清理 `__pycache__`。
- 构建：已重新生成 zstd-12 squashfs（2,449,461,248 B，SHA256 `15fe7ed9…`）并构建 `NovaOS/v2/ploxOS-v4.59-amd64.iso`（2,558,494,720 B，SHA256 `b48ae170…`，BIOS+UEFI 双入口校验通过）。

### 最终结果（已完成并发布）

- **真机首轮发现并修复**：`/api/storage/volumes` 把 `zram0` 显示成只读 0 B 的「数据盘」；已过滤 `[SWAP]`/swap/`zram*` 并补单测，同步 rootfs 后重建最终 squashfs 与 ISO（2,558,494,720 B，SHA256 `b48ae170959ddba80f16b606750255b32930a34a023798cb95bab13defd43c74`）。
- **最终真机验证**：`ploxOS-hosttest/verify_v459.py` → **34 passed, 0 failed, VERIFY_EXIT=0**（`/tmp/v459-verify.log`、`/tmp/v459-verify/report.json`）：2 卷 API（系统盘 root + 未挂载 DATA /dev/vda，zram 不再出现）；桌面存储卡片 2 圆点且真实轮播（DATA 未挂载 ↔ 系统盘）；此电脑 2 张驱动器卡片；系统盘逐层 `此电脑›系统盘›home›nova›Desktop`、上一级/面包屑返回；点击 DATA 通过 udisksctl 挂载到 `/media/nova/DATA` 并自动进入，深入 `文档›ploxOS资料›发布说明.txt`（101 B，guest cat 内容正确）；两次规则任务「在文本编辑器里写一段自我介绍」done（28.0s source=ai_chat、27.9s source=history），生成 496 B `/home/nova/Desktop/自我介绍.txt`；历史 2 条唯一 history_id/stats/筛选/0600/单条删除；AI 工作台历史 6 按钮、搜索空态、清空恢复、状态筛选全部通过。
- **最终单测**：回填 `zip_bytes` 后复跑全量 148 tests OK（`/tmp/v459-unittest-final.log`）。
- **打包与备份**：zip 2,545,011,540 B SHA256 `072b3673…`；分卷 .001 1,468,006,400 B `3c1441ba…`、.002 1,077,005,140 B `2baff97b…`；docs.zip 24 MB、src.zip 3.5 MB、site.zip 2.0 MB；双备份 `/home/user/Doubao/ploxOS-backup/v4.59/` 与 `/home/user/workplace_backup/ploxOS-v4.59-20270101/` 8 个归档 SHA256 一致，`ploxOS-v4.59.LATEST.txt` 已写并指向旧备份 v4.58。
- **截图/官网**：`screenshots/v4.59/` 9 张真实 PNG；`site/assets/` 5 张 `v459-*.webp`；`site/index.html`/`_redirects`/`SITE.md`/`README.md` 更新到 v4.59 Vela；gh-pages 提交 `095fc09`；Cloudflare Pages 无 API 凭据，需 Dashboard 手动上传 `ploxOS-v4.59-site.zip`。
- **GitHub**：tag `v4.59` → `6bcf41a`，Release https://github.com/sishangqu/ploxOS/releases/tag/v4.59 已发布（`draft=false`、latest，资产 `.zip.001/.002` 与 `ploxOS-v4.59-SHA256.txt`，GitHub digest 与本地 SHA256 一致）；`main` 推送 `6bcf41a` 及文档收尾提交。
- **下一轮**：v4.60（Wisp）文件管理器文件操作与目录搜索——目录即时搜索/排序/隐藏文件、新建文件夹/文本、重命名、回收站（移入/恢复/单条删除/清空）、复制路径与属性弹窗；ROADMAP-v5.md 已写入目标、验收标准、验证方法与风险。
