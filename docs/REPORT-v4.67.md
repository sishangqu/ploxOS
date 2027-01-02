# ploxOS v4.67 (Mira) 验证与发布报告

- 日期：2027-01-03
- 版本：**v4.67 · Mira**
- 主题：鸿蒙 / OpenHarmony HAP 兼容层 **Phase 2.5** —— 多语言资源解析与切换、批量 HAP 兼容性报告、官方 HAP 图标/媒体元数据、ArkTS 原生运行时可行性评估
- 真机验证：**`CHECK_SUMMARY: 125 passed, 0 failed`**（`DONE_VERIFY_V467`，最终 ISO，QEMU/OVMF 全新数据盘实例）
- 单元测试：**191 tests OK（2 skipped）**
- 发布状态：**正式发布**（GitHub Release `v4.67`、main/tag/gh-pages、双备份已完成；见下方发布记录）

## 1. 概述

v4.67 沿用户指示「先做兼容层，不行再回退」继续推进 ploxOS 内置鸿蒙兼容层，在 v4.66 Lumen Phase 2（官方 `resources.index` 解码、ArkTS 字节码静态诊断、WebAbility 真实浏览器运行、ARM64 原生库安全落盘、ArkTS/原生诚实预览）基础上交付 Phase 2.5：官方 `Clock_Demo.hap` / `Calc_Demo.hap` 的 `default / zh-CN / zh / en / en-US` 多语言资源可在 API、应用中心检测卡下拉与离线预览页实时切换（「时钟」↔「Clock」；「计算器 / 允许不同设备间的数据交换」↔「Calculator / Allow data exchange between different devices」）；新增批量 HAP 兼容性报告，最多 40 个 HAP 只读静态扫描并导出 Markdown/JSON 到桌面；公开图标/媒体元数据并通过 `/api/ohos/icon` 校验官方 Clock 6790B PNG。**原生 ArkTS/ArkUI 字节码执行与 ARM64 原生库运行时仍未接入**，`/api/ohos` 诚实保持 `arkts_runtime=false`、`native_runtime=false`，ArkTS 包仍为离线兼容性说明预览。新增 `docs/ARKTS-RUNTIME-EVAL-v4.67.md` 记录兼容层继续扩展、Debian 集成 OHOS 运行时、QEMU OpenHarmony 虚拟机回退三条路线的可行性与触发条件。

## 2. 本轮交付内容

- **多语言资源表解析与切换（`desktop-v2/plox_ohos.py`）**：从官方编译资源表 `resources.index` 解码 default / zh-CN / zh / en / en-US 字符串表；`inspect_hap(path, locale)` 支持按语言前缀匹配并回退默认语言；`/api/ohos` 的 `inspect` 接受 `locale`/`lang` 参数；状态 `ohos_status()` 升级 `version=4.67`、`codename=Mira`、`phase=phase2.5`、`runtime.multilocale=true`。
- **批量 HAP 兼容性报告（`desktop-v2/plox_ohos.py`）**：新增 `action:"report"`，接受目录或路径列表（最多 40 个 `.hap`，去重），逐包只读静态检测（WebAbility / ArkTS / 原生库 / 仅元数据），汇总类型统计与逐包结果，原子写入 `~/Desktop/ploxOS-HAP-compat-report.{md,json}`（0644）；损坏包记录失败不中断；全程不执行 HAP 代码；状态 `runtime.batch_report=true`。
- **图标/媒体元数据**：检查结果与安装元数据公开 `icon_entry`、`icon_size`、`media_icon_count`、`icon_url`；新增 `/api/ohos/icon` 端点；官方 `Clock_Demo.hap` 图标 `resources/base/media/app_icon.png` 返回 200 `image/png` 6790 字节（PNG 头 `89504e47`）。
- **离线预览页与前端**：离线兼容性说明页新增 `#localeSel` 本地语言切换脚本与 locale 元数据（切换标题、Ability 标签、权限说明，不重新打包）；`shell/app.js` 鸿蒙面板新增 `#ohosLocale` 资源语言下拉、`#ohosReportDir` 报告目录输入、`#btnOhosReport`「生成并保存报告」、`#ohosReportOut` 输出区；全系统版本串更新为 4.67 / Mira / Phase 2.5；`.js`/`.css`/`.html` 与 `.gz` 成对重建。
- **能力契约与状态**：`/api/ai/capabilities` 升级 v4.67，端点保持 33 项，`ohos_compat` 增加 `multilocale=true`、`batch_report=true`，保持 `arkts_runtime=false`、`native_runtime=false`；`nova-compat status` 与 `/etc/os-release`、`/etc/issue` 同步 v4.67 Mira。
- **文档与测试**：新增 `docs/ARKTS-RUNTIME-EVAL-v4.67.md`、`docs/CHANGELOG-v4.67.md`、本报告、`tests/test_v467_ohos_phase25.py`（6 项）并更新旧版本断言；README 更新到 v4.67 Mira；ROADMAP 追加 v4.67 规划与完成记录。
- **更新清单**：根与 `desktop-v2/update.json` 改为 version 4.67 / Mira / date 2027-01-03，URL/downloads 指向 v4.67，notes 重写为 Phase 2.5 并保留历史功能关键词；打包后回填 `zip_bytes=2545658867`（仓库与磁盘 rootfs 同步；ISO 内嵌仍为构建时 0，沿用历史惯例）。

