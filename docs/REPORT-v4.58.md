# ploxOS v4.58 (Lyra) 验证与发布报告

日期：2027-01-01

## 概述

v4.58（Lyra 维护线）为 AI 操作层新增 **AI 任务历史记录与一键重跑**：任务结束（done / error / cancelled）自动把目标、状态、进度、起止时间、摘要、错误与步骤快照持久化到 `~/.config/ploxos/ai-history.json`，最多保留最近 30 条并自动淘汰最早记录；AI 工作台左侧新增「任务历史」列表与「重跑 / 清空 / 收起」控制，主桌面任务卡显示最近结果并在完成后提供「再运行一次」按钮。重跑沿用 `/api/ai/operate` 重新进入统一五阶段流程，并保留来源 `ai_chat` / `history`。

## 核心改动

- **历史持久化（`plox_ai.py`）**：新增 `history_path()`（`PLOXOS_AI_HISTORY_FILE` / `PLOXOS_AI_HISTORY_PATH` 优先，否则 `$HOME/.config/ploxos/ai-history.json`，回退 `/home/nova`）、`_history_entry()` 规整完整字段、`_history_write()` 同目录 mkstemp + fsync + `os.replace` 原子写入并设 `0600`、`_history_load()` 损坏自动重置、`_history_add()` 最新在前并截断 30 条；`task_end()` 仅在 active→结束 时记录一次（已空闲返回 `already_idle` 不重复记录），写入失败只打印 stderr 不影响任务主流程；公开 `ai_history()` 与 `ai_history_clear()`。
- **接口（`server.py`）**：新增 `GET /api/ai/history`、`POST /api/ai/history/clear`；`POST /api/ai/operate` 接受 `source`（默认 `ai_chat`，历史重跑 `history`）；`/api/ai/task/start` 在代理以 `source=plox_agent` 调用且已存在同 goal 的 active 快照时复用原快照，保留发起来源、任务 ID 与首步记录；`/api/ai/capabilities` 增加 `agent.task_history=true` 及两个历史端点。
- **AI 工作台任务历史面板（`shell/index.html` + `shell/wm.js` + `shell/style.css`）**：`#aiDesk` 新增 `.ai-hist-head`（「任务历史」 + 清空 + 收起/展开）与 `#aiDeskHistory` 列表；`fetchAIHistory(force)` 2.5s 节流、AI 工作台每 4s 刷新、任务 active 结束 250ms 后强制刷新；`renderAIHistory` 显示状态徽章（已完成/已取消/未完成）、时间（当天 HH:MM，跨天 MM-DD HH:MM）、目标、摘要与「重跑」按钮，活跃任务时禁用重跑；空态「暂无任务历史」；`rerunAIHistory` 调 `/api/ai/operate {goal, source:"history"}`；清空按钮调 `/api/ai/history/clear`。
- **主桌面任务卡「再运行一次」（`shell/app.js`）**：`aiFetchTaskHistory()` 在无实时任务时拉 `/api/ai/history`，任务卡以「最近 · 已完成/已取消/未完成」展示最近历史结果、时间与末尾 3 条步骤；任务完成后保留摘要/步骤并输出 `data-task-act="rerun"` 的「再运行一次」按钮；`aiRerunTask(goal)` 调 `/api/ai/operate {goal, source:"history"}` 并写对话记录、启动任务观察与任务卡刷新。
- **版本统一**：桌面端源码（`server.py`、`plox_ai.py`、`plox_extras.py`、`plox_guard.py`、`plox_rag.py`、`plox_traj.py`、`shell/app.js`、`shell/index.html`、`shell/style.css`、`shell/ai_adapters.js`、`browser/plox_browser.py`、`browser/home.html`）与 rootfs `/etc/issue*`、`/etc/motd`、`update.json` 全部更新为 v4.58；`.js/.css/.html` 与同名 `.gz` 成对刷新。
- **官网/文档**：`site/index.html`、`site/_redirects`、`site/SITE.md`、`SITE.md`、`README.md` 更新为 v4.58 特性/体积/哈希/Release 链接与 4 张新 WebP 截图资产；新增 `docs/CHANGELOG-v4.58.md`、`docs/AUTO-PROGRESS-v4.58.md`，更新 `docs/ROADMAP-v5.md`（v4.58 完成、规划 v4.59）。

## 测试结果

