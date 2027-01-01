# ploxOS v4.61 (Xenia) 验证与发布报告

日期：2027-01-02（Asia/Shanghai）  
版本：**v4.61 · Xenia**  
主题：文件管理器批量操作、剪贴板、拖拽复制/移动、冲突选择与快捷键

## 概述

v4.61 在 v4.60 单文件操作基础上，把文件管理器升级为完整的批量工作流：Ctrl/Shift 多选、Ctrl+A/Esc、批量复制/剪切/粘贴、批量移入回收站、回收站批量恢复与永久删除、冲突选择（保留两者自动重命名 / 跳过 / 覆盖确认 / 取消）、指针拖拽移动与 Ctrl 拖拽复制，以及文件管理器键盘快捷键。后端新增 `POST /api/fs/batch` 与 `POST /api/fs/trash/batch`，并保持严格路径、软链、受保护目录与自身子目录校验。本轮同时修复了自动锁屏「永不」被过期偏好整包写回、AI 语义组合键不解析、WebKitGTK 原生拖拽不稳定与 `cut`→`move` 映射等真实问题，最终 ISO 经 QEMU/OVMF 真机 43/43 项通过。

## 核心改动

- **后端（`desktop-v2/server.py`）**：
  - 新增 `POST /api/fs/batch`：支持 `action:"trash"|"copy"|"move"`、`paths`（单批上限 `_FS_BATCH_MAX=200`）、`dest`、`conflict:"ask"|"error"|"rename"|"skip"|"overwrite"`；冲突策略 `ask` 先返回冲突清单，前端弹窗选择后重发 `rename`/`skip`/`overwrite`；`error` 遇到冲突直接失败；`rename` 生成 `名称 (2)` 唯一名称；`skip` 跳过冲突项；`overwrite` 仅覆盖非受保护、非自身目录的目标。
  - 批量回收 `fs_batch_trash`：逐项移入 `~/.local/share/ploxOS/Trash`，预校验错误计入 `failed = len(pre_errors)`，成功/跳过/失败逐项汇报不中断整批。
  - 批量粘贴 `fs_batch_paste`：目录递归复制；同卷移动直接 `rename`；跨卷移动先复制到目标卷 `.ploxos-stage-<hex>` 临时目录校验成功后再删除源；父项与子项同时选中时剪除子项；拒绝软链源、受保护目标、目标位于源自身子目录、同名源覆盖与越界路径；`_fs_guard_dir_dest` / `_fs_unique_target` 辅助校验与唯一命名。
  - 新增 `POST /api/fs/trash/batch`：`{action:"restore"|"delete", ids}` 批量恢复（不覆盖原位置已有文件）与批量永久删除（清理条目与索引）；`ai_capabilities.endpoints` 追加 2 个新路由（共 28 项）。
