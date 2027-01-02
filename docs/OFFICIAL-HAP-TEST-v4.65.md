# 官方 OpenHarmony HAP 在 ploxOS v4.65 上的实测报告

日期：2027-01-02（+08）
测试对象：ploxOS v4.65（Kestrel）最终 ISO（SHA256 `915b61406bdc12c0a93c3565316525d9c498d71e88fe8768a1667f0dcc6ccabc`）QEMU/OVMF 真机 guest
用户问题：「兼容层可行吗，拿官方 hap 试一下」

## 结论（先说结果）

**可行，但要分两层看：**

1. **HAP 包兼容层 Phase 1 已可真实处理官方 OpenHarmony HAP**：在 v4.65 真机 guest 中完成官方 `Clock_Demo.hap`、`Calc_Demo.hap` 的注入、SHA256 校验、`inspect` 元数据解析、安全安装、应用中心展示、启动兼容性预览页、卸载与清理，全程成功，无伪造运行。
2. **完整运行官方 ArkTS 应用尚不可行**：两个官方示例都是 Stage 模型 + ArkTS 字节码（`ets/modules.abc`），不含 WebAbility 的 `resources/rawfile/*.html`；v4.65 按设计诚实标记 `runtime=arkts, supported=false`，启动时打开离线 `preview.html` 兼容性说明，而不是冒充运行了时钟/计算器界面。要真正运行这类官方 HAP，后续需要接入 ArkUI/ArkTS 运行时（或转译/容器）——工程量远大于 Phase 1，不能靠当前兼容层宣称已支持。

## 官方测试包与来源

来源：OpenHarmony 官方二进制归档仓库 `https://github.com/openharmony/applications_hap`（Gitee 镜像 `https://gitee.com/openharmony/applications_hap`）。文件由 Git LFS 存储，实际下载走 `https://media.githubusercontent.com/media/openharmony/applications_hap/master/<name>.hap`。

| 文件 | 大小 | 本地/guest SHA256 | 官方 bundle | 清单 | API | 运行时判定 |
|---|---:|---|---|---|---|---|
| `Clock_Demo.hap` | 152,216 B | `c445e1a54d8df7bb7c0d64af1cd6a4343552d1635bbd721f8d1d2a4e7343df01` | `ohos.samples.etsclock` | Stage `module.json` | min 14 / target 20 | `arkts`（`ets/modules.abc`），`supported=false` |
| `Calc_Demo.hap` | 292,281 B | `1bd47d99fae79672f9ab9cf28667120d4c4983c7980273743d43aef3b1120730` | `ohos.samples.distributedcalc` | Stage `module.json` | min 14 / target 20 | `arkts`（`ets/modules.abc`），`supported=false` |

两个包均由 OpenHarmony `compileSdkVersion 6.0.0.43` 构建，`versionName=1.0.0`、`versionCode=1000000`，主 Ability 为 `MainAbility`（`type=page`，`srcEntry=./ets/MainAbility/MainAbility.ts`）。`Calc_Demo.hap` 声明了 2 项权限：`ohos.permission.DISTRIBUTED_DATASYNC`、`ohos.permission.ACCESS_SERVICE_DM`（编译后包内 `resources.index` 未解出 reason 文本，当前显示为空）。包内未含 `META-INF/*.SF/.RSA` 签名条目，因此 `signed=false`。

## 真机 guest 操作步骤与结果

环境：复用已通过 v4.65 的 108/108 验证的最终 ISO QEMU/OVMF guest（TCG 2 核 / 2 GB / 1920×1080），guest 内 `/home/nova/下载/` 注入两份官方 HAP，串口调用 `http://127.0.0.1:8765/api/ohos` 并配合 AI 语义接口点击应用中心「鸿蒙兼容层」刷新按钮，QMP 真机截图。

