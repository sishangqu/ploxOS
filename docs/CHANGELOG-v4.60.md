# ploxOS v4.60 (Wisp) 更新日志

发布日期：2027-01-01

v4.60「Wisp」聚焦 **文件管理器文件操作与目录搜索**：在 v4.59「此电脑 + 多卷逐层浏览」基础上，把文件管理器从「能看能进」升级为「能搜能管」，形成完整的日常文件管理闭环。

## 新增与改进

### 目录内即时搜索与排序

- 文件管理器工具栏新增搜索框：输入 300ms 防抖即时过滤当前目录，Esc 或清空按钮清除；「含子文件夹」复选框开启后递归搜索子目录，结果行显示相对路径；空结果给出「没有匹配“…”的文件或文件夹」明确提示。
- 排序下拉支持按 **名称 / 大小 / 修改时间 / 类型** 排序，升降序按钮即时切换；目录始终优先展示；排序与搜索状态在进入/返回目录时保留。
- 新增「显示隐藏文件」复选框，默认隐藏以 `.` 开头的文件与目录，开启后显示并标注。
- `GET /api/fs/list` 扩展参数 `hidden/q/sort/order/recursive/limit`，返回 `entries`（`name/path/type/size/mtime/hidden/ext/rel`）与 `show_hidden/q/sort/order/recursive/limit/total/truncated`；递归结果超过上限（默认 400）时截断并在摘要提示。

### 新建、重命名与冲突保护

- 工具栏与空白/行右键菜单支持「新建文件夹」「新建文本文件」「重命名」；自定义模态输入弹窗与危险操作确认弹窗（不依赖原生 prompt，在 WebKitGTK 与自动化环境均可用）。
- 新增/强化 `fs_mkdir(strict)`、`fs_touch`、`fs_rename`：统一经 `canon_user_path` 做 `/home/user`→`/home/nova` 路径归一化，拒绝空名、`/`、NUL、`.`/`..`、路径分隔符、受保护目录（`/proc /sys /dev /run` 等）与 realpath 软链逃逸；同名目标已存在时报错不覆盖；非法输入返回明确中文错误。
- 新建/重命名成功后自动刷新当前目录与面包屑，重命名保留扩展名提示；`/api/fs/touch` 支持 `{dir,name,content}` 新建与 `{path}` 兼容旧调用；`/api/fs/mkdir` 支持 `{dir,name}` 严格新建与 `{path}` 兼容旧 AI 调用。

### 回收站（移入 / 列表 / 恢复 / 单条永久删除 / 清空）

- 文件管理器删除改为移入回收站 `~/.local/share/ploxOS/Trash`：原文件保存在 `items/<trash-id>/<原文件名>`，`index.json` 记录 `id/name/original/original_dir/kind/size/deleted_at/stored`，目录 0700、manifest 0600 原子写入；若索引落盘失败自动回滚移动，避免文件丢失。
- 新增 `POST /api/fs/trash`、`GET /api/fs/trash/list`、`POST /api/fs/trash/restore`、`POST /api/fs/trash/delete`、`POST /api/fs/trash/empty`。
- 侧栏「回收站」实时显示条目数；回收站视图展示每个条目的原位置、删除时间、大小，并支持「恢复」「永久删除」与「清空回收站」；恢复时若原位置已有同名文件则拒绝覆盖并提示。
- 旧 `POST /api/fs/delete` 保留原有永久删除语义，供 AI 适配器与旧接口使用，不破坏已发布行为。

### 复制路径、属性弹窗与右键菜单

- 新增 `GET/POST /api/fs/properties`：返回名称、类型、大小、修改时间、权限、可写状态、所有者/组、挂载卷、文件系统与完整路径；目录返回子项数量。
- 属性弹窗展示类型、大小、修改时间、权限（可写/只读）、所有者、挂载卷与完整路径，并提供「复制路径」；复制优先使用 Clipboard API，失败时回退到聚焦 textarea / 选区 `execCommand('copy')`；真机 QEMU 语义点击已实际显示「已复制」。
- 行 UI 精简为「打开文件夹」箭头 + 「更多操作」按钮（`aria-label="更多操作：名称"`），点击或右键弹出上下文菜单：打开、重命名、复制路径、属性、文件互传、移入保密箱、移入回收站；工具栏保留新建文件夹、新建文本、复制路径、属性、磁盘管理、上一级等操作。

### 语义接口与兼容性

- `ai_capabilities.endpoints` 追加 9 个 v4.60 新路由；`shell/ai_bridge.js` 增加 DOM 变更观察（MutationObserver）在界面变化后 140ms 防抖刷新语义目标，让 AI 操作层与自动化验证更快看到最新按钮与列表项。
- 既有 `editor.save` 直接写 `/api/fs/write`、规则任务快路径、AI 任务历史、桌面存储卡片多卷轮播、多磁盘「此电脑」视图全部保留并回归通过。

### 系统与版本

- 版本统一至 **v4.60 / Wisp**：桌面端源码、`plox_extras.py`、`plox_guard.py`、`shell/*.js|html|css` 与 `.gz`、`browser/home.html`、`browser/plox_browser.py`、`update.json`、rootfs `/etc/issue` `/etc/issue.net` `/etc/motd`，并修复 rootfs `/etc/os-release`、`/etc/novaos-release` 与 `/etc/ploxos/update.json` 仍停留在 v4.56 的问题（系统版本接口现真实返回 4.60）。

## 测试与验证

- **单元测试**：`python3 -m unittest discover -s tests -p "test_*.py"` → **154 tests OK**；新增 `tests/test_v460_file_ops.py` 6 项（路径校验/保护/非法名/软链逃逸、mkdir/touch/rename 冲突不覆盖、搜索排序隐藏递归/limit、回收站生命周期与 0600 manifest、防覆盖恢复/永久删除/清空、属性字段与路由/能力/UI/版本标记）；既有版本断言更新到 4.60 / Wisp。
- **真机验证**：QEMU/OVMF（q35、TCG 2 核、2 GB、1920×1080）启动最终 ISO 并挂载 128 MB ext4 `DATA` 数据盘，`verify_v460.py` **37/37 项通过**（`VERIFY_EXIT=0`）：版本 4.60、26 项能力、此电脑与桌面存储卡片轮播/深层 Desktop 回归、新建文件夹/文本、搜索空结果/过滤/递归、隐藏文件开关、按大小降序、更多菜单重命名、属性弹窗与复制路径「已复制」、移入回收站与 0600 manifest、侧栏回收站列表/恢复/单条永久删除/清空、关闭文件管理器后规则任务「在文本编辑器里写一段自我介绍」done 并生成 496 字节 `/home/nova/Desktop/自我介绍.txt`。
- **产物**：ISO、zstd 12 级 squashfs、单文件 zip 与 `.001/.002` 分卷、SHA256 清单、双备份与 GitHub Release v4.60，详见 `docs/REPORT-v4.60.md`。
- **已知说明**：ISO 内嵌的 `update.json` 为构建时 `zip_bytes:0`（zip 尚未生成），构建完成后已把实测 `zip_bytes:2545028829` 回填到 `ploxOS/update.json`、`desktop-v2/update.json` 与 rootfs 磁盘文件；Cloudflare Pages `ploxos.pages.dev` 仍需在 Dashboard 手动上传 `ploxOS-v4.60-site.zip`。
