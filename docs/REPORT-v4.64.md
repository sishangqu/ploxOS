# ploxOS v4.64 (Juno) 验证与发布报告

日期：2027-01-02（Asia/Shanghai）
版本：**v4.64 · Juno**
主题：AI 多会话对话中心与本地持久化（每个对话独立保存、随时切换与回顾）

## 概述

v4.64 把 AI 提问窗口从单一会话流升级为完整的本地多会话对话中心：新增 `GET/POST /api/ai/sessions`，会话原子写入 `~/.config/ploxos/ai-sessions.json`（0600，最多 30 个对话 / 每对话 100 条消息 / 单条 8000 字符），支持创建、保存、切换、重命名、置顶、删除、清空与后台任务消息 `append`；AI 提问窗口新增「对话」按钮、当前对话标签与可搜索的会话面板（新建、切换、置顶/取消置顶、内联重命名、删除、导出 Markdown），旧版单会话 localStorage 自动迁移；后台任务完成通知投递回发起会话而不打断当前对话。`/api/ai/capabilities` 端点增至 **32 项**。最终 ISO 经 QEMU/OVMF 真机 **81/81** 项检查通过。

## 核心改动

- **后端（`desktop-v2/plox_ai.py`）**：
  - 新增 `MAX_SESSIONS=30`、`MAX_SESSION_MESSAGES=100`、`MAX_MESSAGE_CHARS=8000`、`_SESS_LOCK` 与 `sessions_path()`（支持 `PLOXOS_AI_SESSIONS_FILE` / `PLOXOS_AI_SESSIONS_PATH` 覆盖，默认与 `ai-history.json` 同目录 `ai-sessions.json`）。
  - 会话以同目录临时文件 + `flush/fsync` + `os.replace` 原子写入并 `chmod 0600`；JSON 损坏或结构非法时重置为空；消息 role 仅保留 `user/assistant`，内容截断到 8000 字符，`sources` 仅保留 http/https 最多 4 条，`search` 仅保留白名单字段，`action` 仅保留 `goto-ai/plan`；自动标题取首条用户消息（28 字截断加 `…`）；排序为置顶优先、`updated_at` 降序。
  - `ai_sessions_list(q="")` 返回 `ok / active_id / sessions（摘要）/ total / matched / active（完整消息）`，`q` 不区分大小写匹配标题、预览与全部消息内容。
  - `ai_sessions_action(data)` 支持 `create / save / append / rename / pin / activate / delete / clear`：`create` 设为 active；`save` 更新消息/时间并补标题；`append` 向指定会话追加消息且不切换 active；`rename` 非空且 ≤40 字；`pin` 可显式传 `pinned` 或取反；`activate` 切换 active；`delete` 删除当前会话时自动切到排序首个剩余会话并返回 `deleted_id/active_changed`，无剩余时 `active_id=""`、`active=None`；`clear` 清空消息并重置标题「新对话」；写失败返回 `{"ok": False,"error": "无法写入对话记录文件"}`。
- **后端（`desktop-v2/server.py`）**：
  - 新增 GET `/api/ai/sessions` → `plox_ai.ai_sessions_list(q)` 与 POST `/api/ai/sessions` → `plox_ai.ai_sessions_action(data)`。
  - `ai_capabilities` 新增 `/api/ai/sessions`，`endpoints` 31 → **32**，`agent.sessions=True`、`agent.session_persistence=True`；版本串/UA 统一 4.64、`current_version` 默认 `ploxOS v4.64 (Juno)`。
