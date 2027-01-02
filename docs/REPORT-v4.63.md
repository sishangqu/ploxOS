# ploxOS v4.63 (Zora) 验证与发布报告

日期：2027-01-02（Asia/Shanghai）
版本：**v4.63 · Zora**
主题：AI 任务计划预览与执行确认、运行中任务取消（计划先看后做，可随时取消）

## 概述

v4.63 为 AI 操作层补上「先计划、再确认、可取消」的人机协作闭环：新增只读 `POST /api/ai/plan` 生成结构化执行计划（规则命中走 PloxIR 确定性展开，未命中回退 3 步模型动态计划，完全不加载模型、不创建任务、不写历史、不改文件）；AI 提问窗口操作模式增加「先预览计划」开关，开启后先展示逐步计划卡片（来源、步数、写入步数、只读/写入风险标签、预计影响文件路径），只有点击「确认执行」才以一次性 `plan_id` 进入隔离 AI 工作台执行；点击「取消计划」只清除本地计划并追加说明。新增 `POST /api/ai/operate/cancel` 可取消运行中的 AI 任务：标记取消请求、终止代理进程组、任务收敛为 `cancelled` 并写入历史，主桌面任务卡、AI 提问窗口与 AI 工作台均提供取消入口。`/api/ai/capabilities` 端点增至 **31 项**。最终 ISO 经 QEMU/OVMF 真机 **70/70** 项检查通过。

## 核心改动

- **后端（`desktop-v2/server.py`）**：
  - 新增计划存储 `AI_PLANS / AI_PLAN_LOCK / AI_PLAN_TTL=1800 / AI_PLAN_MAX=30` 与 `ai_plan_create(data)`：优先调用 `plox_ir.nl_to_ir_rules + validate_ir` 展开规则步骤，未命中回退 3 步 `source="model"` 计划（含「动态」步骤）；返回 `ok/mode=plan/source/plan_id/goal/steps/steps_count/write_count/effects/risk/created/expires`；步骤包含 `action/title/app_id/app_name/path/write/risk`。规则「在文本编辑器里写一段自我介绍」生成 4 步（2 步写入，`risk=medium`，`effects=["将写入/修改：/home/user/Desktop/自我介绍.txt"]`）。
  - `ai_operate_start(data)` 支持 `plan_only/preview` 返回计划而不执行；`plan_id` 一次性消费（校验存在/未过期，消费后删除），确认任务 `source="plan"`，保留原 `source = str(data.get("source") or "ai_chat")` 行为。
  - 新增 `ai_operate_cancel(data)` 与 POST 路由 `/api/ai/operate/cancel`：对 active 任务设置 `cancel_requested`、终止代理进程组（SIGTERM，超时回退）、任务状态置 `cancelled`、写入 `cancelled` 历史并推送 `ai_task_end`，返回更新后的 `task/job`；worker 检查 `cancel_requested` 收敛为 `cancelled` 且不被 error 覆盖。
  - `ai_capabilities` 增加 `/api/ai/plan`、`/api/ai/operate/cancel`，`endpoints` 29 → **31**，`agent.plan_preview=True`、`agent.task_cancel=True`。
