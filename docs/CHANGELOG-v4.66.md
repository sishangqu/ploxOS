# ploxOS v4.66（Lumen）更新日志

日期：2027-01-02
主题：鸿蒙 / OpenHarmony HAP 兼容层 Phase 2 —— 官方编译资源表 `resources.index` 解码与 ArkTS 字节码静态诊断（仍不执行 ArkTS/ArkUI 字节码，不虚称官方应用已运行）

## 新增

- **官方 `resources.index` 多语言解码（`desktop-v2/plox_ohos.py`）**：实现 Restool 旧版资源索引解析（128 字节版本头 + `KEYS` 多配置段 + `IDSS` 资源 ID 表 + 字符串 record 记录）：有界读取（≤8 MB）、校验文件长度/块数/偏移/记录大小，容错解析；支持默认/en-US/zh-CN/zh 等配置，按 zh-CN → zh → 默认 → 其它顺序选择字符串；解析 `$string:app_name`、Ability 标签/描述与权限 `reason`，并合并到 `resource_string_count/resource_index` 元数据。对 OpenHarmony 官方 `Clock_Demo.hap` 解析为 **`ArkTSClock` / Ability 标签「时钟」**，`Calc_Demo.hap` 解析为 **`DistributeCalc` / 「计算器」/ 权限说明「允许不同设备间的数据交换」**，不再把 `$string:app_name` 回退为 module 名 `entry`；索引损坏/非 Restool 时安全忽略并回退明文 `resources/base/element/string.json` 或 bundle 短名。
- **ArkTS 字节码静态诊断（不执行）**：读取 `ets/modules.abc`，识别 `PANDA` 魔数、字节码大小、源码模块路径（如 `ohos.samples.etsclock/entry/ets/pages/Index`）、`@ohos` / `@system` 系统 Kit 导入（如 `@ohos.app.ability.UIAbility`、`@ohos.data.distributedKVStore`、`@ohos.router` 等）与 ArkUI 组件/装饰器 token（`Column/Text/Button/Image/Canvas/...`）；解析 `$profile` 页面清单（`main_pages.json` → `pages/Index`）。诊断结果写入 `meta.json` 的 `arkts_info`、`pages_declared` 并进入已安装应用列表；`arkts_info.executable=false`、`analysis=static_metadata` 明确表示仅静态元数据，不执行字节码。
- **离线兼容性报告升级**：`preview.html` 新增「ArkTS 静态诊断（不执行字节码）」面板（字节码入口/大小/格式、声明页面、源码模块、系统 Kit、ArkUI 组件、执行状态），包信息新增「官方编译资源表」（已解码条数）与「声明页面」；修正后的官方应用名/中文 Ability 标签/权限说明显示在标题、Ability 表与权限 chips 中；保留「兼容性提示」，不冒充已运行原生 ArkTS 应用。
- **应用中心「鸿蒙兼容层」Phase 2 展示**：`shell/app.js` 检测结果卡新增「资源解析」（官方编译资源表已解码 N 条字符串）与 ArkTS 静态诊断摘要（格式/字节数/源码模块数/声明页面/系统 Kit/ArkUI 组件）；状态摘要文案升级为「Phase 2 · 官方编译资源解析 + ArkTS 静态诊断 + WebAbility 容器」，并继续明确「原生 ArkTS / ArkUI 尚未接入（已支持官方资源解码与 ArkTS 静态诊断）」。
- **能力声明与状态**：`GET /api/ohos` 升级 `version=4.66`、`codename=Lumen`、`phase=phase2`，`runtime` 新增 `resource_index=true`、`arkts_introspection=true`（仍保持 `arkts=false`、`native=false`）；`/api/ai/capabilities.ohos_compat` 同步 `phase=phase2`、`resource_index=true`、`arkts_introspection=true`、`arkts_runtime=false`、`native_runtime=false`；端点数量保持 33 项。
- **版本统一**：源码、shell、`nova-compat`、`update.json`、`/etc/os-release`、`/etc/issue` 全部更新为 **v4.66 / Lumen**，shell JS/CSS/HTML 与 `.gz` 成对重建。

## 改进

- **对官方 HAP 的兼容体验**：官方示例包的应用名从 `entry` 修正为官方名称（ArkTSClock/DistributeCalc），Ability 列表、权限说明本地化为中文，图标仍从 `resources/base/media/app_icon.png` 提取；检测结果与已安装卡片信息与官方包一致。
- **安全边界**：二进制索引、PANDA 字节码与 profile 解析均做大小/边界/异常保护，任何异常只影响该字段并回退，不执行任何 HAP 代码。
- **兼容层路线**：根据用户「先做兼容层，不行再回退」指示，本版本继续投入原生鸿蒙兼容层；QEMU OpenHarmony 虚拟机仅作为未来若无法满足全面 ArkTS 兼容时的回退备选，不进入本版本 ISO，也不做未经验证的兼容声明。

## 兼容与回归

- 保留 v4.65 鸿蒙 HAP 兼容层 Phase 1 全部能力：安全解析/校验、任意 ABI（含 ARM64 `arm64-v8a`）原生库安全落盘、安装/覆盖/卸载、WebAbility 真实浏览器运行、ArkTS/原生库包诚实预览、桌面入口/图标接口；保留 v4.64 AI 多会话、v4.63 计划确认/取消、v4.62 多标签/批量重命名、v4.61 批量复制/移动/拖拽、v4.60 搜索/属性/回收站、v4.59 此电脑/存储卡片轮播及主桌面/灵动岛等既有功能。
- 新增 `tests/test_v466_ohos_phase2.py`：合成旧版 `resources.index` 多语言解码与 zh-CN 优先级、PANDA 头 ArkTS 静态诊断（PANDA 头/模块/Kit/组件/页面）、损坏索引回退、Phase 2 预览页断言、状态/版本断言；设置 `PLOXOS_OFFICIAL_HAP_DIR` 时验证官方 Clock/Calc HAP 真实解析；全量单测结果与真机验证详见 `REPORT-v4.66.md`。

## 已知限制

- **原生 ArkTS / ArkUI 字节码执行与 ARM64 原生库运行时仍未接入**：`ets/modules.abc` 仅被静态扫描，不执行；ArkTS 包启动仍是离线兼容性说明页，不是官方应用界面。完整的 ArkTS/ArkUI 全面兼容需要 OpenHarmony ArkRuntime/ArkUI/系统服务栈，工作量不等同于普通兼容层；若后续评估无法在可接受成本内达成，将按用户指示回退评估 QEMU OpenHarmony 虚拟机方案。
- `resources.index` 解码针对 Restool 旧版格式（Restool 6.0.0.001）；更新版本的新格式索引将安全回退到明文资源或 bundle 短名，后续版本可扩展。
- ArkTS 静态诊断基于字节码字符串表启发式识别，可能包含误报/漏报，仅用于兼容性说明，不代表运行时支持矩阵。