- **前端（`desktop-v2/shell/app.js`、`style.css`）**：
  - 状态：`aiSessions / aiSessionsActive / aiSessionsLoaded / aiSessionPanelOpen / aiSessionSearch / aiSessionRenameId / aiSessionSaveTimer / aiSessionActionBusy`；`AI_MSG_LIMIT=40`。
  - 会话函数：`aiEnsureSessions(force)`（首次 GET，若服务器无会话则将旧 `nova.ai.history` 迁移创建首个会话）、`aiPersistActiveNow`（180ms 防抖）/`aiFlushSessionSave`、`aiSave`、`aiFindSession/aiSortSessions/aiUpdateSessionBadge/aiSessionPost`、`aiRenderSessionList`、`aiSessionNew`、`aiSessionSwitch`（回答中禁止；先 flush 再 `activate`；清空待确认计划卡片并加载历史）、`aiSessionRenameStart/Save/Cancel`、`aiSessionPin`、`aiSessionDelete`（删活动会话加载下一个，删空自动新建）、`aiToggleSessionsPanel`、`aiExportSession`（Markdown Blob 下载）、`aiClearActiveConversation`、`aiDeliverTaskMessage(sessionId, msg)`。
  - `openAssistant()` 新增 header 按钮 `#aiSessionsBtn`（计数 `#aiSessionCount`）、modebar 当前对话 chip `#aiSessionCurrent`、面板 `#aiSessionsPanel`（`#aiSessionNew / #aiSessionExport / #aiSessionClose / #aiSessionSearch / #aiSessionRenameWrap / #aiSessionRenameInput / #aiSessionRenameSave / #aiSessionRenameCancel / #aiSessionList`）；`bindAIAssistant` 增加事件委托、搜索 input、重命名 Enter/Escape、`#aiClear` 改调 `aiClearActiveConversation()`。
  - `aiWatchOperate` 捕获发起任务时的 `sessionId`，完成/取消/失败统一经 `aiDeliverTaskMessage` 投递（非当前会话走 `append`，不切走用户当前对话）。
  - `shell/style.css` 追加 v4.64 面板、行、置顶/当前态、重命名、搜索、空态与窄屏适配样式；全部 `.js/.css/.html` 与 `.gz` 用 `gzip -9 -n` 成对更新；版本统一 4.64 / Juno。
- **测试**：新增 `tests/test_v464_ai_sessions.py` 4 项（创建/保存/持久化/净化/自动标题/0600；重命名/置顶/搜索/激活/删除活动自动回退/删除非活动/append 不切 active/清空/删最后 active 为空/错误动作；上限 30、消息 100、超长截断、非法角色过滤、损坏重置、写失败；路由/能力 32/UI 标记/版本/双 update.json）；既有测试版本断言更新为 4.64 / Juno / 32 endpoints；全量 **173 tests OK**。

## 测试结果

- **全量单元测试**：`cd ploxOS && python3 -m unittest discover -s tests -p "test_*.py"` → **173 tests OK**（日志 `/tmp/v464-unittest-pre.log`、`/tmp/v464-unittest-pre2.log`、回填 `zip_bytes` 后 `/tmp/v464-unittest-final.log`）。
- **测试覆盖**：会话 API 原子写/权限 0600/损坏恢复/写失败不抛异常；上限淘汰；`q` 搜索；删除活动回退；`append` 不切 active；能力发现 32；UI ARIA 标记；版本 4.64 Juno。

## rootfs 同步与构建校验

- **同步校验**：`server.py, plox_ai.py, plox_extras.py, plox_guard.py, update.json, shell/{app.js,app.js.gz,style.css,style.css.gz,index.html,index.html.gz,wm.js,wm.js.gz,ai_adapters.js,ai_adapters.js.gz,ai_bridge.js,ai_bridge.js.gz}` 同步到 `NovaOS/v2-root/usr/lib/novaos/` 并 `chown root:root`、清理 `__pycache__`；`/etc/os-release` 为 `ploxOS v4.64 (Juno), based on Debian GNU/Linux 12`（`NOVAOS_VERSION="4.64"`, `NOVAOS_CODENAME="Juno"`），`/etc/issue` 为 `ploxOS v4.64 (Juno) — x86_64`；`/etc/ploxos/update.json` 同步。
- **squashfs**：`cd NovaOS && sudo -n ./tools/mksquashfs v2-root /tmp/filesystem-v4.64.squashfs -comp zstd -Xcompression-level 12 -b 1M -noappend -no-xattrs -mem 512M -processors 2` → **2,449,526,784 字节**，SHA256 `51efd7fd9d09b86846ba17d730f077f1c986a3bdb63e064f622e5d9aa85ab705`（日志 `/tmp/v464-mksquashfs.log`）。
- **ISO**：`./tools/xorriso -as mkisofs -o v2/ploxOS-v4.64-amd64.iso -V NOVAOS_V4 -J -joliet-long -l -r -b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -isohybrid-gpt-basdat v2-iso` → **2,558,560,256 字节**，SHA256 `bd7bbe129bd296385af576ffd958a9b7035a5347ca41c5339d130711d5dccd5f`；`xorriso -indev ... -report_el_torito plain` 确认卷标 `NOVAOS_V4`、El Torito boot img 1 BIOS、boot img 2 UEFI 双入口（日志 `/tmp/v464-xorriso.log`、`/tmp/v464-el-torito.log`）。

## QEMU/OVMF 真机验证

