# ploxOS v4.58 自动推进日志

## 2027-01-01 15:38 UTC+8（定时任务第二轮）

### 本轮开始时间与假设
- 开始：2027-01-01 15:38（Asia/Shanghai），定时任务空闲后触发。
- 上一轮确认状态：v4.57 已验收并发布，最终 ISO 真机验证通过；下一版本 v4.58 已在 `ROADMAP-v5.md` 规划但未开工。
- 假设：`ROADMAP-v5.md` 中 v4.58「AI 任务历史记录与一键重跑」描述完整、与现有 `/api/ai/operate` 五阶段流程兼容，可作为本轮目标直接实施。

### 本轮目标
实现 **v4.58（Lyra 维护线）：AI 任务历史记录与一键重跑**：
1. `plox_ai.py` 在任务结束（done/error/cancelled）时把任务快照（目标、状态、进度、起止时间、摘要、错误、步骤等）持久化到 `~/.config/ploxos/ai-history.json`，最多保留最近 30 条，最早自动淘汰；历史文件损坏时自动重置，写入失败不影响任务主流程。
2. `server.py` 新增 `GET /api/ai/history` 与 `POST /api/ai/history/clear`，并让 `/api/ai/operate` 接受 `source`（重跑标记为 `history`）。
3. 主桌面 AI 提问窗口任务卡（`shell/app.js`）：空闲时显示最近一次任务结果摘要，任务完成后提供「再运行一次」按钮；重跑调用 `/api/ai/operate` 重新进入统一五阶段流程。
4. AI 工作台任务面板（`shell/index.html` + `shell/wm.js` + `shell/style.css`）：新增可展开/收起的「任务历史」列表，显示状态、时间、目标、摘要与「重跑」按钮，并提供「清空」按钮。
5. 新增 `tests/test_v458_ai_history.py` 覆盖历史持久化、30 条上限、清空、损坏恢复、接口路由、UI 标记与重跑调用；更新既有版本断言；全量单测通过。
6. 同步 rootfs、重建 squashfs（zstd 12 级）/ISO，QEMU/OVMF 真机验证：规则任务执行一次，随后通过历史接口/重跑再执行一次，核对历史文件落盘与任务完成文件，保存截图。
7. 真机验证通过后完成文档、zip/分卷/SHA256、双备份、GitHub Release v4.58、main/gh-pages 与官网同步，并用 present_files 交付 ISO、REPORT、site.zip。

### 当前证据
- v4.57 最终 ISO：`NovaOS/v2/ploxOS-v4.57-amd64.iso`，2,558,461,952 字节，SHA256 `b6da36c7…67ce1d`，已发布 Release v4.57。
- 现有 `/api/ai/operate` 在规则命中时走确定性五阶段流程，真机约 32 秒完成并写入 496 字节自我介绍文件。
- 现有任务状态保存在 `plox_ai._TASK`（内存），`task_end()` 仅返回快照未落盘；`server.py` 尚无历史路由；`app.js` 任务卡仅渲染当前 `/api/ai/task` 快照；`#aiDesk` 只有任务进程列表。

### 本轮计划
1. 实现 `plox_ai.py` 历史持久化与接口函数，补 `server.py` 路由与 `source` 透传。
2. 实现主桌面任务卡与 AI 工作台历史列表/重跑/清空 UI，更新 `.js/.html/.css` 及其 `.gz`。
3. 编写并运行新增单测与全量单测；核对版本号与文档。
4. 同步 rootfs，重建 squashfs/ISO（zstd），启动 QEMU/OVMF 跑 `verify_v458.py` 真机验证并截图。
5. 通过后打包/备份/Release/官网同步并交付；若失败，记录证据与下一轮最小动作，不发布。

## 2027-01-01 15:59–16:05 UTC+8（第一次真机验证发现并修复 source 保留问题）

- 第一次构建（zstd squashfs 2,449,436,672 字节 → ISO 2,558,470,144 字节）已启动 QEMU/OVMF 并用 `verify_v458.py` 跑通两条规则任务：
  - 任务 1 `status=done/100%/阶段 5/步骤 4/4`，生成 496 字节 `/home/user/Desktop/自我介绍.txt`；历史接口返回 1 条，历史文件 `/home/nova/.config/ploxos/ai-history.json`（4127 字节，0600，21 个字段）。
  - 通过 `/api/ai/operate {goal, source:"history"}` 重跑，任务 2 `done/100%`，历史 2 条；`POST /api/ai/history/clear` 返回 `cleared:2`，文件 items 清空。
  - 截图确认真实 UI：04 任务卡完成态带「再运行一次」；06 AI 工作台任务历史列表两条 + 「重跑/清空/收起」按钮。
- 发现缺陷：历史条目 `source` 均为 `plox_agent` 而非发起来源（应为 `ai_chat` / `history`），且任务 id 从 `ai-task-2`/`ai-task-4` 跳号。根因：`/api/ai/operate` 先建快照标记 source，随后 `plox_agent.py` 调用 `/api/ai/task/start {"source":"plox_agent"}` 再次执行 `plox_ai.task_start()`，重置快照并覆盖 source。
- 修复：`server.py ai_task_start()` 检测到 `source=="plox_agent"` 且已存在同 goal 的 active 快照时，直接复用该快照（保留发起来源、任务 id、起始时间与首步步骤），不重复重置；新增单测 `test_agent_start_preserves_operate_source_and_task_id`。全量单测 **140 tests OK**（`/tmp/v458-unittest.log`）。
- 已同步修复后的 `server.py` 到 rootfs 并重新启动 squashfs 构建；下一次 ISO 将再次做完整 QEMU/OVMF 验证（断言 history source 依次为 `ai_chat`、`history`）。
- 环境备注：本轮容器初始缺少 QEMU/OVMF 与 apt 索引，archive.ubuntu.com 镜像 503；使用临时阿里云源（不改系统 sources.list）安装 `qemu-system-x86` 与 `ovmf` 6.2 后成功启动真机。


