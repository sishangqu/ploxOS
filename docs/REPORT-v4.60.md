# ploxOS v4.60 (Wisp) 验证与发布报告

日期：2027-01-01（Asia/Shanghai）  
版本：**v4.60 · Wisp**  
主题：文件管理器文件操作与目录搜索（v4.59「此电脑 + 多卷逐层浏览」的第二阶段）

## 概述

v4.60 在 v4.59 已发布的 Windows 风格「此电脑」磁盘视图、多卷逐层深入与桌面存储卡片多卷轮播基础上，为文件管理器补齐日常文件管理闭环：目录即时搜索（当前目录/含子文件夹递归）、按名称/大小/修改时间/类型升降序排序、显示隐藏文件开关；新建文件夹/文本、重命名、复制路径与属性弹窗；删除改为移入回收站，支持列表、恢复、单条永久删除与清空。后端新增 9 个安全文件 API 并统一路径归一化/受保护路径/软链逃逸校验；同时修复 rootfs 系统版本标识仍停留在 v4.56 的问题，并在 `ai_bridge.js` 增加 DOM 变更观察以加速语义目标刷新。

## 核心改动

- **后端（`desktop-v2/server.py`）**：
  - `list_dir(path, show_hidden=False, q="", sort="name", order="asc", recursive=False, limit=400)` 支持隐藏文件、关键词搜索、排序、递归与截断，返回 `name/path/type/size/mtime/hidden/ext/rel` 与 `show_hidden/q/sort/order/recursive/limit/total/truncated`。
  - 新增 `TRASH_ROOT=~/.local/share/ploxOS/Trash`（`items/<id>/<basename>` + `index.json` 0600 原子写）、`fs_mkdir(strict)`、`fs_touch`、`fs_rename`、`fs_properties`、`fs_trash`、`fs_trash_list`、`fs_trash_restore`、`fs_trash_delete`、`fs_trash_empty`；统一 `canon_user_path` 归一化与 `_fs_guard_write` 保护校验，拒绝 `..`/NUL/非法名/受保护目录，realpath 防软链逃逸，不覆盖同名目标/原位置已有文件。
  - 新增路由 `GET /api/fs/properties`、`GET /api/fs/trash/list`、`POST /api/fs/trash`、`/api/fs/trash/restore`、`/api/fs/trash/delete`、`/api/fs/trash/empty`、`POST /api/fs/properties`；`/api/fs/rename` 改调严格 `fs_rename`；`/api/fs/touch` 支持 `{dir,name,content}`/`{path}`；`/api/fs/mkdir` 支持严格 `{dir,name}` 与兼容 `{path}`；`/api/fs/list` 解析 `hidden/q/sort/order/recursive/limit`；`ai_capabilities.endpoints` 追加 9 个新路由；旧 `/api/fs/delete` 保留永久删除语义供 AI 适配器使用。
- **前端（`desktop-v2/shell/app.js`、`style.css`）**：
  - 新增 `FM_VIEW={q,sort,order,hidden,recursive}`、`FM_TRASH`、`FM_SELECTED` 与 `fmPost/fmFetchTrash/fmSummaryText/fmRowsHtml/fmDirHtml/fmTrashHtml/fmListUrl/fmDialog/fmCopyText/fmNewFolder/fmNewText/fmRename/fmTrashItem/fmTrashRestore/fmTrashDelete/fmTrashEmpty/fmShowProps/fmShowCtx/fmBindRowEvents/fmRefreshDirList/fmSetSearch/fmBindSearch`；`openFiles` 支持 `__trash__`。
  - 行 UI 精简为「打开文件夹」箭头 + 「更多操作」`⋯`（含 `aria-label="更多操作：name"`），点击或右键弹出上下文菜单；自定义模态 `#fmOverlay/#fmDialog` 与属性弹窗 `.fm-props`；`fmCopyText` 增强聚焦 textarea/选区两重回退；回收站行完整展示原位置/时间/大小与恢复/永久删除按钮常显；窄屏移除会压扁 610px 侧栏的错误媒体查询，5 个行内按钮改为 2 个 + 菜单避免中心点击误触。
  - `shell/style.css` 追加 v4.60 控件/菜单/弹窗/属性/回收站样式；`shell/ai_bridge.js` 新增 MutationObserver（140ms 防抖）在 DOM 变化后刷新语义目标；所有版本字符串更新为 4.60 / Wisp，`shell/*` 与 `.gz` 使用 `gzip -9 -n` 成对更新。