- **前端（`desktop-v2/shell/app.js`、`wm.js`、`index.html`、`style.css`、`ai_bridge.js`）**：
  - 计划预览：`aiPlanPreview`（`localStorage` 键 `nova.ai.planPreview`）、`aiPendingPlan`、`aiPlanRiskLabel/aiRenderPlanCard/aiRequestPlan`；`aiSendOperate` 在预览开启时改走 `/api/ai/plan`；计划卡片 `#aiPlanCard` 含 `.ai-plan-row`（`role=listitem`、`aria-label="序号. 标题（只读 / 写入 · 中风险）"`）、`#aiPlanConfirm`（`aria-label="确认执行计划"`）、`#aiPlanCancel`（`aria-label="取消计划"`）；确认提交 `{goal, plan_id, source:'plan'}`；取消仅清理 `aiPendingPlan` 并在对话中追加「已取消执行计划：…（未执行任何操作）」，显示「计划已取消」状态。
  - 操作模式：`aiUpdateModeUI` 控制 `#aiPlanToggle` 显隐与「先预览计划·开/关」文案；`aiTaskSourceLabel` 增加 `plan -> 计划确认`；`aiWatchOperate` 增加 `cancelled` 分支显示「操作任务已取消」；计划标签判断修正为 `st.write ? '写入 · '+风险 : '只读'`。
  - 任务取消：主桌面任务卡运行中按钮改为「取消任务」(`data-task-act="end"`)，优先调用 `window.parent.ploxAIEndTask`，否则回退 `/api/ai/operate/cancel`；`shell/wm.js` 的 `endAITaskFromHost` 先 POST `/api/ai/operate/cancel`，失败再回退 `/api/ai/task/end`，并更新任务卡与灵动岛。`shell/index.html` 的 `#aiDeskEnd` 文案改为「取消 AI 任务」。
  - 样式：`shell/style.css` 追加 `.ai-plan-card/.ai-plan-head/.ai-plan-goal/.ai-plan-steps/.ai-plan-row/.ai-plan-num/.ai-plan-main/.ai-plan-tag/.ai-plan-effects/.ai-plan-note/.ai-plan-foot/.risk-medium/.risk-high` 及暗色主题。
  - 语义接口：`shell/ai_bridge.js` SELECTOR 追加 `.ai-plan-row`，计划卡片步骤可被语义目标采集；全部 `shell/*.js|css|html` 与 `.gz` 用 `gzip -9 -n` 成对更新。
  - 版本统一 4.63 / Zora（代号避开历史已用的 v4.24 Zephyr）；`desktop-v2/update.json` 与 `ploxOS/update.json` 的 notes 保留 v4.59–v4.62 关键词；rootfs `/etc/os-release`、`/etc/issue`、`/usr/lib/novaos/update.json`、`/etc/ploxos/update.json` 同步。
- **测试**：新增 `tests/test_v463_plan_confirm.py` 5 项（规则计划结构/零副作用/plan_only、模型回退 3 步、plan_id 一次性/未知/过期拒绝、取消 active 任务写 cancelled 历史、路由/capabilities 31/UI 标记/版本断言）；既有版本断言更新为 4.63 / Zora / 31 endpoints；全量 **169 tests OK**。

## 测试结果

- **全量单元测试**：`cd ploxOS && python3 -m unittest discover -s tests -p "test_*.py"` → **169 tests OK**（日志 `/tmp/v463-unittest-final.log`；中途修复 3 个测试断言：update notes 缺历史关键词、gzip 未同步、模型步骤标题不含「动态」）。
- **本地开发交互校验（Playwright，仅辅助）**：宿主临时 server `PLOXOS_HOME=/tmp/v463-localhome PLOXOS_SHELL_PORT=18866`；`/?embed=assistant` 验证操作模式 →「先预览计划」开启 → 发送「在文本编辑器里写一段自我介绍」出现 4 行计划卡片与预计影响、取消后卡片消失/计划已取消/无任务无历史无文件、再确认后 task active `source=plan` 出现「取消任务」、取消后 task cancelled 历史 1 条 cancelled 且无文件；console/pageerror 为空。

## rootfs 同步与构建校验

- **同步校验**：`server.py, plox_extras.py, plox_guard.py, update.json, shell/{app.js,app.js.gz,wm.js,wm.js.gz,index.html,index.html.gz,style.css,style.css.gz,ai_adapters.js,ai_adapters.js.gz,ai_bridge.js,ai_bridge.js.gz}` 与 `desktop-v2` 逐字节比对无不一致；`/etc/os-release` 为 `ploxOS v4.63 (Zora), based on Debian GNU/Linux 12`（`NOVAOS_VERSION="4.63"`, `NOVAOS_CODENAME="Zora"`），`/etc/issue` 为 `ploxOS v4.63 (Zora) — x86_64`。清理 `__pycache__`、`tmp`、`var/tmp`。
- **squashfs**：`cd NovaOS && sudo -n ./tools/mksquashfs v2-root /tmp/filesystem-v4.63.squashfs -comp zstd -Xcompression-level 12 -b 1M -noappend -no-xattrs -mem 512M -processors 2` → **2,449,514,496 字节**，SHA256 `40b31804e01ae508b5851735152d17aae96b0518be9db3a0ffd4c2057523985f`（日志 `/tmp/v463-mksquashfs.log`）。
- **ISO**：`./tools/xorriso -as mkisofs -o v2/ploxOS-v4.63-amd64.iso -V NOVAOS_V4 -J -joliet-long -l -r -b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -isohybrid-gpt-basdat v2-iso` → **2,558,547,968 字节**，SHA256 `e84677f9c31b8b5d82554745b64304e396158e149a379e531f291bf310436a08`；`xorriso -indev ... -report_el_torito plain` 确认卷标 `NOVAOS_V4`、El Torito boot img 1 BIOS `/isolinux/isolinux.bin`、boot img 2 UEFI `/boot/grub/efi.img` 双入口（日志 `/tmp/v463-xorriso.log`、`/tmp/v463-el-torito.log`）。

