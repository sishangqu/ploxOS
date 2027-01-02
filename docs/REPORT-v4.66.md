# ploxOS v4.66 (Lumen) 验证与发布报告

日期：2027-01-02（Asia/Shanghai）
版本：**v4.66 · Lumen**
主题：鸿蒙 / OpenHarmony HAP 兼容层 Phase 2 —— 官方编译资源 `resources.index` 多语言解码 + ArkTS 字节码静态诊断（仍不执行 ArkTS/ArkUI 字节码，不虚称官方应用已运行）

## 概述

v4.66 按用户最新指示「先做兼容层，不行再回退」，继续推进 ploxOS 内置鸿蒙兼容层，不把未验证的 QEMU OpenHarmony 虚拟机作为交付路线。Phase 2 在 v4.65 Phase 1（安全 HAP 解析/安装/卸载、任意 ABI 含 ARM64 原生库安全落盘、WebAbility 真实浏览器运行、ArkTS/原生诚实预览）之上新增两项能力：**解码 OpenHarmony 官方编译资源表 `resources.index`**，以及 **`ets/modules.abc` ArkTS 字节码静态诊断（不执行）**。官方 `Clock_Demo.hap` / `Calc_Demo.hap` 现在可正确解析应用名 `ArkTSClock` / `DistributeCalc`、中文 Ability 标签「时钟」「计算器」与权限说明「允许不同设备间的数据交换」，并在检测结果卡与离线兼容性说明页中展示声明页面、源码模块、`@ohos`/`@system` 系统 Kit 与 ArkUI 组件静态统计。原生 ArkTS/ArkUI 字节码与 ARM64 原生库执行运行时仍未接入，`runtime.arkts=false` / `native=false` 诚实保持。最终 ISO 经 QEMU/OVMF 真机验证 **`115/115`**。

## 核心改动

- **后端（`desktop-v2/plox_ohos.py`）**：
  - **`resources.index` 解码**：新增 `_decode_locale_pair`、`_parse_index_buffer`、`_read_index_resources`；解析 Restool 旧版二进制索引（128 字节版本头 + fileSize/limitKeyConfigSize + `KEYS` 多配置表 + `IDSS` 资源 ID 表 + 字符串 record 记录），有界读取 ≤8 MB，逐项校验范围/长度/记录大小，异常安全回退；支持默认/en/zh/zh-CN 等多语言配置并按 zh-CN → zh → 默认 → 其它 的优先级选择字符串；将 `$string:app_name`、Ability 标签/描述、权限 `reason` 合并到 `strings` 元数据，并公开 `resource_index`、`resource_string_count`。
  - **ArkTS 字节码静态诊断**：新增 `_inspect_arkts` 与 `_read_profile_pages`；识别 `ets/modules.abc` 的 `PANDA` 格式、字节码大小、去重源码模块列表、`@ohos`/`@system` Kit 导入、ArkUI 组件/装饰器 token，解析 `$profile` 页面清单（`pages/Index`）；结果写入 `arkts_info`（`executable=false`、`analysis=static_metadata`）与 `pages_declared`，合并进 `_inspect_path` 返回与 `_ICON_PUBLIC` 公开字段。
  - **Phase 2 状态与预览**：`ohos_status()` 升级 `version=4.66`、`codename=Lumen`、`phase=phase2`、`runtime.resource_index=true`、`runtime.arkts_introspection=true`（保持 `arkts=false`、`native=false`、`preview=true`、`web_ability=true`、`native_install=true`、`install_any_abi=true`）；`make_preview_html` 新增「ArkTS 静态诊断（不执行字节码）」面板（PANDA 格式/字节码入口/大小、声明页面、源码模块、系统 Kit、ArkUI 组件、执行状态），包信息显示「官方编译资源表 已解码（N 条字符串）」，标题/Ability/权限使用解码后的本地化文本，模板标识 `ploxOS v4.66 Lumen`；ArkTS `runtime_reason` 更新为 Phase 2 说明（支持资源解码与静态诊断，尚未接入 ArkTS/ArkUI 字节码执行运行时）。