## 3. 构建与同步

- **rootfs 同步校验**：`plox_ohos.py, server.py, plox_extras.py, plox_guard.py, nova-compat, update.json` 与 `shell/{app.js, ai_adapters.js, ai_bridge.js, index.html, style.css, wm.js}` 源文件与 `NovaOS/v2-root/usr/lib/novaos/` 逐文件 `cmp` 一致；`chown root:root`、清理 `__pycache__`；`/etc/os-release` `NOVAOS_VERSION="4.67"`、`NOVAOS_CODENAME="Mira"`；`/etc/issue` `ploxOS v4.67 (Mira) — x86_64`。
- **squashfs**：`cd NovaOS && sudo -n ./tools/mksquashfs v2-root /tmp/filesystem-v4.67.squashfs -comp zstd -Xcompression-level 12 -b 1M -noappend -no-xattrs -mem 512M -processors 2` → **2,449,551,360 字节**，SHA256 `8236f90770c5d619d316285d0c5c40ea38330a49f12e81ace8bb4f1adab9717f`（与 `NovaOS/v2-iso/live/filesystem.squashfs` 一致）。
- **ISO**：`./tools/xorriso -as mkisofs -o v2/ploxOS-v4.67-amd64.iso -V NOVAOS_V4 -J -joliet-long -l -r -b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -isohybrid-gpt-basdat v2-iso` → **2,558,584,832 字节**，SHA256 `f1d4e26c3eaa0089665ebaa161ed4bd4e6e19189d7d611f15f32c886ec41917e`；卷标 `NOVAOS_V4`，El Torito BIOS `/isolinux/isolinux.bin` + UEFI `/boot/grub/efi.img` 双启动入口。

## 4. 测试