## 2027-01-01 16:26–16:28 UTC+8（最终 ISO 复验通过并完成 v4.58 发布）

- 第一次真机暴露的 `source` 覆盖问题修复后，重新同步 rootfs `server.py`，重建最终 squashfs（2,449,436,672 字节，SHA256 `0b225477…0c791`）与 ISO（2,558,470,144 字节，SHA256 `be5b7fa8…3cd89`，BIOS `isolinux.bin` + UEFI `boot/grub/efi.img` 双入口校验通过）。
- 最终 ISO 第二次完整 QEMU/OVMF 真机验证通过（`/tmp/v458-verify.log`，`DONE_VERIFY_V458 RC=0`）：
  - 初始历史为空（清空此前残留 1 条后 `total 0`）；任务 1「在文本编辑器里写一段自我介绍」`status=done`、进度 100%、阶段 5/5、步骤 4/4、耗时 23.2 秒、`source=ai_chat`、14 步全 ok；真实生成 496 字节 `/home/nova/Desktop/自我介绍.txt`（`/home/user/Desktop` 软链可达）。
  - 历史接口 `total=1`，`/home/nova/.config/ploxos/ai-history.json` 存在（`-rw------- nova:nova`，4124 字节，顶层 `items/limit/updated_at/version`，条目 21 字段）。
  - 任务 2 通过 `/api/ai/operate {goal, source:"history"}` 历史重跑：`status=done`、100%、阶段 5/5、步骤 4/4、耗时 21.8 秒、`source=history`；历史 `total=2`，来源顺序 `['history','ai_chat']`，任务 ID `['ai-task-3','ai-task-2']`。
  - `POST /api/ai/history/clear` 返回 `{"ok":true,"cleared":2,"limit":30,"total":0,"items":[]}`，接口与磁盘历史 items 均已清空；`/api/workspaces` 双工作区（`桌面 1`、`AI 工作台`）切换正常。
- 真实截图 6 张入 `ploxOS/screenshots/v4.58/`，官网 4 张 WebP 入 `ploxOS/site/assets/v458-*.webp`；`docs/REPORT-v4.58.md`、`docs/CHANGELOG-v4.58.md`、`docs/ROADMAP-v5.md`（v4.58 已发布 + v4.59「AI 任务历史管理升级」计划）完成。
- 交付产物：ISO、squashfs、单文件 zip（2,545,547,180 字节，`unzip -tq` 通过）、`.zip.001`/`.zip.002`、SHA256 清单；zip 分卷与校验写入 `/home/user/Doubao/ploxOS-backup/v4.58/`。
- 官网：`site/index.html` 更新至 v4.58（meta/og、hero、gallery 前四图、性能与日志、下载区数字/哈希/链接、FAQ、footer），历史 v4.57 日志保留；`site/_redirects` 302 指向 v4.58 Release；`site/SITE.md`、`SITE.md`、`README.md`、`site/sitemap.xml` 更新。
- GitHub：`main` 提交 `14ca2a8` 已推送；`gh-pages` 提交 `86e9d2c` 已推送；Release v4.58 正式发布（`https://github.com/sishangqu/ploxOS/releases/tag/v4.58`，latest，资产 `.zip.001`/`.zip.002`/SHA256 全部 uploaded；草稿阶段 `.001` 上传遇到一次 503，随后补传并 PATCH `draft=false, make_latest=true`）。
- 剩余事项：完成 docs/screenshots/src/site zip 与双备份（含 workplace `LATEST`），复核三处 SHA256 一致性；`ploxos.pages.dev` 仍需用户在 Cloudflare Dashboard 手动上传 `ploxOS-v4.58-site.zip`；下一版本 v4.59「AI 任务历史管理升级」计划已写入 ROADMAP，下一轮（约 20:00 错峰槽）开始实施。

## 2027-01-01 16:29–16:35 UTC+8（v4.58 收尾完成）

- 补齐备份：`/home/user/Doubao/ploxOS-backup/v4.58/` 与 `/home/user/workplace_backup/ploxOS-v4.58-20270101/` 均已包含 ISO、squashfs、单文件 zip、`.zip.001`/`.zip.002`、两份 SHA256 清单、docs/、screenshots/（6 张）、docs.zip、src.zip、site.zip；`ploxOS-v4.58.LATEST.txt` 写入两处备份目录及 `/home/user/workplace_backup/`，根 `/home/user/Doubao/ploxOS-backup/LATEST.txt` 已更新指向 v4.58；旧 v4.57 等历史备份保持独立目录不干扰。
- 一致性复核：本地备份与 workplace 备份五件大文件 `sha256sum` 完全一致且与 `ploxOS-v4.58-SHA256.txt` 逐项一致；`site/index.html` 中 zip 哈希/体积/文件名/链接/新 WebP 与最终产物一致；`gh-pages` 提交 `86e9d2c` 内容为 v4.58；Release v4.58 资产 `uploaded` 且为 latest。
- 下一轮计划：约 20:00 错峰槽开始 v4.59「AI 任务历史管理升级」（详见 `docs/ROADMAP-v5.md`）。Cloudflare Pages `ploxos.pages.dev` 仍待用户手动上传 `ploxOS-v4.58-site.zip`。