- **服务端（`desktop-v2/server.py`）**：`ai_capabilities.ohos_compat` 升级 `version=4.66`、`phase=phase2`、`resource_index=true`、`arkts_introspection=true`、`arkts_runtime=false`、`native_runtime=false`；端点保持 33 项（`/api/ohos`、`/api/ohos/icon` 不变）。
- **前端与桌面入口（`shell/app.js`、`style.css`、`index.html`、`nova-compat`）**：鸿蒙兼容层面板检测结果新增「资源解析」「ArkTS 静态诊断」「声明页面」「系统 Kit」「ArkUI 组件」行，阶段文案升级为 `Phase 2 · 官方编译资源解析 + ArkTS 静态诊断 + WebAbility 容器`，状态摘要保持「原生 ArkTS / ArkUI 尚未接入（已支持官方资源解码与 ArkTS 静态诊断）」；`nova-compat status` 更新为 Phase 2 文案；版本统一 v4.66 / Lumen，JS/CSS/HTML 与 `.gz` 成对重建。
- **更新清单**：根与 `desktop-v2/update.json` 改为 version 4.66 / Lumen / date 2027-01-02，URL 与 downloads 指向 v4.66，notes 重写为 Phase 2 说明并保留既有功能关键词；打包后回填 `zip_bytes`。
- **测试**：新增 `tests/test_v466_ohos_phase2.py` 5 项（合成旧版 `resources.index` 多语言解码与 zh-CN 优先级、PANDA 头 ArkTS 静态诊断/预览页、损坏索引安全回退、Phase 2 状态/版本断言、`PLOXOS_OFFICIAL_HAP_DIR` 可选官方 HAP 实测）；全量单测 **185 tests OK（1 skipped，未设置官方目录时）**，设置 `PLOXOS_OFFICIAL_HAP_DIR=…/ohos-qemu-test/hap` 后 `test_v466_ohos_phase2` **5/5 OK**。

## 测试结果

- **全量单元测试**：`cd ploxOS && python3 -m unittest discover -s tests -p "test_*.py"` → **185 tests OK（1 skipped）**（最终回填 `zip_bytes` 后再次全量运行，见发布记录）。
- **官方 HAP fixture 测试**：`PLOXOS_OFFICIAL_HAP_DIR=/home/user/Doubao/chats/38457393446376706/ohos-qemu-test/hap python3 -m unittest tests.test_v466_ohos_phase2 -v` → **5/5 OK**；官方 `Clock_Demo.hap` 解析 `ArkTSClock` /「时钟」/ 7 条资源字符串 / `pages/Index` / 5 个源码模块 / Kit 含 `@ohos.app.ability.UIAbility`、`@ohos.app.ability.AbilityStage`、`@ohos.curves`、`@ohos.display`、`@ohos.hilog`、`@ohos.matrix4`、`@system.app` / ArkUI 组件 `Stack`、`Canvas`；`Calc_Demo.hap` 解析 `DistributeCalc` /「计算器」/ 9 条资源字符串 / 权限说明「允许不同设备间的数据交换」/ 13 个源码模块 / ArkUI 组件 `Column,Text,Button,Image,List,ListItem,Stack,Flex,Grid,GridItem,ForEach,AppStorage`。
- **新增覆盖**：二进制索引越界/损坏回退、多语言选择顺序、PANDA 头与模块/Kit/组件提取、页面清单、Phase 2 状态与能力契约、预览页静态诊断面板、版本/UI 文案。

## rootfs 同步与构建校验

