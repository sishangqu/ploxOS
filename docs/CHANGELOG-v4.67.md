# ploxOS v4.67（Mira）更新日志

日期：2027-01-03
主题：鸿蒙 / OpenHarmony HAP 兼容层 Phase 2.5 —— 多语言资源选择、批量 HAP 兼容性报告与 ArkTS 运行时可行性评估（仍不执行 ArkTS/ArkUI 字节码，不虚称官方应用已运行）

## 新增

- **多语言资源表解析与选择（`desktop-v2/plox_ohos.py`）**：在 v4.66 官方 `resources.index` 解码基础上新增 `_parse_index_buffer_all` / `_read_index_resources_all`，返回 `strings_by_locale`（每语言最多 400 条）与 `available_locales`，同时保留 `label_ref`、Ability `label_ref`/`description_ref`、权限 `reason_ref`；新增 `_localize_meta(meta, locale)`，`inspect_hap(path, locale="")` 与 `POST /api/ohos {action:"inspect", locale|lang}` 支持 `default`（中文优先，沿用 Phase 2 行为）、`zh-CN`/`zh`、`en`/`en-US` 等语言，未知语言安全回退 `default`；应用名、Ability 标签/描述与权限说明按所选语言重新解析，`meta.json` 保存完整多语言表。
- **官方 HAP 多语言实测**：`Clock_Demo.hap` 可用语言 `default, zh-CN, zh, en, en-US`，Ability 标签默认/中文「时钟」↔ `en`「Clock」；`Calc_Demo.hap` 可用语言 `default, zh, en`，标签「计算器」↔「Calculator」，权限说明「允许不同设备间的数据交换」↔「Allow data exchange between different devices」。
- **批量 HAP 兼容性报告（静态只读，零执行）**：新增 `batch_report()` 与 `POST /api/ohos {action:"report", dir|paths, save}`；扫描目录或路径列表（最多 40 个 `.hap`），汇总单个 HAP 解析失败信息、兼容类型（`web_ability` / `arkts` / `native` / `metadata_only`）、应用名、Bundle、版本、资源索引与字符串条数、可用语言、ArkTS 静态诊断摘要（格式/模块/Kit/ArkUI 组件/页面）、原生库 ABI、图标条目与大小、SHA256；输出 Markdown 表格 + 详细诊断与 JSON；`save:true` 写入 `PLOXOS_OHOS_REPORT_DIR` 或 `~/Desktop/ploxOS-HAP-compat-report.{md,json}`（0644，原子写入）。`GET /api/ohos` 暴露 `report_dir`。
- **离线预览页资源语言切换**：`make_preview_html` 新增「资源语言」下拉（`#localeSel`，`aria-label="资源语言"`，选项来自 `available_locales`），内嵌 `strings_by_locale`、初始本地化文本与 `label_ref`/`description_ref`/`reason_ref`，切换语言即时更新应用标题、Ability 标签与权限 `title` 说明；不执行任何 HAP 代码；页脚 Phase 2.5 文案。
- **应用中心「鸿蒙兼容层」Phase 2.5 面板**：新增资源语言下拉 `#ohosLocale`（change 后自动重新检测 HAP）、批量报告目录输入 `#ohosReportDir`（`aria-label="HAP 目录"`）、`#btnOhosReport`「生成并保存报告」与 `#ohosReportOut` 输出（扫描数量、Markdown/JSON 路径与报告摘要）；检测结果新增「当前资源语言 · 可用语言」；状态摘要阶段更新为「Phase 2.5 · 多语言资源 + 批量兼容报告 + ArkTS 静态诊断」，仍明确「原生 ArkTS / ArkUI 尚未接入」。
- **图标 / 媒体元数据完善**：`_ICON_PUBLIC` 新增公开 `icon_entry`、`icon_size`、`media_icon_count`、`locale`、`available_locales`、`strings_by_locale`；官方 Clock 图标 `resources/base/media/app_icon.png` 6790 B 经 `/api/ohos/icon?bundle=…` 返回 `200 image/png`，已安装列表卡片继续通过 `icon_url` 展示真实图标；新增官方图标/媒体计数断言。
- **ArkTS 执行可行性评估**：新增 `docs/ARKTS-RUNTIME-EVAL-v4.67.md`，诚实记录原生 ArkTS/ArkUI 字节码与 ARM64 原生库运行时未接入（`runtime.arkts=false`、`runtime.native=false`），比较「继续扩展兼容层 / Debian 上集成 OHOS 运行时 / QEMU OpenHarmony 虚拟机回退」三条路线与触发条件，明确当前按用户指示优先兼容层，不把评估写成已实现。
- **能力与状态契约**：`GET /api/ohos` 升级 `version=4.67`、`codename=Mira`、`phase=phase2.5`，`runtime` 新增 `multilocale=true`、`batch_report=true`（保持 `arkts=false`、`native=false`）；`/api/ai/capabilities.ohos_compat` 同步 `version=4.67`、`phase=phase2.5`、`multilocale=true`、`batch_report=true`、`arkts_runtime=false`、`native_runtime=false`，端点保持 33 项；`nova-compat status` 升级 Phase 2.5 文案。
- **版本统一**：源码、shell、`nova-compat`、`update.json`、`/etc/os-release`、`/etc/issue` 全部更新为 **v4.67 / Mira**，shell JS/CSS/HTML 与 `.gz` 成对重建。

