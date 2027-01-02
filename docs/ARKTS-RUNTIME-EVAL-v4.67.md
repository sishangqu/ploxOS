# ArkTS / ArkUI 运行时执行可行性评估（v4.67，Mira）

日期：2027-01-03
结论先行：**ploxOS v4.67 的鸿蒙兼容层仍不能执行 ArkTS/ArkUI 字节码，也不执行 ARM64 原生库。** 当前可交付能力是安全包管理、官方 `resources.index` 多语言解码、多语言切换、ArkTS 静态诊断与批量兼容性报告；用户要求的「ArkTS 全面兼容」尚未达成。本评估给出三条技术路线的成本/风险与后续决策门槛，不把评估写成已实现。

## 1. 当前能力与客观缺口（基于官方 HAP 实测）

| 能力 | 状态 | 证据 |
|---|---|---|
| HAP 解析 / 安装 / 卸载（任意 ABI，含 arm64-v8a 原生库安全落盘） | 已实现 | v4.65 起；v4.67 回归通过 |
| 官方 Restool `resources.index` 多语言解码（default/zh/en 等） | 已实现 | Clock_Demo: 7 条字符串、5 语言；Calc_Demo: 9 条字符串、3 语言 |
| 多语言切换（API locale / UI 资源语言 / 离线预览页下拉） | 已实现 | Clock: 默认「时钟」↔ en「Clock」；Calc: 「计算器」↔「Calculator」、权限理由中英文切换 |
| WebAbility（带 Web 资源的 HAP 在内置浏览器运行） | 已实现 | v4.65/v4.66 真机回归 |
| ArkTS 静态诊断（PANDA 头、源码模块、页面、Kit、ArkUI 组件） | 已实现，仅静态 | Clock: PANDA 18260 B、5 模块、11 Kit、2 组件；Calc: 93540 B、13 模块、14 Kit、12 组件 |
| 批量兼容性报告（Markdown/JSON，只读扫描） | 已实现 | v4.67 新增 |
| ArkTS/ArkUI 字节码执行（`ets/modules.abc`） | **未实现** | `runtime.arkts=false`，启动 ArkTS 包仅打开离线兼容性说明页 |
| ARM64 / arm64-v8a 原生库执行 | **未实现** | `runtime.native=false`，`.so` 仅落盘并展示 ABI |
| OpenHarmony 系统服务（Ability 生命周期、ArkUI 渲染、分布式数据等） | **未实现** | 无 OHOS 运行时栈 |

## 2. 三条技术路线

### 路线 A：继续扩展 ploxOS 内置兼容层（当前选定）
- **可做**：更完整的归档/图标/多分辨率 `$media:` 处理、资源类型扩展（颜色/尺寸/多态资源）、HAP 签名/权限风险展示、WebAbility 能力桥接、批量报告与兼容性分级、把官方 HAP 的元数据/静态诊断做深。
- **不可做**：没有 ArkRuntime（PANDA 解释器/JIT 与 `@ohos` 系统 API 实现）和 ArkUI 渲染管线时，无法真正运行官方 ArkTS 应用界面。PANDA 字节码是 ArkCompiler 内部格式，完整解释器与系统 API 实现工作量等同于移植一个 OpenHarmony 运行时子集，不是普通兼容层可覆盖。
- **成本/风险**：低到中；可在 Debian 12 x86_64 上稳定运行；但永远达不到「ArkTS 全面兼容」的终点，只能提升包级兼容与可解释性。

### 路线 B：在 ploxOS / Debian 上集成 OpenHarmony 运行时容器
- 需要 `ark_js_runtime`/`arkcompiler`、`arkui`、`ability_runtime`、`savedata`、图形/输入服务等大量 OHOS 组件，它们默认面向 OHOS 的 musl/bionic 类环境与 init 服务模型；Debian glibc 上直接混跑 ABI、动态库、服务注册均冲突。
- 更现实的形态是独立 OHOS 用户态容器/VM，由 ploxOS 负责启动与窗口集成；这实际趋近路线 C。
- **暂不选**：缺少可验证的官方 Linux x86_64 运行时包，冒然集成会出现大量不可测依赖。

### 路线 C：QEMU OpenHarmony 虚拟机回退（用户指定的备选）
- 前期试验（v4.65 之后、v4.66 之前）：`harmony-contrib/ohos-qemu` v20261213 x86_64 2in1 镜像 + QEMU 6.2 TCG（当前云主机无 `/dev/kvm`，2 核约 4 GB）。修改 vendor fstab/userdata/cmdline 后仍只到早期 init，`/data` 报 `e2fsck ret = 8`，未取得桌面、hdc 连接或官方 HAP 运行证据。
- **可行条件**：具备 KVM 加速（或有耐心做长时间 TCG 调试）、正确的 userdata 镜像/分区表与官方镜像版本匹配；届时应把 QEMU VM 作为 ploxOS 外挂虚拟机入口（或单独交付 OpenHarmony 镜像），不假装是 ploxOS 原生兼容层。
- **风险**：当前环境无 KVM、启动时间极长、调试反馈慢；未验证前不能向用户宣称回退方案已可用。

## 3. 决策建议（本版本落地）

1. **短期继续路线 A**：符合用户「先做兼容层，不行再回退」；v4.67 已完成多语言资源与批量报告，下一步优先补齐 HAP 图标/入口/资源类型与 WebAbility 能力，提升对官方 HAP 的可解释覆盖率。
2. **设定回退触发条件**：当出现用户必须运行的核心 ArkTS 应用（如官方 Clock/Calc 的真实交互界面）且路线 A 无法在 1–2 个版本内给出可用替代时，启动路线 C 的专项验证；路线 C 必须以真实 QEMU 桌面、hdc 连接、官方 HAP 安装与运行截图作为通过标准，否则保持诚实标注不可用。
3. **不虚构运行时**：在 `runtime.arkts=false`、`runtime.native=false` 保持不变前，应用中心与预览页继续明确「ArkTS 静态诊断（不执行字节码）」「离线兼容性说明」，避免用户误以为官方应用已运行。

## 4. 后续可验证的小目标（供 v4.68+ 候选）

- HAP 图标多分辨率/多态（`$media:` 变体）优先级与尺寸标注；已验证当前官方 Clock/Calc 的 `resources/base/media/app_icon.png`（6790 B）可提取并由 `/api/ohos/icon` 返回。
- 批量报告加入签名/权限风险与资源类型统计（`$color`、`$float`、`$media`），保持只读。
- 评估最小 PANDA 字节码解析器（仅反汇编统计，不执行）用于更准确的 ArkTS 诊断；若涉及执行须单独立项评审。
- 对路线 C 做一次受控预研（需要可用 KVM 或更长 TCG 窗口），结果无论成败都归档真实日志。