- **同步校验**：`plox_ohos.py, server.py, plox_extras.py, plox_guard.py, nova-compat, update.json` 同步到 `NovaOS/v2-root/usr/lib/novaos/`，`shell/{app.js,app.js.gz,ai_adapters.js,ai_adapters.js.gz,style.css,style.css.gz,index.html,index.html.gz,wm.js,wm.js.gz,ai_bridge.js,ai_bridge.js.gz}` 同步到 `usr/lib/novaos/shell/`，`usr/bin/nova-compat`、`etc/ploxos/update.json` 同步；`chown root:root`、清理 `__pycache__`；源与 rootfs SHA256 一致；`/etc/os-release` 为 `ploxOS v4.66 (Lumen), based on Debian GNU/Linux 12`（`NOVAOS_VERSION="4.66"`、`NOVAOS_CODENAME="Lumen"`），`/etc/issue` 为 `ploxOS v4.66 (Lumen) — x86_64`。
- **squashfs**：`cd NovaOS && sudo -n ./tools/mksquashfs v2-root /tmp/filesystem-v4.66.squashfs -comp zstd -Xcompression-level 12 -b 1M -noappend -no-xattrs -mem 512M -processors 2` → **2,449,547,264 字节**，SHA256 `d30959cfdd9f6996a599c043fde3b423c44c0870fa21f397c2f831a6e8cf9abe`（与 `NovaOS/v2-iso/live/filesystem.squashfs` 一致）。
- **ISO**：`./tools/xorriso -as mkisofs -o v2/ploxOS-v4.66-amd64.iso -V NOVAOS_V4 -J -joliet-long -l -r -b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -isohybrid-gpt-basdat v2-iso` → **2,558,580,736 字节**，SHA256 `cf4307b920a7fc4537db295ea0377887c8d0b376c3db01e15a57d3b688e8a4fa`；`xorriso -indev ... -report_el_torito plain` 确认卷标 `NOVAOS_V4`、El Torito boot img 1 BIOS、boot img 2 UEFI 双入口。

## QEMU/OVMF 真机验证

- **环境**：QEMU 6.2.0 + OVMF 4M，q35、TCG 2 核、2 GB 内存、1920×1080、`virtio-vga` + `usb-tablet`、VNC :5、串口 `/tmp/plox-v457-serial.sock`、QMP `/tmp/plox-v457-qmp.sock`；数据盘 `/tmp/v466-data.img`（128 MB ext4 卷标 DATA，每轮重建）；启动脚本 `ploxOS-hosttest/qemu_v466_start.sh`，验证脚本 `ploxOS-hosttest/verify_v466.py`；宿主本地 HTTP 服务 `0.0.0.0:8099` 提供官方 HAP，guest 通过 `10.0.2.2:8099` 下载并校验 SHA256；最终日志 ``ploxOS/docs/verify-v4.66.log`（原始 `/tmp/v466-verify-final.log` 归档）`，输出目录 ``/tmp/v466-verify` / 归档 `ploxOS/docs/verify-v4.66-report.json``（`report.json` 与 39 张 1920×1080 PPM）。
- **最终结果（`115/115`，`DONE_VERIFY_V466`）**：``CHECK_SUMMARY: 115 passed, 0 failed`、`DONE_VERIFY_V466`。版本/能力：`/api/ai/capabilities` 返回 `version=4.66`、`endpoints=33`，含 `ohos_compat`（`phase=phase2, resource_index=true, arkts_introspection=true, arkts_runtime=false, native_runtime=false`）；`/etc/issue` 输出 `ploxOS v4.66 (Lumen) — x86_64`；`GET /api/ohos` 初始 `phase=phase2`、`app_count=0`，`runtime={web_ability:true, preview:true, arkts:false, native:false, native_install:true, install_any_abi:true, resource_index:true, arkts_introspection:true}`；`nova-compat status` 输出「鸿蒙 HAP 兼容层：Phase 2」。v4.59–v4.65 回归：桌面存储卡片多卷轮播（系统盘 ↔ DATA）；文件管理器此电脑 2 磁盘、逐层深入至 v466验证、多标签页/搜索独立/关闭、批量重命名替换/连续编号/前后缀保留扩展名/冲突阻止、F2/Enter/Backspace、Ctrl+C/V、Ctrl+X/V 移动、QMP 拖拽移动；计划 API 规则 4 步（2 写）/模型回退 3 步、预览零副作用、计划取消 `cancelled` 零落盘、确认执行 `done/source=plan` 生成 496 字节 `自我介绍.txt`、直接规则任务 `done/source=ai_chat`（11.6 s）；AI 多会话面板新建/置顶/重命名/搜索/切换/删除/跨工作区恢复与 `ai-sessions.json` 0600 持久化。鸿蒙兼容层回归与新增（真机 35 项）：应用中心卡片与面板控件；WebAbility HAP 检测零副作用、UI 安装/真实浏览器启动/卸载；ArkTS HAP 检测/安装/离线 `preview.html`（Phase 2 文案、资源解析与静态诊断字段）/启动预览窗口/卸载；ARM64 混合 HAP `libs/arm64-v8a`+`armeabi-v7a` 3 个 `.so` inspect/install/SHA256/预览/卸载；官方 Clock/Calc 下载 SHA256 校验、API inspect Phase 2 元数据、应用中心 UI 检测/安装预览/启动/卸载，最终 `app_count=0`。`
- **官方 HAP 真机段**：`Clock_Demo.hap`（SHA256 `c445e1a5…`）与 `Calc_Demo.hap`（SHA256 `1bd47d99…`）在 guest 内下载校验通过；API inspect 返回 `app=ArkTSClock / 时钟 / 资源 7 条 / pages/Index / 5 模块 / Kit 11` 与 `app=DistributeCalc / 计算器 / 资源 9 条 / 权限说明「允许不同设备间的数据交换」/ 13 模块`；应用中心「鸿蒙兼容层」输入 Clock 路径检测，结果卡 OCR 识别 `ArkTSClock`、官方编译资源表已解码（7 条字符串）、PANDA 18260 字节、5 个源码模块、声明页面 `pages/Index`、系统 Kit `@ohos.app.ability.UIAbility` 等；安装后 `meta.json` 0600、`runtime.mode=preview`、`app_name=ArkTSClock`、`resource_index=true`、预览页含「ArkTS 静态诊断（不执行字节码）」「官方编译资源表」「已解码（7 条字符串）」「pages/Index」「时钟」；点击「启动鸿蒙应用：ArkTSClock」后真实 `plox_browser.py` 窗口标题 `ArkTSClock · 鸿蒙兼容性说明`，URL `ohos.samples.etsclock/preview.html`，OCR 识别「静态诊断」；关闭窗口后 API 卸载清理，最终 `app_count=0`、`runtime.arkts=false`。
- **真机截图**：`ploxOS/screenshots/v4.66/` 共 **39 张** 1920×1080 PNG（`ploxOS/docs/` 同步副本）：01–15 为 v4.59–v4.62 回归，16–26 为 v4.63/v4.64 AI 计划与多会话，27–36 为 Phase 1 鸿蒙兼容层回归，37–39 为 v4.66 官方 Clock HAP 检测/安装/离线静态诊断预览。
- **验证迭代**：第 1 轮 114/115 通过，唯一失败项 `ohos_official_clock_ui_inspect_phase2` 为验证脚本 OCR 把标题 `ArkTSClock` 误读为 `ArkrsCock`（截图与 DOM 均正确显示 `ArkTSClock`，安装前后 API/meta 断言均通过）；修正 `verify_v466.py` 标题行裁剪二次 OCR 后，重建数据盘、重启全新 QEMU/OVMF 实例重跑全量，最终 `115/115`。

