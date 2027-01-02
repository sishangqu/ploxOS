# ploxOS 长期路线（至 v5.00 及以后）

更新时间：2027-01-01 20:40 UTC+8  
维护方式：每轮自动任务开始时读取本文件，选取当前版本的阻塞项或下一项最高价值功能，完成后更新状态；版本号按 vX.Y 递增，每个 x.x 发布都执行真实测试、QEMU/OVMF 验证、zip 打包、备份、GitHub Release 与官网同步。

## 总目标

把 ploxOS 作为长期持续演进的桌面系统自主推进：持续迭代 v4.58–v4.99，最终交付经过真机验证的 v5.00 功能里程碑，之后继续维护与演进。每个版本必须有实质性用户可感知改进，不做只改版本号的空更新。

## 历史版本：v4.58（已验收并发布）

状态：2027-01-01 已完成「AI 任务历史记录与一键重跑」实现、140 项单测、最终 ISO QEMU/OVMF 真机验证（两次规则任务、来源 ai_chat/history、清空落盘）、文档/官网/zip 分卷/SHA256/双备份、GitHub Release v4.58 与 main/gh-pages 同步；`ploxos.pages.dev` 仍需在 Dashboard 手动上传 `ploxOS-v4.58-site.zip`。下一版本见下方 v4.59 计划。

验收结果：
- 单测全量通过：`python3 -m unittest discover -s tests -p "test_*.py"` → **140 tests OK**。
- `verify_v458.py` 真机验证：任务 1 `done/23.2s/source=ai_chat`，真实生成 496 字节 `/home/user/Desktop/自我介绍.txt`；历史接口 1 条、`/home/nova/.config/ploxos/ai-history.json`（0600，4124 字节，完整字段）；通过 `/api/ai/operate {source:"history"}` 重跑任务 2 `done/21.8s/source=history`，历史累计 2 条且来源 `['history','ai_chat']`；`POST /api/ai/history/clear` 返回 `cleared:2`，历史接口与文件 items 清空为 0；截图 `screenshots/v4.58/` 6 张真实 1920×1080 画面。
- 最终 ISO `ploxOS-v4.58-amd64.iso`（2,558,470,144 字节，SHA256 `be5b7fa87d1c97935c75fc4f39bc7ee907a169ca202c03a1f7b6952777f3cd89`）BIOS+UEFI 双入口校验通过。
- 官网、README、SITE、CHANGELOG/REPORT/AUTO-PROGRESS、备份与 Release 资产同步完成。

## 上一版本：v4.59（Vela · 已验收并发布）

状态：2027-01-01 完成用户新增需求「文件管理器像 Windows 一样磁盘显示、层层深入；桌面存储卡片不要一直卡着一个磁盘」与原计划的 AI 任务历史管理升级；148 项单测、最终 ISO QEMU/OVMF 真机 34/34 检查、zstd-12 squashfs/ISO 构建、zip/分卷/SHA256、双备份、GitHub Release v4.59 与 main/tag/gh-pages 同步均已完成。

目标功能：
- **文件管理器 Windows 风格磁盘视图与层层深入（用户新增）**：`GET /api/storage/volumes`（别名 `/api/fs/volumes`）基于 lsblk 树列出系统盘/数据盘/可移动盘/Live/未挂载分区与裸盘整盘，返回容量/已用/剩余/百分比/文件系统/设备/只读/挂载状态，过滤 zram/swap 伪磁盘，无 lsblk 合成根卷回退；文件管理器默认「此电脑」：左侧快速访问+磁盘卷、右侧设备和驱动器卡片、后退/前进/上一级/此电脑/刷新与可点击面包屑；双击文件夹逐层进入；未挂载卷点击 `/api/disk/mount` 挂载后自动打开；`/api/fs/list` 补充 name/parent/fallback/mount/fstype/total/truncated。
- **桌面存储卡片多卷轮播（用户新增）**：6 秒自动轮播全部磁盘卷（圆点/←→ 切换，30 秒刷新），已挂载卷显示容量与使用率、未挂载卷显示容量并可点击挂载，`refreshStats` 不再覆盖轮播结果。
- **AI 任务历史管理升级**：`GET /api/ai/history` 支持 q/status/limit 与全量 stats；新增 `POST /api/ai/history/delete` 单条原子删除；每条历史唯一 `history_id` 修复重复任务 id 串条；AI 工作台历史面板搜索/状态筛选/统计/详情/重跑/单条删除，主桌面任务卡来源标签。

验收结果：
- 单测：**148 tests OK**（日志 `/tmp/v459-unittest.log`、回填 zip_bytes 后 `/tmp/v459-unittest-final.log`）；新增 `tests/test_v459_storage_files.py` 8 项（含 zram 过滤与唯一 history_id）。
- 真机：`ploxOS-hosttest/verify_v459.py` 在最终 ISO 上 **34/34 PASS，VERIFY_EXIT=0**（`/tmp/v459-verify.log`、`/tmp/v459-verify/report.json`）：真实挂载 128 MB ext4 DATA 数据盘；`/api/storage/volumes` 2 卷（系统盘 root + 未挂载 DATA /dev/vda，zram 已过滤）；文件管理器此电脑 2 张驱动器卡片、系统盘逐层 `此电脑›系统盘›home›nova›Desktop`、上一级/面包屑返回、点击 DATA 挂载 `/media/nova/DATA` 并自动进入、深入 `文档›ploxOS资料›发布说明.txt`（101 B）；桌面存储卡片 2 圆点真实轮播（未挂载 DATA ↔ 系统盘）；两次规则任务「在文本编辑器里写一段自我介绍」done（28.0s/27.9s，source ai_chat/history），生成 496 字节 `/home/nova/Desktop/自我介绍.txt`；历史 2 条唯一 history_id、筛选/统计/limit/0600 文件/单条删除；AI 历史 UI 搜索/状态筛选/清空/恢复/空态全部通过。
- 产物：ISO `ploxOS-v4.59-amd64.iso` 2,558,494,720 字节 SHA256 `b48ae170959ddba80f16b606750255b32930a34a023798cb95bab13defd43c74`（BIOS+UEFI 双入口）；squashfs 2,449,461,248 字节 SHA256 `15fe7ed9a101a4f642ba69216e23bc44ead498b0ca213a8740b4919c0a2e348a`；zip 2,545,011,540 字节 SHA256 `072b3673098cdfdb09dac4407ef9a29fdf9bd762943320c0c5e14b09f4b6d56b`；`.001` 1,468,006,400 SHA256 `3c1441ba…`、`.002` 1,077,005,140 SHA256 `2baff97b…`（GitHub 资产 digest 与本地一致）。
- 截图：`screenshots/v4.59/` 9 张真实 QEMU 1920×1080 PNG；官网 5 张 `v459-*.webp`。
- 发布：GitHub Release https://github.com/sishangqu/ploxOS/releases/tag/v4.59 （latest，资产 .001/.002/SHA256.txt）；`main` 提交 `6bcf41a` + 文档收尾提交，tag `v4.59`，`gh-pages` 提交 `095fc09`；双备份 `/home/user/Doubao/ploxOS-backup/v4.59/` 与 `/home/user/workplace_backup/ploxOS-v4.59-20270101/`，LATEST 标记已写；`ploxos.pages.dev` 仍需 Dashboard 手动上传 `ploxOS-v4.59-site.zip`。
- 已知限制：udisks 挂载的 ext4 根目录 `root:root 755` 导致存储卡片/文件管理器显示只读徽标（可读可浏览）；ISO 内嵌 `update.json` zip_bytes 为构建时 0，磁盘 rootfs 已回填 2545011540。

## 当前版本：v4.60（Wisp · 文件管理器文件操作与目录搜索 · 已验收并发布）

目标：在 v4.59「此电脑 + 多卷逐层浏览」基础上，把文件管理器从「能看能进」升级为「能搜能管」，形成完整的日常文件管理闭环；这是用户文件管理器优化需求的第二阶段。