- **单元测试**：`cd ploxOS && python3 -m unittest discover -s tests -p "test_*.py"` → **140 tests OK**（`/tmp/v458-unittest.log`，含既有 ResourceWarning 无失败）。
- **新增测试**（`tests/test_v458_ai_history.py`，11 项）：
  1. `test_task_end_persists_full_history_file`：历史完整字段、结果步骤、final 快照落盘 0600；
  2. `test_error_and_cancelled_are_recorded_newest_first`：error/cancelled 记录且最新在前；
  3. `test_history_capped_at_30_evicts_oldest`：35 条任务截断保留最近 30 条并淘汰最早；
  4. `test_clear_history_persists_empty`：清空持久化空 items；
  5. `test_corrupt_history_file_resets_to_empty`：损坏 JSON 自动重置为空历史；
  6. `test_history_write_failure_does_not_break_task_end`：不可写路径写入失败不影响任务结束；
  7. `test_history_does_not_duplicate_when_task_already_idle`：已空闲不重复追加；
  8. `test_agent_start_preserves_operate_source_and_task_id`：代理启动复用快照，保留 `history` 来源与任务 ID；
  9. `test_server_routes_capabilities_and_source`：server 路由/能力/source 源码断言；
  10. `test_task_card_and_workbench_ui_markers`：主桌面任务卡与 AI 工作台历史面板 UI 标记/重跑/清空/gzip；
  11. `test_gzip_counterparts_match_sources`：app.js/wm.js/index.html/style.css 与 `.gz` 字节一致。
- **更新既有断言**：`tests/test_ai_interfaces_v452.py` 期望版本 4.58、`tests/test_v454_bundle.py` 期望 `update.json` version 4.58 与登录页 `ploxOS v4.58`。

## rootfs 同步与构建校验

- 同步 `desktop-v2` 到 `NovaOS/v2-root/usr/lib/novaos/`：`server.py`、`plox_ai.py`、`plox_extras.py`、`plox_guard.py`、`plox_rag.py`、`plox_traj.py`、`update.json`、`browser/plox_browser.py`；`shell` 的 `app.js/app.js.gz`、`wm.js/wm.js.gz`、`index.html/index.html.gz`、`style.css/style.css.gz`、`ai_adapters.js/ai_adapters.js.gz`；同步 `usr/share/ploxos/browser/home.html`、`etc/issue`、`etc/issue.net`、`etc/motd` 为 v4.58；清理 rootfs `usr/lib/novaos/__pycache__`；逐文件 SHA256 比对一致。
- **squashfs**：`cd NovaOS && sudo -n ./tools/mksquashfs v2-root /tmp/filesystem-v4.58.squashfs -comp zstd -Xcompression-level 12 -b 1M -noappend -no-xattrs -mem 512M -processors 2`（2 核云主机 xz 过慢，继续使用内核支持的 zstd 12 级；含修复后的 server.py 最终构建，无权限读取告警）。
- **ISO**：`./tools/xorriso -as mkisofs -o v2/ploxOS-v4.58-amd64.iso -V NOVAOS_V4 -J -joliet-long -l -r -b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -isohybrid-gpt-basdat v2-iso`；`xorriso -report_el_torito plain` 确认 BIOS `/isolinux/isolinux.bin` + UEFI `/boot/grub/efi.img` 双入口。

## QEMU 真机验证详情