- **环境**：QEMU 6.2.0 + OVMF 4M（`/usr/share/OVMF/OVMF_CODE_4M.fd` / `OVMF_VARS_4M.fd`），q35、TCG 2 核、2 GB 内存、1920×1080、`virtio-vga` + `usb-tablet`、VNC :5、串口 `/tmp/plox-v457-serial.sock`、QMP `/tmp/plox-v457-qmp.sock`、hostfwd 18767→8765；数据盘 `/tmp/v464-data.img`（128 MB ext4 卷标 DATA）；启动脚本 `ploxOS-hosttest/qemu_v464_start.sh`，验证脚本 `ploxOS-hosttest/verify_v464.py`，输出 `/tmp/v464-verify/{report.json,volumes-initial.json,*.ppm}` 与 `/tmp/v464-verify.log`。本机环境初始未装 QEMU/OVMF，已通过 Aliyun 镜像源安装 `qemu-system-x86`、`ovmf`（apt 源备份 `/etc/apt/sources.list.bak-v464`）。
- **最终 ISO 真机结果（81/81 PASS，VERIFY_RC=0）**：
  - **版本与能力**：`SHELL_READY after 85 s`；`/api/ai/capabilities` 返回 `version=4.64`、`endpoints=32`（含 `/api/ai/sessions`）；`/etc/issue` 为 `ploxOS v4.64 (Juno) — x86_64`；`/api/storage/volumes` 2 卷；自动锁屏「永不」生效。
  - **v4.59–v4.63 回归**：存储卡片 2 圆点真实轮播（系统盘 ↔ DATA 未挂载）；「此电脑」2 驱动器；逐层进入 `v464验证`（12 个 fixture 行完整）；多标签新建/独立历史/独立搜索/复制/关闭/最后标签重置；批量重命名查找替换/连续编号/前后缀/冲突阻止/真实落盘；F2/Enter/Backspace/Ctrl+C/V/Ctrl+X/V 与 QMP 真实拖拽全部通过；规则/模型计划预览零副作用、计划卡片 4 步与确认/取消、取消计划零副作用、确认后取消任务 `cancelled` 不落盘、再次确认 `done/source=plan` 生成 496 字节 `自我介绍.txt`、直接规则任务 `done/source=ai_chat` 全部通过（TCG 负载下计划任务 34.5 s、直接任务 32.8 s）。
  - **多会话初始持久化**：验证前清理所有已有会话；完成 1 次计划任务 + 取消 + 1 次直接任务后，打开 AI 提问窗口点击「对话记录」→ 面板显示 `＋ 新对话` 与 `切换对话：在文本编辑器里写一段自我介绍`，会话总数 **1**、标题为任务目标、消息数 **11**；guest `stat /home/nova/.config/ploxos/ai-sessions.json` → **`600 2199`**（权限 0600、2199 字节）。
  - **新建第二对话并取消计划**：点击「新对话」→ 总数 **2**、active 切换为新会话且消息数 0；发送「打开计算器」→ 生成计划卡片（1 步只读）→ 点击「取消计划」→ 第二对话消息数 **3**、标题更新为 `打开计算器`，第一对话仍为 11 条消息（无串话）。
  - **置顶 / 重命名 / 搜索**：置顶第一对话后 API 列表首位 `pinned=true` 且行按钮变为 `取消置顶：在文本编辑器里写一段自我介绍`；内联重命名第二对话为 `计算器计划` 并校验 API 标题；搜索 `自我介绍` 后 `计算器计划` 行隐藏、A 行保留，清空搜索后恢复。
  - **切换与删除回退**：点击第一对话行 → API `active_id=s-cf9d325c53`、消息数 11、当前对话 chip 显示 `当前对话：在文本编辑器里写一段自我介绍`；删除非活动 B → 总数 1、active 仍 A；新建临时 C → 删除活动 C → 自动回退到 A 且 chip 恢复当前标题。
  - **跨工作区重开恢复**：切到 AI 工作台再切回主桌面、重开 AI 提问窗口，打开面板仍见 A 行，API 会话总数 **1**、active 为 A、消息数 **11**、`sessions_final={'total':1,'matched':1}`、`sessions_file='600 2199'`。
- **真机截图**：`ploxOS/screenshots/v4.64/` 共 **26 张** 1920×1080 PNG：`01-desktop-storage-card` … `15-files-drag-moved`（v4.59–v4.62 回归），`16-plan-preview` … `21-desktop-ai-direct-done`（v4.63 回归），`22-ai-sessions-panel`（对话记录面板 1 个会话 11 条消息）、`23-ai-session-second`（第二对话「打开计算器」取消计划）、`24-ai-session-search`（搜索「自我介绍」过滤 1/2）、`25-ai-session-switched`（切回第一对话加载 11 条消息）、`26-ai-sessions-reopened`（切工作区并重开窗口后会话恢复；验证结束后在同 guest 面板完全展开时重拍，验证脚本已补等待面板展开后再截图）。
- **官网资产**：`ploxOS/site/assets/` 5 张 `v464-*.webp`（`v464-sessions-panel`、`v464-second-conversation`、`v464-session-search`、`v464-switch-history`、`v464-reopened`）。

