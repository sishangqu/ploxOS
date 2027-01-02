# ploxOS v4.65 (Kestrel) 验证与发布报告

日期：2027-01-02（Asia/Shanghai）
版本：**v4.65 · Kestrel**
主题：鸿蒙 / OpenHarmony HAP 兼容层 Phase 1（安全 HAP 管理、WebAbility 兼容运行与诚实的 ArkTS/原生兼容性说明）

## 概述

v4.65 响应「可以添加一个鸿蒙兼容层吗」新增鸿蒙 HAP 兼容层 Phase 1：`desktop-v2/plox_ohos.py` 按「不可信压缩包」模型安全解析 HarmonyOS/OpenHarmony `.hap`（Stage `module.json` / FA `config.json`，bundleName、版本、API、Ability、权限、图标、签名标记、ArkTS 字节码与原生库 ABI），支持检测、原子安装/覆盖/卸载、桌面入口与图标接口；`GET/POST /api/ohos` 与 `/api/ohos/icon` 接入服务端，`/api/ai/capabilities` 端点由 32 增至 **33 项**。带 `resources/rawfile` 页面资源的 WebAbility 包通过内置浏览器 `plox-browser` 真实运行本地 HAP 页面；支持安装含 ARM64（`arm64-v8a`）等任意 ABI 原生库的 HAP：解析 `libs/<abi>/*.so` 列表与数量并随包安装保留，检测结果卡与已安装卡标注「原生库 ABI … 已安装未执行」；含 `ets/modules.abc` 的 ArkTS/ArkUI 包与原生库包被**明确标记为原生运行时尚未接入**，启动时打开离线 `preview.html` 兼容性说明页（「兼容性提示」+ 包信息/Ability/权限/原生库 ABI），不伪装运行。应用中心新增「鸿蒙兼容层」卡片与完整面板。最终 ISO 经 QEMU/OVMF 真机验证 **`108`/`108`** 项检查通过（`VERIFY_EXIT=0`）。

## 核心改动

