# ploxOS v4.61 (Xenia) 自动推进进度

## 目标（2027-01-02）

按 ROADMAP-v5.md 的 v4.61 计划，把文件管理器从 v4.60 的单文件操作升级为 Windows 资源管理器常用的「批量 + 剪贴板 + 拖拽 + 快捷键」工作流，同时保证既有 v4.59/v4.60 功能与 AI 规则任务回归通过。

- 后端：`POST /api/fs/batch`（trash / copy / move，冲突策略 ask/error/rename/skip/overwrite，跨卷 stage 后移动，拒绝软链源、受保护路径、自身子目录，父项/子项剪枝）、`POST /api/fs/trash/batch`（restore/delete）；单测覆盖批量回收/永久删除、冲突策略、软链与路径校验。
- 前端：Ctrl/Shift 多选、Ctrl+A/Esc、批量复制/剪切/剪贴板/粘贴/复制路径/批量移入回收站；回收站批量恢复/永久删除；冲突选择弹窗（保留两者自动重命名 / 跳过 / 覆盖确认 / 取消）；指针拖拽（拖到文件夹、侧栏快速访问、已挂载磁盘，Ctrl 拖拽复制）；快捷键 ↑↓/Enter/F2/Delete/Ctrl+C/X/V/Ctrl+A/Esc/Backspace。
- 版本统一 4.61 / Xenia；新增 `tests/test_v461_file_batch.py`，全量单测通过。
- 同步 rootfs，重建 zstd-12 squashfs 与 BIOS+UEFI ISO，在 QEMU/OVMF 真机运行 `verify_v461.py` 全部通过并保存真实截图。
- 通过后完成文档、zip/分卷/SHA256、双备份、GitHub main/tag/gh-pages/Release v4.61、官网同步与交付。

## 检查点

- [x] 后端批量 API/回收站批量 API 与单测（159 tests OK）
- [x] 前端多选/剪贴板/冲突弹窗/拖拽/快捷键实现与版本号 4.61/Xenia
- [x] 同步 rootfs 与重建 zstd-12 squashfs/ISO（候选构建，未验收）
- [x] QEMU/OVMF 真机验证 0 失败（最终 43/43 PASS，VERIFY_EXIT=0，日志 `/tmp/v461-verify.log`、报告 `/tmp/v461-verify/report.json`）
- [x] 文档/官网/打包/双备份/GitHub Release 完成（Release v4.61 已发布，资产 digest 与本地一致；官网与 gh-pages 已同步）

## 已发现并修复的真机验证问题（2027-01-02）

1. **自动锁屏在长验证中触发黑屏**：首轮失败从第 11 张截图起只剩底栏，guest 实际进入访客锁屏页。定位到 Settings「永不」只改了设置 iframe 的内存 `SET_PREFS`，主桌面外壳 `refreshLockLook()` 每 60 秒仍用启动时的旧 `SET_PREFS`（含 `screenTimeout:"5"`）整包写回 `nova.prefs`，并且主壳空闲计时器未重置。
   - 修复：`shell/app.js` 新增 `patchStoredPrefs(patch)`，`refreshLockLook()` 仅在 `lockWallpaper` 变化时合并写单个键；Settings 修改自动锁屏/电源策略时发送 `embedPost({type:'prefs-patch',patch:{screenTimeout}})`；`shell/wm.js` 处理 `prefs-patch`，合并 localStorage 后调用 `ploxReloadPrefs()`（重载 `SET_PREFS`、应用 UI 并 `authStartIdle()` 重置计时器）；`ploxRefreshAppearance` 也调用 `authStartIdle()`。
