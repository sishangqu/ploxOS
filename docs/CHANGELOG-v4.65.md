# ploxOS v4.65（Kestrel）更新日志

日期：2027-01-02
主题：鸿蒙 / OpenHarmony HAP 兼容层 Phase 1（安全包管理、WebAbility 兼容运行与诚实的 ArkTS/原生兼容性说明）

## 新增

- **鸿蒙 HAP 兼容层后端（`desktop-v2/plox_ohos.py`）**：新增独立模块，按「不可信压缩包」模型安全解析 HarmonyOS / OpenHarmony 应用包 `.hap`，支持 Stage 模型根目录 `module.json` 与 FA 模型 `config.json`；读取 `bundleName`、应用名（`$string:` 资源解析）、`vendor`、`versionName/versionCode`、`minAPIVersion/targetAPIVersion`、模块类型与设备类型、入口 Ability、Ability 列表与 `skills`、`requestPermissions` 及权限说明、`$media:` 图标、签名标记、`ets/modules.abc`（ArkTS 字节码）与 `libs/<abi>/` 原生库。
- **安全校验与限额**：拒绝 ZIP 路径穿越、绝对路径、反斜杠、空名、重复条目、符号链接、特殊文件、加密条目与非法 `bundleName`；限制 HAP ≤ 512 MB、解压总量 ≤ 1 GB、条目 ≤ 20000、清单/图标 ≤ 2 MB；`inspect_hap` 只在内存读取清单与图标，检测绝不落盘或安装。
- **运行时分类与诚实预览**：把 HAP 分为 `web_ability`（含 `resources/rawfile/**/*.html` 页面资源且无 ArkTS 字节码，或在清单声明 Web Ability）、`arkts`（含 `ets/modules.abc`）、`native`（含 ARM64/arm64-v8a 等任意 ABI 原生库；支持安全解析、安装并保留原始 `.so`，结果卡显示 ABI 与 `.so` 数量，安装不等于可执行）、`metadata_only`。`web_ability` 标为可兼容运行；`arkts` / `native` 明确标记「Phase 1 尚未接入原生运行时」，启动时打开离线 `preview.html` 兼容性说明页（含「兼容性提示」、包信息、Ability 列表与权限声明），不伪装已运行原生应用。
- **安装 / 覆盖 / 卸载**：`POST /api/ohos` 支持 `inspect / install / uninstall / launch / status`；安装原子写入 `/opt/nova-apps/ohos/apps/<bundle>/`（`PLOXOS_OHOS_ROOT` / `PLOXOS_APP_ROOT` 可覆盖测试），包含完整解包文件 `files/`、`meta.json`（权限 `0600`）、`preview.html`、图标 `icon.<ext>`、`runtime.mode`、`runtime.entry` 与桌面入口 `ohos-<bundle>.desktop`（`Exec=/usr/bin/nova-compat ohos <bundle>`、`X-PloxOS-Ohos=true`）；覆盖安装先写临时目录再原子替换，失败回滚；卸载清理应用目录与桌面入口。
- **WebAbility 兼容运行**：带页面资源的 HAP 安装后由 `launch_app` 通过内置浏览器 `plox-browser` 以 `file://` 打开 HAP 内的本地 HTML，真实呈现 WebAbility 页面；桌面入口由 `nova-compat ohos <bundle>` 按 `runtime.mode` 选择 `files/<entry>` 或 `preview.html` 调起浏览器。
- **HTTP API 与能力声明**：新增 `GET /api/ohos`、`POST /api/ohos`、`GET /api/ohos/icon?bundle=<bundle>`；`/api/ai/capabilities` 新增 `ohos_compat`（`phase=phase1`、`hap_manage`、`manifest_parse`、`web_ability=true`、`arkts_runtime=false`、`native_runtime=false`），端点由 32 增至 **33 项**（含 `/api/ohos`）；`GET /api/apps` 解析 `X-PloxOS-Ohos` / `/ohos/apps/` 标记，已安装 HAP 自动登记到应用中心/桌面外部应用，来源标签显示「鸿蒙」。
- **应用中心「鸿蒙兼容层」面板**：应用中心新增「鸿蒙兼容层」卡片（HAP 安装 / Ability 解析 / WebAbility 运行）；面板显示 Phase 1 阶段、WebAbility 运行已就绪、原生 ArkTS/ArkUI 尚未接入、已安装数量与应用目录；提供 HAP 路径输入、检测 HAP、安装 HAP、刷新状态；检测结果卡展示应用名、Bundle、版本、Stage/FA 清单与 API 级别、入口 Ability、Ability 列表、权限、兼容徽标与原因；已安装列表显示图标、名称、Bundle、版本、运行徽标、原因、「启动」与「卸载」按钮，并反馈启动/兼容性说明已打开/卸载结果。
- **版本与界面**：版本统一为 **v4.65 / Kestrel**（server、`plox_extras.py`、`plox_guard.py`、shell JS/CSS/HTML、`nova-compat`、`update.json`、`/etc/os-release`、`/etc/issue` 与对应 `.gz` 全部成对更新）。