- **后端（`desktop-v2/plox_ohos.py`，新增）**：
  - 安全解析：支持 Stage 根目录 `module.json`（并兼容单层嵌套目录）与 FA `config.json` 回退；解析 `bundleName / app_name（$string: 资源解析）/ vendor / versionName / versionCode / minAPIVersion / targetAPIVersion / module_type / device_types / mainElement / abilities（name/label/type/srcEntry/skills）/ requestPermissions（含 reason）/ $media: 图标 / signed / has_arkts / native_libs / native_files（全部 `libs/<abi>/*.so` 列表，最多 24 条）/ native_file_count`；`inspect_hap` 只在内存读取，零落盘零安装。
  - 安全限制：`MAX_HAP_BYTES=512 MB`、`MAX_UNCOMPRESSED_BYTES=1 GB`、`MAX_ENTRIES=20000`、`MAX_MANIFEST_BYTES=2 MB`、`MAX_ICON_BYTES=2 MB`；`_zip_safety` 拒绝 ZIP 路径穿越、绝对路径、反斜杠、空名、重复条目、符号链接、特殊文件、加密条目与非法/越界 `bundleName`（白名单 `^[A-Za-z0-9][A-Za-z0-9._-]{1,126}$` 且禁止 `.`/`..`）。
  - 运行时分类：`web_ability`（存在 `resources/rawfile/**/*.html` 且无 ArkTS 字节码，或 Ability `type=web`；`supported=true`）、`arkts`（存在 `ets/modules.abc`，`supported=false`，原因明确说明 Phase 1 未接入 ArkTS/ArkUI 运行时）、`native`（存在 `libs/<abi>/`，`supported=false`；支持含 `arm64-v8a` 等任意 ABI 的 HAP 安全安装并保留原始 `.so`，`runtime_reason` 明确列出 ABI 与 `.so` 数量，`ohos_status().runtime` 增加 `native_install=True` / `install_any_abi=True`）、`metadata_only`；`preview.html` 由 `make_preview_html` 生成，展示「兼容性提示」、包信息、Ability 列表与权限声明、原生库 ABI 与 `.so` 数量，不执行 ArkTS 字节码或原生库。
  - 安装/覆盖/卸载：`install_hap` 原子写入 `/opt/nova-apps/ohos/apps/<bundle>/`（`PLOXOS_OHOS_ROOT` / `PLOXOS_APP_ROOT` 可覆盖测试）：完整解包 `files/`、`meta.json`（0600，原子写入）、`preview.html`、`icon.<ext>`、`runtime.mode`（web/preview）、`runtime.entry`、`ohos-<bundle>.desktop`（`Exec=/usr/bin/nova-compat ohos <bundle>`、`X-PloxOS-Ohos=true`）；先写同目录临时目录再原子替换，覆盖失败保留旧目录；`uninstall_app` 清理目录与桌面入口。
  - 启动：`launch_app` 对 WebAbility 返回 `mode=web_ability` 并拉起 `PLOXOS_BROWSER_BIN` / `plox-browser` 打开本地 HTML；对 ArkTS/native 返回 `mode=preview` 打开 `preview.html`；`dry_run` 仅返回计划不拉起进程；`icon_payload` 提供图标字节与 MIME；`ohos_status` 返回版本、阶段、运行时能力矩阵、应用列表、限额与说明。
  - 动作路由：`GET /api/ohos`、`POST /api/ohos`（`inspect / install / uninstall / launch / status`）、`GET /api/ohos/icon?bundle=`。
- **服务端（`desktop-v2/server.py`）**：
  - 导入 `plox_ohos`，注册 GET/POST `/api/ohos` 与 `/api/ohos/icon`；`ai_capabilities` 新增 `ohos_compat`（`version=4.65, phase=phase1, endpoint=/api/ohos, hap_manage=true, manifest_parse=true, web_ability=true, arkts_runtime=false, native_runtime=false`），`endpoints` 32 → **33**（加入 `/api/ohos`）。
  - `parse_desktop` 支持 `X-PloxOS-Ohos=true` 或路径含 `/ohos/apps/` 判定 `ohos=true`；`/api/apps` 扫描返回鸿蒙应用供应用中心/桌面登记；版本串 4.64/Juno → 4.65/Kestrel。
- **前端（`desktop-v2/shell/app.js`、`style.css`、`index.html`）**：
  - 应用中心新增「鸿蒙兼容层」卡片 `#cardOhosCompat`（data-name `鸿蒙兼容层`），点击 `openOhosCompat()` 打开面板；`extAppMeta / loadExternal` 识别 ohos 并显示来源标签「鸿蒙」。
  - 面板：标题「鸿蒙兼容层」，状态摘要 `#ohosPhase`（Phase 1 · HAP 包管理与 WebAbility 容器）、`#ohosWebState`（已就绪）、`#ohosArkState`（尚未接入（后续版本扩展））、`#ohosCount`；输入 `#ohosPath`（aria-label `HAP 文件路径`）、按钮 `#btnOhosInspect`（`检测 HAP`）、`#btnOhosInstall`（`安装 HAP`）、`#ohosRefresh`；检测输出 `#ohosInspectOut` 显示应用名/Bundle/版本/Stage-FA 清单与 API/入口 Ability/Ability 列表/权限/兼容徽标（`WebAbility · 可兼容运行`、`ArkTS / ArkUI · 待接入原生运行时`、`原生库 · 待接入转译运行时`、`仅元数据 / 兼容性预览`）与原因；已安装列表 `#ohosAppList` 中 `.ohos-card[data-bundle]` 提供 `.ohos-run`（aria-label `启动鸿蒙应用：<name>`）与 `.ohos-del`（aria-label `卸载鸿蒙应用：<name>`）；`#ohosLaunchOut` 反馈启动/兼容性说明；安装/卸载后刷新列表并同步 `loadExternal(true)` 与桌面图标。
  - `style.css` 追加 v4.65 `.ohos-*` 样式；版本串统一 4.65 / Kestrel；JS/CSS/HTML 与 `.gz` 全部以 `gzip -9 -n` 成对更新。