- **前端（`desktop-v2/shell/app.js`、`style.css`、`wm.js`、`ai_bridge.js`）**：
  - 多选与批量：`FM_SELECTION`、`FM_SEL_ANCHOR`、`FM_TRASH_SELECTION`、`FM_TRASH_ANCHOR`、`FM_CLIPBOARD`、`FM_PASTE_BUSY`；`fmBatchBar` 批量栏（`fmSelCount`/`fmSelNames`/`fmClipInfo`/`fmSelAll`/`fmSelClear`/`fmCopySel`/`fmCutSel`/`fmPasteBtn`/`fmTrashBtn`/`fmTrashRestoreSel`/`fmTrashDeleteSel`），`.fm-batchbar` 样式与选中/待剪切/拖拽状态。
  - 冲突弹窗：`fmChoiceDialog`/`#fmChoiceDialog`/`fmChooseConflict`，提供「保留两者（自动重命名）」「跳过目标项目」「覆盖目标项目」「取消」四个明确选项，`fmDialog` 的 `okAria` 不重复读“确认”。
  - 剪贴板：`fmSetClipboard('copy'|'cut')`、`fmPasteClipboard(dest)`、`fmPastePaths`、`fmPasteClipboard` 与右键「粘贴到此处」将 `cut` 映射为后端 `move`、`copy` 映射为 `copy`；移动成功后清空剪贴板。
  - 拖拽：`FM_PTR_DRAG`、`fmPointerDropTargetAt`、`fmBindPointerDrag`、`fmEndPointerDrag`、`data-fm-drag="pointer"`；pointerdown/move/up 超过 6px 启动，`elementFromPoint` 识别文件夹行 `[data-fm-drop-path]`、侧栏快速访问、已挂载磁盘与当前目录空白处；Ctrl 拖拽复制；`.dragging`/`.fm-drop` 高亮；拖拽结束 450ms 内抑制单击/双击误触；同时支持 AI 语义 `drag` 动作。
  - 快捷键：`fmKeydown` 绑定一次（`FM_KEY_BOUND`）处理 Esc、Ctrl+A、Ctrl+C/X/V、↑/↓、Shift+↑/↓、Enter、F2、Delete、Backspace；输入框/搜索框/弹窗打开时不抢占。
  - 自动锁屏/偏好修复：`patchStoredPrefs(patch)` 只合并写变化偏好键；`refreshLockLook()` 仅在 `lockWallpaper` 变化时写入 `lockWallpaper`，不再用桌面外壳启动时的旧 `SET_PREFS` 整包覆盖 `screenTimeout`；设置页点击「永不」或保存电源策略后发送 `embedPost({type:'prefs-patch', patch:{screenTimeout}})`；`wm.js` 处理 `prefs-patch` 合并 localStorage 并调用 `ploxReloadPrefs()`，`ploxReloadPrefs`/`ploxRefreshAppearance` 重载 `SET_PREFS` 并调用 `authStartIdle()` 重置计时器。
  - AI 语义组合键修复：`ai_bridge.js doKey` 只要 `key` 包含 `+` 就拆分 ctrl/shift/alt/meta 并合并已有 `modifiers` 对象，修复 `plox_ai.py` 总是附带默认 `modifiers` 导致 `ctrl+x/c/v` 不生效的问题。
  - 版本字符串统一 4.61 / Xenia；`shell/*` 与 `.gz` 使用 `gzip -9 -n` 成对更新。
- **rootfs 与系统版本**：`/etc/issue`、`/etc/issue.net`、`/etc/motd`、`/etc/os-release`、`/etc/novaos-release`、`/etc/ploxos/update.json`、`/usr/lib/novaos/update.json` 全部更新为 v4.61 / Xenia，系统版本接口真实返回 `4.61`。
- **测试**：新增 `tests/test_v461_file_batch.py`（5 项）；更新既有版本断言到 4.61 / Xenia；全量 **159 tests OK**。

## 测试结果

- **全量单元测试（构建前）**：`cd ploxOS && python3 -m unittest discover -s tests -p "test_*.py"` → **159 tests OK**（日志 `/tmp/v461-unittest-final2.log`）。
- **全量单元测试（zip_bytes 回填后复跑）**：**159 tests OK**（日志 `/tmp/v461-unittest-final.log`）。
- **新增 `tests/test_v461_file_batch.py`（5 项）**：批量回收/恢复/永久删除与 manifest、批量复制/移动与冲突策略（rename/skip/overwrite/error）、路径归一化/软链/受保护目录/自身子目录拒绝、跨卷 stage 移动与父项/子项剪枝、路由/capabilities 28 项/UI 标记/版本断言，以及自动锁屏显式 `0` 与 `prefs-patch`/`patchStoredPrefs`/`AI 组合键` 修复的静态回归断言。

## rootfs 同步与构建校验