- **rootfs 与系统版本**：`/etc/issue`、`/etc/issue.net`、`/etc/motd`、`/etc/os-release`（`PRETTY_NAME`/`NOVAOS_VERSION="4.60"`/`NOVAOS_CODENAME="Wisp"`）、`/etc/novaos-release`、`/etc/ploxos/update.json` 与 `/usr/lib/novaos/update.json` 全部更新为 v4.60；修复此前 rootfs `/etc/os-release` 仍为 4.56（Lyra）导致 `/api/ai/capabilities.version` 返回 4.56 的问题，真机已验证返回 `4.60`。
- **测试**：新增 `tests/test_v460_file_ops.py`（6 项）；更新 `tests/test_ai_interfaces_v452.py`、`tests/test_v454_bundle.py`、`tests/test_v459_storage_files.py` 版本断言到 4.60 / Wisp；全量 154 项通过。

## 测试结果

- **全量单元测试（构建前）**：`cd ploxOS && python3 -m unittest discover -s tests -p "test_*.py"` → **154 tests OK**（日志 `/tmp/v460-unittest.log`）。
- **全量单元测试（zip_bytes 回填后最终复跑）**：**154 tests OK**（日志 `/tmp/v460-unittest-final.log`）。
- **新增 `tests/test_v460_file_ops.py`（6 项）**：路径归一化/受保护目录/非法名/软链逃逸拒绝；mkdir/touch/rename 冲突不覆盖与递归/隐藏/排序/limit；回收站移入-列表-恢复-0600 manifest-单条永久删除-清空与防覆盖；属性字段；路由、capabilities、UI 标记与 4.60 版本断言。本地无头 Chromium + 本地 server 实测搜索/隐藏/排序/新建/重命名/属性/复制/回收站/右键菜单无 pageerror；语义 API 全流程通过（截图 `/tmp/v460-local-trash.png`、`/tmp/v460-local-ctx.png` 等，非发布资产）。

## rootfs 同步与构建校验

- **同步**：`desktop-v2` 的 `server.py, plox_extras.py, plox_guard.py, plox_browser.py, update.json, shell/*`（含 `.gz`）与 `usr/share/ploxos/browser/home.html` 同步到 `NovaOS/v2-root/usr/lib/novaos/` 或对应路径，`chown root:root`、`chmod 644`、删除 `__pycache__`；逐文件 SHA256 核对一致（含最终 `app.js`/`ai_bridge.js` 回退与 DOM 观察补丁）。
- **squashfs**：`cd NovaOS && sudo -n ./tools/mksquashfs v2-root /tmp/filesystem-v4.60.squashfs -comp zstd -Xcompression-level 12 -b 1M -noappend -no-xattrs -mem 512M -processors 2` → **2,449,473,536 字节**，SHA256 `57da66ca321df5010d45448cb9c4f136ababa2e690f2f55d38562c6d22b07cca`（日志 `/tmp/v460-mksquashfs.log`）。
- **ISO**：`./tools/xorriso -as mkisofs -o v2/ploxOS-v4.60-amd64.iso -V NOVAOS_V4 -J -joliet-long -l -r -b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -isohybrid-gpt-basdat v2-iso` → **2,558,507,008 字节**，SHA256 `724f9716d795eeea58a12748b8f6d8aa841341aeff87b8422667aea349acae65`；`xorriso -indev ... -report_el_torito plain` 确认 BIOS `/isolinux/isolinux.bin`（El Torito boot img 1 BIOS）与 UEFI `/boot/grub/efi.img`（boot img 2 UEFI）双入口。

## QEMU/OVMF 真机验证