- **桌面启动入口（`desktop-v2/nova-compat`）**：升至 v4.65，`status` 增加鸿蒙 HAP 兼容层摘要（已安装数量、Phase 1、ArkTS 原生运行时待接入）；新增 `ohos <bundle>` 分支：按 `PLOXOS_OHOS_ROOT` / `/opt/nova-apps/ohos` / `$HOME/.nova-apps/ohos` 查找 `runtime.mode` / `runtime.entry`，生成 `file://` URL 后 `exec /usr/bin/plox-browser "$url"`，缺少浏览器时给出明确错误。
- **更新清单**：根与 `desktop-v2/update.json` 改为 version 4.65 / Kestrel / date 2027-01-02，URL 与 downloads 指向 v4.65，notes 说明鸿蒙兼容层 Phase 1 与诚实限制并保留既有功能关键词；打包后回填 `zip_bytes`。
- **测试**：新增 `tests/test_v465_ohos_compat.py` 7 项（Stage Web 检测零落盘与资源解析、安装/列表/桌面入口/图标/卸载、ArkTS/native 诚实预览与 `preview.html`、FA `config.json` 回退、恶意包拒绝、API/caps/UI/版本断言，以及纯 ARM64 与 ArkTS+ARM64 混合 HAP 检测/安装/落盘/预览/卸载）；既有测试断言更新到 4.65 / Kestrel / 33 endpoints；全量 **180 tests OK**。

## 测试结果

- **全量单元测试**：`cd ploxOS && python3 -m unittest discover -s tests -p "test_*.py"` → **180 tests OK**（最终回填 `zip_bytes` 后再次全量运行，见发布记录）。
- **新增覆盖**：安全 ZIP 校验（Zip Slip/符号链接/加密/超限/非法 bundleName）、Stage/FA 清单与 `$string:`/`$media:` 资源、WebAbility 启动信息、ArkTS/native 预览诚实性、桌面入口与 `/api/apps` 的 `ohos` 标记、能力端点 33 项与 UI ARIA/版本断言。

## rootfs 同步与构建校验

- **同步校验**：`plox_ohos.py, server.py, plox_extras.py, plox_guard.py, nova-compat, update.json` 同步到 `NovaOS/v2-root/usr/lib/novaos/`，`shell/{app.js,app.js.gz,ai_adapters.js,ai_adapters.js.gz,style.css,style.css.gz,index.html,index.html.gz,wm.js,wm.js.gz}` 同步到 `usr/lib/novaos/shell/`，`usr/bin/nova-compat`、`etc/ploxos/update.json` 同步；`chown root:root`、清理 `__pycache__`；`/etc/os-release` 为 `ploxOS v4.65 (Kestrel), based on Debian GNU/Linux 12`（`NOVAOS_VERSION="4.65"`, `NOVAOS_CODENAME="Kestrel"`），`/etc/issue` 为 `ploxOS v4.65 (Kestrel) — x86_64`。
- **squashfs**：`cd NovaOS && sudo -n ./tools/mksquashfs v2-root /tmp/filesystem-v4.65.squashfs -comp zstd -Xcompression-level 12 -b 1M -noappend -no-xattrs -mem 512M -processors 2` → **2,449,543,168 字节**，SHA256 `71d80db303fbb2ff1ff3850ca04ab9b7b82a503b1c91392fc5d610c58a5a8cf0`（与 `NovaOS/v2-iso/live/filesystem.squashfs` 一致）。
- **ISO**：`./tools/xorriso -as mkisofs -o v2/ploxOS-v4.65-amd64.iso -V NOVAOS_V4 -J -joliet-long -l -r -b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -isohybrid-gpt-basdat v2-iso` → **2,558,576,640 字节**，SHA256 `915b61406bdc12c0a93c3565316525d9c498d71e88fe8768a1667f0dcc6ccabc`；`xorriso -indev ... -report_el_torito plain` 确认卷标 `NOVAOS_V4`、El Torito boot img 1 BIOS、boot img 2 UEFI 双入口。

## QEMU/OVMF 真机验证