- **同步**：`desktop-v2` 的 `server.py, plox_extras.py, plox_guard.py, plox_browser.py, update.json, shell/{app.js,app.js.gz,style.css,style.css.gz,ai_bridge.js,ai_bridge.js.gz,wm.js,wm.js.gz,...}` 与浏览器文件同步到 `NovaOS/v2-root/usr/lib/novaos/` 或对应路径，`chown root:root`，删除 `__pycache__`；逐文件 `cmp` 与 SHA256 核对一致。
- **squashfs**：`cd NovaOS && sudo -n ./tools/mksquashfs v2-root /tmp/filesystem-v4.61.squashfs -comp zstd -Xcompression-level 12 -b 1M -noappend -no-xattrs -mem 512M -processors 2` → **2,449,494,016 字节**，SHA256 `85fd09728850cf0cfe3a2a4c336e29033b2ea505943335b4c87dec71e27358db`（日志 `/tmp/v461-mksquashfs-final2.log`）。
- **ISO**：`./tools/xorriso -as mkisofs -o v2/ploxOS-v4.61-amd64.iso -V NOVAOS_V4 -J -joliet-long -l -r -b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -isohybrid-gpt-basdat v2-iso` → **2,558,527,488 字节**，SHA256 `f127cbea5bf30b19b2561082d4d2fbbb9e5bac681d0049b9ffdc2e97a8f253c4`；`xorriso -indev ... -report_el_torito plain` 确认卷标 `NOVAOS_V4`、El Torito boot img 1 BIOS `/isolinux/isolinux.bin` 与 boot img 2 UEFI `/boot/grub/efi.img` 双入口（日志 `/tmp/v461-xorriso-final2.log`、`/tmp/v461-el-torito-final2.log`）。

## QEMU/OVMF 真机验证

- **环境**：QEMU 6.2.0 + OVMF（`/usr/share/OVMF/OVMF_CODE_4M.fd` / `OVMF_VARS_4M.fd`），q35、TCG 2 核、2 GB 内存、1920×1080、`virtio-vga` + `usb-tablet`、VNC :5、串口 `/tmp/plox-v457-serial.sock`、QMP `/tmp/plox-v457-qmp.sock`、hostfwd 18767→8765；数据盘 `/tmp/v461-data.img`（128 MB ext4 卷标 DATA，干净重建）；启动脚本 `ploxOS-hosttest/qemu_v461_start.sh`，验证脚本 `ploxOS-hosttest/verify_v461.py`，最终输出 `/tmp/v461-verify/{report.json,volumes-initial.json,*.ppm}` 与日志 `/tmp/v461-verify.log`。
- **迭代修复过程（真实失败与根因）**：
  1. 首轮 40/43：自动锁屏在约 5 分钟后触发黑屏（仅底栏可见）、组合键 `ctrl+x/c/v` 全部无效、原生 HTML5 拖拽不触发。定位：(a) 桌面外壳每 60 秒 `refreshLockLook()` 用启动时旧 `SET_PREFS`（`screenTimeout:"5"`）整包覆盖 localStorage，且主壳空闲计时器未重置；(b) `plox_ai.py` 总是附带默认 `modifiers` 对象，`ai_bridge.js` 原来仅在 `!cmd.modifiers` 时解析 `ctrl+x`；(c) WebKitGTK 下 QMP 真实指针拖拽只选中源行未启动原生 dragstart。分别以 `patchStoredPrefs`/`prefs-patch`/`ploxReloadPrefs`+`authStartIdle`、组合键始终解析、自有 pointer 拖拽实现修复。
  2. 第 2 轮（`/tmp/v461-verify6.log`）：验证脚本的自动锁屏步骤在 TCG 慢渲染下 25 秒等待偶发未找到 Settings 安全行；已将等待增加到 45 秒并最多重试 3 次打开设置。
  3. 第 3 轮（`/tmp/v461-verify7.log`）42/43：Ctrl+X 已把剪贴板设为「剪切 1 项」，但 Ctrl+V 粘贴失败；定位 `FM_CLIPBOARD.mode` 为 `cut`/`copy` 而 `/api/fs/batch` 仅接受 `move`/`copy`，修复 `fmPasteClipboard` 与右键「粘贴到此处」的映射后重新构建最终 ISO。