- **环境**：QEMU 6.2.0 + OVMF（`/usr/share/OVMF/OVMF_CODE_4M.fd` / `OVMF_VARS_4M.fd`），q35、TCG 2 核、2 GB 内存、1920×1080、`virtio-vga` + `usb-tablet`、VNC :5、串口 `/tmp/plox-v457-serial.sock`、QMP `/tmp/plox-v457-qmp.sock`、hostfwd 18767→8765；数据盘 `/tmp/v460-data.img`（128 MB ext4 卷标 DATA，含 `/文档/ploxOS资料/发布说明.txt`）。启动脚本 `ploxOS-hosttest/qemu_v460_start.sh`，验证脚本 `ploxOS-hosttest/verify_v460.py`，输出 `/tmp/v460-verify/{report.json,volumes-initial.json,*.ppm}` 与日志 `/tmp/v460-verify.log`。
- **首轮真机（32/37，发现并修复）**：
  1. `version_460`：`/api/ai/capabilities.version` 返回 `4.56`（`/etc/issue` 已是 4.60，但 rootfs `/etc/os-release` 停留在 4.56）；修复 `os-release`/`novaos-release`/`/etc/ploxos/update.json` 并重新构建 ISO，最终返回 `4.60`。
  2. `ui_trash_move/ui_trash_view/ui_trash_restore`：文件管理器实际已刷新（截图显示 2 项、回收站角标 1），但 `ai_bridge` 的语义目标在异步 UI 刷新后未及时重报，验证脚本拿到旧目标（回收站 0）而点击失败；已在 `ai_bridge.js` 增加 MutationObserver + 140ms 防抖刷新，验证脚本改为等待「回收站 1」新目标后再点击，并补充属性弹窗/回收站截图前的绘制等待。
  3. 复制路径在合成点击下显示「复制失败」：`fmCopyText` 的 textarea 回退未 `focus()`；增强 `focus()+select()+setSelectionRange` 与选区回退后，最终真机语义点击直接显示「已复制」；验证脚本另保留 QMP 真实指针点击兜底路径。
  4. 同步修复验证脚本在对象属性弹窗/回收站视图截图前的帧等待，确保发布截图是真实弹窗/回收站画面。
- **最终 ISO 真机结果（37/37 PASS，VERIFY_EXIT=0）**：
  - 启动约 50 秒 shell ready；`/etc/issue` 与 capabilities 均 `v4.60 (Wisp)` / `4.60`；caps 26 个 endpoints 含 9 个新路由。
  - **v4.59 回归**：`/api/storage/volumes` 返回 2 卷（系统盘 root overlay + 未挂载 DATA /dev/vda ext4 128 MB）；桌面存储卡片显示 DATA 未挂载并轮播切换到系统盘，圆点 `查看系统盘`、`查看DATA`；文件管理器此电脑 2 张驱动器卡片；系统盘逐层进入 `此电脑 › 系统盘 › home › nova › Desktop`。
  - **新建与文本**：打开文件管理器进入 Desktop，点击「新建文件夹」弹出自定义对话框，确认后 `v460验证/` 真实创建（`/api/fs/properties` `kind=dir`），进入后面包屑为 `此电脑 › 系统盘 › home › nova › Desktop › v460验证`；新建文本 `素材.txt`（`kind=file`）；guest 侧补充 `资料子目录/深层笔记.txt`、`.secret-v460`（18 B）与 `大文件.log`（2048 B）。
  - **搜索/隐藏/排序**：搜索不存在的词返回空结果；搜索「素材」仅显示 `素材.txt`；开启「含子文件夹」搜「深层」显示 `深层笔记.txt`；隐藏文件开关开/关分别显示/隐藏 `.secret-v460`；按大小降序排列；截图 05/06/07 均为真实 QEMU 画面。
  - **重命名**：打开 `素材.txt` 的「更多操作」菜单点击「重命名」，输入 `改名素材.txt` 后磁盘旧名不存在、新名存在且行刷新为 `改名素材.txt`。
  - **属性与复制路径**：点击属性弹出 `.fm-props` 属性弹窗（名称/类型/大小/修改时间/权限/所有者/挂载卷/完整路径），点击「复制路径」按钮文本变为「已复制」（真机真实反馈）。
  - **回收站**：通过更多菜单「移入回收站」→确认对话框→移动成功（原目录消失、`/api/fs/trash/list total=1` 且 item 含原路径 `/home/nova/Desktop/v460验证/改名素材.txt`、18 字节、`index.json` 权限 0600）；侧栏显示「回收站 1」；进入回收站视图见「恢复 改名素材.txt」「永久删除 改名素材.txt」按钮；点击恢复后原文件 `properties.ok=true`、回收站 total=0；随后经 API 再入回收站 `待删1.txt`、`待删2.txt`，在回收站视图单条永久删除 `待删1.txt` 后 total=1，点击「清空回收站」并确认后 total=0 且 `items` 目录条目数 0、原目录仅剩 `.secret-v460/大文件.log/改名素材.txt/资料子目录`（截图 09 为回收站列表、10 为清空后空态）。
  - **AI 规则任务回归**：关闭文件管理器窗口、清空历史后，`POST /api/ai/operate {"goal":"在文本编辑器里写一段自我介绍"}` → 任务 11.4 秒完成（`status=done, progress=100, phase=5, source=ai_chat`），摘要「统一五步流程完成 1 项：写入文章并保存：自我介绍.txt 已生成（496 字节）」；guest `/home/nova/Desktop/自我介绍.txt` 存在且内容含「自我介绍」；历史 total=1；主桌面截图 11 正常。