2. **组合键 `ctrl+x/c/v` 语义按键不生效**：`plox_ai.py` 总是附带 `modifiers` 对象（默认全 false 的 dict），`ai_bridge.js doKey` 原来仅在 `!cmd.modifiers` 时解析 `ctrl+x` 字符串，导致组合键被当作普通键名。修复为只要 `key` 含 `+` 就拆分并合并 ctrl/shift/alt/meta。
3. **QEMU/WebKitGTK 原生 HTML5 drag 不触发**：验证中 QMP 真实指针拖拽只选中了源文件、未触发 dragstart。改为自定义指针拖拽（`data-fm-drag="pointer"`、`FM_PTR_DRAG`、`fmPointerDropTargetAt`、`fmBindPointerDrag`、`fmEndPointerDrag`），用 pointerdown/move/up + `elementFromPoint` 识别文件夹/侧栏快速访问/已挂载磁盘/当前目录空白处，超过 6px 启动，支持 Ctrl 拖拽复制与 `.fm-drop` 高亮，并同步支持 AI 语义 `drag` 动作；CSV 样式与点击抑制避免拖拽后误触单击/双击。
4. **Ctrl+X 剪贴板粘贴报 unknown action**：`FM_CLIPBOARD.mode` 为 `cut`/`copy`，`fmPasteClipboard` 与右键「粘贴到此处」直接把 `cut` 传给 `/api/fs/batch`，后端只接受 move/copy。修复为 `FM_CLIPBOARD.mode === 'cut' ? 'move' : 'copy'`。
5. **验证脚本稳健性**：F2 改为重命名 `乙.txt`；批量回收站名称按集合比较；Ctrl 多选增加轮询等待消除 `sel1=[]` 竞态；点击后按键改为重新获取 fresh row 目标；QMP 拖拽前 `hmp("mouse_set 3")` 选择 HID Tablet；自动锁屏步骤增加 Settings 打开重试与 45 秒等待（TCG 下设置首次渲染较慢）。

## 构建记录

- 最终候选构建（修复 cut→move 后重建）：ISO `2,558,527,488` 字节 SHA256 `f127cbea5bf30b19b2561082d4d2fbbb9e5bac681d0049b9ffdc2e97a8f253c4`；squashfs `2,449,494,016` 字节 SHA256 `85fd09728850cf0cfe3a2a4c336e29033b2ea505943335b4c87dec71e27358db`（`/tmp/v461-final2-hash.txt`，`/tmp/v461-mksquashfs-final2.log`，`/tmp/v461-xorriso-final2.log`）。
- 真机日志：`/tmp/v461-verify5.log` 首轮 40/43（锁屏+组合键+原生拖拽失败）、`/tmp/v461-verify6.log` 自动锁屏等待竞态中断、`/tmp/v461-verify7.log` 42/43（仅 cut→move 映射失败）、最终 `/tmp/v461-verify.log`：**43 passed, 0 failed，VERIFY_EXIT=0**，`report.json` 与 17 张真实截图已生成。

## 最终结果（2027-01-02）

- 最终镜像构建：ISO 2,558,527,488 字节 SHA256 `f127cbea5bf30b19b2561082d4d2fbbb9e5bac681d0049b9ffdc2e97a8f253c4`；squashfs 2,449,494,016 字节 SHA256 `85fd09728850cf0cfe3a2a4c336e29033b2ea505943335b4c87dec71e27358db`；El Torito BIOS `/isolinux/isolinux.bin` + UEFI `/boot/grub/efi.img` 双入口校验通过。
- 全量单测 159 tests OK（构建前 `/tmp/v461-unittest-final2.log`，回填 zip_bytes 后 `/tmp/v461-unittest-final.log`）。
- 真机最终结果：版本 4.61、28 项能力端点、自动锁屏关闭后在约 8 分钟流程中未黑屏；v4.59/v4.60 回归、多选、批量回收→批量恢复、复制粘贴与冲突四选项（保留两者/跳过/覆盖）、F2 重命名、Enter/Backspace、Ctrl+X/V 移动、Ctrl+C/V 复制目录、QMP 真实拖拽移动、Delete 批量永久删除、AI 规则任务 20.9s done 与 496 字节 `自我介绍.txt`、历史 total=1 全部通过。
- 17 张 1920×1080 真实截图在 `ploxOS/screenshots/v4.61/`。



## 收尾记录（2027-01-02）

- 最终单测复跑：159 tests OK（`/tmp/v461-unittest-final.log`）。
- 归档：`ploxOS-v4.61-site.zip` 2,397,779 B SHA256 `beb12720…`；`ploxOS-v4.61-docs.zip` 26,170,879 B SHA256 `148d62da…`；`ploxOS-v4.61-src.zip` 3,626,129 B SHA256 `7b043c5b…`。
- 双备份：`/home/user/Doubao/ploxOS-backup/v4.61/` 与 `/home/user/workplace_backup/ploxOS-v4.61-20270102/`（文件逐项 SHA256 一致），`ploxOS-v4.61.LATEST.txt`。
- Git：main `28b8c4a`（源码/文档/官网/update.json）→ 文档收尾提交；tag `v4.61`→`28b8c4a`；gh-pages `8fd1bd8`。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.61 （latest；`.zip.001/.002/SHA256.txt` 资产 digest 与本地一致）。
- 下一版本：v4.62 文件管理器多标签页与批量重命名（详见 ROADMAP-v5.md）。