## QEMU/OVMF 真机验证

- **环境**：QEMU 6.2.0 + OVMF 4M（`/usr/share/OVMF/OVMF_CODE_4M.fd` / `OVMF_VARS_4M.fd`），q35、TCG 2 核、2 GB 内存、1920×1080、`virtio-vga` + `usb-tablet`、VNC :5、串口 `/tmp/plox-v457-serial.sock`、QMP `/tmp/plox-v457-qmp.sock`、hostfwd 18767→8765；数据盘 `/tmp/v463-data.img`（128 MB ext4 卷标 DATA）；启动脚本 `ploxOS-hosttest/qemu_v463_start.sh`，验证脚本 `ploxOS-hosttest/verify_v463.py`，输出 `/tmp/v463-verify/{report.json,volumes-initial.json,*.ppm}` 与 `/tmp/v463-verify.log`。环境因 QEMU/OVMF 缺失先通过 Aliyun 镜像源安装 `qemu-system-x86`、`ovmf`（apt 源备份 `/etc/apt/sources.list.bak-v463`）。
- **验证脚本迭代（真实失败与根因）**：
  1. 发现 v4.63 代号 `Zephyr` 与历史 v4.24 Zephyr 重复，统一改名为 **Zora**（源码/测试/rootfs/verify 脚本），重新生成 gzip、重建 squashfs 与 ISO 后重跑；不改历史文档。
  2. 首轮（Zephyr 候选 ISO）在计划卡片检查 `ui_plan_card_steps` 只得到 3 行，后续 `ui_plan_confirm_visible_again` 连带失败。根因是验证脚本 `plan_row_labels()` 只匹配「打开文本编辑器/写入文本内容/写入并保存文件」三个标题词，遗漏第 2 步「打开文件：…（只读）」，导致等待超时后未点击确认；并非应用缺陷。改为统一匹配所有 `role=listitem` 且标签以「数字. 」开头的计划行，重跑后通过。
- **最终 ISO 真机结果（70/70 PASS，`VERIFY_EXIT=0`）**：
  - **版本与能力**：`SHELL_READY after 45 s`；`/api/ai/capabilities` 返回 `version=4.63`、`endpoints=31`（含 `/api/ai/plan`、`/api/ai/operate/cancel`）；`/etc/issue` 为 `ploxOS v4.63 (Zora) — x86_64`；`/api/storage/volumes` 2 卷；自动锁屏「永不」生效。
  - **v4.59/v4.60/v4.61/v4.62 回归**：存储卡片圆点轮播；「此电脑」2 驱动器；逐层进入 `v463验证` 且 12 个 fixture 行完整；多标签新建/独立历史/独立搜索/复制/关闭非活动/最后标签重置；批量重命名查找替换/连续编号/前后缀/冲突禁用与真实落盘；F2/Enter/Backspace/Ctrl+C/V/Ctrl+X/V 与 QMP 真实拖拽全部通过。
  - **计划预览 API**：`POST /api/ai/plan` 规则命中返回 `source=rule, steps_count=4, write_count=2, risk=medium, effects=["将写入/修改：/home/user/Desktop/自我介绍.txt"]` 并带 `plan_id`；未知目标回退 `source=model, steps_count=3, write_count=1, risk=medium`；预览后 `task=idle, hist=0, 文件=ABSENT`，确认零副作用。
  - **UI 计划预览与取消**：打开 AI 提问窗口 → 操作模式 →「先预览计划」开启 → 发送「在文本编辑器里写一段自我介绍」→ 计划卡片语义行 `['1. 打开文本编辑器（只读）', '2. 打开文件：/home/user/Desktop/自我介绍.txt（只读）', '3. 写入文本内容（写入 · 中风险）', '4. 写入并保存文件（写入 · 中风险）']`，确认与取消按钮存在；取消后卡片消失，`task=idle, hist=0, 文件=ABSENT`。
  - **确认执行与取消任务**：再次发送并点击「确认执行」→ 任务 `status=active, source=plan, goal=在文本编辑器里写一段自我介绍`；切换到 AI 工作台点击「取消 AI 任务」→ 任务 `cancelled`，历史 total=1 且最新 `status=cancelled, source=plan`，`/home/nova/Desktop/自我介绍.txt` 仍为 `ABSENT`（未落盘）。
  - **计划确认完整执行**：切回主桌面再次确认计划并等待完成 → 任务 12.5 秒 `done, progress=100, phase=5, source=plan`，摘要「统一五步流程完成 1 项：写入文章并保存：自我介绍.txt 已生成（496 字节）」；guest `/home/nova/Desktop/自我介绍.txt` 存在且内容含「自我介绍」；历史 total=2，最新为 `done/plan`，另含 `cancelled/plan`。
  - **直接任务回归**：`POST /api/ai/operate {"goal":"在文本编辑器里写一段自我介绍"}`（默认直接路径）12.5 秒完成 `status=done, source=ai_chat`，历史 total=3。
