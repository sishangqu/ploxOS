# ploxOS v4.65（Kestrel）自动推进进度

版本目标：鸿蒙 / OpenHarmony HAP 兼容层 Phase 1（安全解析与安装 `.hap`、Ability/权限/图标/桌面入口、WebAbility 兼容运行、ArkTS/native 诚实兼容性说明、应用中心「鸿蒙兼容层」面板）。
本轮启动：2027-01-02（+08）。上一版本：v4.64（Juno）已验收并发布（Release latest，main `306944d`）。用户新增需求：「可以添加一个鸿蒙兼容层吗」，按最新要求优先并入 v4.65，原 AI 对话中心增强顺延至 v4.66。

## 检查清单

- [x] 后端 `plox_ohos.py`：Stage `module.json` / FA `config.json` 解析、字符串与图标资源解析、ZIP 安全校验（路径穿越/符号链接/重复/加密/超限）、元数据净化与 `inspect_hap`
- [x] 安装/覆盖/卸载：原子目录替换、`meta.json` 0600、`preview.html`、`runtime.mode|entry`、`ohos-<bundle>.desktop`（`X-PloxOS-Ohos=true`）、图标读取
- [x] WebAbility 启动与诚实预览：`launch_app` 调用 `plox-browser` 打开本地文件夹页/兼容性说明页，`nova-compat ohos <bundle>` 桌面入口
- [x] `/api/ohos` GET/POST（inspect/install/launch/uninstall）与 `/api/ohos/icon`；`ai_capabilities` endpoints 32 → 33、`ohos_compat` 能力声明
- [x] 前端应用中心「鸿蒙兼容层」卡片与面板：状态摘要、HAP 路径输入、检测/安装、解析结果卡、已安装列表（图标/徽标/启动/卸载）、启动反馈
- [x] 版本号 4.65 / Kestrel：server/plox_extras/plox_guard/shell js|css|html、根目录与 desktop-v2 `update.json`、`.gz` 成对更新；rootfs `/etc/os-release`、`/etc/issue`、update.json 副本（待同步）
- [x] 新增 `tests/test_v465_ohos_compat.py`（6 项）；既有测试版本断言更新 4.65 / Kestrel / 33 endpoints
- [x] 全量单测 179 tests OK（`/tmp/v465-unittest-pre.log`、`/tmp/v465-unittest-pre2.log`）
- [x] 同步 rootfs（plox_ohos.py、server.py、plox_extras.py、plox_guard.py、nova-compat、shell/*.js|css|html 与 .gz、update.json）
- [x] 重建 zstd-12 squashfs / ISO，BIOS+UEFI 入口校验（squashfs 2,449,543,168 B SHA256 `085fe877…`；候选 ISO 2,558,576,640 B SHA256 `08d9dc9f…`）
- [ ] QEMU/OVMF `verify_v465.py` 真机验证与真实截图（鸿蒙面板、WebAbility 真实窗口、ArkTS 预览、卸载、v4.59–v4.64 回归）
- [ ] CHANGELOG / REPORT / SITE / 官网 v4.65 资产与页面更新
- [ ] zip 单文件 + .001/.002 分卷 + SHA256 清单
- [ ] 双备份（/home/user/Doubao/ploxOS-backup/v4.65 + /home/user/workplace_backup/ploxOS-v4.65-20270102）与 LATEST
- [ ] main/tag/gh-pages/Release v4.65 发布与资产核查
- [ ] present_files 交付 ISO / REPORT / site.zip


### 验证轮次记录

- 第 1 轮（2027-01-02 19:48–20:11）：验证推进到 v4.65 区块前出现 2 个脚本超时误判（`rename-apply-init` 10 s 内未等到对话框按钮、切工作区重开后 `sess-open` 面板未刷新），以及 v4.65 应用中心卡片 `ohos-app-card` 25 s 超时（截图证明卡片已渲染且后续 targets 从 53 增至 88）。均为 TCG 长时运行后 UI 语义映射/渲染延迟导致的脚本等待不足，非产品功能错误：`batch_rename_replace_preview`/`number`/`affix`/`conflict` 等后续检查仍通过；`ai_sessions_persist_reopen` 时服务器 `session_total=1 active=s-f83d8a626a` 正常；截图 `27-ohos-app-center-card-v4.65.ppm` 显示「鸿蒙兼容层」卡片完整可见。
- 脚本加固：`rename-apply-init` 超时 10→35 s；切工作区重开 AI 窗口先等「操作模式」就绪并最多重试 3 次打开对话面板；`ohos-app-card` 25→65 s、鸿蒙面板控件/HAP 启动/卸载按钮 15–18→35–45 s。
- 第 2 轮（2027-01-02 20:23 起）：全新 QEMU/OVMF + 重建 ext4 DATA 盘，重跑 `verify_v465.py`，日志 `/tmp/v465-verify2.log`，输出 `/tmp/v465-verify/`；第 1 轮日志/截图保留在 `/tmp/v465-verify-run1/` 与 `/tmp/v465-verify.log`。

## 检查点/下一步

- 当前检查点（2027-01-02 19:48）：源码、单测（179 tests OK）、rootfs 同步、zstd-12 squashfs 与候选 ISO 构建/BIOS+UEFI 入口校验均已完成；第 2 轮 `verify_v465.py` 正在全新 QEMU/OVMF 真机镜像上运行（含 v4.59–v4.64 回归 + 鸿蒙兼容层 UI/API/WebAbility/ArkTS 预览/卸载检查）。
- 验证重点：应用中心可见「鸿蒙兼容层」；检测/安装 Web HAP 后 `meta.json`、`.desktop` 与 HAP 内 `files/resources/rawfile/index.html` 落盘；启动打开真实浏览器窗口显示 WebAbility 页面；ArkTS HAP 启动打开含「兼容性提示」的离线说明页；卸载后 `app_count=0`；v4.64 多会话与 v4.59–v4.63 回归全部通过。
- 风险：不虚称已支持原生 ArkTS/ArkUI 运行；HAP 仅作为不可信压缩包处理；若真机失败保留 v4.64 并记录证据。

### 本轮结束检查点（2027-01-02 20:34）

- 第 2 轮 `verify_v465.py` 仍在运行（PID 6696，QEMU PID 6688，日志 `/tmp/v465-verify2.log`，输出 `/tmp/v465-verify/`）；截至 20:34 已 **42 项 PASS / 0 FAIL**，刚通过批量重命名冲突阻止，后续 v4.61–v4.64 回归与 v4.65 鸿蒙兼容层检查尚未跑完，**不得视为已验收**。
- v4.65 源码、179 项单测、rootfs 同步、zstd-12 squashfs 与候选 ISO（2,558,576,640 B，SHA256 `08d9dc9f32870050a5d2c0e170a23e6073889afbc7f7f7c990e762322cd5e021`）均已就绪；文档占位符、官网资产/页面、zip/分卷/SHA256、双备份、Git commit/push、Release v4.65 与 present_files 全部未完成。
- 下一轮最小动作：读取 `/tmp/v465-verify2.log` 与 `/tmp/v465-verify/report.json`；若验证已通过则继续截图转换（`/tmp/prepare_artifacts_v465.py`）、更新文档（`/tmp/update_site_v465.py`、`/tmp/update_docs_v465.py` 需先写 `/tmp/v465-release-meta.json`）、打包/备份/发布；若未通过或未完成，先处理对应 check 并重跑，绝不能虚报通过。
- 若环境已重置导致进程丢失：按 `qemu_v465_start.sh` 重启全新 QEMU（重建 `/tmp/v465-data.img` ext4 卷标 DATA）并重跑已加固的 `verify_v465.py`（超时已放宽、AI 会话重开重试已加入）。

### 第 2 轮最终结果与根因修复（2027-01-02 20:43–20:51）

- 第 2 轮在 AI 阶段出现约 15 项失败：`OPEN_AI_ASK` 返回 `ok=true confirmed=true`，但 `/api/ai/context` 的 `ui.targets` 停在 32–48 项、缺少 AI 窗口控件；20:43 截图证明 AI 提问窗口实际可见但停在默认「对话模式」，因此未找到「操作模式」按钮。日志保存在 `/tmp/v465-verify2-fail.log`。
- 根因判断：`shell/ai_bridge.js` 的 `reportUI()` 用全局 `reporting` 锁串行化上报；一旦 `fetch('/api/ai/ui')` 未 settle 或 `collect()` 因某个 DOM 元素抛错，后续 1.8 s 定时器与 MutationObserver 全部被跳过，语义目标永久冻结在旧快照；`pollCmds()` 仍正常，所以 API 任务能执行但 UI 自动化看不到新控件。`collect()` 内 `attachDoc`/逐元素循环也缺少局部异常隔离。
- 源码修复：`shell/ai_bridge.js` 增加 5 s 上报看门狗（超时释放 `reporting`）、`report_seq` 与最近错误上报、`attachDoc` 与逐元素 `try/catch` 隔离；`plox_ai.py` 保存/返回 `report_seq/error/raw_count`；`server.py` `/api/ai/context` 暴露 `ui.report_seq/raw_count/error`；`verify_v465.py` 的 `WAIT_TARGET_MISS` 打印诊断字段、鸿蒙路径输入改为等待 `value` 刷新后再断言（第 3 轮暴露的 2 项仅是该验证读取时差，OCR/检测与安装均实际操作成功）。
- 用户最新需求「可以安装hap的，包括ARM64的」：`plox_ohos.py` 增加 `native_files/native_file_count`、任意 ABI 安装说明、`runtime.native_install=true`、`runtime.install_any_abi=true`，`preview.html` 显示原生库 ABI 与 `.so` 数量；`shell/app.js` 检测结果卡/已安装卡显示「原生库 ABI … 已安装未执行」；`tests/test_v465_ohos_compat.py` 增加纯 ARM64 与 ArkTS+ARM64 混合 HAP 测试（7 tests OK，全量 180 tests OK）。明确不宣称 Phase 1 能执行 ARM64 `.so`。
- `verify_v465.py` 新增 ARM64 真机检查：`com.example.kestrelarm64`（`libs/arm64-v8a/libkestrel.so`、`librender.so`、`libs/armeabi-v7a/libkestrel.so`）inspect、安装（`meta.json` 0600、3 个 `.so` SHA256 落盘一致、桌面入口）、状态/预览、卸载。
- 重建：rootfs 同步（含 `.gz` 成对更新），180 tests OK；zstd-12 squashfs 2,449,543,168 B SHA256 `71d80db303fbb2ff1ff3850ca04ab9b7b82a503b1c91392fc5d610c58a5a8cf0`；候选 ISO 2,558,576,640 B SHA256 `915b61406bdc12c0a93c3565316525d9c498d71e88fe8768a1667f0dcc6ccabc`，BIOS+UEFI 双入口校验通过。

### 第 3 轮真机验证（2027-01-02 20:54–21:18）

- 全新 QEMU/OVMF 启动新候选 ISO（PID 8517）+ 新建 ext4 DATA 盘；`verify_v465.py` 全流程跑完（`DONE_VERIFY_V465`），日志 `/tmp/v465-verify3.log`，输出 `/tmp/v465-verify/`、`report.json`。
- 结果：**106 PASS / 2 FAIL（共 108）**。两项失败均为验证脚本断言时差：`ohos_input_web_path`、`ohos_input_ark_path` 在 `set_val` 返回后立即读 `ui.targets` 缓存拿到旧值 `kestrel-web.hap`，而紧随其后的 OCR 检测与安装检查均正确识别 `kestrelweb`/`kestrelark`（证明输入框实际已更新）；`ai_bridge.js` 修复后 AI 阶段 25 项全数通过（`ai_ask_window_open` 操作模式、计划预览/取消/确认、`direct_rule_task_regression` done 33.6s、`自我介绍.txt` 496 B、多会话面板/切换/持久化）；ARM64 4 项检查全部 PASS（inspect/install/files/status/uninstall）。不得将本轮记为通过，需用修正后的脚本重跑。
- 修正：`verify_v465.py` 两项路径输入检查改为 `wait_target` 等文本框 `value` 等于目标路径（12 s）后再断言，其余流程不变。

### 第 4 轮最小动作（待执行）

- 用最终候选 ISO（SHA256 `915b6140…`）重新启动全新 QEMU/OVMF + 新 DATA 盘，重跑修正后的 `verify_v465.py`；目标 108/108 PASS。
- 通过后立即：运行 `/tmp/prepare_artifacts_v465.py` 生成 PNG/WebP 与 5 张官网截图；写 `/tmp/v465-release-meta.json`（从实际产物计算）；运行 `/tmp/update_docs_v465.py`、`/tmp/update_site_v465.py`；回填 `REPORT-v4.65.md`、`CHANGELOG-v4.65.md` 占位符与四处 `update.json` 的 `zip_bytes`；按 v4.64 惯例打 zip/分卷/SHA256、双备份+LATEST、Git main/tag/gh-pages 推送、`ploxos-github-release v4.65`、`present_files` 交付 ISO/REPORT/site.zip。

### 第 4 轮真机验证通过（2027-01-02 22:13，最终 ISO）

- 最终候选 ISO（SHA256 `915b61406bdc12c0a93c3565316525d9c498d71e88fe8768a1667f0dcc6ccabc`，2,558,576,640 B；squashfs 2,449,543,168 B SHA256 `71d80db303fbb2ff1ff3850ca04ab9b7b82a503b1c91392fc5d610c58a5a8cf0`）全新 QEMU/OVMF + 新 DATA 盘重跑修正后的 `verify_v465.py`：**108/108 PASS，0 FAIL**（`CHECK_SUMMARY: 108 passed, 0 failed`，`DONE_VERIFY_V465`），日志 `/tmp/v465-verify5.log`（副本 `/tmp/v465-verify-final.log`），输出 `/tmp/v465-verify/`（副本 `/tmp/v465-verify-final/`，36 张 1920×1080 PPM + report.json）。
- 修复的验证稳定性：`open_ai_ask()` 对取消后短暂繁忙的确认超时重试至多 3 次（12s/次）；ArkTS 预览改为 `oh_wait_ocr(..., "兼容性提示", timeout=45)` 轮询真实截图，不再单次 OCR 误判；`set_val` 后等待文本框 `value` 刷新。
- 关键结果：AI 阶段全通过（`ai_ask_window_open`、计划预览/取消/确认、`direct_rule_task_regression` done、496 B 自我介绍、多会话 11 条/置顶/重命名/搜索/切换/删除/重开）；鸿蒙 27 项全通过（应用中心卡片与面板、WebAbility 检测/安装/真实浏览器窗口、ArkTS 检测/离线预览、ARM64 HAP inspect/install（3 个 .so SHA256 与 meta 0600）/launch preview/uninstall、Web 卸载清理、最终 `app_count=0`）。
- 已生成产物（验证通过后）：
  - PNG 36 张：`ploxOS/screenshots/v4.65/` 与 `ploxOS/docs/`；官网 WebP 5 张：`ploxOS/site/assets/v465-{webability-running,inspect-web,two-apps,arkts-inspect,arkts-preview}.webp`。
  - 备份目录 `/home/user/Doubao/ploxOS-backup/v4.65/`：ISO（2,558,576,640 B）、`filesystem-v4.65.squashfs`（2,449,543,168 B）、`ploxOS-v4.65-amd64.zip`（2,545,653,597 B，SHA256 `c80b9172e4751f04643ff7fd041ae7493f79c70cd3be33d57b2a5c2f1f036715`，zip -T OK）、`.zip.001`（1,468,006,400 B，SHA256 `9321cfa112d6936495206a41c9c1be741fed6cfad44d7d89416c1d608a67ef67`）、`.zip.002`（1,077,647,197 B，SHA256 `d34732b53d7e691d2fc8f158afca33630d8ff473121709420eb6ab9d32966140`）；两卷拼接 SHA256 与完整 zip 一致（`cat .001 .002 | sha256sum` = c80b9172…）。`/home/user/workplace_backup/ploxOS-v4.65-20270102/` 目录已建但尚未同步。
- **历史检查点（已由下文「发布完成」取代，非当前状态）**：写 `/tmp/v465-release-meta.json` 并运行 `/tmp/update_docs_v465.py`、`/tmp/update_site_v465.py`；回填 `REPORT-v4.65.md`/`CHANGELOG-v4.65.md` 占位符与四处 `update.json` `zip_bytes`；更新 ROADMAP v4.65 状态；生成 `ploxOS-v4.65-SHA256.txt`/`-zip-SHA256.txt`/`docs.zip`/`src.zip`/`site.zip`/`LATEST` 并同步 workplace 备份；Git main/tag v4.65/gh-pages 推送；`/home/user/.local/bin/ploxos-github-release v4.65` 并核对资产 digest；最后 `present_files` 交付 ISO/REPORT/site.zip。本轮因墙钟预算耗尽在打包后暂停，下一轮从该检查点继续。


### 发布完成（2027-01-02 22:31，v4.65 正式发布）

- 全量单测回填 `zip_bytes=2545653597` 后 180 tests OK；最终 ISO 真机 108/108 通过；REPORT/CHANGELOG/README/SITE/官网/update.json（四处，含 notes 增加 ARM64 安装说明与 zip_bytes 回填）已定稿，无占位符。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.65 （id 507703670，published 2027-01-02T14:31:03Z，标题 ploxOS v4.65 — Kestrel），资产 `.zip.001`（1,468,006,400 B，digest 9321cfa1…）、`.zip.002`（1,077,647,197 B，digest d34732b5…）、`ploxOS-v4.65-SHA256.txt`（456 B，digest b51cb8d8…），与本地一致。
- Git：main `485beb7` + 本次 docs 收尾提交，annotated tag `v4.65`（tag object 436966d6…），gh-pages `989d8c5`；均已推送。
- 产物：`/home/user/Doubao/ploxOS-backup/v4.65/`（ISO、squashfs、zip、.001/.002、site.zip 3,725,630 B SHA256 881639d2…、src.zip 5,204,198 B SHA256 1cef0aef…、docs.zip、docs/、screenshots/、SHA256 清单、LATEST）与 `/home/user/workplace_backup/ploxOS-v4.65-20270102/` 同步，LATEST 已写入；旧 v4.64 备份保留不动。

### 官方 OpenHarmony HAP 真机实测（2027-01-02 22:40）

- 从 OpenHarmony 官方 `openharmony/applications_hap` 获取 `Clock_Demo.hap`（SHA256 c445e1a5…）与 `Calc_Demo.hap`（SHA256 1bd47d99…），经串口注入 v4.65 最终 ISO 的 QEMU/OVMF guest `/home/nova/下载/`，guest SHA256 与本地一致。
- 真机 `/api/ohos`：inspect 两包均 ok，识别 Stage `module.json`、bundle、`runtime=arkts`、`supported=false`、`has_arkts=true`、`MainAbility`、Calc 2 项权限；官方图标 `resources/base/media/app_icon.png` 提取成功；install 均成功（meta.json 0600、runtime_mode=preview、desktop 入口，app_count=2）；launch Clock 返回 `mode=preview, supported=false`，真实 `plox_browser.py` 打开离线 `preview.html`；应用中心「鸿蒙兼容层」刷新后真机截图显示「已安装 HAP 2 个」；卸载两包后 app_count=0。
- 结论：HAP 包管理/元数据/图标/安全安装/诚实预览链路对官方 HAP **可行**；**完整运行官方 ArkTS/ArkUI 应用尚不可行**（需 ArkTS 字节码运行时 + ArkUI + Ability/系统 API 桥接）。实测发现二进制 `resources.index` 的 `$string:app_name` 未解码导致名称回退 `entry`、权限 reason 为空，列为 v4.66 优先改进。
- 证据：`docs/OFFICIAL-HAP-TEST-v4.65.md`、`docs/37-official-hap-appcenter-v4.65.png`、`docs/38-official-hap-clock-preview-v4.65.png`；LATEST 与双备份已同步更新（docs.zip 重建）。