- **全量单元测试**：`cd ploxOS && python3 -m unittest discover -s tests -p "test_*.py"` → **Ran 191 tests in 11.195s，OK（skipped=2）**；日志归档 `docs/verify-v4.67-unittest.log`。
- **官方 HAP 定向测试**：`PLOXOS_OFFICIAL_HAP_DIR=/home/user/Doubao/chats/38457393446376706/ohos-qemu-test/hap python3 -m unittest tests.test_v467_ohos_phase25 tests.test_v466_ohos_phase2 -v` → **11 tests OK**。
- **官方 HAP fixture**：`Clock_Demo.hap` SHA256 `c445e1a54d8df7bb7c0d64af1cd6a4343552d1635bbd721f8d1d2a4e7343df01`（`ArkTSClock`，locales `default/zh-CN/zh/en/en-US`，7 条资源字符串，图标 6790 B）；`Calc_Demo.hap` SHA256 `1bd47d99fae79672f9ab9cf28667120d4c4983c7980273743d43aef3b1120730`（`DistributeCalc`，locales `default/zh/en`，9 条资源字符串，权限说明可切换）。
- **真机环境**：QEMU 6.2.0 + OVMF 4M（本次宿主重装 `qemu-system-x86`、`ovmf`，apt 镜像 `mirrors.ivolces.com`），q35、TCG 2 核、2 GB 内存、1920×1080、`virtio-vga` + `usb-tablet`、VNC :5、串口 `/tmp/plox-v457-serial.sock`、QMP `/tmp/plox-v457-qmp.sock`；数据盘 `/tmp/v467-data.img`（128 MB ext4 卷标 DATA，每轮 `mkfs` 重建）；启动脚本 `ploxOS-hosttest/qemu_v467_start.sh`，验证脚本 `ploxOS-hosttest/verify_v467.py`；宿主本地 HTTP `0.0.0.0:8099` 提供官方 HAP，guest 经 `10.0.2.2:8099` 下载并校验 SHA256；最终日志 `ploxOS/docs/verify-v4.67.log`（原始 `/tmp/v467-verify-final.log` 归档），`report.json` 与 42 张 1920×1080 PPM 归档为 `docs/verify-v4.67-report.json` 与 `screenshots/v4.67/`。
- **验证过程（如实记录）**：① 第 1 轮验证脚本把 UI 批量报告块误放在 `OH_BATCH_DIR` 定义前，108 项 PASS 后脚本 `NameError`；② 第 2 轮 123 passed / 2 failed（`ohos_batch_report_api_save` 脚本 probe 把 ArkTS 数写成 2，产品正确为 3；`ohos_official_clock_ui_locale_switch_back_default` 整卡 OCR 把「时钟」误读为 `bbr`，实际截图与 4× 裁剪 OCR 正确）；③ 第 3 轮在 88 项出现偶发 `direct_rule_task_regression`（TCG 下前端确认偶发抖动；本轮增加失败时输出 `DIRECT_FAIL_DETAIL` 与 `/tmp/plox_flow_last.json`，随后未复现）；④ 第 4 轮 124 passed / 1 failed（`ohos_batch_report_api_save` 的 summary 断言仍期望 `arkts==2`，修正为 3；其余含 OCR 回切检查全部 PASS）；⑤ 第 5 轮（最终 ISO、全新数据盘/全新 QEMU 实例、脚本修正后）**125 passed / 0 failed**，退出码 0。前 4 轮试验日志未纳入最终归档（`/tmp` 中），最终归档只使用第 5 轮全绿结果。
- **最终结果（`125/125`，`DONE_VERIFY_V467`）**：
  - 版本与能力：`version=4.67`、`/etc/issue` `ploxOS v4.67 (Mira) — x86_64`、`/api/ai/capabilities` `endpoints=33`、`/api/ohos` `phase=phase2.5`、`multilocale=true`、`batch_report=true`、`arkts_runtime=false`、`native_runtime=false`；`nova-compat status` Phase 2.5；应用中心卡片与面板控件（inspect/install/refresh/locale/report_btn/report_dir）齐全。
  - 官方 HAP 多语言：API `Clock` `en=en/Clock, zh=zh/时钟, locales=[default, zh-CN, zh, en, en-US]`；`Calc` `en=en/Calculator/Allow data exchange between different devices, zh=zh/计算器/允许不同设备间的数据交换`；UI 资源语言切 `en` 后 OCR 读出 `Clock MainAbility` 与 `en · 可用: default, zh-cn, zh, en, en-us`；切回 `default` 后 4× 放大裁剪 OCR 读出「时钟 MainAbility」与「官方编译资源表已解码（7 条字符串）」。
  - 批量兼容性报告：API 扫描 5 个 HAP 成功 5 / 失败 0，`summary={web_ability:1, arkts:3, native:1, metadata_only:0}`，保存 `/home/nova/Desktop/ploxOS-HAP-compat-report.md`（0644，4326 B）与 `.json`（0644，7400 B）；UI 输入 `/home/nova/下载/hap批次` 点击「生成并保存报告」后 OCR 读到「报告已生成: 扫描 5 个 hap (成功 5，失败 0)」、Markdown/JSON 路径与类型统计；`ohos_ui_batch_report_zero_side_effect` 通过（`app_count=0`）。
  - 官方 Clock 安装链路：API inspect `ArkTSClock/时钟/res=True/7/pages=['pages/Index']/mods=5/kits=.../ui=['Stack','Canvas']`；UI 检测/安装预览 `meta=600 3838 mode=preview`；`/api/ohos/icon` 返回 200 `image/png` 6790 B；已安装卡片显示图标、ArkTSClock、启动/卸载；启动打开离线兼容性说明页 `preview.html`（OCR 显示兼容性说明与 Ability 列表）；卸载后 `app_count=0`。
  - v4.59–v4.66 全量回归：存储卡片轮播、此电脑多磁盘与逐层目录、多标签页/独立搜索/关闭、批量重命名（查找替换/连续编号/前后缀保留扩展名/冲突阻止/覆盖）、F2/Enter/Backspace、Ctrl+C/V、Ctrl+X/V、拖拽移动；计划 API 4 步（2 写）、模型回退 3 步、预览/取消零副作用、UI 计划确认 `done/source=plan` 耗时 12.9s 生成 496 B `/home/user/Desktop/自我介绍.txt`（含「自我介绍」）、直接规则任务回归 `done/source=ai_chat` 耗时 14.3s；AI 多会话（持久化 0600、新建/置顶/重命名/搜索/切换/删除/重开恢复）；鸿蒙 Phase 1/2 回归（WebAbility 真实浏览器运行、ArkTS 静态诊断与离线预览、ARM64 原生库安全落盘/卸载清理）。