## 真实截图

目录 `ploxOS/screenshots/v4.60/`（最终 ISO 经 QEMU/OVMF 真实 1920×1080 抓屏转 PNG，共 11 张）：
- `01-desktop-storage-card-v4.60.png`：主桌面存储卡片显示 DATA 数据盘（128 MB，圆点多卷）与桌面卡片/任务栏。
- `02-files-this-pc-v4.60.png`：文件管理器「此电脑」：系统盘与未挂载 DATA 两张驱动器卡片、左侧快速访问与磁盘卷导航。
- `03-files-desktop-v4.60.png`：系统盘逐层深入 `此电脑 › 系统盘 › home › nova › Desktop`。
- `04-files-new-folder-dialog-v4.60.png`：自定义「新建文件夹」模态输入对话框（文件夹名称，取消/创建）。
- `05-files-search-empty-v4.60.png`：搜索不存在的关键词时显示无匹配空态。
- `06-files-search-result-v4.60.png`：搜索「素材」后仅显示 `素材.txt`，摘要显示搜索关键词与排序方式。
- `07-files-sorted-v4.60.png`：按大小降序排序后的目录列表与排序摘要。
- `08-files-props-dialog-v4.60.png`：属性弹窗（名称 `改名素材.txt`、类型文件、大小 18 B、修改时间、权限 `rw-r--r--（可写）`、所有者 nova:nova、挂载卷 `/ · overlay`、完整路径，底部「复制路径」「关闭」）。
- `09-files-trash-list-v4.60.png`：回收站视图：1 个项目 · 原位置/删除时间/大小，右侧「清空回收站」，条目「恢复」「永久删除」。
- `10-files-trash-empty-v4.60.png`：清空回收站后的空态与「回收站已经是空的」提示。
- `11-desktop-ai-done-v4.60.png`：关闭文件管理器并完成规则任务后的主桌面（存储卡片、AI 提问窗口、任务栏）。

官网 WebP 资产（`site/assets/`，均来自上述真实 QEMU 截图 1500px 宽）：`v460-files-props.webp`、`v460-files-search.webp`、`v460-files-trash.webp`、`v460-files-this-pc.webp`、`v460-storage-card.webp`、`v460-desktop-done.webp`。

## 产物与校验

- **ISO**：`ploxOS-v4.60-amd64.iso`（2,558,507,008 字节，2.38 GiB，卷标 `NOVAOS_V4`）SHA256 `724f9716d795eeea58a12748b8f6d8aa841341aeff87b8422667aea349acae65`
- **squashfs**：`filesystem-v4.60.squashfs`（2,449,473,536 字节，2.28 GiB）SHA256 `57da66ca321df5010d45448cb9c4f136ababa2e690f2f55d38562c6d22b07cca`
- **zip**：`ploxOS-v4.60-amd64.zip`（2,545,028,829 字节，2.37 GiB，`unzip -tq` 无错误）SHA256 `0e0572c02adc66ed67e17d2049158ba882f8d4b5bc9ad5b402fede994c22cfda`
- **分卷**：`.zip.001`（1,468,006,400 字节，1.37 GiB）SHA256 `3ac4ccaffb438892ec9adfd907dc30d66035e09c53478bce5073c3c85e29c064` + `.zip.002`（1,077,022,429 字节，1.00 GiB）SHA256 `c01a89cd587068a121c82791fa81ea8625baaf06c51ba8bc4aad4083792c0a8e`；`cat .001 .002` 合并后 SHA256 与完整 zip 一致。
- **SHA256 清单**：`ploxOS-v4.60-SHA256.txt` / `ploxOS-v4.60-zip-SHA256.txt`（ISO、squashfs、zip、.001、.002 五条）。
- **本地备份**：`/home/user/Doubao/ploxOS-backup/v4.60/`（ISO、squashfs、zip、分卷、SHA256 清单、docs、screenshots、docs.zip、src.zip、site.zip、LATEST 标记）。
- **workplace 持久备份**：`/home/user/workplace_backup/ploxOS-v4.60-20270101/`（与本地备份逐文件 SHA256 一致），标记 `/home/user/workplace_backup/ploxOS-v4.60.LATEST.txt`；旧版本备份保留不删。
- **官网**：`ploxOS/site/index.html`、`site/_redirects`（302 → v4.60 Release）、`site/SITE.md`、`SITE.md`、`site/sitemap.xml` 更新；6 张 `v460-*.webp` 资产；`ploxOS-v4.60-site.zip` 生成；`ploxos.pages.dev` 无 Cloudflare API 凭据，需在 Dashboard 手动上传 site.zip；GitHub Pages 随 `gh-pages` 同步。
- **已知说明**：ISO 与 squashfs 内嵌 `/usr/lib/novaos/update.json` 为构建时 `zip_bytes:0`（zip 尚未生成），构建完成后已把实测 `zip_bytes:2545028829` 回填到 `ploxOS/update.json`、`desktop-v2/update.json` 与 rootfs 磁盘文件，不阻塞在线更新；`NovaOS/v2-root/etc/ploxos/update.json` 已同步为 v4.60 完整清单。