- **真机截图**：`ploxOS/screenshots/v4.63/` 共 **21 张** 1920×1080 PNG：`01-desktop-storage-card` … `15-files-drag-moved`（v4.62 回归），`16-plan-preview`（计划卡片 4 步/预计影响/确认取消）、`17-plan-cancelled`（计划已取消且无副作用）、`18-plan-confirmed-active`、`19-ai-workspace-cancelled`（AI 工作台运行中与「取消 AI 任务」按钮）、`20-desktop-ai-plan-done`（来源「计划确认」任务卡完成 496 字节）、`21-desktop-ai-direct-done`（取消消息与直接任务完成）。其中 16/17 为验证完毕后在同一 guest 重新生成计划并重拍的无拖拽残影干净截图。
- **官网资产**：`ploxOS/site/assets/` 5 张 `v463-*.webp`（`v463-plan-preview`、`v463-plan-cancelled`、`v463-ai-workspace-cancel`、`v463-plan-done`、`v463-direct-done`）。

## 发布记录

- **GitHub Release**：https://github.com/sishangqu/ploxOS/releases/tag/v4.63 （标题 `ploxOS v4.63 — Zora`，Release id `507268251`，发布时间 2027-01-02T05:18:54Z，当前 latest，draft=false）。资产 3 个：`ploxOS-v4.63-amd64.zip.001`（1,468,006,400 B，digest `sha256:a6ce1122587f59a9ccf533362b0947e01decfe72ad2dc902d3e89766b9dd7b92`）、`ploxOS-v4.63-amd64.zip.002`（1,077,616,669 B，digest `sha256:1c3779a1a4e705a5a721d90da2be986104227228f504b10c5be2277fd0894e21`）、`ploxOS-v4.63-SHA256.txt`（456 B，digest `sha256:a6935322b22fabc0719ca7a8db35fc2c3718424e701b12b6efcd02cb844488a7`，与本地一致）。
- **Git 同步**：main 提交 `5ee532c`（v4.63 源码/文档/截图/官网/update.json）→ 后续 docs 收尾提交（本文件所在提交，含发布记录、ROADMAP 与 AUTO-PROGRESS 收尾）；annotated tag `v4.63` 指向 `5ee532c`（tag object `3a7f7aad8399525646f3d4fc58154012e6d6a59e`）；`gh-pages` 提交 `accf330`（site: publish v4.63 Zora website），`origin/main`、`origin/v4.63`、`origin/gh-pages` 均已推送并 `git ls-remote` 复核。
- **官网**：`ploxOS/site/` 更新到 v4.63 Zora（5 张 `v463-*.webp` 真实截图 + 2 张 v4.62 回归图、下载体积/哈希、`_redirects` → v4.63 Release、`sitemap.xml` lastmod 2027-01-02），`ploxOS-v4.63-site.zip`（3,012,514 B，SHA256 `6f73f3ddddf69fc6a3fde512f80c863d42886b0644316990d4de5a16ea0e83de`）已备份；Cloudflare Pages `ploxos.pages.dev` 无 API 凭据需手动上传该 zip，GitHub Pages 随 `gh-pages` 已同步。
- **归档与双备份**：`ploxOS-v4.63-docs.zip`、`ploxOS-v4.63-src.zip`（3,652,662 B，SHA256 `88388667bcb56db86a5655eab0fc5c7ed1a9c51ec0649a7e450d48f5df0e458e`）、`ploxOS-v4.63.LATEST.txt` 与 ISO/squashfs/zip/分卷/site.zip/docs/screenshots 同时归档到 `/home/user/Doubao/ploxOS-backup/v4.63/` 与 `/home/user/workplace_backup/ploxOS-v4.63-20270102/`，逐项 SHA256 一致；`/home/user/workplace_backup/ploxOS-v4.63.LATEST.txt` 标明最新版（docs.zip 最终校验值记录于 LATEST）。