- **最终 ISO 真机结果（43/43 PASS，`CHECK_SUMMARY: 43 passed, 0 failed`，`VERIFY_EXIT=0`）**：
  - 启动约 75 秒 shell ready；`/etc/issue` 为 `ploxOS v4.61 (Xenia) — x86_64`，`/api/ai/capabilities` 返回 `version=4.61` 且 `endpoints=28`；`/api/storage/volumes` 返回 2 卷（系统盘 root overlay + 未挂载 DATA `/dev/vda` ext4 128 MB）。
  - 自动锁屏：通过真实 Settings 界面进入「安全 → 自动锁屏 → 永不」，语义目标 `selected=True`；后续长达约 8 分钟的真机流程未再黑屏锁定（v4.61 修复生效）。
  - **v4.59/v4.60 回归**：桌面存储卡片显示系统盘/DATA 两圆点并真实轮播；文件管理器「此电脑」2 张驱动器卡片；进入系统盘逐层 `此电脑 › 系统盘 › home › nova › Desktop › v461验证`，目录 8 个 fixture 行完整。
  - **多选与批量回收**：Ctrl 点击 `甲.txt` → `sel1=['甲.txt']`，Ctrl 点击 `乙.txt` → `sel2=['乙.txt','甲.txt']`；批量栏复制/剪切/移入回收站按钮全部启用；点击「移入回收站」弹出自定义确认「确认批量移入」，确认后回收站 total=2（`乙.txt`、`甲.txt`）；进入回收站 Ctrl 多选两条，批量恢复后回收站 total=0，返回目录两文件属性 `ok=True`。
  - **复制粘贴与冲突选择**：复制 `甲.txt` 粘贴到子目录，冲突弹窗四个选项均出现（保留两者/跳过/覆盖/取消）；选择「保留两者」生成 `甲 (2).txt`；选择「跳过」只保留 `甲.txt`；在目标目录修改内容后再次粘贴并选择「覆盖目标项目」，磁盘内容为「甲内容 v4.61」。
  - **F2 / Enter / Backspace**：F2 弹出「新名称」输入框，改为 `乙改名.txt` 后磁盘新名存在旧名不存在（`new=True old=False`）；点击 `子文件夹` 按 Enter 打开进入并见 `深层.txt`，Backspace 返回 `v461验证`。
  - **Ctrl+X / Ctrl+V 移动**：选中 `丙.txt` 按 Ctrl+X，剪贴板变「剪切 1 项」，双击进入 `移动目标` 按 Ctrl+V，目标目录出现 `丙.txt`、原位置不存在（`dst=True src=False`）。
  - **Ctrl+C / Ctrl+V 复制目录**：对 `子文件夹` 按 Ctrl+C，进入 `移动目标` 按 Ctrl+V，`移动目标/子文件夹/深层.txt` 存在且原 `子文件夹/深层.txt` 仍存在（`copy=True orig=True`）。
  - **QMP 真实鼠标拖拽**：`hmp("mouse_set 3")` 选择 HID Tablet 后，用 QMP `input-send-event` 按下-移动-松开把 `拖拽源.txt` 拖到 `拖拽目标` 行，目标目录出现 `拖拽源.txt` 且源位置不存在（`moved dst=True src_gone=False` 中 `src_gone` 为源属性 `ok=False` 即已消失）。
  - **Delete 批量永久删除**：向目录新建 `批删A.txt`、`批删B.txt`，Ctrl 多选后按 Delete 弹出「确认永久删除所选」，确认后回收站 total=2；在回收站 Ctrl 多选两条按 Delete，确认后 total=0 且两文件属性均不存在。
  - **AI 规则任务回归**：关闭文件管理器窗口后 `POST /api/ai/operate {"goal":"在文本编辑器里写一段自我介绍"}` → 任务 20.9 秒完成（`status=done, progress=100, phase=5, summary=统一五步流程完成 1 项：写入文章并保存：自我介绍.txt 已生成（496 字节）`）；guest `/home/nova/Desktop/自我介绍.txt` 存在且内容含「自我介绍」（报告长度 152），历史 total=1；主桌面截图 14 正常。

## 真实截图