- **环境**：本机初始缺少 QEMU/OVMF 且默认 Ubuntu 源 503，使用临时阿里云源（`/tmp/ubuntu-aliyun.list`，未修改系统 sources.list）安装 `qemu-system-x86` 6.2 + `ovmf`；QEMU 参数沿用 `ploxOS-hosttest/qemu_v458_start.sh`（q35、TCG 2 核、2048 MB、OVMF 4M、virtio-vga 1920×1080、usb-tablet、VNC 127.0.0.1:5、QMP/串口、hostfwd 18767/18790）。验证脚本为 `ploxOS-hosttest/verify_v458.py`（本次新增，修复串口重连/标记解析后完整执行），原始日志 `/tmp/v458-verify.log` 与结果 `/tmp/v458-verify/{report,task1,task2,history-after-task2}.json`。
- **第一次真机（修复前）发现的问题**：真实任务能完成、历史接口与清空均工作，但历史条目 `source` 被代理进程调用 `/api/ai/task/start` 时覆盖为 `plox_agent` 且任务 ID 跳号。修复 `server.py ai_task_start()` 复用 `/api/ai/operate` 已建 active 快照，并新增单测；重建 squashfs/ISO 后重新完整验证。
- **最终 ISO 真机验证**（ISO `be5b7fa8…`，2,558,470,144 字节）：
  - 启动约 80 秒 shell ready；`/api/workspaces` 返回 `current:0,total:2,names:["桌面 1","AI 工作台"],kinds:["normal","ai"],ai_index:1`；`/api/wm/state` 确认主桌面已打开 `assistant`（AI 提问）窗口；初始 `/api/ai/history` 为空（`total:0,items:[]`）。
  - **任务 1**：`POST /api/ai/operate {"goal":"在文本编辑器里写一段自我介绍"}` → `status=done`、进度 100%、阶段 5/5、步骤 4/4，耗时 23.2 秒，`source=ai_chat`，`summary=统一五步流程完成 1 项：写入文章并保存：自我介绍.txt 已生成（496 字节）`，14 条步骤全部 `ok=true`；真实文件 `-rw-r--r-- 1 nova nova 496 /home/nova/Desktop/自我介绍.txt`（软链 `/home/user/Desktop/自我介绍.txt`），内容以「自我介绍」开头。
  - **历史落盘 1**：`GET /api/ai/history` 返回 `total:1,limit:30`，条目字段 21 个（`current_step, elapsed, error, failed_steps, finished_at, goal, id, ok_steps, phase, phase_total, progress, recorded_at, source, started_at, status, step_count, step_current, step_total, steps, summary, updated_at, workspace`）；`/home/nova/.config/ploxos/ai-history.json` 真实存在（`-rw------- nova:nova`，4124 字节），顶层键 `items/limit/updated_at/version`。
  - **任务 2（历史重跑）**：`POST /api/ai/operate {"goal":"在文本编辑器里写一段自我介绍","source":"history"}` → `status=done`、进度 100%、阶段 5/5、步骤 4/4，耗时 21.8 秒，`source=history`，14 条步骤全部 `ok=true`；历史累计 `total:2`，来源顺序 `['history','ai_chat']`，任务 ID `['ai-task-3','ai-task-2']` 且各自保留来源。
  - **清空**：`POST /api/ai/history/clear` 返回 `{"ok":true,"cleared":2,"limit":30,"total":0,"items":[]}`；`GET /api/ai/history` 返回 `total:0,items:[]`；guest 历史文件 items 长度为 0、limit 为 30，空历史已持久化。
  - **工作区切换**：切到 AI 工作台（`current:1`）抓取任务历史面板截图；清空后切回桌面 1（`current:0,ver:3`）抓取清空后的主桌面截图。

## 真实截图

目录 `ploxOS/screenshots/v4.58/`（均为最终 ISO 经 QEMU/OVMF 真实 1920×1080 抓屏转 PNG）：
- `desktop-v4.58.png`：清空历史并切回桌面 1 后的主桌面，AI 提问窗口显示最近任务完成摘要（`自我介绍.txt 已生成（496 字节）`）与「再运行一次」按钮。
- `ai-history-v4.58.png`：AI 工作台左侧任务面板，「任务历史」列表显示两条「已完成」记录（16:11 历史重跑与 16:10 首次任务）、各自摘要、重跑按钮、清空/收起按钮。
- `task-progress-v4.58.png`：任务进行中主桌面任务卡 + 灵动岛同步显示 `AI 任务 3/5 · 18%` 与当前步骤。
- `task-done-v4.58.png`：首次任务完成后主桌面任务卡 100% 完成态与「再运行一次」按钮。
- `rerun-done-v4.58.png`：历史重跑任务完成后同一任务卡完成态（时间 16:11）。
- `01-boot-loading-v4.58.png`：首屏启动加载帧（AI 窗口 iframe 尚未完成首帧，作过程留档）。

官网 WebP 资产（`site/assets/`）：`v458-desktop.webp`（来自 desktop）、`v458-task-rerun.webp`（来自 rerun-done）、`v458-ai-history.webp`（来自 ai-history）、`v458-task-progress.webp`（来自 task-progress），均 1920×1080 真实 QEMU 截图。

## 产物与校验