1. **注入与完整性**：两份 HAP 通过串口 base64 写入 guest `/home/nova/下载/`，guest 内 `sha256sum` 与本地完全一致（见上表）。
2. **inspect（零落盘）**：`POST /api/ohos {"action":"inspect"}` 两包均 `ok=true`；正确识别 Stage 清单、bundle、厂商 `samples`、版本、min/target API、主 Ability、ArkTS 字节码、原生库为空、`runtime=arkts`、`supported=false`；`Calc_Demo` 解析出 2 项权限。图标 `icon_entry=resources/base/media/app_icon.png` 已正确定位并提取（114×114 RGBA 官方模板图标）。
3. **install**：两包均 `ok=true`，安装到 `/opt/nova-apps/ohos/apps/<bundle>/`，`meta.json` 权限 `0600`（Clock 1666 B、Calc 1843 B），`runtime_mode=preview`，生成桌面入口（`Exec=/usr/bin/nova-compat ohos <bundle>`，`X-PloxOS-Ohos=true`）；`GET /api/ohos` 返回 `app_count=2`。
4. **应用中心 UI**：打开应用中心「鸿蒙兼容层」面板并点击刷新，真机截图显示「已安装 HAP 2 个」，列表显示两条已安装的官方 HAP（bundle `ohos.samples.distributedcalc` 等，ArkTS/ArkUI 待接入徽标、兼容性提示与官方图标）。
5. **启动**：`launch ohos.samples.etsclock` 返回 `ok=true, launched=true, mode=preview, supported=false`，真实 `plox_browser.py` 进程打开 `file:///opt/nova-apps/ohos/apps/ohos.samples.etsclock/preview.html`；截图显示「entry · 鸿蒙兼容性说明」页面，包含 bundle、版本、Stage 清单、MainAbility 与「兼容性提示：检测到 ArkTS 字节码（ets/modules.abc）…」；没有时钟界面，符合 Phase 1 诚实声明。
6. **卸载清理**：API 卸载两包均 `ok=true`，最终 `app_count=0`，`/api/ohos` 应用列表为空。

## 实测暴露的兼容细节（下一版改进点）

- **官方编译资源表未解码导致应用名显示为 `entry`**：官方 `module.json` 的 `app.label="$string:app_name"`，真实字符串（如 `ArkTSClock`、`DistributeCalc`/`Calculator`）打包在二进制 `resources.index` 中，而不是明文 `resources/base/element/string.json`。v4.65 只读取明文 string.json，未解出 `$string:app_name` 时回退到 module 名 `entry`，所以应用中心两条记录和预览页标题都显示「entry」。图标解析不受影响（`resources/base/media/app_icon.png` 可读）。
- **权限 reason 为空**：同理，权限说明在编译资源表中，当前显示空字符串。
- **未签名检测**：官方示例包未带签名块，`signed=false` 为如实反映。
- **没有可运行的 WebAbility 页面**：官方示例为纯 ArkTS，不含 rawfile HTML，因此只能打开离线兼容性预览，不能进入 WebAbility 容器运行。

## 截图证据

- `37-official-hap-appcenter-v4.65.png`：真机应用中心「鸿蒙兼容层」显示已安装 2 个官方 HAP（含官方图标与 ArkTS 待接入提示）。
- `38-official-hap-clock-preview-v4.65.png`：官方 `Clock_Demo.hap` 启动后打开离线兼容性说明页（`ohos.samples.etsclock` / `MainAbility` / 兼容性提示），未冒充运行时钟应用。

## 可行性与后续路线建议

- **Phase 1 结论**：官方 HAP 的「安全解析 + 安装/卸载 + 元数据/图标/桌面入口 + 诚实兼容性预览」链路可行且已真机验证；ARM64 等任意 ABI 原生库包可安全安装保留（v4.65 已有 3 个 ABI 测试）。
- **尚不可行**：真正执行官方 ArkTS/ArkUI 应用（时钟、分布式计算器等）需要 ArkTS 字节码运行时 + ArkUI 渲染/组件系统 + Ability 生命周期与系统 API 桥接，当前兼容层不包含，不能宣称已兼容官方应用运行。
- **建议 v4.66 优先项**：为 `resources.index` 增加编译资源解析（至少解析字符串表以还原 `$string:app_name` 与权限 reason）；在无法可靠解析时回退使用 bundle 末段或更好的显示名，避免多个官方 HAP 都显示为 `entry`。之后再把 ArkTS 运行时可行性作为独立的调研/技术验证任务，不混入纯打包层版本。