目录 `ploxOS/screenshots/v4.61/`（最终 ISO 经 QEMU/OVMF 真实 1920×1080 抓屏转 PNG，共 17 张）：
- `01-desktop-storage-card-v4.61.png`：主桌面存储卡片与任务栏（v4.59 回归）。
- `02-files-this-pc-v4.61.png`：文件管理器「此电脑」驱动器卡片（v4.59 回归）。
- `03-files-verify-dir-v4.61.png`：`v461验证` 目录 fixture。
- `04-files-multiselect-v4.61.png`：Ctrl 多选后批量栏「已选择 2 项」与批量按钮。
- `05-files-trash-multiselect-v4.61.png`：回收站视图批量多选与「恢复所选 / 永久删除所选 / 清空回收站」。
- `06-files-copied-v4.61.png`：复制粘贴到子目录后的结果。
- `07-files-conflict-dialog-v4.61.png`：冲突选择弹窗（保留两者自动重命名 / 跳过 / 覆盖 / 取消）。
- `07b-files-conflict-dialog-overwrite-v4.61.png`：覆盖策略冲突确认弹窗。
- `08-files-conflict-renamed-v4.61.png`：保留两者后生成 `甲 (2).txt`。
- `09-files-conflict-overwritten-v4.61.png`：覆盖后目标内容更新。
- `10-files-f2-rename-v4.61.png`：F2 重命名 `乙改名.txt`。
- `11-files-moved-cut-v4.61.png`：Ctrl+X/Ctrl+V 移动到 `移动目标/丙.txt`。
- `11b-files-copied-dir-v4.61.png`：Ctrl+C/V 递归复制 `子文件夹`。
- `12-files-drag-moved-v4.61.png`：QMP 真实拖拽把 `拖拽源.txt` 移入 `拖拽目标`。
- `13-files-trash-delete-dialog-v4.61.png`：回收站 Delete 批量永久删除确认弹窗。
- `13b-files-trash-empty-v4.61.png`：批量永久删除后回收站空态。
- `14-desktop-ai-done-v4.61.png`：规则任务完成后主桌面（AI 任务卡完成态）。

官网 WebP 资产（`site/assets/`，来自上述真实 QEMU 截图 1500px 宽）：`v461-multiselect.webp`、`v461-conflict.webp`、`v461-keep-both.webp`、`v461-f2-rename.webp`、`v461-move-cut.webp`、`v461-copy-dir.webp`、`v461-drag.webp`、`v461-trash-multiselect.webp`、`v461-desktop-done.webp`。

## 产物与校验

- **ISO**：`ploxOS-v4.61-amd64.iso`（2,558,527,488 字节，2.38 GiB，卷标 `NOVAOS_V4`）SHA256 `f127cbea5bf30b19b2561082d4d2fbbb9e5bac681d0049b9ffdc2e97a8f253c4`
- **squashfs**：`filesystem-v4.61.squashfs`（2,449,494,016 字节，2.28 GiB）SHA256 `85fd09728850cf0cfe3a2a4c336e29033b2ea505943335b4c87dec71e27358db`
- **zip**：`ploxOS-v4.61-amd64.zip`（2,545,046,065 字节，2.37 GiB，`unzip -tq` 无错误）SHA256 `0960fe7aadfced0cc21219f09d14c2e988210fecdad64fadc5ccecb97bc5e4e8`
- **分卷**：`.zip.001`（1,468,006,400 字节，1.37 GiB）SHA256 `e9b0aec6ec7397e8593c90a95004c304a79064924478c88affebf7c3e18b8c37` + `.zip.002`（1,077,039,665 字节，1.00 GiB）SHA256 `49aaadb747d883000476c6015786f8782b2c6e02f68dfb5b8e11cdb6956059f8`；`cat .001 .002` 合并后 SHA256 与完整 zip 一致（`0960fe7a…`）。
- **SHA256 清单**：`ploxOS-v4.61-SHA256.txt` / `ploxOS-v4.61-zip-SHA256.txt`（ISO、squashfs、zip、.001、.002 五条）。
- **本地备份**：`/home/user/Doubao/ploxOS-backup/v4.61/`（ISO、squashfs、zip、分卷、SHA256 清单、docs、screenshots、docs.zip、src.zip、site.zip、LATEST 标记）。
- **workplace 持久备份**：`/home/user/workplace_backup/ploxOS-v4.61-20270102/`（与本地备份逐文件 SHA256 一致），标记 `/home/user/workplace_backup/ploxOS-v4.61.LATEST.txt`；旧版本备份保留不删。
- **官网**：`ploxOS/site/index.html`、`site/_redirects`（302 → v4.61 Release）、`site/SITE.md`、`SITE.md`、`site/sitemap.xml` 更新；9 张 `v461-*.webp` 资产；`ploxOS-v4.61-site.zip` 生成；`ploxos.pages.dev` 无 Cloudflare API 凭据，需在 Dashboard 手动上传 site.zip；GitHub Pages 随 `gh-pages` 同步。
- **已知说明**：ISO 与 squashfs 内嵌 `/usr/lib/novaos/update.json` 为构建时 `zip_bytes:0`（zip 尚未生成），构建完成后已把实测 `zip_bytes:2545046065` 回填到 `ploxOS/update.json`、`desktop-v2/update.json` 与 rootfs 磁盘文件，不阻塞在线更新。