## 改进

- **诚实的兼容性边界**：对只能解析元数据的包不长篇报错或假装运行；检测/安装/启动均返回明确 `runtime`、`supported`、`runtime_reason` / `reason`，让用户清楚当前是 WebAbility 兼容容器、离线说明预览还是仅元数据。
- **安全更新与回滚**：安装过程先完整校验并解包到同目录临时目录，`meta.json` 原子写入并强制 `0600`，最后原子替换目标目录；覆盖旧版本失败时保留旧目录；`bundleName` 白名单字符校验阻断路径越界。
- **桌面与 AI 能力协同**：`README`/`update.json` 更新说明，`/api/ai/capabilities` 暴露鸿蒙兼容层能力，应用中心外部应用识别鸿蒙来源并展示标签。

## 兼容与回归

- 保留 v4.64 AI 多会话对话中心（会话新建/切换/置顶/重命名/搜索/删除/导出 Markdown 与 `ai-sessions.json` 0600 落盘）、v4.63 计划预览/确认/取消、v4.62 文件管理器多标签与批量重命名、v4.61 批量剪贴板/拖拽/冲突、v4.60 搜索/属性/回收站、v4.59 此电脑多磁盘与存储卡片轮播，以及主桌面 AI 窗口、任务卡、灵动岛、`/home/user` 路径归一化等既有功能。
- 新增 `tests/test_v465_ohos_compat.py` 7 项（含纯 ARM64 与 ArkTS+ARM64 混合 HAP 检测/安装/落盘/预览/卸载）：Stage Web HAP 检测零落盘与资源解析、安装/列表/桌面入口/图标/卸载、ArkTS 与 native 诚实预览（含 `preview.html` 检查）、FA `config.json` 回退、恶意包拒绝（Zip Slip / 符号链接 / 非法后缀 / 缺失 / 坏 JSON / 非法 bundleName）、API 能力与 UI/版本断言；既有测试版本断言更新为 4.65 / Kestrel / 33 端点，全量 **180 tests OK**。
- 最终 ISO 经 QEMU/OVMF 真机验证（`ploxOS-hosttest/verify_v465.py`）：**108/108** 项检查通过，覆盖真实应用中心「鸿蒙兼容层」卡片与面板、WebAbility HAP 检测/安装/真实浏览器窗口启动、ArkTS HAP 诚实预览窗口、卸载清理，以及 v4.59–v4.64 全量回归。

## 已知限制

- Phase 1 **不包含**原生 ArkTS / ArkUI 运行时（`ets/modules.abc` 不会被执行）与 ARM64 原生库转译运行时；这类 HAP 支持安全解析、安装（含 ARM64 `arm64-v8a` 原生库与原始 `.so` 保留）、元数据和离线兼容性说明页，但不执行其字节码或原生库，后续版本再扩展。
- WebAbility 容器仅直接加载 HAP 内的本地 HTML/JS/CSS 静态资源，不提供完整 HarmonyOS Ability 生命周期、系统服务与 JS API 桥接；需要额外原生能力的页面可能无法完全工作。
- 鸿蒙兼容层应用默认安装于 Live 系统临时覆盖层 `/opt/nova-apps/ohos/apps/`；持久化到数据盘/用户目录依赖现有 `/opt/nova-apps` 持久化或后续版本扩展。