- **真机截图**：`ploxOS/screenshots/v4.67/` 共 **42 张** 1920×1080 PNG（`ploxOS/docs/` 同步副本）：01–15 文件管理器/多标签/批量重命名回归，16–24 AI 计划/取消/直接任务/多会话，25–36 鸿蒙 Phase 1/2 回归，37–42 为 v4.67 官方 Clock 检测/多语言 en/多语言 default/安装卡片/离线预览/UI 批量报告。

## 5. 打包、备份与发布

- **归档与哈希**：`ploxOS-v4.67-amd64.zip` **2,545,658,867 字节**（`zip -1`，`unzip -tq` No errors detected），SHA256 `93b0440725e740719f4f5d49793a8f078ebb133169135d887e08452035ac716e`；分卷 `.zip.001` **1,468,006,400 字节** SHA256 `d0e81b2f6b8abded3c99ee3b4aede86f8cc1c838371daa1ef4fe237bebddee9a`、`.zip.002` **1,077,652,467 字节** SHA256 `e9a0f1ec1cc57ce57abe4d8699b8257d04a59a6d0c3e18c42eb0756bca09cf51`；两卷 `cat` 拼接 SHA256 与完整 zip 一致；`ploxOS-v4.67-SHA256.txt` 与 `ploxOS-v4.67-zip-SHA256.txt`（456 B，SHA256 `53730d4a5bb7fcf47fbee303d4bc6696fb91464c6cccc1588f57f7c3a1dbfb47`）记录 ISO/squashfs/zip/分卷校验值；`sha256sum -c` 5/5 OK。
- **官网**：`ploxOS/site/` 更新到 v4.67 Mira（新增 `v467-batch-report.webp`（hero）、`v467-locale-en.webp`、`v467-clock-installed.webp`；hero/features/截图库/性能区/日志区/下载区/FAQ/footer/sitemap `lastmod 2027-01-03` 更新；`_redirects` → `https://github.com/sishangqu/ploxOS/releases/tag/v4.67`；保留 v4.66/v4.65 历史截图与日志），`ploxOS-v4.67-site.zip` **4,237,728 B**，SHA256 `c7241e8ba299c7462625b01e5e2f5d5f051910a2d695a1a22b43d325ee63ad3b`。Cloudflare Pages `ploxos.pages.dev` 无 API 凭据，需用户在 Dashboard 手动上传该 zip；GitHub Pages 随 `gh-pages` 同步。
- **本地备份**：ISO、squashfs（`filesystem-v4.67.squashfs`）、zip、分卷、SHA256 清单、docs、screenshots、`ploxOS-v4.67-site.zip`、`ploxOS-v4.67-src.zip` 备份至 `/home/user/Doubao/ploxOS-backup/v4.67/` 与 `/home/user/workplace_backup/ploxOS-v4.67-20270103/`，逐项 SHA256 校验一致；`/home/user/workplace_backup/ploxOS-v4.67.LATEST.txt` 标明最新版并包含上一版 v4.66 旧备份路径（旧备份保留，不干扰后续运行）。
<!--V467_RELEASE_RECORD-->
- **已知限制**：ISO 内嵌 `update.json` 的 `zip_bytes` 为构建时 0，磁盘 rootfs 与仓库已回填 `2545658867`（沿用历史版本惯例）；`ploxos.pages.dev` 仍需在 Cloudflare Dashboard 手动上传 `ploxOS-v4.67-site.zip`；原生 ArkTS/ArkUI 字节码与 ARM64 原生库运行时尚未接入，继续诚实标注。