## 改进

- **对官方 HAP 的兼容体验**：同一官方包可在应用中心与离线预览页切换中英文标签/权限说明，不再局限于单一默认语言；批量报告可一次列出多个 HAP 的资源/ArkTS 诊断/原生 ABI，方便评估兼容覆盖范围。
- **安全边界**：语言切换与报告均为只读解析，不执行 HAP 字节码/原生库；报告仅写入用户目录（`PLOXOS_OHOS_REPORT_DIR` 可覆盖），最多扫描 40 个包，损坏包单独记录 `ok:false` 不影响其它包；所有新增字段有长度/数量上限。
- **兼容层路线**：继续按用户「先做兼容层，不行再回退」推进；QEMU OpenHarmony 虚拟机仅作为评估中的回退备选，不进入本版本 ISO，不做未经验证的兼容声明。

## 兼容与回归

- 保留 v4.66 官方 `resources.index` 旧版 Restool 解码、ArkTS 静态诊断（不执行字节码）、离线兼容性说明页；保留 v4.65 安全解析/安装/卸载、任意 ABI（含 ARM64 `arm64-v8a`）原生库安全落盘、WebAbility 真实浏览器运行；保留 v4.64 AI 多会话、v4.63 计划确认/取消、v4.62 多标签/批量重命名、v4.61 批量复制/移动/拖拽、v4.60 搜索/属性/回收站、v4.59 此电脑/存储卡片轮播/任务历史及主桌面/灵动岛等既有功能。
- 新增 `tests/test_v467_ohos_phase25.py`（6 项）：多语言 `inspect` 切换与 `lang` 别名/未知语言回退、多语言预览页切换控件、批量报告（成功/失败/保存 0644/JSON 校验/路径列表）、图标提取与 `icon_url`、Phase 2.5 状态断言、官方 Clock/Calc 多语言/批量报告/图标实测（需 `PLOXOS_OFFICIAL_HAP_DIR`）；全量单测 **191 tests OK（2 skipped，未设置官方目录时）**，官方 fixture 定向 11/11 OK。

## 已知限制

- **原生 ArkTS / ArkUI 字节码执行与 ARM64 原生库运行时仍未接入**：`ets/modules.abc` 仅被静态扫描，不执行；ArkTS 包启动仍是离线兼容性说明页，不是官方应用界面；`runtime.arkts=false`、`runtime.native=false` 保持不变。
- `resources.index` 解码针对 Restool 旧版格式（Restool 6.0.0.001）；新格式索引会安全回退到明文资源或 bundle 短名。
- 多语言切换只覆盖字符串资源（应用名/Ability 标签/权限说明/预览页标题等），不改变图标/布局；`zh-CN` 配置缺失某 key 时按合并表回退默认或原值。
- ArkTS 静态诊断基于字节码字符串表启发式识别，可能误报/漏报，仅用于兼容性说明，不代表运行时支持矩阵。