- **环境**：QEMU 6.2.0 + OVMF 4M（`/usr/share/OVMF/OVMF_CODE_4M.fd` / `OVMF_VARS_4M.fd`），q35、TCG 2 核、2 GB 内存、1920×1080、`virtio-vga` + `usb-tablet`、VNC :5、串口 `/tmp/plox-v457-serial.sock`、QMP `/tmp/plox-v457-qmp.sock`；数据盘 `/tmp/v465-data.img`（128 MB ext4 卷标 DATA，每轮重建）；启动脚本 `ploxOS-hosttest/qemu_v465_start.sh`，验证脚本 `ploxOS-hosttest/verify_v465.py`，最终日志 `/tmp/v465-verify-final.log`，输出 `/tmp/v465-verify-final/{report.json,36 张 1920×1080 PPM}`；最终 ISO SHA256 `915b6140…`。
- **最终结果（108/108 PASS，0 FAIL，`CHECK_SUMMARY: 108 passed, 0 failed`，`DONE_VERIFY_V465`）**：
  - **版本与能力**：`/api/ai/capabilities` 返回 `version=4.65`、`endpoints=33`，含 `ohos_compat`（`phase=phase1, hap_manage=true, manifest_parse=true, web_ability=true, arkts_runtime=false, native_runtime=false`）；`/etc/issue` 为 `ploxOS v4.65 (Kestrel) — x86_64`；`GET /api/ohos` 初始 `app_count=0`，`runtime={web_ability:true, preview:true, arkts:false, native:false, native_install:true, install_any_abi:true}`；`nova-compat status` 输出「鸿蒙 HAP 兼容层：Phase 1」。
  - **v4.59–v4.64 回归**：存储卡片多卷轮播、文件管理器此电脑 2 磁盘/逐层深目录/多标签/批量重命名（查找替换、连续编号、前后缀保留扩展名、冲突阻止、覆盖）/F2/Enter/Backspace/Ctrl+C/V/Ctrl+X/V/QMP 拖拽；计划 API 零副作用、`先预览计划` 开关、计划卡片取消（`cancelled` 零落盘）、确认后 `done/source=plan` 生成 496 字节 `自我介绍.txt`；直接规则任务 `done/source=ai_chat`（33.6 s）；AI 多会话面板、新建/置顶/重命名/搜索/切换加载 11 条/删除非活动/删除活动回退/跨工作区重开恢复（`sessions_final={total:1, active_id:s-04156fa15a, matched:1}`）全部通过。修复 `ai_bridge.js` 上报看门狗后 AI 阶段 25 项全数通过。
  - **鸿蒙兼容层（真机 27 项）**：应用中心「鸿蒙兼容层」卡片与面板控件；HAP 路径输入（Web/ArkTS）、检测 WebAbility HAP 零副作用且 OCR 识别 `kestrelweb`/WebAbility；UI 安装后 `meta.json` 0600、`runtime.mode=web`、`runtime.entry=resources/rawfile/index.html`、`.desktop` 入口、图标接口 `200 image/png 68 B`、`/api/apps` 来源标记 `ohos=true`；启动后真实 `plox_browser.py` 窗口加载 `file:///opt/nova-apps/ohos/apps/com.example.kestrelweb/files/resources/rawfile/index.html`；ArkTS HAP 检测/安装/离线 `preview.html`（OCR 识别「兼容性提示」与 Ability/权限说明）且 URL 无 rawfile 回退；ARM64 HAP `com.example.kestrelarm64`（`libs/arm64-v8a/libkestrel.so`、`librender.so`、`libs/armeabi-v7a/libkestrel.so`）inspect 返回 `runtime=native, supported=false, native_libs=[arm64-v8a, armeabi-v7a], native_file_count=3`；安装后 3 个 `.so` SHA256 与输入一致、`meta.json` 0600（1978 B）、桌面入口 `Exec=/usr/bin/nova-compat ohos com.example.kestrelarm64`；status/preview 显示「原生库 ABI …（3 个 .so）」并标记兼容性提示；UI 卸载 ArkTS、API 卸载 ARM64、UI 卸载 Web 后目录均消失，`/api/apps` 无残留，最终 `app_count=0`、`runtime.arkts=false`。