## 发布记录

- **最终单测（回填 zip_bytes 后复跑）**：`python3 -m unittest discover -s tests -p "test_*.py"` → **154 tests OK**，日志 `/tmp/v460-unittest-final.log`。
- **GitHub Release**：https://github.com/sishangqu/ploxOS/releases/tag/v4.60 （tag `v4.60`，标题 `ploxOS v4.60 — Wisp`，`draft=false`、`prerelease=false`，`releases/latest` 已指向 v4.60；发布脚本退出码 0，日志 `/tmp/v460-release.log`）。
  - 资产 `ploxOS-v4.60-amd64.zip.001`：1,468,006,400 字节，GitHub 资产 digest `sha256:3ac4ccaffb438892ec9adfd907dc30d66035e09c53478bce5073c3c85e29c064`（与本地一致）。
  - 资产 `ploxOS-v4.60-amd64.zip.002`：1,077,022,429 字节，GitHub 资产 digest `sha256:c01a89cd587068a121c82791fa81ea8625baaf06c51ba8bc4aad4083792c0a8e`（与本地一致）。
  - 资产 `ploxOS-v4.60-SHA256.txt`：456 字节，GitHub 资产 digest `sha256:1877668c031a1f6437d77f9a3dbca47a294a78f4cdf6b03db1c6720b54aaa11d`；`gh release download` 下载后与本地 `ploxOS-v4.60-SHA256.txt` 逐字节一致，含 ISO / squashfs / zip / .001 / .002 五条校验。
- **Git 同步**：`main` 功能提交 `21556bd`（v4.60 源码/测试断言/文档/截图/官网/update.json），tag `v4.60` → `21556bd`；随后 `main` 追加本轮报告/ROADMAP/AUTO-PROGRESS 收尾提交。`gh-pages` 提交 `672c6ae`（site/ 全量同步，含 `v460-*.webp` 6 张新资产、index/_redirects/SITE.md）。`git ls-remote` 复核 `main`、`tag v4.60` 与 `gh-pages` 均指向预期提交。
- **双备份**：`/home/user/Doubao/ploxOS-backup/v4.60/` 与 `/home/user/workplace_backup/ploxOS-v4.60-20270101/` 均含 ISO、squashfs、zip、.001/.002、SHA256 清单、docs/（含 `REPORT-v4.60.md` 等与 11 张 v4.60 截图）、screenshots/（11 张 PNG）、docs.zip、src.zip（3.5 MB，源码/测试/README/SITE/update.json）、site.zip（2.1 MB）；ISO/squashfs/zip/.001/.002/site.zip/docs.zip/src.zip 8 个归档逐文件 SHA256 两处一致；`ploxOS-v4.60.LATEST.txt` 标记最新版并记录上一版备份 `/home/user/workplace_backup/ploxOS-v4.59-20270101/`。
- **官网**：`site/index.html` 更新到 v4.60 Wisp（meta/OG、hero、属性弹窗/搜索/回收站/此电脑/存储卡片/主桌面 6 张 v4.60 画廊 WebP、性能与更新日志、下载体积/哈希/Release 链接、FAQ、footer），`_redirects` 302 → `releases/tag/v4.60`，`SITE.md`/`site/SITE.md` 同步；GitHub Pages `gh-pages` 已推送。`ploxos.pages.dev`（Cloudflare Pages）仍无 API 凭据，需在 Dashboard 手动上传 `ploxOS-v4.60-site.zip`。
- **已知说明**：ISO 内嵌 `update.json` 保持构建时 `zip_bytes:0`，磁盘 rootfs `/usr/lib/novaos/update.json` 与 `/etc/ploxos/update.json` 已回填 `2545028829`（同 v4.59 处理，不影响应用内更新校验）；Cloudflare Pages 仍为手动上传流程。