## 发布记录

- **归档与哈希**：`ploxOS-v4.64-amd64.zip` **2,545,633,684 字节**（zip -1，`zip -T` OK），SHA256 `99fab1cbb809301913302723cc105f282f4a6488a17022fcbe4c5e33a0c50288`；分卷 `.zip.001` **1,468,006,400 字节** SHA256 `edbe37003b0604450dd03a2ed4ad37340fcd5d882b04c9a186c989581c183f1c`、`.zip.002` **1,077,627,284 字节** SHA256 `c858d184cedfb9a70d1fef456da79310a380ec67ebba5d965072cc625e131a7f`；两卷拼接 SHA256 与完整 zip 一致；`ploxOS-v4.64-SHA256.txt` 记录 zip/分卷/ISO/squashfs 校验值。
- **GitHub Release**：https://github.com/sishangqu/ploxOS/releases/tag/v4.64 （标题 `ploxOS v4.64 — Juno`，Release id `507395948`，发布时间 2027-01-02T08:27:52Z，当前 latest，draft=false）。资产 3 个：`ploxOS-v4.64-amd64.zip.001`（1,468,006,400 B，digest `sha256:edbe37003b0604450dd03a2ed4ad37340fcd5d882b04c9a186c989581c183f1c`）、`ploxOS-v4.64-amd64.zip.002`（1,077,627,284 B，digest `sha256:c858d184cedfb9a70d1fef456da79310a380ec67ebba5d965072cc625e131a7f`）、`ploxOS-v4.64-SHA256.txt`（456 B，digest `sha256:13a75e534dc22c5985b8681848f99f010960de5239d18707d97c2f2e50bdaa70`，与本地一致）。
- **Git 同步**：main 功能提交 `da06873`（v4.64 源码/文档/截图/官网/update.json）→ 后续 docs 收尾提交（本文件所在提交，含发布记录、ROADMAP 与 AUTO-PROGRESS 收尾）；annotated tag `v4.64` 指向 `da06873`（tag object `d193e5e46d13adfab34e462620491395336200af`）；`gh-pages` 提交 `49571c0`（site: publish v4.64 Juno website），`origin/main`、`origin/v4.64`、`origin/gh-pages` 均已推送并 `git ls-remote` 复核。
- **官网**：`ploxOS/site/` 更新到 v4.64 Juno（5 张 `v464-*.webp` + 2 张 v4.62 回归图、下载体积/哈希、`_redirects` → v4.64 Release、sitemap lastmod 2027-01-02），`ploxOS-v4.64-site.zip`（3,283,833 B，SHA256 `d326cc7e07c627ee7d5bc1d3f56396af562007cd16594ba9d651848c0b3beeb1`）已备份；Cloudflare Pages `ploxos.pages.dev` 无 API 凭据需 Dashboard 手动上传该 zip，GitHub Pages 随 `gh-pages` 已同步。
- **归档与双备份**：`ploxOS-v4.64-docs.zip`（37,020,820 B，SHA256 `4940eca772fb118d59e73e8de7ae8c8b62b0e48dcd33b5aa8724940d80b6b0ef`）、`ploxOS-v4.64-src.zip`（3,829,350 B，SHA256 `e3c821840aeb1ebd738f5548f1bb99554c0b5a3aacab15725c35f43f9690cb72`）、`ploxOS-v4.64.LATEST.txt` 与 ISO/squashfs/zip/分卷/site.zip/docs/screenshots 归档到 `/home/user/Doubao/ploxOS-backup/v4.64/`（大小 `9.5G` 左右）与 `/home/user/workplace_backup/ploxOS-v4.64-20270102/`，逐项 SHA256 一致；`/home/user/workplace_backup/ploxOS-v4.64.LATEST.txt` 标明最新版。
- **已知限制**：ISO 内嵌 `update.json` `zip_bytes` 为构建时 0，磁盘 rootfs 与仓库已回填 `2545633684`（沿用历史版本惯例）；`ploxos.pages.dev` 仍需在 Cloudflare Dashboard 手动上传 `ploxOS-v4.64-site.zip`。
