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
- 构建：重新生成 zstd-12 squashfs 并构建 `NovaOS/v2/ploxOS-v4.59-amd64.iso`（进行中，待完成后记录字节与 SHA256）。

### 待完成

- 等待最终 ISO 构建完成并校验 BIOS+UEFI 双入口。
- 启动 QEMU/OVMF（挂载带多层目录的 DATA 数据盘）运行 `ploxOS-hosttest/verify_v459.py`：验证多卷 API、存储卡片轮播、文件管理器逐层深入、DATA 未挂载→挂载→深层目录、真实任务与历史搜索/筛选/删除 UI；保存真实截图。
- 文档/官网/update.json zip_bytes、zip 分卷/SHA256/双备份/GitHub Release/gh-pages/present_files 交付。