功能范围：
1. **目录内即时搜索与排序**：文件管理器工具栏新增搜索框（按当前目录递归或仅当前层切换，300ms 防抖，支持 Esc 清空）；支持按名称/大小/修改时间/类型升序降序排序（保留目录优先或混合可选）；新增「显示隐藏文件」开关；搜索/排序状态随目录导航保留，空结果有明确提示。
2. **新建与重命名**：工具栏/右键/空白处菜单支持「新建文件夹」「新建文本文件」；行项支持重命名（保留扩展名提示，禁止路径分隔符和空名，重名冲突报错不覆盖）；重命名后保持选中并刷新当前目录与面包屑。
3. **回收站（删除/恢复/清空）**：删除文件/目录改为移入回收站 `~/.local/share/ploxOS/Trash`（保留原路径/删除时间/大小元数据 manifest），不直接永久删除；文件管理器侧栏新增「回收站」入口（显示条目、原位置、删除时间，可恢复、单条永久删除、清空回收站）；确认弹窗与结果 toast；对只读卷/无权限路径给出明确错误。
4. **复制路径与属性**：行右键/工具栏支持复制绝对路径（或相对当前卷路径）、查看属性弹窗（名称、类型、大小、修改时间、权限/只读、挂载卷与完整路径）；桌面/布局适配窄屏。
5. **后端安全 API**：新增 `/api/fs/mkdir`、`/api/fs/touch`、`/api/fs/rename`、`/api/fs/trash`（移动入回收站）、`/api/fs/trash/list`、`/api/fs/trash/restore`、`/api/fs/trash/delete`、`/api/fs/trash/empty`、`/api/fs/properties`（可按需合并为 `/api/fs/trash` 动作参数）；统一路径归一化（`/home/user`→`/home/nova`、拒绝 `..` 越界/空名/系统保护路径如 `/proc /sys /dev`、不覆盖已有目标、回收站恢复不覆盖原位置已有文件）；写操作沿用现有权限/保护策略并在响应中返回明确 `ok/error`。
6. **测试与验证**：新增 `tests/test_v460_file_ops.py` 覆盖 mkdir/touch/rename/冲突/非法名/路径越界拒绝/回收站移动-列表-恢复-删除-清空/属性/搜索排序隐藏文件辅助函数/版本 UI 标记；更新版本号到 4.60 / Wisp 与既有版本断言、保留 v4.59 文件管理器磁盘视图回归；全量单测通过；同步 rootfs（server.py、shell/*.js|css|html 及 .gz）、重建 zstd-12 squashfs/ISO 并 BIOS+UEFI 校验；`ploxOS-hosttest/verify_v460.py` 在 QEMU/OVMF 真实镜像验证：文件管理器新建文件夹/文本、重命名、搜索过滤、排序、隐藏文件、删除到回收站→侧栏回收站恢复→清空，属性弹窗与复制路径，以及 v4.59 的此电脑/磁盘逐层/存储卡片轮播回归；保存真实截图。
- 验收标准：上述 API 单测全过 + 真机验证脚本 0 失败；文件管理器所有新操作在真实 ISO 中可见可用且不破坏 v4.59 功能；生成 CHANGELOG/REPORT/AUTO-PROGRESS-v4.60、zip/分卷/SHA256、双备份、GitHub Release v4.60 与官网同步（官网替换 v460-*.webp 资产与下载体积/哈希）。
- 验证方法：`verify_v460.py` 在 v4.59 脚本基础上扩展文件操作与回收站流程；回归 `verify_v459.py` 关键路径（此电脑卡片、系统盘逐层、DATA 挂载深层、存储卡片轮播、AI 历史）。
- 风险与回滚：文件写操作需严格限制在用户可写路径且绝不静默覆盖；回收站只处理用户主动删除，保留 manifest 原子写入；若真机验证失败保留已发布 v4.59 并记录证据，不得虚报；跨轮未完成时在 AUTO-PROGRESS-v4.60 记录检查点与下一轮最小动作。

### v4.60 验收结果（2027-01-01）

- **单测**：新增 `tests/test_v460_file_ops.py` 6 项，既有版本断言更新 4.60 / Wisp；全量 **154 tests OK**（`/tmp/v460-unittest.log`，回填 zip_bytes 后 `/tmp/v460-unittest-final.log` 同样通过）。
- **真机**：`verify_v460.py` 在最终 ISO 上 **37/37 PASS，VERIFY_EXIT=0**（`/tmp/v460-verify.log`、`/tmp/v460-verify/report.json`）：版本 4.60、26 项 caps（含 9 个新路由）、此电脑/存储卡片轮播/深层 Desktop 回归、新建文件夹 `v460验证` 与 `文本 素材.txt`、搜索空结果/过滤/递归「深层笔记.txt」、隐藏文件开关、按大小降序、更多菜单重命名 `改名素材.txt`、属性弹窗与复制路径「已复制」、回收站移入/0600 manifest/侧栏「回收站 1」/恢复/单条永久删除/清空、关闭文件管理器后规则任务「在文本编辑器里写一段自我介绍」done（11.4s，496 字节 `自我介绍.txt`，历史 total=1）。
- **首轮真机修复**：rootfs `/etc/os-release` 曾停留在 4.56（修复为 4.60/Wisp 并重建 ISO）；`ai_bridge` 语义目标在异步 UI 刷新后刷新滞后（增加 MutationObserver 140ms 防抖）；`fmCopyText` textarea 回退缺少 focus 导致合成点击显示复制失败（增强聚焦/选区回退后真机显示已复制）；验证脚本补充截图前绘制等待与「回收站 1」目标等待。
- **产物**：ISO `ploxOS-v4.60-amd64.iso` 2,558,507,008 B SHA256 `724f9716d795eeea58a12748b8f6d8aa841341aeff87b8422667aea349acae65`（BIOS+UEFI 双入口）；squashfs 2,449,473,536 B SHA256 `57da66ca321df5010d45448cb9c4f136ababa2e690f2f55d38562c6d22b07cca`；zip 2,545,028,829 B SHA256 `0e0572c02adc66ed67e17d2049158ba882f8d4b5bc9ad5b402fede994c22cfda`；`.001` 1,468,006,400 B SHA256 `3ac4ccaffb438892ec9adfd907dc30d66035e09c53478bce5073c3c85e29c064`、`.002` 1,077,022,429 B SHA256 `c01a89cd587068a121c82791fa81ea8625baaf06c51ba8bc4aad4083792c0a8e`。
- **截图**：`screenshots/v4.60/` 11 张真实 QEMU 1920×1080 PNG；官网 6 张 `v460-*.webp`。
- **发布**：2027-01-01 完成 GitHub Release https://github.com/sishangqu/ploxOS/releases/tag/v4.60 （latest；资产 `.zip.001` 1,468,006,400 B digest `3ac4ccaf…`、`.zip.002` 1,077,022,429 B digest `c01a89cd…`、`ploxOS-v4.60-SHA256.txt` 456 B）；`main` 功能提交 `21556bd` + 收尾提交，tag `v4.60` → `21556bd`，`gh-pages` 提交 `672c6ae`；双备份 `/home/user/Doubao/ploxOS-backup/v4.60/` 与 `/home/user/workplace_backup/ploxOS-v4.60-20270101/` 及 LATEST 标记完成；`ploxos.pages.dev` 仍需 Dashboard 手动上传 `ploxOS-v4.60-site.zip`。
- **已知说明**：ISO 内嵌 `update.json` `zip_bytes` 为构建时 0；磁盘 rootfs 已回填 2545028829。

## 当前版本：v4.61（Xenia · 文件管理器批量操作与拖拽复制/移动 · 已验收并发布）

目标：延续文件管理器优化主线，把 v4.60 的「单文件操作」升级为 Windows 资源管理器常用的「批量 + 拖拽」工作流，同时继续打磨键盘与跨卷体验。

候选功能（进入实现前按可行性确定范围）：
1. **多选与批量操作**：Ctrl/Shift 点击多选、Ctrl+A 全选、Esc 清除；工具栏显示所选数量，支持批量复制路径、批量移入回收站、批量永久删除（回收站视图）；选择状态与当前目录/搜索/排序联动。
2. **复制 / 剪切 / 粘贴与拖拽**：右键或工具栏「复制」「剪切」「粘贴」，跨目录/跨卷复制（目录递归）与移动（同卷 rename、跨卷 copy+delete），带冲突策略（跳过/覆盖确认/重命名）与进度提示；支持把行拖到侧栏目标目录或当前目录空白处完成移动/复制。
3. **键盘导航与快捷键**：↑/↓ 移动选择、Enter 打开、F2 重命名、Delete 移入回收站、Ctrl+C/X/V、Ctrl+A、退格上一级；焦点不抢占搜索框输入。
4. **测试与验证**：新增 `tests/test_v461_file_batch.py` 覆盖批量回收/永久删除、递归复制/移动冲突、路径与软链校验、粘贴不覆盖已有目标、键盘/UI 标记与版本 4.61；更新版本断言到 4.61 / 新代号；QEMU/OVMF `verify_v461.py` 真机验证多选→批量移入回收站→恢复、复制/粘贴到子目录、剪切/粘贴跨目录移动、F2/Delete/Enter 快捷键与 v4.60 文件操作回归；保存真实截图。
5. **验收标准**：上述 API/单测全过 + 真机 0 失败；生成 CHANGELOG/REPORT/AUTO-PROGRESS-v4.61、zip/分卷/SHA256、双备份、GitHub Release v4.61 与官网同步（官网替换 `v461-*.webp`）。
6. **风险与回滚**：跨卷移动先复制校验成功再删除源；粘贴默认不覆盖，冲突需明确确认；批量操作逐项汇报成功/失败不中断整批；若真机失败保留 v4.60 已发布版本并记录证据，不得虚报。

### v4.61 验收结果（2027-01-02）

- **单测**：新增 `tests/test_v461_file_batch.py` 5 项，既有版本断言更新 4.61 / Xenia；全量 **159 tests OK**（`/tmp/v461-unittest-final2.log`，回填 zip_bytes 后 `/tmp/v461-unittest-final.log`）。
- **真机**：`verify_v461.py` 在最终 ISO 上 **43/43 PASS，VERIFY_EXIT=0**（`/tmp/v461-verify.log`、`/tmp/v461-verify/report.json`）：版本 4.61、caps 28 endpoints、v4.59/v4.60 回归、自动锁屏「永不」持久生效（约 8 分钟未黑屏）、Ctrl 多选、批量移入回收站→回收站多选→批量恢复、复制粘贴到子目录、冲突弹窗四选项与保留两者/跳过/覆盖内容校验、F2 重命名 `乙改名.txt`、Enter/Backspace、Ctrl+X/Ctrl+V 移动 `丙.txt`、Ctrl+C/Ctrl+V 递归复制 `子文件夹`、QMP 真实鼠标拖拽 `拖拽源.txt`→`拖拽目标`、Delete 批量永久删除、AI 规则任务 20.9s done 并生成 496 字节 `自我介绍.txt`、历史 total=1。
- **修复的真实问题**：(a) 自动锁屏「永不」被桌面外壳 `refreshLockLook()` 过期 `SET_PREFS` 整包写回 + 主壳计时器未重置（`patchStoredPrefs`/`prefs-patch`/`ploxReloadPrefs`/`authStartIdle`）；(b) AI 语义组合键 `ctrl+x/c/v` 因 `modifiers` 默认对象不解析（`ai_bridge.js doKey` 始终拆分 `+`）；(c) WebKitGTK/QEMU 原生 HTML5 拖拽不稳定（自有 pointer 拖拽 `FM_PTR_DRAG`/`fmPointerDropTargetAt`/`fmBindPointerDrag`/`fmEndPointerDrag`，兼容语义 `drag`）；(d) 剪贴板 `cut`→`move` 映射缺失（`fmPasteClipboard` 与右键「粘贴到此处」）。
- **产物**：ISO `ploxOS-v4.61-amd64.iso` 2,558,527,488 B SHA256 `f127cbea5bf30b19b2561082d4d2fbbb9e5bac681d0049b9ffdc2e97a8f253c4`（BIOS+UEFI 双入口）；squashfs 2,449,494,016 B SHA256 `85fd09728850cf0cfe3a2a4c336e29033b2ea505943335b4c87dec71e27358db`；zip 2,545,046,065 B SHA256 `0960fe7aadfced0cc21219f09d14c2e988210fecdad64fadc5ccecb97bc5e4e8`；`.001` 1,468,006,400 B SHA256 `e9b0aec6ec7397e8593c90a95004c304a79064924478c88affebf7c3e18b8c37`、`.002` 1,077,039,665 B SHA256 `49aaadb747d883000476c6015786f8782b2c6e02f68dfb5b8e11cdb6956059f8`。
- **截图**：`screenshots/v4.61/` 17 张真实 QEMU 1920×1080 PNG；官网 9 张 `v461-*.webp`。
- **发布**：GitHub Release https://github.com/sishangqu/ploxOS/releases/tag/v4.61 （latest，资产 `.zip.001/.002/SHA256.txt` digest 与本地一致）；main `28b8c4a` + 文档收尾提交，tag `v4.61`→`28b8c4a`，gh-pages `8fd1bd8`；本地与 workplace 双备份 + LATEST；官网已更新（Cloudflare Pages 需手动上传 `ploxOS-v4.61-site.zip`，GitHub Pages 已随 gh-pages 同步）。

## 上一版本：v4.62（Yuki · 文件管理器多标签页与批量重命名 · 已验收并发布）

目标：继续把文件管理器打磨为日常可用的 Windows 风格文件工具，在 v4.61 批量/拖拽/快捷键基础上补齐「多标签 + 批量重命名」。

功能范围：
1. **多标签页**：文件管理器顶部标签栏支持新建标签（Ctrl+T）、关闭标签（Ctrl+W）、切换标签（点击 / Ctrl+Tab）、复制当前路径为新标签；每个标签独立保存路径、后退/前进历史、搜索与排序状态；关闭最后一个标签时保留当前目录并回到单标签空态。
2. **批量重命名**：多选后右键/工具栏「批量重命名」弹窗，支持「查找替换」「前缀/后缀」「连续编号（起始值/位数/保留扩展名）」三种模式，弹窗内列出旧名→新名实时预览；后端新增 `POST /api/fs/batch-rename` 校验非法名/重名/受保护路径/软链，冲突时不覆盖并返回逐项结果；成功后刷新目录与选中状态。
3. **体验与测试**：标签持久化到当前窗口会话（不写磁盘或写设置项）；新增 `tests/test_v462_tabs_batchrename.py`（批量重命名各模式/冲突/非法名/路径校验/UI 标记/版本断言）；更新版本到 4.62 / 代号待定；QEMU/OVMF `verify_v462.py` 验证多标签新建/切换/关闭、批量重命名预览与落盘、并回归 v4.61 多选/拖拽/快捷键；保存真实截图。
4. **验收标准**：单测全过 + 真机 0 失败；生成 CHANGELOG/REPORT/AUTO-PROGRESS-v4.62、zip/分卷/SHA256、双备份、GitHub Release v4.62 与官网同步。
5. **风险与回滚**：批量重命名先完成全量预校验再执行，任一非法/冲突项不覆盖既有文件；标签状态只影响前端会话，不影响磁盘；真机失败保留 v4.61 并记录证据，不虚报。

### v4.62 验收结果（2027-01-02）

- **单测**：新增 `tests/test_v462_tabs_batchrename.py` 5 项（三模式与 preview 只读、交换/链式/多目录、冲突/非法名/软链/受保护路径/无部分落盘、mock 两阶段失败回滚、路由/caps 29 项/UI 标记/版本断言），既有版本断言更新 4.62 / Yuki；回填 update.json `zip_bytes=2545042936` 后全量 **164 tests OK**（`/tmp/v462-unittest-final.log`）。
- **真机**：QEMU 6.2 + OVMF 4M 启动最终 ISO，`verify_v462.py` **52/52 PASS，VERIFY_EXIT=0**（`/tmp/v462-verify.log`、`/tmp/v462-verify/report.json`）：版本 4.62、`/etc/issue` `ploxOS v4.62 (Yuki) — x86_64`、capabilities 29 endpoints、v4.59/60/61 回归、多标签新建/独立历史/独立搜索/复制/关闭非活动/关闭最后标签重置、批量重命名查找替换/前缀后缀/连续编号预览与真实落盘、冲突禁用且不覆盖、F2/Ctrl+C/V/Ctrl+X/V/QMP 拖拽回归、AI 规则任务 32.7s done 生成 496 字节 `自我介绍.txt` 且历史 total=1。
- **产物**：ISO `ploxOS-v4.62-amd64.iso` 2,558,539,776 B SHA256 `c596532d6dd4d9c0a557dbccd5c81ceeb90046d8df714685fdeb79e5fe3e91c5`（BIOS+UEFI 双入口，卷标 `NOVAOS_V4`）；squashfs 2,449,506,304 B SHA256 `7a100417636e815bfd102cd39a35850ff46e6d0f3433bb7779a03eca78f2d58f`；zip 2,545,042,936 B SHA256 `b3511d26d5329b955b0c532902ea79db5267457ef9ae955a6118e3fc4b9c65e1`；`.001` 1,468,006,400 B SHA256 `0527710692bdd4f82bb1b7016601ca13776ca188b6fa01f7c3606b668e684432`、`.002` 1,077,036,536 B SHA256 `cf5341f6cf9e18de813752f336c7411ef77f6a76e7ea1f302dc36e5076d99926`。
- **截图与官网**：`screenshots/v4.62/` 16 张真实 QEMU 1920×1080 PNG；官网 9 张 `v462-*.webp`；site/index.html、SITE.md、_redirects 已切到 v4.62 Release。
- **发布**：GitHub Release https://github.com/sishangqu/ploxOS/releases/tag/v4.62 （latest，资产 `.zip.001` 1,468,006,400 B digest `0527710692bdd4f82bb1b7016601ca13776ca188b6fa01f7c3606b668e684432`、`.zip.002` 1,077,036,536 B digest `cf5341f6cf9e18de813752f336c7411ef77f6a76e7ea1f302dc36e5076d99926`、`SHA256.txt` 456 B digest `ac479024568476a74b67ec7ec30339ddc39ce783e4b28966384d458f04c2c9c7`，均与本地一致）；main `af2062e` + 收尾提交，tag `v4.62`，gh-pages `5ca0b81`；双备份 `/home/user/Doubao/ploxOS-backup/v4.62/` 与 `/home/user/workplace_backup/ploxOS-v4.62-20270102/` 及 LATEST 完成；site.zip 2,797,613 B SHA256 `d76464802c5379ba150f0bc47916e5872b0bf10f7825dafa0daa5a975c1bb783`；Cloudflare Pages 仍需 Dashboard 手动上传 v4.62 site.zip。

## 上一版本：v4.63（Zora · AI 任务计划预览与执行确认 · 已验收并发布）

目标：回到 AI 桌面操作层主线，为 AI 操作任务增加「先预览计划、再确认执行」与运行中取消能力，提升自动化透明度与可控性，同时不破坏规则快路径与既有五阶段流程。

功能范围：
1. **计划预览 API**：新增 `POST /api/ai/plan`（或 `/api/ai/operate` `plan_only:true` 兼容入口），根据目标生成结构化计划：`plan_id`、编译来源（rule/model/rag）、阶段与步骤列表（每步标题、动作、目标应用/路径、是否写操作、风险级别）、预计影响摘要；纯规则任务快速返回，不触发 0.8B 模型加载。计划保存于内存/最近记录，不执行任何窗口或文件操作。
2. **确认执行**：AI 提问窗口在操作模式下可切换「先预览计划」；提交后显示计划卡片（步骤、写操作/风险标记），提供「确认执行」「取消」；确认后把 `plan_id` 交给现有 `/api/ai/operate` 统一五阶段流程执行，取消不产生任务记录副作用（或记录 cancelled 历史）；保留默认直接执行快路径兼容旧流程与规则任务。
3. **任务取消**：主桌面任务卡、AI 提问窗口与 AI 工作台在任务运行中提供「取消任务」，调用取消接口终止队列/模型进程并把任务标记 `cancelled` 写入历史；验证取消后不会继续落盘文件。
4. **测试与验证**：新增 `tests/test_v463_plan_confirm.py` 覆盖计划生成（规则/回退）、plan_only 零副作用、确认后执行、取消历史与 API 契约、UI 标记与版本 4.63；更新版本断言到 4.63 / 新代号；QEMU/OVMF `verify_v463.py` 真机验证计划卡片显示、取消不落盘、确认后「写一段自我介绍」完成并生成 496 字节文件、任务取消状态与既有 v4.62 文件管理器/多标签/批量重命名回归；保存真实截图。
5. **验收标准**：单测全过 + 真机 0 失败；生成 CHANGELOG/REPORT/AUTO-PROGRESS-v4.63、zip/分卷/SHA256、双备份、GitHub Release v4.63 与官网同步。
6. **风险与回滚**：计划预览必须零副作用；确认流程需兼容现有 AI 工作台历史与主桌面任务卡；取消需确保后端子进程与前端轮询都收敛，不能留下僵尸任务；真机失败保留 v4.62 并记录证据，不虚报。

### v4.63 验收结果（2027-01-02）

- **单测**：`python3 -m unittest discover -s tests -p "test_*.py"` → **169 tests OK**（新增 `tests/test_v463_plan_confirm.py` 5 项；日志 `/tmp/v463-unittest-final.log`）。
- **真机**：QEMU 6.2 + OVMF 4M 启动最终 Zora ISO，`verify_v463.py` **70/70 PASS，VERIFY_EXIT=0**（`/tmp/v463-verify.log`、`/tmp/v463-verify/report.json`）：版本 4.63、`/etc/issue` `ploxOS v4.63 (Zora) — x86_64`、capabilities 31 endpoints（含 `/api/ai/plan`、`/api/ai/operate/cancel`）、v4.59–v4.62 文件管理器多标签/批量重命名/拖拽/快捷键全套回归；`POST /api/ai/plan` 规则 4 步 2 写入 risk=medium/effects 目标文件且零副作用，模型回退 3 步；UI 计划卡片 4 行（打开文本编辑器只读、打开文件 path 只读、写入文本内容写入·中风险、写入并保存文件写入·中风险）+ 确认/取消按钮，取消计划后 task idle/hist 0/文件 ABSENT；确认后任务 active `source=plan`，切换 AI 工作台点击「取消 AI 任务」→ task cancelled、历史 latest cancelled/source=plan、文件仍 ABSENT；再次确认并等待 12.5s → done progress=100 source=plan，guest `/home/nova/Desktop/自我介绍.txt` 496 字节含「自我介绍」，历史 total=2（done/plan + cancelled/plan）；直接规则任务 12.5s done source=ai_chat，历史 total=3。首轮失败为验证脚本 `plan_row_labels()` 漏匹配「打开文件」标题导致确认按钮未点击（已改为匹配所有 `role=listitem` 数字计划行），并修正代号与 v4.24 Zephyr 冲突改为 **Zora**。
- **产物**：ISO `ploxOS-v4.63-amd64.iso` 2,558,547,968 B SHA256 `e84677f9c31b8b5d82554745b64304e396158e149a379e531f291bf310436a08`（BIOS+UEFI 双入口，卷标 `NOVAOS_V4`）；squashfs 2,449,514,496 B SHA256 `40b31804e01ae508b5851735152d17aae96b0518be9db3a0ffd4c2057523985f`；zip 2,545,623,069 B SHA256 `18d88b77611c6d15cd99ebbb4a5f2de1f309b80df59076c9bea775cad0f4e05e`；`.001` 1,468,006,400 B SHA256 `a6ce1122587f59a9ccf533362b0947e01decfe72ad2dc902d3e89766b9dd7b92`、`.002` 1,077,616,669 B SHA256 `1c3779a1a4e705a5a721d90da2be986104227228f504b10c5be2277fd0894e21`；site.zip 3,012,514 B SHA256 `6f73f3ddddf69fc6a3fde512f80c863d42886b0644316990d4de5a16ea0e83de`；docs.zip（重新归档最终 docs/，校验见 LATEST）；src.zip 3,652,662 B SHA256 `88388667bcb56db86a5655eab0fc5c7ed1a9c51ec0649a7e450d48f5df0e458e`。
- **截图与官网**：`screenshots/v4.63/` 21 张真实 QEMU 1920×1080 PNG（含 16/17 干净重拍）；官网新增 5 张 `v463-*.webp`，site/index.html、SITE.md、_redirects、sitemap 已切到 v4.63 Zora Release。
- **发布**：GitHub Release https://github.com/sishangqu/ploxOS/releases/tag/v4.63 （id `507268251`，latest，2027-01-02T05:18:54Z；资产 `.zip.001` 1,468,006,400 B digest `a6ce1122...`、`.zip.002` 1,077,616,669 B digest `1c3779a1...`、`SHA256.txt` 456 B digest `a6935322...`，均与本地一致）；main `5ee532c` + docs 收尾提交，tag `v4.63`（tag object `3a7f7aad...`），gh-pages `accf330`；双备份 `/home/user/Doubao/ploxOS-backup/v4.63/` 与 `/home/user/workplace_backup/ploxOS-v4.63-20270102/` 及 LATEST 完成；site.zip 3,012,514 B SHA256 `6f73f3ddddf69fc6a3fde512f80c863d42886b0644316990d4de5a16ea0e83de`；Cloudflare Pages 仍需 Dashboard 手动上传 v4.63 site.zip。

## 上一版本：v4.64（Juno · AI 多会话对话中心与本地持久化 · 已验收并发布）

目标：在 v4.63「先计划、再确认、可取消」基础上，把 AI 提问窗口从单一会话流升级为完整的本地多会话对话中心：用户可并行保留多个对话、随时切换与回顾，重启后仍在；为后续 AI 桌面操作层与知识问答提供会话基础。

功能范围：
1. **本地持久化会话 API**：`plox_ai.py` 新增 `ai_sessions_list(q)` / `ai_sessions_action(data)`，持久化到 `~/.config/ploxos/ai-sessions.json`（原子写入、0600，`PLOXOS_AI_SESSIONS_FILE` 可覆盖测试）；支持 `create/save/append/rename/pin/activate/delete/clear` 动作；最多 30 个会话、每个 100 条消息，单条消息上限 8000 字符；清洗角色/来源（仅 http/https）/搜索状态；自动标题取首条用户消息（28 字截断），首次用户消息到来时自动命名；置顶优先、最近更新排序；`q` 关键词搜索标题/预览/全部消息内容；删除当前会话自动切到下一个置顶/最近会话，无会话时返回 `active_id=""`；`append` 用于后台任务完成通知追加到发起会话而不切换当前会话。
2. **API 路由与能力发现**：新增 `GET /api/ai/sessions`（列出摘要 + `active` 完整消息 + `active_id`）与 `POST /api/ai/sessions`（动作）；`ai_capabilities.endpoints` 31 → 32，新增 `agent.sessions=true`、`agent.session_persistence=true`。
3. **AI 提问窗口多会话 UI**：header 新增「对话」按钮与计数；modebar 新增当前对话标签（`当前对话：标题`，点击也可展开）；面板 `#aiSessionsPanel` 提供「＋ 新对话」「导出」（当前对话导出 Markdown）「收起」、搜索框、内联重命名输入与保存/取消、会话列表（置顶优先、当前高亮、消息数+预览）；每行按钮「切换对话」「置顶/取消置顶」「重命名」「删除」。
4. **会话状态与兼容**：每个会话独立保留消息、联网来源、搜索元信息、`goto-ai`/`plan` 动作；旧版 `nova.ai.history` 单会话 localStorage 首次打开自动迁移为第一个持久化会话；单会话保留消息上限 20 → 40，发送模型上下文仍取最近 20 条；任务完成通知按任务发起会话投递（`aiDeliverTaskMessage` + `append`）；切换会话清空待确认计划卡片；回答进行中禁止切换/新建/删除当前会话；清空按钮改为清空当前会话并重置标题，不影响其他会话。
5. **测试与验证**：新增 `tests/test_v464_ai_sessions.py` 覆盖创建/保存/追加/置顶/搜索/重命名/激活/删除/清空/上限淘汰/净化/损坏恢复/写入失败/路由与能力/UI 标记/版本 4.64 Juno；既有版本断言更新为 4.64 / Juno / 32 endpoints；全量单测通过；rootfs 同步、zstd-12 squashfs 与 ISO 重建并校验 BIOS+UEFI；`ploxOS-hosttest/verify_v464.py` 在 QEMU/OVMF 真实镜像回归 v4.59–v4.63 并新增多会话 UI 验证：打开面板、新建对话、第二对话发送计划预览并取消、置顶、重命名、搜索过滤、切换加载历史、删除非活动、删除活动自动回退、切桌面重开窗口后持久化恢复、配置文件 0600；保存真实截图。
- 验收标准：单测全过 + 真机 0 失败；生成 CHANGELOG/REPORT/AUTO-PROGRESS-v4.64、zip/分卷/SHA256、双备份、GitHub Release v4.64 与官网同步。
- 验证方法：`verify_v464.py`（在 v4.63 脚本 70 项基础上扩展会话测试）；检查 `/home/nova/.config/ploxos/ai-sessions.json` 权限 600 与 API 状态。
- 风险与回滚：会话文件采用临时文件 + fsync + `os.replace` 原子写入，损坏时重置为空不阻塞 AI 功能；删除当前会话自动回退到剩余会话；任务完成通知投递到发起会话避免串话；若真机失败保留已发布 v4.63 并记录证据，不得虚报；跨轮未完成时在 AUTO-PROGRESS-v4.64 记录检查点与下一轮最小动作。

### 本轮启动记录（2027-01-02 15:34）

- 版本：v4.64（Juno · AI 多会话对话中心与本地持久化）
- 假设：v4.63（Zora）已验收发布并双备份；新版本代号 Juno 未在历史版本使用；`plox_ai.py` 历史持久化与 `plox_ai.ai_history` 模式可复用。
- 目标：实现后端 `ai_sessions_*` + `/api/ai/sessions`、AI 提问窗口多会话面板（新建/切换/置顶/重命名/搜索/删除/导出/清空当前）与旧单会话迁移；完成单测、rootfs、ISO、QEMU 真机验证与截图后打包、双备份、GitHub Release v4.64 与官网同步。
- 验收：`verify_v464.py` 在最终 ISO 上 0 失败并保存真实截图；zip/分卷/SHA256 与 Release 资产一致；main/tag/gh-pages/官网/双备份/LATEST 同步。
- 风险：会话持久化写入失败不得影响对话；旧 localStorage 迁移只执行一次；删除活动会话与后台任务完成通知不得串话或丢失；若真机失败保留 v4.63 已发布版本并记录证据。

### v4.64 验收结果（2027-01-02）

- **单测**：新增 `tests/test_v464_ai_sessions.py` 4 项；既有测试版本断言更新 4.64 / Juno / 32 endpoints；全量 **173 tests OK**（`/tmp/v464-unittest-pre.log`、`/tmp/v464-unittest-pre2.log`、回填 zip_bytes 后 `/tmp/v464-unittest-final.log`）。
- **真机**：`verify_v464.py` 在最终 ISO 上 **81/81 PASS，VERIFY_RC=0**（`/tmp/v464-verify.log`、`/tmp/v464-verify/report.json`）：`SHELL_READY after 85 s`；version=4.64、endpoints=32（含 `/api/ai/sessions`）、`/etc/issue` 为 `ploxOS v4.64 (Juno) — x86_64`；v4.59–v4.63 全套回归（存储卡片轮播、此电脑多卷、多标签、批量重命名三模式与冲突、剪贴板/拖拽/快捷键、计划预览/取消/确认/取消任务/直接规则任务）全部通过；多会话：面板 1 个会话 11 条消息、`ai-sessions.json` 权限 `600 2199`、新建第二对话并取消「打开计算器」计划（3 条 / A 11 条无串话）、置顶、重命名「计算器计划」、搜索「自我介绍」过滤 1/2、切换回 A 加载 11 条历史并显示当前对话 chip、删除非活动 B、新建 C 后删除活动 C 自动回退 A、切到 AI 工作台再切回并重开 AI 提问窗口后面板仍恢复 1 个置顶会话 11 条消息。
- **产物**：ISO `ploxOS-v4.64-amd64.iso` **2,558,560,256 B** SHA256 `bd7bbe129bd296385af576ffd958a9b7035a5347ca41c5339d130711d5dccd5f`（BIOS+UEFI 双入口）；squashfs **2,449,526,784 B** SHA256 `51efd7fd9d09b86846ba17d730f077f1c986a3bdb63e064f622e5d9aa85ab705`；zip **2,545,633,684 B** SHA256 `99fab1cbb809301913302723cc105f282f4a6488a17022fcbe4c5e33a0c50288`；`.001` 1,468,006,400 B SHA256 `edbe37003b0604450dd03a2ed4ad37340fcd5d882b04c9a186c989581c183f1c`、`.002` 1,077,627,284 B SHA256 `c858d184cedfb9a70d1fef456da79310a380ec67ebba5d965072cc625e131a7f`（拼接 SHA256 与完整 zip 一致）。
- **截图**：`screenshots/v4.64/` 26 张 1920×1080 PNG；官网 5 张 `v464-*.webp`。
- **发布**：GitHub Release https://github.com/sishangqu/ploxOS/releases/tag/v4.64 （id 507395948，latest，资产 .001/.002/SHA256.txt，digest 与本地一致）；main 功能提交 `da06873` + docs 收尾提交，tag `v4.64`（tag object `d193e5e4…`），gh-pages `49571c0`；双备份 `/home/user/Doubao/ploxOS-backup/v4.64/` 与 `/home/user/workplace_backup/ploxOS-v4.64-20270102/` 及 LATEST 已写入。
- **已知说明**：环境初始缺少 QEMU/OVMF，已通过 Aliyun 镜像源安装；ISO 内嵌 `update.json` zip_bytes=0，磁盘 rootfs 与仓库回填 2545633684；`ploxos.pages.dev` 仍需 Dashboard 手动上传 `ploxOS-v4.64-site.zip`。

## 当前版本：v4.65（Kestrel · 鸿蒙 HAP 兼容层 Phase 1 · 已发布 2027-01-02）

来源：2027-01-02 用户新增需求「可以添加一个鸿蒙兼容层吗」，按最新要求并入当前版本并优先实现；原计划的 AI 对话中心增强顺延至 v4.66。

目标：在应用中心新增独立「鸿蒙兼容层」，为 HarmonyOS / OpenHarmony `.hap` 应用提供 Phase 1 兼容基础，不虚称已具备完整 ArkTS/ArkUI 运行时：
- **安全 HAP 解析与校验**：`plox_ohos.py` 解析 Stage `module.json` 与 FA `config.json`，提取 bundleName、版本/API、Ability/技能/入口、权限、图标、签名标记、`ets/modules.abc` 与原生库 ABI；拒绝 ZIP 路径穿越、绝对路径、符号链接、重复条目、加密包、非法 bundleName 与超限压缩包；inspect 零落盘。
- **安装 / 覆盖 / 卸载**：原子安装到 `/opt/nova-apps/ohos/apps/<bundle>/`（`files/`、`meta.json` 0600、`preview.html`、图标、`runtime.mode|entry`、`ohos-<bundle>.desktop`），生成 `X-PloxOS-Ohos=true` 桌面入口，应用中心显示「鸿蒙」来源标记；支持安装含 ARM64（`arm64-v8a`）等任意 ABI 原生库的 HAP 并保留原始 `.so`，界面与元数据展示原生库 ABI 与数量（已安装未执行）；`/api/ohos` GET 状态、POST `inspect/install/launch/uninstall`，`/api/ohos/icon?bundle=` 图标；能力端点 32 → 33。
- **WebAbility 兼容运行**：带 `resources/rawfile/**/*.html` 页面资源且无 ArkTS 字节码（或 ability type=web）的 HAP 由内置 `plox-browser` 以本地文件窗口真实启动，`/usr/bin/nova-compat ohos <bundle>` 也可从桌面/应用中心启动。
- **诚实兼容性说明**：仅含 `ets/modules.abc` 的 ArkTS/ArkUI 包与 ARM64 原生库包明确标记 `supported=false` 并给出原因；启动时打开本地离线 `preview.html` 兼容性报告（Ability/权限/包信息/后续 ArkRuntime 路线），不伪装已运行。
- **UI**：应用中心卡片「鸿蒙兼容层」→ 面板展示阶段、WebAbility/ArkTS 状态、已安装数量；输入本机 `.hap` 路径检测/安装；结果卡展示名称/Bundle/版本/API/Ability/权限/兼容级别；已安装列表含图标、运行徽标、启动、卸载与启动反馈。
- **验收**：新增 `tests/test_v465_ohos_compat.py` 覆盖解析、安装/卸载、图标与桌面入口、ArkTS/native 诚实预览、FA 回退、恶意包拒绝、UI/capabilities/版本断言；全量单测通过；最终 ISO QEMU/OVMF 真机验证鸿蒙兼容层面板、检测/安装 Web HAP、WebAbility 真实浏览器窗口、ArkTS 包预览页、卸载与 v4.59–v4.64 回归；截图、zstd-12 squashfs/ISO、zip 分卷、双备份、Release v4.65 与官网同步。
- **风险与回滚**：HAP 只作为不可信压缩包处理（限制大小/条目/路径/符号链接）；原生 ArkTS 与 ARM64 运行不在此版本宣称支持；若真机失败保留 v4.64 并记录证据，不得虚报。

### 本轮启动记录（2027-01-02）

- 版本：v4.65（Kestrel · 鸿蒙 HAP 兼容层 Phase 1）。
- 假设：v4.64 已发布并双备份；`/opt/nova-apps` 为应用中心持久化目录；内置 `plox-browser` 支持本地 HTML 文件；QEMU/OVMF 仍可用。
- 目标：实现 `plox_ohos.py` 与 `/api/ohos`（GET/POST + icon）、`nova-compat ohos`、应用中心「鸿蒙兼容层」面板；补单测并同步 rootfs、重建 ISO，QEMU/OVMF 真机验证 WebAbility 启动、ArkTS 诚实预览、卸载与 v4.64 回归；通过后完成文档、打包、双备份、Release v4.65 与官网同步。
- 验收：179+ 项单测通过；`verify_v465.py` 在最终 ISO 上 0 失败且保存真实截图；zip/分卷/SHA256 与 Release 资产一致；main/tag/gh-pages/官网/双备份/LATEST 同步。
- 风险：不可信 HAP 安全边界；WebAbility 包结构与真实 HarmonyOS 差异；不虚称原生 ArkTS/ArkUI 已运行；若真机失败保留 v4.64 并记录证据。

## v4.66（Lumen · 鸿蒙兼容层 Phase 2：官方资源解析 + ArkTS 静态诊断 · 已发布）

背景修正（2027-01-02 23:xx 用户最新指示）：「需要 ArkTS 兼容，全面兼容，如果不行，到时候要么就回退 qemu OpenHarmony 虚拟机再说」→「先做兼容层，不行再回退」。因此 v4.66 暂停原定 AI 对话中心增强，优先继续推进 ploxOS 内置鸿蒙兼容层；QEMU OpenHarmony 虚拟机方案仅作为后续评估/回退备选，不在本版本交付，也不虚称 ArkTS/ArkUI 已完整运行。原 v4.66 的 AI 对话中心增强（服务端全文搜索/会话备份/消息级操作）顺延。

目标：在 v4.65 官方 OpenHarmony HAP 实测结论基础上，把兼容层的「包管理」推进到「官方编译资源解析 + ArkTS 静态诊断」：
- **官方 `resources.index` 解码（优先）**：实现 Restool 旧版索引（Restool 6.0.0.001：128 字节头 + KEYS 多语言配置 + IDSS 资源 ID 表 + record 字符串记录）安全有界解析；支持默认/en/zh-CN/zh 多配置，按 zh-CN → zh → 默认 → 其它顺序选择字符串，解析 `$string:app_name`、Ability 标签/描述与权限 reason；官方 `Clock_Demo.hap` → `ArkTSClock`/`时钟`，`Calc_Demo.hap` → `DistributeCalc`/`计算器`/权限说明「允许不同设备间的数据交换」，不再回退 `entry`；损坏/非 Restool 索引安全忽略并回退明文 `string.json`/bundle 短名。
- **ArkTS 字节码静态诊断（不执行）**：读取 `ets/modules.abc`（PANDA 魔数、字节数），从字符串表静态识别源码模块列表、`@ohos`/`@system` Kit 导入、ArkUI 组件/装饰器 token，并解析 `$profile` 页面清单（`pages/Index`）；元数据新增 `resource_index / resource_string_count / arkts_info / pages_declared / pages` 并写入 `meta.json` 与列表输出；`/api/ohos` 状态升级 Phase 2、version 4.66 Lumen、`runtime.resource_index=true / arkts_introspection=true`，仍保持 `arkts=false / native=false`。
- **诚实预览与 UI**：预览页新增「ArkTS 静态诊断（不执行字节码）」面板（字节码入口/大小/格式、声明页面、源码模块、系统 Kit、ArkUI 组件、执行状态），包信息显示编译资源表解码条数；应用中心面板检测结果展示资源解析与 ArkTS 静态诊断摘要，阶段文案更新为 Phase 2，仍明确标注「原生 ArkTS / ArkUI 尚未接入」。
- **可选回退评估（不交付）**：记录 QEMU OpenHarmony x86_64 2in1 镜像宿主侧试验（TCG 启动、vendor fstab 与 userdata 文件系统不匹配导致 /data 初始化告警、无 KVM 下速度慢/未取得桌面与官方 HAP 运行证据），仅作为若原生兼容层无法满足全面 ArkTS 兼容时的备选，不进入 v4.66 ISO。
- **验收**：新增 `tests/test_v466_ohos_phase2.py`（合成旧版 `resources.index` 多语言解码与 zh-CN 选择、损坏索引回退、ArkTS 静态诊断、预览页 Phase 2 标记、状态断言，以及 `PLOXOS_OFFICIAL_HAP_DIR` 提供时对官方 Clock/Calc HAP 的真实解析断言）；全量单测通过；重建 ISO 后在 QEMU/OVMF 真机 ISO 上验证官方 HAP（Clock/Calc）inspect/install/launch 预览、中文名与权限说明、ArkTS 静态诊断面板、应用中心 UI 及既有功能回归；文档/截图/zip 分卷/双备份/Release v4.66/官网同步（若本轮时间不足，必须如实记录检查点，不得虚称已发布）。
- **风险与回滚**：`resources.index` 仅按不可信二进制做有界解析（≤8MB、块计数/边界检查、异常即回退）；PANDA 字节码仅做 ASCII 字符串静态扫描，绝不执行；不宣称官方 ArkTS 应用可运行；若真机失败保留 v4.65 并记录证据。

### 本轮启动记录（2027-01-02 23:35）

- 版本：v4.66（Lumen · 鸿蒙兼容层 Phase 2）。
- 用户最新指示：先做兼容层，不行再回退 QEMU OpenHarmony 虚拟机；因此暂停 QEMU VM 宿主试验（已停止 QEMU/hdc 进程释放资源），优先实现原生兼容层 Phase 2。
- 假设：v4.65 已发布并双备份；源码与 rootfs、QEMU/OVMF 工具链仍可用；官方 HAP 可从项目目录 `ohos-qemu-test/hap/` 获取。
- 目标：实现 `plox_ohos.py` 官方 `resources.index` 解码 + ArkTS 字节码静态诊断、`server.py` 能力契约升级、应用中心 Phase 2 展示、预览页静态诊断面板；补单测，同步 rootfs/重建 ISO，QEMU/OVMF 真机验证官方 HAP 与既有功能，按规则完成文档、打包、备份、Release 与官网同步。
- 验收：全量单测通过（含官方 HAP 可选测试）；`verify_v466.py` 在最终 ISO 上 0 失败；官方 Clock/Calc HAP 在 guest 中解析为 ArkTSClock/DistributeCalc、中文标签/权限说明、资源条数、ArkTS 模块/Kit/组件与页面诊断可见；产物与 GitHub Release 资产 digest 一致。

## v4.60–v4.99 迭代候选池（每轮按价值与风险挑选）

- AI 桌面操作层：任务执行前计划预览/确认、长任务分步重试、任务取消与恢复、更多内置应用语义动作、PloxIR 规则覆盖与自然语言解析。
- 本地模型与双模型协同：0.5B/0.8B 分工、上下文与推理体验、模型加载与内存保护、联网搜索与知识问答引用。
- 主桌面体验：AI 提问窗口、任务卡、灵动岛与多桌面交互优化；应用启动与窗口管理；通知与快捷控制。
- 应用生态与兼容性：应用中心、内置应用、Wine/AppImage/解包应用、浏览器与多媒体。
- 系统工程：性能、稳定性、安全隔离、更新与安装链路、发布自动化与文档站点。

## v5.00 阶段里程碑（提前拆解、逐版验证）

v5.00 必须是实质性功能升级集合，而非版本号跳跃。进入 v4.9x 阶段前将 v5.00 候选功能拆成多个可在 v4.x 中逐项验证的子版本；最终 v5.00 需完成真实 QEMU/OVMF 全流程验证、截图、报告与发布。

## 历史

- 2027-01-01：建立路线文件；v4.57 任务激活态 `open_app` 确认超时根因定位并修复，最终 ISO（zstd squashfs）真机验证通过，v4.57 完成发布。
- 2027-01-01：v4.58 首轮真机验证发现并修复代理启动覆盖任务来源/ID 问题；最终 ISO 再次真机验证通过（140 tests OK），v4.58 完成发布；规划下一版本 v4.59「AI 任务历史管理升级」。
- 2027-01-01：用户新增 v4.59 需求「文件管理器像 Windows 一样显示磁盘、层层深入；桌面存储卡片不要一直卡着一个磁盘」，并入 v4.59 实现；最终 ISO QEMU/OVMF 真机 34/34 通过（首轮发现 zram 伪磁盘并修复），148 项单测通过，完成打包/双备份/GitHub Release v4.59/官网同步；规划下一版本 v4.60「文件管理器文件操作与目录搜索」（搜索排序、新建/重命名、回收站、路径/属性）。
- 2027-01-01：v4.60 完成文件操作与目录搜索、回收站与属性弹窗，154 项单测与 QEMU/OVMF 真机 37/37 通过，修复 rootfs os-release 版本标识、ai_bridge 语义目标刷新滞后与复制路径无焦点回退；进入打包/发布收尾，规划 v4.61「文件管理器批量操作与拖拽复制/移动」。

### 本轮启动记录（2027-01-02 07:18）

- 版本：v4.62（Yuki · 文件管理器多标签页与批量重命名）
- 目标：实现文件管理器多标签（Ctrl+T/W/Tab、点击切换、复制路径新标签、每标签独立路径/历史/搜索排序视图、最后标签关闭回单标签空态与历史清空）；实现批量重命名弹窗（查找替换 / 前缀后缀 / 连续编号、实时旧名→新名预览、冲突/非法名预检不覆盖、逐项结果）与后端 `POST /api/fs/batch-rename`；保留 v4.59/v4.60/v4.61 文件管理能力并回归验证；通过后完成文档、打包、备份、GitHub Release 与官网同步。
- 验收：新增 `tests/test_v462_tabs_batchrename.py`，全量单测通过；`ploxOS-hosttest/verify_v462.py` 在最终 ISO（QEMU/OVMF）0 失败；17+ 张真实截图（按实际需要）；Release v4.62 latest 与资产 digest 校验通过；官网/GitHub Pages 更新；双备份一致。
- 风险：批量重命名两阶段 rename 失败回滚；全量预检任何非法/冲突整批不落盘；标签状态仅内存会话不改磁盘。

- 2027-01-02：v4.62（Yuki）完成文件管理器多标签页与批量重命名，164 项单测与 QEMU/OVMF 真机 52/52 通过，修复验证脚本对标签/搜索语义与时序误判；完成打包、双备份、GitHub Release v4.62（latest）与 main/tag/gh-pages 同步；规划下一版本 v4.63「AI 任务计划预览与执行确认」。
- 2027-01-02 12:10：定时轮次续作 v4.62 发布收尾：发现 503 后 Release 实际为含全部 3 个资产的草稿（id 507075730），通过 API PATCH 发布并设为 latest，资产 digest 与本地一致；补完 site.zip、gh-pages 5ca0b81、双备份、LATEST 与 REPORT 发布记录。

### 本轮启动记录（2027-01-02 12:20）

- 版本：v4.63（Zora · AI 任务计划预览与执行确认）
- 假设：v4.62 已完整发布；工作树已有 v4.63 计划/取消后端与前端改动，语法检查和 `ai_plan_create` 手测通过；当前全量单测 169 项通过（新增 `tests/test_v463_plan_confirm.py` 5 项）。
- 目标：补齐 zipline 版本/文案/文档，真实 QEMU/OVMF 验证计划卡片预览（规则计划零副作用）、取消不落盘、确认后执行「在文本编辑器里写一段自我介绍」生成 496 B 文件与取消状态/历史，回归 v4.62 文件管理器多标签/批量重命名；通过后完成打包、双备份、GitHub Release v4.63 与官网同步。
- 验收：`verify_v463.py` 在最终 ISO 上 0 失败并存真实截图；zip/分卷/SHA256 与 Release 资产一致；main/tag/gh-pages/官网/双备份/LATEST 同步。
- 风险：计划预览必须零副作用；取消需终止代理进程并让前端轮询收敛；若真机失败保留 v4.62 已发布版本并记录证据，不虚报。
- 2027-01-02 13:15：v4.63（Zora）完成 AI 任务计划预览与执行确认、运行中任务取消；169 项单测与 QEMU/OVMF 真机 70/70 通过（首轮验证脚本计划行匹配遗漏已修复，代号由 Zephyr 改为 Zora 避开 v4.24）；完成 squashfs/ISO/zip/分卷/site.zip/docs.zip/src.zip、官网更新与双备份，进入 GitHub Release v4.63 发布。
- 2027-01-02：v4.64（Juno）完成 AI 多会话对话中心与本地持久化，173 项单测与 QEMU/OVMF 真机 81/81 通过，完成打包、双备份、GitHub Release v4.64 与官网同步；规划下一版本 v4.65「AI 对话中心增强：服务端全文搜索、会话备份与消息操作」。
- 2027-01-02：用户新增需求「可以添加一个鸿蒙兼容层吗」，并入 v4.65（Kestrel · 鸿蒙 HAP 兼容层 Phase 1）；实现安全 HAP 解析/安装/卸载、Ability/权限/图标/桌面入口、WebAbility 兼容运行与 ArkTS/native 诚实兼容性说明，原 AI 对话中心增强顺延至 v4.66（Lumen）。
- 2027-01-02 22:40：用户要求「拿官方 hap 试一下」——在 v4.65 最终 ISO 真机 guest 实测 OpenHarmony 官方 `Clock_Demo.hap`/`Calc_Demo.hap`：inspect/install（官方图标提取、meta 0600、preview）/应用中心刷新显示 2 个/启动离线兼容性说明页（不冒充运行 ArkTS）/卸载清空全部成功；结论为 HAP 包管理层可行、完整 ArkTS/ArkUI 运行尚不可行；发现二进制 `resources.index` 导致 `$string:app_name` 回退 `entry`，并入 v4.66 优先项。证据见 `docs/OFFICIAL-HAP-TEST-v4.65.md` 与截图 37/38。
- 2027-01-02：用户最新要求「先做兼容层，不行再回退」；暂停 QEMU OpenHarmony VM 宿主侧试验（2in1 镜像 TCG 启动中 /data 仍有初始化告警、无 KVM 且未取得桌面/官方 HAP 运行证据，保留为备选），v4.66 聚焦鸿蒙兼容层 Phase 2：官方 `resources.index` 多语言解码与 ArkTS 字节码静态诊断，保持 ArkTS/ArkUI 原生执行未接入的诚实边界。
- 2027-01-02：v4.66（Lumen）完成官方 `resources.index` Restool 旧版格式多语言解码与 ArkTS 字节码静态诊断，官方 Clock_Demo.hap 正确解析 ArkTSClock/时钟/7 条资源/5 模块/页面 pages/Index，Calc_Demo.hap 解析 DistributeCalc/计算器/权限说明「允许不同设备间的数据交换」/13 模块；新增 5 项单测，全量 185 tests OK（1 skipped），官方 fixture 5/5；构建 zstd-12 squashfs 2,449,547,264 B 与 ISO 2,558,580,736 B（BIOS+UEFI 双启动），QEMU/OVMF 真机 `verify_v466.py` 115/115 通过（首轮 114/115，验证脚本 OCR 误读标题 ArktsClock→ArkrsCock，裁剪标题行二次 OCR 后全新实例重跑全绿）；39 张真机截图归档；v4.66 已完成打包（zip 2,545,656,088 B、分卷 .001/.002、site.zip 3,934,649 B）、双备份、GitHub Release v4.66（id 507811273，资产 digest 与本地一致）、main/tag/gh-pages 同步与官网更新；规划下一版本 v4.67（Mira）。

## 计划下一版本：v4.67（Mira · 鸿蒙兼容层 Phase 2.5：多语言资源切换 + 批量 HAP 兼容性报告 + ArkTS 执行可行性验证）

- **版本号**：v4.67（Mira），在 v4.66 发布后启动。
- **目标功能**：
  1. **多语言资源选择与展示**：鸿蒙兼容层面板检测/预览支持选择语言配置（默认/zh-CN/en-US），同一官方 HAP 可在中英文应用名/Ability/权限说明间切换；`GET /api/ohos` 暴露可用语言列表，`meta.json` 保留 strings_by_locale。
  2. **批量 HAP 兼容性报告导出**：应用中心面板支持扫描目录 / 多选 HAP，汇总兼容类型（web_ability/arkts/native/metadata_only）、应用名、版本、资源解码条数、ArkTS 静态诊断摘要、原生库 ABI，导出 Markdown/JSON 报告（仅内存/用户目录，不执行 HAP 代码）。
  3. **ArkTS 执行可行性 spike（只做评估不虚称）**：调研 OpenHarmony ArkRuntime/ArkUI 在 Debian 12 x86_64 上的可移植边界与替代方案（静态 JSON 资源解析、PANDA 解释器可行性、QEMU OpenHarmony 回退成本），形成 `docs/ARKTS-RUNTIME-EVAL-v4.67.md` 决策建议；不把评估写成已运行。
  4. **官方 HAP 图标/入口完善**：验证 `$media:` 多分辨率图标提取与已安装列表图标展示，官方 Clock/Calc 图标在应用中心与应用卡片正确显示。
- **验收标准**：(a) 中/英/默认资源切换 API 与 UI 断言通过；(b) 批量扫描 2 个官方 HAP + 合成 Web/ARM64 HAP 输出报告字段完整、零执行副作用；(c) 图标接口返回官方 PNG 且 UI 列表显示；(d) 全量单测通过；(e) ISO 经 QEMU/OVMF 真机验证通过并留存截图；(f) 诚实记录 ArkTS 运行时未接入与 QEMU 备选评估结论。
- **验证方法**：`tests/test_v467_*.py` 单测 + `verify_v467.py` 真机（官方 Clock/Calc HAP 中英文切换、批量报告、图标显示、v4.59–v4.66 回归）；rootfs 同步校验、zstd-12 squashfs、xorriso ISO、El Torito 双启动检查。
- **回滚/风险**：语言选择与报告均为新增只读接口，失败可回退到 v4.66 默认语言解析；ArkTS 运行时评估不进入运行时改动，若判断不可行则按用户指示评估回退 QEMU OpenHarmony 虚拟机（需 KVM 或更长 TCG 验证，不轻率交付不可用镜像）。


### 本轮启动记录（2027-01-03 00:53）

- 版本：v4.67（Mira · 鸿蒙兼容层 Phase 2.5）。v4.66 已完整发布并双备份，本轮按用户「先做兼容层，不行再回退」继续推进兼容层。
- 实现计划：多语言资源表保存与切换（API/UI/预览页）、批量 HAP 兼容性报告（Markdown/JSON，静态只读，可保存到用户目录）、图标 `$media:` 元数据与提取验证、`docs/ARKTS-RUNTIME-EVAL-v4.67.md` 诚实评估；全量单测、rootfs 同步、zstd-12 squashfs、xorriso ISO、QEMU/OVMF 真机验证（`verify_v467.py`）、zip 分卷、双备份、GitHub Release v4.67、官网同步。
- 验收：v4.67 单测全绿；真机验证通过并保存真实截图（含官方 Clock/Calc 中英文资源切换、批量报告保存与列出、图标显示、v4.59–v4.66 回归）；产物哈希与 Release 资产一致；失败则如实记录证据并保留可测 ISO。
- 风险/回滚：语言切换与批量报告为只读解析，不执行 HAP；若真机或发布失败可回退 v4.66 镜像；原生 ArkTS/ArkUI 运行时仍未接入，不虚称。

- 2027-01-03 03:20：**v4.67（Mira）完成并正式发布**。实现鸿蒙 HAP 兼容层 Phase 2.5：多语言资源表解析与切换（default/zh-CN/zh/en/en-US，API/应用中心检测卡资源语言下拉/离线预览 `#localeSel`，官方 Clock_Demo.hap「时钟」↔「Clock」、Calc_Demo.hap「计算器 / 允许不同设备间的数据交换」↔「Calculator / Allow data exchange between different devices」）、批量 HAP 兼容性报告（最多 40 个 `.hap` 只读静态扫描，保存 `~/Desktop/ploxOS-HAP-compat-report.{md,json}` 0644，损坏包不中断，不执行 HAP 代码）、图标/媒体元数据与 `/api/ohos/icon` 6790B PNG、`docs/ARKTS-RUNTIME-EVAL-v4.67.md` 路线评估；保持 `arkts_runtime=false`、`native_runtime=false`。191 项单测 OK（2 skipped，官方 fixture 定向 11/11）；QEMU/OVMF 最终 ISO 全新实例 `verify_v467.py` **125/125 通过**（42 张 1920×1080 截图）；squashfs 2,449,551,360 B / ISO 2,558,584,832 B / zip 2,545,658,867 B（`.001` 1,468,006,400 + `.002` 1,077,652,467）；GitHub Release v4.67（id 507979260，资产 digest 与本地一致）、main `25c7364` + tag `v4.67` + gh-pages `59d0157`、site.zip、双备份与 LATEST 完成；Cloudflare Pages 需用户 Dashboard 手动上传 site.zip。