## 发布记录

- **最终单测（回填 zip_bytes 后复跑）**：`python3 -m unittest discover -s tests -p "test_*.py"` → **159 tests OK**，日志 `/tmp/v461-unittest-final.log`。
- **GitHub Release**：https://github.com/sishangqu/ploxOS/releases/tag/v4.61 （标题 `ploxOS v4.61 — Xenia`，发布时间 2027-01-01T21:23:46Z，当前 latest）。资产 3 个：`ploxOS-v4.61-amd64.zip.001`（1,468,006,400 B，digest `sha256:e9b0aec6ec7397e8593c90a95004c304a79064924478c88affebf7c3e18b8c37`）、`ploxOS-v4.61-amd64.zip.002`（1,077,039,665 B，digest `sha256:49aaadb747d883000476c6015786f8782b2c6e02f68dfb5b8e11cdb6956059f8`）、`ploxOS-v4.61-SHA256.txt`（456 B，digest `sha256:da1a5d741b182a6c8aed7b026fafc3a61a7c13ce92325c37710287afca3d3005`，下载逐字节与本地一致）。Release 分卷 digest 与本地 SHA256 完全一致。
- **Git 同步**：main 提交 `28b8c4a`（v4.61 源码/文档/截图/官网/update.json）→ 后续 docs 收尾提交（本文件所在提交，含发布记录、ROADMAP 与 AUTO-PROGRESS）；annotated tag `v4.61` 指向 `28b8c4a`（tag object `79da4b9`）；`gh-pages` 提交 `8fd1bd8`（site: publish v4.61 Xenia website），`origin/main`、`origin/v4.61`、`origin/gh-pages` 均已推送。
- **官网**：`ploxOS/site/` 更新到 v4.61 Xenia（hero、9 张 `v461-*.webp` 真实截图、性能区、更新日志、下载区体积/哈希、FAQ、footer、`_redirects` → v4.61 Release、`sitemap.xml` lastmod 2027-01-02），`ploxOS-v4.61-site.zip`（2,397,779 B，SHA256 `beb127201ea96b87ebd614667898ad274062cfcc79bc709f4e2942b91239f40f`）已备份；Cloudflare Pages `ploxos.pages.dev` 无 API 凭据需手动上传该 zip，GitHub Pages 随 `gh-pages` 已同步。
- **备份归档**：`ploxOS-v4.61-docs.zip` 26,170,879 B SHA256 `148d62da222505212ba1544186251dcabbb9780876a6fa45c7db05af728f4034`；`ploxOS-v4.61-src.zip` 3,626,129 B SHA256 `7b043c5b220a9bf67a79e998a4964219fa02e22a50e1f64b7219899ca42c0475`；`/home/user/Doubao/ploxOS-backup/v4.61/` 与 `/home/user/workplace_backup/ploxOS-v4.61-20270102/` 文件逐项 SHA256 一致，`ploxOS-v4.61.LATEST.txt` 标明最新版。
