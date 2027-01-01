# ploxOS v4.59 (Vela) 更新日志

发布日期：2027-01-01

v4.59「Vela」聚焦 **Windows 风格文件管理器与多磁盘存储体验**，同时升级 **AI 任务历史管理**。

## 新增与改进

### 文件管理器：此电脑 · 驱动器卡片 · 层层深入（新要求）

- **「此电脑」磁盘视图**：打开文件管理器默认进入 Windows 风格此电脑，左侧为「快速访问 + 此电脑 + 磁盘卷」导航，右侧为「文件夹」快捷瓦片与「设备和驱动器」卡片。驱动器卡片显示卷名、设备与文件系统、类型徽标（系统盘 / 数据盘 / 可移动盘 / Live 启动盘 / 未挂载 / 只读）、真实容量、已用/总量、百分比与剩余空间；未挂载卷以虚线卡片显示容量与「点击挂载并打开」。
- **多磁盘卷 API**：新增 `GET /api/storage/volumes`（别名 `/api/fs/volumes`），基于 lsblk/sysfs 列出系统盘、数据盘、可移动盘、Live 卷及未挂载分区与裸盘整盘，提供 `id/name/label/kind/device/fstype/mountpoint/path/mounted/readonly/protected/total/used/free/pct/used_h/free_h/size_h` 等字段与汇总 `stats`；无 lsblk 时仍合成系统根卷回退；**过滤 zram/swap 伪磁盘**，不再把内存交换区显示为 0 B 可用的数据盘。
- **逐层深入导航**：保留 后退 / 前进 / 上一级 / 此电脑 / 刷新 工具栏与可点击面包屑；进入磁盘显示 `此电脑 › 系统盘`，逐层双击 `home → nova → Desktop` 显示 `此电脑 › 系统盘 › home › nova › Desktop`；挂载的数据盘显示 `此电脑 › DATA › 文档 › ploxOS资料`；`/api/fs/list` 补充 `name/parent/fallback/mount/fstype/total/truncated` 等导航元数据。
- **未挂载卷一键挂载**：文件管理器中点击未挂载卷卡片或侧栏卷条目，调用 `POST /api/disk/mount`（优先 udisksctl，失败回退 sudo mount 至 `/media/<dev>` 并 `chmod 777`），成功后刷新卷列表并自动进入挂载根目录；挂载失败给出 toast 并回退此电脑。
- **桌面存储卡片多卷轮播**：主桌面「存储」卡片不再固定单一磁盘，改为轮播全部磁盘卷（6 秒自动切换，圆点可点击切换、聚焦后 ←/→ 切换；每 30 秒刷新卷数据）；已挂载卷显示真实容量与使用率，未挂载卷显示容量与「点击挂载」；点击卡片打开当前卷或直接挂载未挂载卷。
- **桌面任务卡来源标签**：主桌面任务卡新增来源 chip（AI 对话 / 历史重跑）。

### AI 任务历史管理升级

- `GET /api/ai/history` 支持 `q`（匹配目标/摘要/编号，忽略大小写）、`status`（done/error/failed/cancelled/unfinished）、`limit`；返回全量统计 `stats`（total/done/failed/cancelled/success_rate/avg_elapsed），筛选不改变统计。
- 新增 `POST /api/ai/history/delete {id}` 单条删除并原子持久化；每条历史新增唯一 `history_id`（新记录 `h-<ms>-<uuid10>`，旧版无该字段的记录加载时生成 `legacy-<ms>-<taskid>` 去重），修复重启后任务 id 复用导致详情/重跑/删除串条的问题，删除兼容旧任务 id。
- AI 工作台任务历史面板新增搜索框（240ms 防抖）、状态筛选下拉、统计行、每条记录「详情」展开步骤与结果、「重跑」「删除」按钮；空结果提示「没有符合筛选条件的任务」。

### 修复与体验

- 修复文件管理器面包屑对 `/home/nova` 的特殊映射导致深入路径丢失 `系统盘 → home → nova` 的问题，严格按磁盘与目录层级展示。
- 修复文件管理动态行图标尺寸与工具栏布局；`ai_bridge` 非 AI 工作台 `open_app` 支持传递 `arg` 深链参数。
- 版本统一至 **v4.59 / Vela**（桌面端源码、rootfs 系统信息、`update.json`、登录页与关于页）。

## 测试与验证

- **单元测试**：`python3 -m unittest discover -s tests -p "test_*.py"` → **148 tests OK**；新增 `tests/test_v459_storage_files.py` 8 项（多卷分类与 zram 过滤、无 lsblk 回退、存储路由与能力、list_dir 元数据、历史筛选/统计/limit、单条删除、重复任务 id 历史唯一 history_id、路由/UI/版本标记）。
- **真机验证**：QEMU/OVMF（q35、TCG 2 核、2 GB、1920×1080）启动最终 ISO 并挂载 128 MB ext4 `DATA` 数据盘，`verify_v459.py` **34/34 项通过**：存储卷 API、桌面存储卡片轮播与圆点多卷、文件管理器此电脑 2 张驱动器卡片、系统盘逐层 `此电脑→系统盘→home→nova→Desktop`、上一级/面包屑回此电脑、DATA 未挂载卡片点击挂载至 `/media/nova/DATA` 并深入 `文档/ploxOS资料/发布说明.txt`、两次规则任务完成（`ai_chat` 与 `history` 重跑）、历史筛选/统计/单条删除、AI 工作台历史搜索/状态筛选 UI、历史文件 0600 持久化。
- **产物**：ISO、zstd 12 级 squashfs、单文件 zip 与 `.001/.002` 分卷、SHA256 清单、双备份与 GitHub Release v4.59，详见 `docs/REPORT-v4.59.md`。