## 计划下一版本：v4.68（Nyx · 鸿蒙 HAP 兼容层 Phase 3 与稳定性收尾）

- **版本号**：v4.68（暂定代号 Nyx），在 v4.67 发布后启动。
- **目标功能**：
  1. **HAP 兼容层 Phase 3**：只读解析 HAP 签名块/证书与 module 版本元数据；支持覆盖安装/升级与版本比较（保留用户数据目录策略明确化）；多 Ability 入口展示与按 Ability 维度解析标签/图标；批量报告增加历史对比摘要（vs 上次报告）。
  2. **ArkTS 运行时路线继续评估**：在 `docs/ARKTS-RUNTIME-EVAL-v4.67.md` 基础上做最小 PANDA/ABC 解析或资源混合解码可行性实验，明确哪些子集可静态还原；未达到真实执行标准前继续保持 `arkts_runtime=false`，不虚称官方 ArkTS 应用已运行。
  3. **真机稳定性专项**：排查 TCG 下 `direct_rule_task_regression` 偶发 17s 失败（前端确认/轮询抖动），增加任务错误详情落盘/前端确认超时诊断与合理重试策略，目标连续多轮真机验证无偶发失败。
  4. **官网与发布链路**：沿用 zip/分卷/SHA256/双备份/GitHub Release/gh-pages 流程，评估不依赖人工 Dashboard 的 Cloudflare 部署备选（若仍无凭据则继续如实标注手动）。
- **验收标准**：(a) Phase 3 新增能力有单测与真机 UI/API 证据；(b) 全量单测通过且 v4.59–v4.67 回归全绿；(c) 最终 ISO 在全新 QEMU/OVMF 实例 0 失败并保存真实截图；(d) Release 资产 digest、main/tag/gh-pages、双备份 SHA256 一致；(e) 原生 ArkTS 运行时边界如实标注。
- **验证方法**：`tests/test_v468_*.py`、`verify_v468.py` 真机回归、rootfs 同步校验、zstd-12 squashfs、xorriso ISO（BIOS+UEFI）、GitHub API 资产核对。
- **回滚/风险**：新增解析/报告/安装策略均保留兼容回退；若覆盖安装策略影响既有安装数据则保留不覆盖路径；ArkTS 运行时实验失败不影响兼容层既有能力，随时回退 v4.67 已发布镜像。
