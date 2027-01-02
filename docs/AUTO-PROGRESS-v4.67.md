# v4.67（Mira）自动推进进度

## 本轮开始：2027-01-03 00:53（Asia/Shanghai）

- 上一轮结论：v4.66（Lumen）已完整验证、打包、双备份、GitHub Release 与官网同步，等待验收。
- 假设：v4.66 发布链路与 QEMU/OVMF 工具链可复用；官方 HAP 位于 `/home/user/Doubao/chats/38457393446376706/ohos-qemu-test/hap/`；本轮为手动触发，不创建定时任务。
- 本轮目标（v4.67 · Mira · 鸿蒙兼容层 Phase 2.5）：
  1. 多语言资源选择：解析并保存 `strings_by_locale`/`available_locales` 与原始 `label_ref`/`reason_ref`，`inspect` 支持 `locale`/`lang` 参数（default 中文优先 / zh / en 等），离线预览页提供资源语言下拉切换；UI 检测面板提供资源语言选择。
  2. 批量 HAP 兼容性报告：`POST /api/ohos {action:"report", dir|paths, save}` 静态扫描（最多 40 个，不执行 HAP），输出 Markdown/JSON，可保存到 `PLOXOS_OHOS_REPORT_DIR` 或 `~/Desktop/ploxOS-HAP-compat-report.{md,json}`（0644）；应用中心面板新增目录输入、生成并保存按钮与结果输出。
  3. 图标/媒体元数据完善：公开 `icon_entry`/`icon_size`/`media_icon_count`，测试官方图标 PNG 提取与列表 icon_url。
  4. 评估文档：`docs/ARKTS-RUNTIME-EVAL-v4.67.md`，诚实记录原生 ArkTS/ArkUI 与 ARM64 原生库运行时未接入，QEMU OpenHarmony VM 作为备选。
  5. 全量版本号 v4.67/Mira、phase2.5 与单测、rootfs 同步、zstd-12 squashfs、xorriso ISO（BIOS+UEFI）、QEMU/OVMF 真机验证、打包/双备份/GitHub Release/官网同步。
- 计划：先完成后端+前端+单测，再同步 rootfs/构建 ISO 并跑真机 `verify_v467.py`，通过后回填文档与构建产物哈希并发布。
- 风险：QEMU/OVMF TCG 验证较慢（约 13 分钟），若失败记录真实证据不虚称；批量报告只读、语言切换为只读解析，可回滚到 v4.66。

## 检查点 1：源码与单测（2027-01-03 00:59）

- `plox_ohos.py`：已完成多语言 `_parse_index_buffer_all`/`_read_index_resources_all`、`_localize_meta`、`inspect_hap(path, locale)`、`handle_action` inspect locale/lang、`batch_report` 与 report 动作、预览页语言下拉与本地切换脚本、状态 `version=4.67,codename=Mira,phase=phase2.5,runtime.multilocale=true,batch_report=true,report_dir`、`_ICON_PUBLIC` 增加 locale/available_locales/strings_by_locale/icon_entry/icon_size/media_icon_count。
- `server.py`：`/api/ai/capabilities.ohos_compat` 升级 4.67/phase2.5，新增 multilocale/batch_report=true，arkts_runtime/native_runtime 保持 false；端点 33 项。
- `shell/app.js`：鸿蒙面板新增资源语言下拉 `#ohosLocale`（change 重新 inspect）、批量报告目录 `#ohosReportDir`、`#btnOhosReport`「生成并保存报告」与 `#ohosReportOut` 输出；阶段文案升级 Phase 2.5。JS `node --check` 通过并重建 `.gz`。
- 新增 `tests/test_v467_ohos_phase25.py`（6 项）并更新旧版本断言为 4.67/Mira/phase2.5。
- 单测：全量 `190→191`（新增 6 项）正在复跑；官方 fixture 定向 `tests.test_v467_ohos_phase25` 6/6 OK。
- 文档：已写 `docs/ARKTS-RUNTIME-EVAL-v4.67.md`。
- 下一步最小动作：全量单测→同步 rootfs→构建 squashfs/ISO→复制 `verify_v467.py`/`qemu_v467_start.sh` 并真机验证。