## 发布记录

（发布后在本文件回填最终记录，见后续 docs 收尾提交。）

## 已知限制

- **原生 ArkTS / ArkUI 字节码执行与 ARM64 原生库运行时仍未接入**：`ets/modules.abc` 只做静态元数据扫描，不执行；ArkTS 包启动仍打开离线兼容性说明页，并非官方应用界面。用户「ArkTS 全面兼容」目标尚未达成；若后续评估无法在可接受成本内实现全面 ArkTS/ArkUI 兼容，将按用户指示回退评估 QEMU OpenHarmony 虚拟机（当前宿主 TCG 试验未取得桌面/hdc/官方 HAP 运行证据，且无 KVM、2 核约 4GB 内存，尚不适合作为产品化交付）。
- `resources.index` 解码仅覆盖 Restool 旧版格式（Restool 6.0.0.001）；更新版本的新格式将安全回退明文资源或 bundle 短名。
- ArkTS 静态诊断基于字节码字符串表启发式识别，Kit/组件统计可能存在误报或漏报，仅用于兼容性说明，不代表运行时支持。
- ISO 内嵌 `update.json` `zip_bytes` 为构建时 0，磁盘 rootfs 与仓库在打包后回填真实值（沿用历史版本惯例）；`ploxos.pages.dev` 仍需在 Cloudflare Dashboard 手动上传 `ploxOS-v4.66-site.zip`（环境无 Cloudflare API 凭据），GitHub Pages 随 `gh-pages` 同步。