- **真机截图**：`ploxOS/screenshots/v4.65/` 共 **36 张** 1920×1080 PNG（`ploxOS/docs/` 同步副本）：01–15 为 v4.59–v4.62 回归，16–21 为 v4.63 AI 计划/取消/完成，22–26 为 v4.64 多会话，27–36 为 v4.65 鸿蒙兼容层（27 应用中心卡片、28 空面板、29 检测 Web HAP、30 已安装 Web、31 WebAbility 真实浏览器运行、32 检测 ArkTS、33 两应用列表、34 ArkTS 离线预览、35 卸载 ArkTS 后、36 卸载清空）。
- **官网资产**：`ploxOS/site/assets/` 新增 5 张 WebP：`v465-webability-running.webp`、`v465-inspect-web.webp`、`v465-two-apps.webp`、`v465-arkts-inspect.webp`、`v465-arkts-preview.webp`。
- **验证稳定性迭代**：第 1–2 轮暴露 TCG 长时运行下语义目标上报可能被挂起（`reporting` 锁）与 OCR/输入时差；已通过 `ai_bridge.js` 看门狗与异常隔离、`open_ai_ask` 重试、路径输入值等待、ArkTS 预览 OCR 轮询修正。第 3 轮 106/108（2 项验证读取时差）、第 4 轮 106/108（2 项验证等待不足）、第 5 轮最终 **108/108** 全通过。

## 官方 OpenHarmony HAP 补充实测（2027-01-02，发布后文档补测，不改变 ISO）

详见 `ploxOS/docs/OFFICIAL-HAP-TEST-v4.65.md`：

- 从 OpenHarmony 官方仓库 `openharmony/applications_hap` 获取 `Clock_Demo.hap`（152,216 B，SHA256 `c445e1a5…`）与 `Calc_Demo.hap`（292,281 B，SHA256 `1bd47d99…`），在最终 ISO 的 QEMU/OVMF guest 中注入并完成 `inspect`/`install`/`launch`/卸载全流程：均成功识别 Stage `module.json`、ArkTS（`ets/modules.abc`）、主 Ability 与权限，图标 `resources/base/media/app_icon.png` 正常提取，`meta.json` 0600、`runtime_mode=preview`、`app_count=2`。
- 应用中心「鸿蒙兼容层」真机截图显示已安装 2 个官方 HAP；启动 `Clock_Demo.hap` 真实打开离线 `preview.html` 兼容性说明页（`ploxOS 浏览器` 进程 URL 指向该文件），未冒充运行官方 ArkTS 时钟/计算器界面；卸载后 `app_count=0`。
- 结论：**HAP 包管理/元数据/图标/安装预览链路对官方 HAP 可行**；**完整运行官方 ArkTS/ArkUI 应用尚不可行**（Phase 1 不含 ArkTS 运行时）。实测暴露官方包使用编译后的二进制 `resources.index`，当前未解码 `$string:app_name`/权限 reason，应用名回退为 module 名 `entry`；列为 v4.66 官方 HAP 兼容改进项（补充截图 `37-official-hap-appcenter-v4.65.png`、`38-official-hap-clock-preview-v4.65.png`）。

## 发布记录