## 检查点 2 — 2027-01-03 02:19（真机验证第 3 轮中断，尚未发布）
- 修复 `verify_v467.py` 的 `OH_BATCH_DIR` 定义顺序（将 UI 批量报告段移到官方 HAP 段之后）；同时修正验证脚本自身两处误判：批量报告 JSON probe 的 ArkTS 计数应为 `5 5 0 3 1 1`（官方 Clock/Calc + 合成 ArkTS 包共 3 个），以及回切 `default` 时整卡 OCR 把行内「时钟」误读为 `bbr`，改用 4× 放大 Ability 行裁剪 OCR；官方 Clock 多语言请求用 `zh` 配置（`zh-CN` 无 MainAbility_label）。
- 第 2 轮全量验证（`/tmp/v467-verify-trial2.log`）：123 passed / 2 failed，均为验证脚本期望/OCR 问题（`ohos_batch_report_api_save`、`ohos_official_clock_ui_locale_switch_back_default`），产品功能正常。
- 第 3 轮修正脚本后（`/tmp/v467-verify-final.log`）：进行到 88 项时出现新的偶发失败 `direct_rule_task_regression`（规则任务「在文本编辑器里写一段自我介绍」17.0s 后 status=error，前两轮同一检查均通过，疑为 TCG 负载下 open_app/确认超时抖动），随后验证进程被人工终止，**未取得全绿结果，未打包/备份/发布**。
- 下轮最小动作：查看 `/tmp/v467-verify-final.log` 第 80–110 行确认任务 error 原因与前端确认时间；若为超时抖动，评估放宽规则任务前端确认超时或重跑全新实例；在取得 125/125 全绿后再归档日志/截图并继续 REPORT/README/SITE/site/packaging/backup/GitHub Release。

## 本轮开始：2027-01-03 02:30（Asia/Shanghai）—— 真机复验与发布收尾
- 假设：上一轮 124 项产品检查真实通过，唯一失败 `ohos_batch_report_api_save` 为验证脚本 summary 仍期望 arkts==2（实际 3 个 ArkTS 包，产品正确）；`/tmp` 被清理后已重装 QEMU/OVMF（apt 镜像 mirrors.ivolces.com）。
- 假设2：上一轮第 3 轮 `direct_rule_task_regression` 偶发失败本轮未复现（第 4 轮已 PASS，耗时正常）；已在 verify 增加失败时输出 `DIRECT_FAIL_DETAIL` 与 `/tmp/plox_flow_last.json` 以便定位。
- 目标：完成 v4.67 真机 125/125 全绿 → 归档日志/截图/报告 → 回填 REPORT/README/SITE/site/update.json → zip 分卷与 SHA256 → 双备份 + LATEST → Git main/tag/gh-pages + Release v4.67 → 交付。
- 计划：等待全新 QEMU/OVMF 第 5 轮验证；期间准备官网与报告回填脚本；验证通过后执行打包与发布。
- 风险：TCG 下规则任务偶发延迟；若本轮再次失败则按日志定位修复，不虚称通过。

## 检查点 3（最终完成）— 2027-01-03 03:20
- 全新 QEMU/OVMF 第 5 轮（修正 `verify_v467.py` 中 `summary.arkts == 2` → `3` 后）结果：`CHECK_SUMMARY: 125 passed, 0 failed`、`DONE_VERIFY_V467`、退出码 0。全程无失败；`direct_rule_task_regression` 通过（14.3s，done），UI 计划确认 done 12.9s，`/home/user/Desktop/自我介绍.txt` 496 B 含「自我介绍」。前 4 轮脚本/偶发失败已记录于 REPORT-v4.67.
- 归档：`docs/verify-v4.67.log`、`docs/verify-v4.67-report.json`、`docs/verify-v4.67-unittest.log`；`screenshots/v4.67/` 42 张 1920×1080 PNG（docs 副本 42 张）；官网新增 3 张 webp。
- 单测：全量 191 tests OK（2 skipped，11.195s）；官方 HAP 定向 11/11 OK。
- 打包：zip 2,545,658,867 B SHA256 93b04407…；.001 1,468,006,400 B d0e81b2f…；.002 1,077,652,467 B e9a0f1ec…；拼接 SHA256 与 zip 一致；`ploxOS-v4.67-SHA256.txt` SHA256 53730d4a…；ISO f1d4e26c…；squashfs 8236f907…；unzip -t OK；`sha256sum -c` 5/5 OK；update.json 仓库与磁盘 rootfs 回填 zip_bytes=2545658867。
- 官网：`site/index.html`、`SITE.md`、`site/SITE.md`、`_redirects`、`sitemap.xml` 更新 v4.67；`ploxOS-v4.67-site.zip` 4,237,728 B SHA256 c7241e8b…；Cloudflare Pages 需用户 Dashboard 手动上传（无 API 凭据），GitHub Pages 随 gh-pages 同步。
- Git/Release：main `25c7364`、tag `v4.67`（object ce6f6433…，指向 25c7364）、gh-pages `59d0157` 已推送并 ls-remote 复核；GitHub Release id 507979260 正式发布（首次脚本在 .001 报 HTTP 503 但草稿资产实际全部 uploaded，PATCH draft=false 后核对 3 个资产 size/digest 全部一致）。
- 状态：v4.67 已完成验证、发布、官网与双备份；下一版本 v4.68（Nyx）规划已写入 ROADMAP-v5.md。