- **ISO**：`ploxOS-v4.58-amd64.iso`（2,558,470,144 字节，2.38 GiB，卷标 `NOVAOS_V4`）SHA256 `be5b7fa87d1c97935c75fc4f39bc7ee907a169ca202c03a1f7b6952777f3cd89`
- **squashfs**：`filesystem-v4.58.squashfs`（2,449,436,672 字节，2.28 GiB）SHA256 `0b225477c12553532bf81f86ffe51de79d5f97acd54c8f1ca7c94a222760c791`
- **zip**：`ploxOS-v4.58-amd64.zip`（2,545,547,180 字节，2.37 GiB，`unzip -tq` No errors detected）SHA256 `c5fa21bace3ba4622a35c28f6106555622cb166f912b79ae91d73163d3ec761f`
- **分卷**：`.zip.001`（1,468,006,400 字节，1.37 GiB，SHA256 `f4b7a9b201ac79f01e9297584bd121e700ad40f9f304a8bd97035cf7b7248956`）+ `.zip.002`（1,077,540,780 字节，1.00 GiB，SHA256 `34bad941445736b5a51ec2c69986612fdeb3412c29be389b3fc0af02fd4d1884`）；合并与完整 zip 一致。
- **SHA256 清单**：`ploxOS-v4.58-SHA256.txt` / `ploxOS-v4.58-zip-SHA256.txt`（ISO、squashfs、zip、.001、.002 五条）。
- **本地备份**：`/home/user/Doubao/ploxOS-backup/v4.58/`（ISO、squashfs、zip、分卷、SHA256、docs、screenshots、docs.zip、src.zip、site.zip、LATEST 标记）。
- **workplace 持久备份**：`/home/user/workplace_backup/ploxOS-v4.58-20270101/`，标记 `/home/user/workplace_backup/ploxOS-v4.58.LATEST.txt`。
- **GitHub Release**：https://github.com/sishangqu/ploxOS/releases/tag/v4.58 已正式发布并经 `gh release view` / GitHub API 复核：`tag v4.58` 指向 main 提交 `14ca2a88aa8364253a57b50a980a3b7b7c908966`，`isDraft=false`、`isPrerelease=false`、`make_latest` 生效（`/releases/latest` 返回 v4.58），3 个资产均 `uploaded`：`ploxOS-v4.58-amd64.zip.001`（1,468,006,400 字节）、`ploxOS-v4.58-amd64.zip.002`（1,077,540,780 字节）、`ploxOS-v4.58-SHA256.txt`（456 字节，五条校验）。发布过程记录：`ploxos-github-release 4.58` 调用旧版 gh 2.4 创建 Release 时 `.001` 上传遇到一次 HTTP 503，草稿中 `.002` 与 SHA256 已上传成功；随后用 `gh release upload` 补传 `.001` 成功，并通过 GitHub API `PATCH /repos/sishangqu/ploxOS/releases/506267500`（`draft=false, make_latest=true`）将 Release 正式发布（令牌仅在运行时由 `ploxos-github-token` 解密注入，未回显/落盘）。
- **Git 同步**：`main` 发布提交 `14ca2a88aa8364253a57b50a980a3b7b7c908966`（远端 `refs/heads/main` 已核对一致）；`gh-pages` 官网提交 `86e9d2cf25620990c87a1bd84cfe1dcf52c73c8b`（`refs/heads/gh-pages` 已核对一致，已含 v4.58 index/新 WebP 资产/_redirects/SITE.md）。
- **官网**：`ploxOS/site/index.html`、`site/_redirects`（302 → v4.58 Release）、`site/SITE.md`、`SITE.md`、`site/sitemap.xml`（lastmod 2027-01-01）已更新；`site.zip` 已入备份；Cloudflare Pages `ploxos.pages.dev` 无 API 凭据，需在 Dashboard 手动上传 `ploxOS-v4.58-site.zip`；GitHub Pages `gh-pages` 已同步推送。
- **已知说明**：ISO 与 squashfs 内嵌的 `/usr/lib/novaos/update.json` 为构建时的 v4.58 链接与 `zip_bytes:0`（zip 尚未生成前构建）；构建完成后已把实测 `zip_bytes:2545547180` 回填到 `ploxOS/update.json`、`desktop-v2/update.json` 与 rootfs 磁盘文件，与 v4.57 处理一致，不阻塞在线更新（在线更新读取仓库/站点 update.json 的真实字节数）。

## 已知限制

- QEMU TCG 2 GB 环境不加载/推理 0.8B 模型；规则任务走确定性五阶段快路径，真机验证聚焦规则任务、历史与重跑链路。
- 历史列表最多 30 条，仅记录任务结束时快照；任务运行中的中间状态仍由 `/api/ai/task` 实时提供。
- `ploxos.pages.dev` 仍需在 Cloudflare Dashboard 手动上传 `ploxOS-v4.58-site.zip`（本环境无 Cloudflare API 凭据）。
EOF
echo report_done