- **归档与哈希**：`ploxOS-v4.65-amd64.zip` **2,545,653,597 字节**（zip -1，`zip -T` OK），SHA256 `c80b9172e4751f04643ff7fd041ae7493f79c70cd3be33d57b2a5c2f1f036715`；分卷 `.zip.001` **1,468,006,400 字节** SHA256 `9321cfa112d6936495206a41c9c1be741fed6cfad44d7d89416c1d608a67ef67`、`.zip.002` **1,077,647,197 字节** SHA256 `d34732b53d7e691d2fc8f158afca33630d8ff473121709420eb6ab9d32966140`；两卷拼接 SHA256 与完整 zip 一致；`ploxOS-v4.65-SHA256.txt`（456 B，SHA256 `b51cb8d8b8bdaa179543c1fde6d3ef1d8e4de6e6c90d79aa8250bf987fe7c61d`）记录 ISO/squashfs/zip/分卷校验值。
- **GitHub Release**：https://github.com/sishangqu/ploxOS/releases/tag/v4.65 （标题 `ploxOS v4.65 — Kestrel`，Release id `507703670`，发布时间 2027-01-02T14:31:03Z，draft=false）。资产 3 个：`ploxOS-v4.65-amd64.zip.001`（1,468,006,400 B，digest `sha256:9321cfa112d6936495206a41c9c1be741fed6cfad44d7d89416c1d608a67ef67`）、`ploxOS-v4.65-amd64.zip.002`（1,077,647,197 B，digest `sha256:d34732b53d7e691d2fc8f158afca33630d8ff473121709420eb6ab9d32966140`）、`ploxOS-v4.65-SHA256.txt`（456 B，digest `sha256:b51cb8d8b8bdaa179543c1fde6d3ef1d8e4de6e6c90d79aa8250bf987fe7c61d`，与本地一致）。
- **Git 同步**：main 功能提交 `485beb7`（v4.65 源码/文档/截图/官网/update.json）→ 后续 docs 收尾提交（本文件所在提交，含发布记录、ROADMAP 与 AUTO-PROGRESS 收尾）；annotated tag `v4.65` 指向 `485beb7`（tag object `436966d6fa06bc49582de8a15be5cb652bc9fa9b`）；`gh-pages` 提交 `989d8c5`（site: publish v4.65 Kestrel website），`origin/main`、`origin/v4.65`、`origin/gh-pages` 均已推送并 `git ls-remote` 复核。
- **官网**：`ploxOS/site/` 更新到 v4.65 Kestrel（5 张 `v465-*.webp` + 2 张 v4.62 回归图、下载体积/哈希、`_redirects` → v4.65 Release、sitemap lastmod 2027-01-02），`ploxOS-v4.65-site.zip`（3,725,630 B，SHA256 `881639d21b3aeae5d8924eabb12acf1ad13de4c773f8f631c33d5852fc2f17a1`）已备份；Cloudflare Pages `ploxos.pages.dev` 无 API 凭据需 Dashboard 手动上传该 zip，GitHub Pages 随 `gh-pages` 已同步。
- **归档与双备份**：`ploxOS-v4.65-src.zip`（5,204,198 B，SHA256 `1cef0aef7aa27b9b3b3d5c6ad149733e14d04753ffb6aad7d9a39fa9b031a84c`）、`ploxOS-v4.65-docs.zip`（docs 归档，含 36 张验证 PNG + 2 张官方 HAP 补充 PNG、CHANGELOG、REPORT、ROADMAP、AUTO-PROGRESS 与 OFFICIAL-HAP-TEST，SHA256 见 LATEST/副本）、`ploxOS-v4.65.LATEST.txt` 与 ISO/squashfs/zip/分卷/site.zip/docs/screenshots 归档到 `/home/user/Doubao/ploxOS-backup/v4.65/` 与 `/home/user/workplace_backup/ploxOS-v4.65-20270102/`，逐项 SHA256 一致；`/home/user/workplace_backup/ploxOS-v4.65.LATEST.txt` 标明最新版。
- **复测**：回填 `update.json` `zip_bytes=2545653597` 后再次运行全量单测 → **180 tests OK**（29.6 s）。
- **已知限制**：ISO 内嵌 `update.json` `zip_bytes` 为构建时 0，磁盘 rootfs 与仓库已回填 `2545653597`（沿用历史版本惯例）；`ploxos.pages.dev` 仍需在 Cloudflare Dashboard 手动上传 `ploxOS-v4.65-site.zip`。

## 已知限制

- ISO 内嵌 `update.json` `zip_bytes` 为构建时 0，磁盘 rootfs 与仓库在打包后回填真实值（沿用历史版本惯例）。
- 鸿蒙兼容层 Phase 1 不执行 ArkTS 字节码、不提供 ArkUI 渲染与 ARM64 原生库转译；WebAbility 容器只加载 HAP 内本地 HTML/JS/CSS 静态资源，不含完整 Ability 生命周期与系统 JS API 桥接；相关包如实显示为待接入并以离线说明页预览。官方 OpenHarmony HAP 实测暴露：二进制 `resources.index` 中的 `$string:app_name` 与权限 reason 尚未解码，使用官方编译资源包时应用显示名回退为 module 名 `entry`（`OFFICIAL-HAP-TEST-v4.65.md`，拟在 v4.66 补编译资源解析）。
- `ploxos.pages.dev` 仍需在 Cloudflare Dashboard 手动上传 `ploxOS-v4.65-site.zip`（环境无 Cloudflare API 凭据）；GitHub Pages 随 `gh-pages` 同步。
