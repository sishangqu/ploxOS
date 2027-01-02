# ploxOS

ploxOS 是一个可启动的 x86_64 Linux 桌面系统，基于 Debian GNU/Linux 12 (bookworm)，带有自行编写的全屏 WebKitGTK 桌面、文件管理器、图片/视频/音乐播放器和安装器。

> 本项目由 **NovaOS** 更名为 **ploxOS**。为了兼容已有镜像、安装器和持久化数据，内部仍保留 `nova` 用户、`/usr/lib/novaos` 路径及 `NOVAOS-DATA` 分区卷标；这些是兼容命名，不影响产品名。

## 当前基线

- 产品名：**ploxOS**
- 桌面版本：**v4.67 · Mira**
- v4.67 更新：鸿蒙 / OpenHarmony HAP 兼容层 **Phase 2.5**——在 v4.66 官方 `resources.index` 解码与 ArkTS 静态诊断基础上，新增**多语言资源解析与切换**（`default / zh-CN / zh / en / en-US`，覆盖 `/api/ohos` inspect `locale/lang` 参数、应用中心鸿蒙面板「资源语言」下拉与离线预览页 `#localeSel`，支持语言前缀匹配与未知语言回退默认；官方 `Clock_Demo.hap` 可显示「时钟」↔「Clock」，`Calc_Demo.hap` 可显示「计算器 / 允许不同设备间的数据交换」↔「Calculator / Allow data exchange between different devices」）；新增**批量 HAP 兼容性报告**（`POST /api/ohos {action:"report"}` 与鸿蒙面板「生成并保存报告」：扫描目录或路径列表最多 40 个 `.hap`，逐包静态只读检测并汇总 Markdown/JSON，保存到 `~/Desktop/ploxOS-HAP-compat-report.{md,json}` 0644，损坏包记录失败不中断，不执行任何 HAP 代码）；完善图标/媒体元数据（`icon_entry`、`icon_size`、`media_icon_count` 与 `/api/ohos/icon` 6790B PNG）；`/api/ohos` 状态升级 `phase2.5`、`multilocale=true`、`batch_report=true`，仍诚实保持 `arkts=false`、`native=false`（原生 ArkTS/ArkUI 运行时与 ARM64 原生库执行尚未接入）；新增 `docs/ARKTS-RUNTIME-EVAL-v4.67.md` 评估兼容层继续扩展、Debian 集成 OHOS 运行时与 QEMU OpenHarmony 虚拟机回退三条路线；新增 `tests/test_v467_ohos_phase25.py`；全量 **191 项单测**（2 项可选跳过）与最终 ISO QEMU/OVMF 真机验证 **125/125 项检查通过**（42 张 1920×1080 截图），重建 zstd-12 squashfs、ISO、zip 与分卷
- v4.66 更新：鸿蒙 / OpenHarmony HAP 兼容层 **Phase 2**——`desktop-v2/plox_ohos.py` 新增官方编译资源索引 `resources.index` 有界解码（Restool 旧版格式：`KEYS` 多语言配置 + `IDSS` 资源表 + 字符串记录，按 zh-CN → zh → 默认优先级选择），官方 `Clock_Demo.hap` / `Calc_Demo.hap` 可正确解析为 `ArkTSClock` /「时钟」与 `DistributeCalc` /「计算器」及权限说明「允许不同设备间的数据交换」，不再回退 `entry`；新增 `ets/modules.abc` **ArkTS 字节码静态诊断（不执行）**：PANDA 格式/字节数、源码模块列表、`$profile` 声明页面、`@ohos`/`@system` Kit 导入与 ArkUI 组件/装饰器识别，写入 `meta.json` 并展示于检测结果卡和离线 `preview.html`「ArkTS 静态诊断（不执行字节码）」面板；`/api/ohos` 升级 Phase 2 / v4.66 Lumen，`runtime.resource_index=true`、`arkts_introspection=true`，仍诚实保持 `arkts=false`、`native=false`（原生 ArkTS/ArkUI 字节码与 ARM64 原生库运行时尚未接入，ArkTS 包仍为离线兼容性说明预览）；保留 v4.65 Phase 1 全部能力（安全解析/安装/卸载、任意 ABI 含 ARM64 原生库安全落盘、WebAbility 兼容运行、桌面入口/图标接口）。新增 `tests/test_v466_ohos_phase2.py`（含官方 HAP 可选测试）
- v4.64 更新：AI 提问窗口升级为本地多会话对话中心——新增 `GET/POST /api/ai/sessions`（`create/save/append/rename/pin/activate/delete/clear`），会话原子写入 `~/.config/ploxos/ai-sessions.json`（0600，最多 30 个对话 / 每对话 100 条消息 / 单条 8000 字符），置顶优先、最近更新排序、关键词搜索标题与全部消息；AI 提问窗口新增「对话 N」按钮与当前对话标签，面板支持新建对话、切换（加载该会话历史并清空待确认计划卡片）、置顶/取消置顶、内联重命名、删除（删当前自动回退到下一会话，删空自动新建）、搜索过滤与导出当前对话 Markdown；旧版单会话 `nova.ai.history` 首次打开自动迁移，单会话消息保留上限 20 → 40（发送模型仍取最近 20 条）；后台任务完成/取消/失败通知按任务发起会话投递（非当前会话用 `append` 不切走当前对话）；`ai_capabilities.endpoints` 增至 **32 项**，新增 `agent.sessions` / `agent.session_persistence`；173 项单测与最终 ISO QEMU/OVMF 真机 81/81 检查通过，重建 zstd-12 squashfs、ISO、zip 与分卷。
- v4.63 更新：AI 操作层新增「先计划、再确认、可取消」闭环——新增只读 `POST /api/ai/plan`（规则命中走 PloxIR 确定性展开 4 步，未命中回退 3 步模型动态计划；返回 `plan_id`、来源、步骤、写入数、预计影响与风险，不加载模型、不创建任务、不写历史、不改文件）；AI 提问窗口操作模式新增「先预览计划」开关，发送后展示执行计划卡片（逐步只读/写入 · 中风险标签、目标路径、预计影响），点击「确认执行」才用一次性 `plan_id` 进入隔离 AI 工作台（任务来源 `plan -> 计划确认`），点击「取消计划」仅清空本地待确认计划且零副作用；新增 `POST /api/ai/operate/cancel`，主桌面任务卡、AI 提问窗口与 AI 工作台可取消运行中任务（终止代理进程、状态 `cancelled`、写入历史、未落盘文件不会继续写入）；`ai_capabilities.endpoints` 增至 **31 项**；169 项单测与最终 ISO QEMU/OVMF 真机 70/70 检查通过，重建 zstd-12 squashfs、ISO、zip 与分卷。
- v4.62 更新：文件管理器补齐「多标签页 + 批量重命名」——支持 Ctrl+T 新建标签、Ctrl+W 关闭标签、Ctrl+Tab / Shift+Ctrl+Tab 切换、点击标签切换与「复制标签」把当前路径打开为新标签；每个标签独立保存当前路径、后退/前进历史、搜索关键字（含递归）、排序与隐藏文件视图，关闭非活动标签保持当前路径，关闭最后一个标签保留当前目录并重置为单标签空态；多选后可通过工具栏或右键打开批量重命名弹窗，支持「查找替换 / 前缀后缀 / 连续编号（起始值 1–8 位/保留扩展名）」三种模式与实时旧名→新名预览，空名/非法字符/重复目标名/目录内已存在同名项目即时提示并禁用应用；新增 `POST /api/fs/batch-rename`（显式 `items` 或 `mode+paths+preview`，单批 200 项，全量预检非法名/重名/软链/受保护路径/父目录不可写/同名冲突，同批交换与链式改名允许，先同目录临时名两阶段 rename、失败回滚并逐项返回结果），`ai_capabilities.endpoints` 增至 **29 项**；164 项单测与最终 ISO QEMU/OVMF 真机 52/52 检查通过，重建 zstd-12 squashfs、ISO、zip 与分卷。
- v4.61 更新：文件管理器升级为「批量操作 + 剪贴板 + 拖拽 + 快捷键」——支持 Ctrl/Shift 多选、Ctrl+A 全选、Esc 清除，工具栏/右键/批量栏可批量复制、剪切、复制路径、移入回收站，侧栏回收站支持多选、批量恢复与批量永久删除；新增剪贴板 Ctrl+C/Ctrl+X/Ctrl+V 跨目录/跨卷复制与移动（同卷 rename，跨卷先复制到 `.ploxos-stage-<hex>` 校验成功再删除源），拖拽行到文件夹、侧栏快速访问或已挂载磁盘完成移动，按住 Ctrl 拖拽复制；目标同名时弹出冲突选择（保留两者自动重命名 / 跳过 / 覆盖确认 / 取消），批量接口逐项汇报成功失败；快捷键 ↑↓/Shift+↑↓、Enter、F2、Delete、Ctrl+C/X/V、Ctrl+A、Esc、Backspace；新增 `POST /api/fs/batch`（trash/copy/move，`conflict` 策略）与 `POST /api/fs/trash/batch`（restore/delete），严格拒绝软链源、受保护路径、自身子目录与覆盖源；修复自动锁屏「永不」被桌面外壳过期偏好写回、AI 语义组合键 `ctrl+x/c/v` 不解析与 WebKitGTK 原生拖拽不稳定问题；159 项单测与最终 ISO QEMU/OVMF 真机 43/43 检查通过，重建 zstd-12 squashfs、ISO、zip 与分卷。
- v4.60 更新：文件管理器升级为「文件操作与目录搜索」——在「此电脑」多磁盘视图与逐层深入目录的基础上，新增目录内即时搜索（300ms 防抖、Esc 清空、可切换含子文件夹递归搜索）、按名称/大小/修改时间/类型升降序排序与显示隐藏文件开关；工具栏/右键菜单支持新建文件夹、新建文本文件、重命名（拒绝非法名、同名冲突不覆盖）、复制路径与属性弹窗（名称/类型/大小/修改时间/权限/所有者/挂载卷/完整路径）；删除改为移入回收站 `~/.local/share/ploxOS/Trash`（`items/<id>/<原文件名>` + 0600 原子 `index.json` 记录原路径/时间/大小），侧栏「回收站」支持列表、恢复（不覆盖原位置）、单条永久删除与清空；后端新增 `GET /api/fs/properties`、`GET /api/fs/trash/list`、`POST /api/fs/trash`、`/api/fs/trash/restore`、`/api/fs/trash/delete`、`/api/fs/trash/empty`、`POST /api/fs/properties`，扩展 `/api/fs/list` 支持 `hidden/q/sort/order/recursive/limit`，`/api/fs/mkdir`/`touch`/`rename` 加入严格路径校验（`/home/user`→`/home/nova` 归一化、拒绝 `..`/NUL/非法名/受保护目录、realpath 防软链逃逸、不覆盖已有目标）；旧 `/api/fs/delete` 保持 AI 适配器永久删除语义；`ai_bridge.js` 增加 DOM 变更观察加速语义目标刷新；154 项单测与最终 ISO QEMU/OVMF 真机 37/37 检查通过，重建 zstd-12 squashfs、ISO、zip 与分卷；修复 `/etc/os-release` 等系统版本标识统一到 4.60 / Wisp。
- v4.59 更新：文件管理器升级为 **Windows 风格「此电脑」磁盘视图**——新增 `GET /api/storage/volumes`（别名 `/api/fs/volumes`）列出系统盘、数据盘、可移动盘、Live 卷与未挂载分区/整盘，提供真实容量/已用/剩余/百分比、文件系统、设备、只读与挂载状态（过滤 zram/swap 伪磁盘）；文件管理器默认打开「此电脑」，左侧快速访问 + 磁盘卷导航，右侧设备与驱动器卡片，支持后退/前进/上一级/此电脑/刷新与可点击面包屑，双击文件夹逐层深入（`此电脑 › 系统盘 › home › nova › Desktop`、`此电脑 › DATA › 文档 › ploxOS资料`），未挂载卷点击调用 `/api/disk/mount` 挂载后自动打开；桌面「存储」卡片改为 6 秒轮播全部磁盘卷（圆点/←→ 切换，不再固定根盘），点击打开当前卷或挂载未挂载卷；`GET /api/ai/history` 支持 `q/status/limit` 筛选与全量统计，新增 `POST /api/ai/history/delete` 单条删除，历史记录新增唯一 `history_id` 修复重复任务 id 串条，AI 工作台历史面板支持搜索/状态筛选/统计/详情展开/重跑/删除；148 项单测与最终 ISO QEMU/OVMF 真机 34/34 检查通过，重建 zstd squashfs、ISO、zip 与分卷。
- v4.58 更新：新增 **AI 任务历史记录与一键重跑**——任务结束（done/error/cancelled）自动把目标、状态、进度、起止时间、摘要、错误与步骤快照持久化到 `~/.config/ploxos/ai-history.json`（0600，原子写入，最多保留最近 30 条并自动淘汰最早记录；文件损坏自动重置，写入失败不影响主任务）；新增 `GET /api/ai/history` 与 `POST /api/ai/history/clear` 接口；AI 工作台左侧任务面板新增可展开/收起的「任务历史」列表（状态/时间/目标/摘要 + 重跑/清空）；主桌面任务卡在空闲或任务完成后显示最近一次结果摘要与「再运行一次」按钮，重跑经 `/api/ai/operate {goal, source:"history"}` 重新进入统一五阶段流程，并保留发起来源 `ai_chat`/`history` 与任务 ID；140 项单测与最终 ISO QEMU/OVMF 真机验证（两次规则任务完成、历史来源 ai_chat/history、清空落盘）通过，重建 squashfs、ISO、zip 与分卷。
- v4.57 更新：修复真实镜像中 AI 任务保存失败（guest 家目录属主与 `/home/user -> /home/nova` 兼容软链接、服务端 `/home/user` 路径归一化、编辑器保存结果校验）；默认只保留「桌面 1」+「AI 工作台」两个工作桌面，并自动迁移旧 4 桌面默认配置；AI 提问窗口默认在主桌面打开，主桌面 AI 窗口新增实时任务卡，灵动岛精简显示 AI 任务进度与当前步骤；为「写一段自我介绍」「打开浏览器 B 站」补充确定性 PloxIR 规则，避免 0.8B 小模型猜错路径或误选命令；规则命中的任务免等待 0.8B 模型加载直接执行；`ai_bridge.js` 的命令轮询缩短到 150ms，任务激活态 `open_app` 先异步创建 AI 窗口并立即回传确认，`waitAppReady` 延长到 12 秒，`plox_agent.py` 动作/HTTP 超时提升到 11/16 秒，`plox_ai.wait_result` 上限提升到 12 秒，解决低配/TCG 环境下首个编辑窗口加载慢导致的「等待前端确认超时」；同步 rootfs、squashfs、ISO、zip 与分卷，完成 QEMU/OVMF 真机验证。
- v4.56 更新：内置模型升级为 **PloxAI-0.8B-v13F5 · Q4_K_M**（约 505 MB，32K 上下文）；AI 提问窗口新增联网搜索三态（自动/开启/关闭）、按需深度思考、来源卡片与引用角标；新增 `/api/ai/search`、`/api/ai/web_fetch`、`/api/ai/capabilities` 接口与浏览器语义动作 web_search/web_fetch，语义动作扩至 **25 个应用 / 226 个动作**，RAG 索引 **294 条文档 + 4 条种子轨迹**；合并 `plox_guard` 结构化动作约束与 `plox_traj` 成功轨迹检索；118 项单测与 QEMU/OVMF 真机验证通过，重建 squashfs、ISO、zip 与分卷。
- v4.55 更新：AI 操作层统一为固定 **五阶段流程**（自然语言→工程语言 PloxIR v2 → 判定步骤 → 选取命令分步执行 → 分步检查/自动修复/收尾 → 总结），覆盖简单、日常、中等自动化、复合任务、批量设置与写文章；规则、模型生成与自适应 RAG 三路编译统一接入 `plox_flow.py`，修复 v4.54 暴露的工具格式识别、summary 完成 JSON、计算表达式、壁纸/文件管理误判与文章内容问题；同步重建 squashfs、ISO、zip 与分卷。
- v4.54 更新：系统内置本地模型替换为微调版 **PloxAI-0.5B-v7 · Q4_K_M**（约 380 MB，基于 Qwen2.5-0.5B-Instruct 第 7 阶段；原版 Q4_0 保留为模型库可下载回滚项）；AI 操作层补齐 **25 个内置 Web 应用 / 219 个语义动作 / 17 个 Agent 工具**；操作模式默认启用离线 **RAG 系统工具库**（`plox_rag.py` + 282 条文档索引）与 **PloxIR v1 自然语言→工程语言**（`plox_ir.py`，`--rag --ir-mode auto`）；新增桌面整理、代码壁纸、浏览器标签页清理与链接清单、系统状态报告、截图、卡片 HTML、大文件清单、音乐控制等语义动作；同步更新 rootfs、GRUB/ISOLINUX/EFI 引导菜单与发布镜像。
- v4.52 更新：AI 隔离工作台语义接口从 6 个内置应用扩展到全部 **23 个内置 Web 应用**（设置、文件、编辑器、终端、计算器、关于、应用市场、应用中心、保密箱、文件互传、图片、PPT、音乐、视频、磁盘、安装器、打印、开发者、系统保护、默认应用、网络、兼容层、AI 提问）；新增 `GET /api/ai/app_actions` 与 `desktop-v2/shell/ai_adapters.js`；重写 `ai_bridge.js` 精细 UI 接口（click 右键/双击/三击/修饰键/相对坐标/长按、hover、pointer、drag、wheel、scroll_to、key 真实编辑、focus、set_checked、下拉 select_by、wait_for 规则）；`plox_agent.py` 增至 15 个工具并压缩上下文保留开关/下拉状态；26 项单测、宿主全应用回归与 QEMU/OVMF 真机验证通过。
- v4.51 更新：AI 工作台新增常驻「AI 提问窗口」（进入 AI 工作台自动创建，离开/结束即销毁）；本地模型「对话模式 / 操作模式」切换；模型库支持 GGUF 直链下载、本地导入、切换/删除与推荐模型；支持 OpenAI 兼容 API 配置、测试与调用；优化 Qwen2.5-0.5B 操作模式与小模型超时；14 项单测、宿主真实模型与 QEMU/OVMF 真机闭环验证通过。
- v4.50 更新：新增隔离式 AI 工作台与 AI 操作层（固定工作桌面末尾、按需启动零空闲占用、任务态隔离、6 个内置应用语义接口、极简自研 Agent `plox_agent.py`、宿主可切换查看任务与窗口）。
- v4.49 更新：Vega 稳定维护版：全系统固定 24 小时制（移除 12 小时开关；顶栏 / 锁屏 / 桌面时钟 / 灵动岛 / 任务栏一致；日期和时间手动输入改为 YYYY-MM-DD + HH:MM:SS 24 小时文本框）；系统更新改为应用内下载 ploxOS 分卷（.zip.001/.zip.002）→ 自动合并 → Release SHA256 校验，支持 Range 断点续传、进度条与取消，不再跳转失效的 .iso 直链；窗口首次点击在 iframe pointerdown 捕获阶段聚焦，内部 focus 消息不再重复抢焦；应用沙箱接入 bubblewrap 挂载命名空间（禁止文件 / 仅主目录 / 全部文件）并保留断网隔离与自动回退；修复设置说明内联图标过大。蓝牙、真休眠、双供电与 HP 打印仍需真机验证。
- v4.48 更新：Vega 灵动岛修正版：修正灵动岛折叠时圆点偏上偏左的问题（隐藏的快捷面板与媒体控制不再参与布局，圆点严格居中）；灵动岛随壁纸主色动态取色，折叠/展开/AI/媒体/通知/快捷面板统一使用与壁纸协调的玻璃底色、描边与辉光，圆点强调色融合当前色系与壁纸主色；无壁纸时跟随当前色系。
- v4.47 更新：Vega 壁纸、色系与通知中心版：设置新增「桌面与壁纸」，支持上传 JPG / PNG / WebP 背景图（自动压缩到 1920×1080 内、可调壁纸压暗 0~55%）与 8 种色系（极光蓝 / 海盐青 / 森野绿 / 樱花粉 / 暮光紫 / 琥珀暖阳 / 玫瑰金 / 曜石灰）；底部任务栏恢复红色「↻ 应用」应用重启按钮；应用通知统一聚合到系统通知（来源识别、1.2 秒去重、最多 80 条）；点击任务栏右下角时间弹出时钟 + 通知面板（秒级时钟、日期/天气、通知列表、全部清除、未读红点、Esc 关闭）；顶栏移除网络连接显示；后端新增 `/api/extras/wallpaper`、`/api/extras/wallpaper/image`、`/api/extras/notifications`。
- v4.46 更新：Vega Win11 任务视图版：工作桌面升级为 Win11 风格全屏任务视图——柔焦模糊桌面背景、当前桌面窗口真实截图缩略图卡片（最小化窗口图标占位）、底部一排桌面缩略图与「新建桌面」卡片；支持拖拽窗口卡片到目标桌面、点击窗口选中后点击目标桌面放置，窗口布局面板新增「移动到工作桌面」；桌面卡片悬停 ⋯ 或右键可重命名 / 左移 / 右移 / 删除，最多 12 个桌面；移除顶栏锁定按钮、顶栏与任务栏应用重启按钮（保留 Ctrl+Alt+L / Ctrl+Alt+R 快捷键）；后端新增 `/api/workspaces/move_window` 与 `window_move` 命令，原生 X11/Wine 窗口同步隔离迁移。
- v4.45 更新：Vega 工作桌面版面版：任务栏左下角只保留一个工作桌面按钮（带当前桌面编号徽标）；点击后从按钮位置向右上角拉出 3×4 工作桌面版面，最多 12 个工作桌面，支持点击切换、新建（含空位新建与命名）、重命名、删除（至少保留 1 个，窗口自动迁移到相邻桌面）与排序（前移/后移），管理模式下显示改名/删除/排序控件；工作桌面状态与排序通过 `workspace_sync` 实时同步到 Web 窗口管理器和原生 X11/Wine 窗口；后端新增 `/api/workspaces/add|rename|delete|reorder` 并持久化到 `workspaces.json`；修复版面窗口 `set_resizable(False)` 导致面板 1×1 不显示、GTK `move_resize` 不存在与焦点误关闭问题。
- v4.44 更新：Vega 多工作桌面：新增 4 个独立工作桌面（工作桌面 1–4），每个桌面拥有独立窗口集合与焦点；底部任务栏左下角新增多工作桌面切换器（工作桌面图标循环切换 + 1–4 编号按钮直接点选，当前桌面蓝白高亮）；Web 窗口按工作桌面隔离显示，原生 X11/Wine 窗口通过 XIconifyWindow + wmctrl 隔离与恢复；后端持久化当前桌面并通过命令队列 0.4s 内同步；支持 Alt+Shift+PageUp/PageDown 快捷键与切换 HUD；窗口菜单、自动铺屏、最小化/关闭全部均按当前工作桌面生效。
- v4.43 更新：Vega 灵动岛增强：重做顶部灵动岛弹性动画与文本切换，新增快捷控制面板（AI 助手 / 音乐 / 控制中心 / 锁屏）与 7 秒自动收起、系统通知分色上岛、统一音乐/视频媒体控制（上一首 / 播放暂停 / 下一首 / 可拖动进度）、AI 加载进度条与就绪后隐藏，以及思考时小圆点变成会眨的双眼；修复关闭媒体窗口后灵动岛残留。同时汇总 v4.30 以来升级：Windows 风格窗口三键与最大化内嵌分屏面板、内置 PPT/PPTX 查看器、Wine 11.10 双击启动与兼容层面板、任务栏图标修复与上浮高亮、默认 1920×1080 布局与鸿蒙风格控制中心。
- v4.33 更新：Breeze：浏览器从 Firefox ESR（约 271 MB）替换为从源码编译的 NetSurf 3.10（GTK3，自带排版引擎，体积小、启动快）；新增 ploxOS 本地起始页与 plox-browser 启动器，支持启动参数传 URL；启动面板、任务栏窗口图标、窗口列表与应用中心全部适配 NetSurf；移除旧 Firefox 强制沉底规则，应用市场保留 Firefox ESR 供按需安装。
- v4.32 更新：Lumina：默认分辨率调整为 1920×1080；重排主屏为两行四列（时钟 2 列 + 性能/存储 / 快捷/天气/日历/便签），收紧留白并居中卡片内容；删除顶栏页名、「系统已就绪」、运行时长/内核胶囊、天气来源与主屏说明等冗余文字；设置中心新增「默认桌面」，可选择开机进入主页（小组件）或桌面（文件图标），配置持久化到 `desktop.json`。
- v4.31 更新：Nexus：Wine 兼容层深度融合（run-win 自动登记为桌面应用并显示在应用中心/任务栏，支持扫描前缀程序、手动登记与移除，原生 X11/Wine 窗口纳入任务栏分组与聚焦/最小化/关闭）；修复多窗口左右+上下组合分屏二次对半切分与越界，最小化窗口不参与自动铺屏，原生拖拽磁贴以指针位移判定并贴合工作区；控制中心改为鸿蒙风格卡片，顶栏开关鼠标悬停展开、停留/闲置过期自动收回，新增蓝牙快捷开关、锁屏与亮度百分比。 真实 QEMU 中验证 Wine 应用自动进入应用中心、控制中心悬停展开与过期收回、组合分屏及原生窗口任务栏联动。
- v4.29 更新：移除旧版 Debian Wine 8.0 全套包与 winetricks 旧包，接入 WineHQ 官方仓库安装 **WineHQ Staging 11.10**（`winehq-staging 11.10~bookworm-1`，amd64 + i386 双架构）并保留 `winetricks` 组件安装能力；清理 APT 缓存/索引、无用文档手册、非中英 locale、重复 initrd 与 `/boot/firmware` 备份；真实 QEMU 桌面终端验证 `wine --version` = `wine-11.10 (Staging)`。镜像由 3.12 GB 降至 2.93 GB（约 -198 MB）。
- v4.28 更新：rootfs 预装 BlueZ 5.66 蓝牙（bluez/rfkill，启用 bluetooth.service）与 Wine 8.0（wine64 + wine32:i386）、winetricks、7zip；在真实 QEMU 虚拟机中实测 Windows 版微信 4.2.1 静默安装成功（安装返回码 0，需将 Wine 前缀放到数据盘以避开低内存 Live overlay 限制），启动阶段受 Wine 8 与微信 crashpad_handler 兼容性限制，详见 docs/RELEASE-v4.28.md。
- v4.28 · Nexus 更新：窗口分屏布局锁/最小化不参与铺屏/拖拽防抖与磁吸预览/置顶置底；Wine 组件面板、前缀隔离备份与 PE 32/64 位检测；保密箱审计日志、空闲强锁、防爆破与流式加密；互传网卡端口设置、断点续传与文件夹打包；WebKit 内存回收与后台服务降频；插电/电池电源策略、独立锁屏壁纸、动画细分开关与高刷同步；蓝牙完整面板、CUPS 打印机（HP M132a）、手绘板；全局媒体控制器、视频字幕/倍速/画中画、系统监视器/日志/开发者面板、配置导入导出、自身更新检测、可选 Wayland 会话与共享内存状态快路径。
- 多窗口与分屏（v4.28）：每个内置应用在独立窗口中运行，右上角提供 左分屏 / 右分屏 / 上半屏 / 下半屏 / 四分屏（点击在左上·右上·左下·右下四角轮换，循环后取消）/ 最大化还原 / 最小化 / 关闭共 8 个按钮；左右分屏、上下分屏可组合，其余窗口自动填入剩余区域；打开 2 个及以上应用自动铺屏（2 列 / 3 列 / 2×2 / 3 列网格）；顶栏「窗口管理」提供自动铺屏、四分铺屏（1 窗最大化、2 窗左右、3 窗左+右上下、4 窗 2×2）、最小化全部与关闭全部及逐窗操作；`Alt+Shift+方向键` 左右上下分屏，`Q` 四分屏，`M` 最大化，`N` 最小化。
- 独立 AI 助手（v4.28）：去除 AI 陪伴侧栏与右侧拉手，AI 助手只在独立窗口中运行（顶栏星形按钮、桌面图标或点击灵动岛打开），与本机 Qwen2.5-0.5B-Instruct 离线对话；与灵动岛联动：模型加载进度条、就绪后隐藏进度条、提问思考时圆点变成会眨的小眼睛。
- 主题实时同步（v4.25+）：在设置中切换深色/浅色或动画档位后，已打开的全部应用窗口即时同步，无需重开。
- 冷启动加速（v4.24）：GRUB/ISOLINUX 等待 5s → 1s；精简 ModemManager、smartmontools、cron 等 7 个非必要服务；`nova-session` 去掉 7 秒固定 sleep 与关键路径冗余探测，端口探测后立即显示 Web 桌面，任务栏/贴靠/手势并行启动，输入法延后 5 秒加载；服务端预热认证探测与首屏 gzip 缓存；前端首帧优先渲染。
- 开机桌面显示顺序（v4.24）：先用壁纸同色底铺屏，桌面内容先出、顶栏与灵动岛淡入，底部任务栏等前端双 rAF 真实首帧信号（`/api/shell/ready`）后滑入，15 秒 `load-finished` 长兜底，不再先显示任务栏与空白桌面；`xsetroot` 移到 `xrandr` 后消除启动黑带。
- 流畅度（v4.24）：性能统计按阈值/120 秒节流（消除每 8 秒整页重绘尖峰）、去大半径阴影、时钟按分钟去重、隐藏登录页停止秒级重绘、`xprop -spy` 实时切换桌面、开启平滑滚动、默认精简动画取消卡片悬停位移并增加 `contain` 与合成层；同环境实测空闲 WebKit CPU 由 36%~55% 降至 0%~6%。
- 架构：x86_64
- 启动：UEFI（Live ISO），安装版写入 UEFI 引导
- 基础：Debian GNU/Linux 12 + Linux 6.1
- 桌面：WebKitGTK + Python 后端 + 原生 HTML/CSS/JS
- 本地 AI：PloxAI-0.8B-v13F5（Q4_K_M，约 505 MB）+ llama.cpp，完全离线，AVX2 自动加速；AI 操作层含 RAG 工具库与 PloxIR 自然语言工程语言

## 功能

- 自定义全屏桌面、Dock、控制中心、实时性能卡片、深浅色主题。
- 文件管理器按类型打开文件：图片、视频、音乐、文本/代码、PDF、文档、表格、压缩包分别处理；不再把所有文件都送进文档编辑器。
- 默认应用管理：可在文件管理器或设置页为每类文件选择处理器，配置保存在当前用户目录。
- 内置图片查看器、视频播放器、音乐播放器；音乐播放时灵动岛上岛显示曲名、播放状态、上一首/播放/下一首和进度条，最小化或切到其他窗口仍继续后台播放。
- 视频自定义全屏，不依赖 WebKitGTK 原生全屏，避免进入全屏后黑屏；支持 `F` 进入、`Escape` 退出。
- 顶部灵动岛：无应用时收缩；打开应用显示应用名；音乐播放后显示曲名、播放状态、上一首/播放/下一首和进度条。
- 主屏只保留最近使用的 4 个应用，其余统一进「全部应用」，不再铺满桌面。
- 所有应用面板右上角有真正的关闭 ❌：关闭应用并清空面板内容；清空对话/清屏改用垃圾桶图标。
- 控制中心点击空白、失焦、15 秒无操作都会自动收回；右下角悬浮恢复键闲置会自动缩小。
- Wine 兼容层修复：自动识别 Debian multiarch 库布局，安装过程实时显示进度，结束时用 `wine --version` 验证。
- 本地 AI 助手：顶栏星形按钮或“AI 助手”应用打开；内置 PloxAI-0.8B-v13F5（Q4_K_M）在本机 CPU 推理，可按需联网搜索并附来源，不上传对话。
- Live 运行 + 安装到磁盘；GPT 三分区（EFI、根分区、数据分区），`/home`、`/opt` 通过数据分区持久化。
- 安装器支持大容量磁盘，`blockdev` 失败时回退 `lsblk` 和 sysfs，避免把 21.5GB 磁盘误报成“小于 8GB”。
- 网络：NetworkManager 状态、真实错误、一键修复、重启 NM；`nova` 已加入 `netdev` 组并配置 polkit。
- 应用市场：33 个精选应用、8 个分类，真实 apt 安装并显示依赖解析/下载/解包/配置进度，支持卸载与索引更新。
- 动画预算：完整 / 精简 / 关闭三档，默认精简，只对 transform 与 opacity 做过渡；设置页可用 rAF 实测当前帧率。
- 鸿蒙风格设置中心：账户卡、搜索、五组分类、20 个真实子页（WLAN、蓝牙、电池、存储、安全、日期时间、更新等）。
- 用户管理：PBKDF2-SHA256 加盐密码、管理员/标准用户、添加/改名/改密/删除账户；支持指纹与人脸录入登录，无账户时自动以访客会话进入桌面。
- 登录与锁屏：开机显示本地账户登录页；`Ctrl+Alt+L` 或顶栏锁图标立即锁定，支持密码/指纹/人脸解锁，默认 5 分钟无操作息屏，任意键鼠唤醒。
- 时间与日期：内置 HTTP 校时服务，开机与每 6 小时校准；可选时区、24 小时制、日期格式，以及 Windows 双系统 RTC 本地时间开关。
- 系统更新：检查 `update.json` 清单与 apt 可升级包，真实执行 `apt-get upgrade` 并显示进度与日志。
- 磁盘管理：查看磁盘/分区表/分区、自动挂载；支持重建 GPT/MBR、格式化 ext4/FAT32/exFAT/NTFS/swap、改卷标、文件系统检查、擦除签名、SMART 与整盘弹出。危险操作需输入设备名确认，系统盘会被锁定。
- 声音：ALSA 音量/静音，控制中心滑条 + 设置页状态；无声卡时明确提示而不是假装可调。
- 开关机：同步返回结果并提示失败原因，控制中心电源栏固定可见。
- 邮件：内置 IMAP 客户端已移除，改为 Claws Mail 4.0.0 轻量客户端。
- 保密箱（v4.21）：文件用 AES-256-CBC + PBKDF2（20 万次）+ HMAC-SHA256 加密后从原目录移入隔离存储；支持单选/多选及整个文件夹移入、独立口令解锁、文本/图片/视频在线预览、提取到磁盘与彻底删除；锁屏或退出登录时自动锁定，可设置无操作自动锁定与修改口令。
- 文件互传（v4.22）：同一局域网内的 ploxOS 设备通过 UDP 广播自动发现（也可手动添加 IP:端口），12 位设备 ID + 6 位动态接收码；使用独立端口 8799 提供手机/电脑可直接打开的浏览器上传页（拖拽/多选、进度条、同名自动编号），点对点发送以流式 HTTP 直传至对方「下载 / 互传」，不经过云端。
- 灵动岛 AI 状态（v4.23）：模型已 100% 就绪后不再显示加载进度条；使用 AI 助手（打开 AI 面板或提问思考中）时，灵动岛圆点变为一双会眨的小眼睛。
- 全部重启保活任务栏（v4.23）：`nova-session` 常驻守护 `server.py` 与 `nova-shell.py`；「重启所有应用」原地重启 Web 桌面与所有应用（不重启 X/Openbox/原生任务栏），约 1 秒恢复；仅在守护失效时回退重启 LightDM。
- 系统优化（v4.22）：`/api/stats` 1 秒缓存、`nmcli`/本机 IP 15 秒缓存、天气接口单飞防线程堆积、账户列表按 mtime 缓存；静态 JS/CSS/HTML 启用 gzip（app.js 约 238 KB → 63 KB）与 ETag 304；HTTP 服务监听队列扩到 128、连接读写超时与请求体大小保护，所有接口最外层异常统一返回 JSON；文件接口严格类型校验。
- 文件互传安全：接收端校验 6 位接收码（常量时间比较），同一 IP 连续错 5 次锁 30 秒；文件名只保留 basename 并过滤控制字符，先写 `.part` 临时文件再原子落盘，同名自动编号不覆盖；发送前预检、中断自动清理残留。

## 目录

```text
desktop-v2/       当前桌面层（WebKitGTK 外壳、后端、HTML/CSS/JS、启动脚本）
  shell/          桌面前端
  server.py       桌面后端（文件、媒体、AI、安装、互传 API）
  plox_transfer.py 文件互传（局域网发现、浏览器上传页、点对点发送）
  ai/             本地模型说明与下载脚本（模型/运行时二进制不进入 Git）
  nova-shell.py   桌面窗口与会话
  nova_install.py 安装器后端
installer/        Live 安装器与 zram 脚本
source/           Debian Live 构建配置（历史 v1 builder）
docs/             版本变更记录
build.sh          历史 v1 live-build 构建脚本
```

> `build.sh` 保留用于早期 v1 live-build 流程；当前 v4.67 的桌面层源码在 `desktop-v2/`，发布 ISO 由项目构建产物提供，不提交到 Git 仓库。

## 运行与安装

Live ISO 可直接挂到 QEMU 或写入 U 盘：

```sh
qemu-system-x86_64 -machine q35 -m 2048 -smp 2 \
  -cdrom ploxOS-v4.67-amd64.iso -boot d
```

写入 U 盘会清空整个设备，请先确认设备名：

```sh
sudo dd if=ploxOS-v4.67-amd64.iso of=/dev/sdX bs=4M status=progress oflag=sync
```

Live 默认用户为 `nova`，密码 `nova`（自动登录）。安装器会清空目标磁盘，请先备份；安装完成后从硬盘启动。

## 系统保护（v4.14 Sentinel）

- `ploxos-guard` 常驻守护：每 2 秒探测桌面心跳，连续 16 秒无响应自动重启图形会话。
- 内存压力保护：可用内存过低时先停止本地 AI 并清理缓存；AI 进程有较高 OOM 优先级。
  v4.14 起不再给 llama.cpp 设置 `RLIMIT_AS`（旧的 1400MB 虚拟地址上限会让 0.5B 模型在 `ggml_backend_sched_new` 处 abort，表现为 AI 永远“待加载”）。
- 设置 → 系统保护：查看桌面心跳、内存、AI 状态，并执行“立即体检 / 重启桌面 / 停止 AI 并释放内存”。
- 文本恢复：Ctrl+Alt+F2 登录后运行 `ploxos-recover`；也可用 Ctrl+Alt+Backspace 重启 X。
- 安全模式：GRUB 选择“安全模式（禁用 AI 与动画）”，内核参数 `novaos_safe=1`。

> v4.14 新增：`Ctrl+Alt+R`、任务栏红色 ↻、桌面右下角悬浮 ↻ 都调用独立的 `ploxos-panic`；即使 `server.py` 或 WebKit 主线程卡死也能重启图形会话。

> 构建提示：`mksquashfs` 必须用 root 运行。普通用户打包会读不到 `/etc/shadow`，把它打成 0 字节，导致 LightDM/PAM 无法登录。

## 本地 AI 助手

AI 助手默认随 ISO 一起提供，模型和推理运行时位于系统内 `/usr/lib/novaos/ai/`：

- 模型：`PloxAI-Qwen3.5-0.8B-v13F5-Q4_K_M.gguf`，约 505 MB；基于 Qwen3.5-0.8B 全层微调（Q4_K_M）。
- 运行时：`llama.cpp` 的 `llama-server`（CPU，x86_64）。
- 接口：桌面后端 `server.py` 提供 `/api/ai/status` 与 `/api/ai/chat`，懒启动本地 `llama-server`，只监听 `127.0.0.1:8788`。
- 使用：顶栏星形按钮，或应用列表中的“AI 助手”。对话保存在本机 `localStorage`，不会上传。

源码仓库不提交模型和二进制；需要从源码运行桌面时，执行：

```sh
cd desktop-v2/ai
./fetch-model.sh
# 再把 llama-server 及其 lib*.so 放到同一目录
```

`fetch-model.sh` 只下载模型，不包含 llama.cpp 运行时。发布 ISO 已内置两者，最终用户无需联网。

## AI 多会话对话中心与本地持久化（v4.64）

### 会话 API 与持久化
- 新增 `GET /api/ai/sessions?q=`：返回 `active_id`、`total`、`matched`、`sessions` 摘要（id/title/preview/message_count/pinned/created_at/updated_at）与 `active` 完整消息；按置顶优先、`updated_at` 降序排序；`q` 不区分大小写匹配标题、预览与全部消息。
- 新增 `POST /api/ai/sessions`：`{action:"create"}`（新建并设为 active）、`save`（更新当前会话消息）、`append`（向指定会话追加消息但不切换 active）、`rename`（非空 ≤40 字）、`pin`（显式 `pinned` 或取反）、`activate`（切换 active）、`delete`（删除当前会话自动回退到排序首个剩余会话；删空后 `active_id=""`）、`clear`（清空消息并重置标题「新对话」）。
- 持久化文件 `~/.config/ploxos/ai-sessions.json`（测试用 `PLOXOS_AI_SESSIONS_FILE` 覆盖）采用临时文件 + fsync + `os.replace` 原子写入与 `chmod 0600`；最多 30 个对话、每对话 100 条消息、单条 8000 字符；角色仅 `user/assistant`、来源仅 http/https 最多 4 条、动作仅 `goto-ai/plan`；自动标题取首条用户消息（28 字截断）；损坏文件重置为空、写失败返回错误不抛异常。

### 多会话界面与投递
- AI 提问窗口 header 新增 `#aiSessionsBtn`「对话 N」按钮，modebar 新增当前对话 chip `#aiSessionCurrent`；面板 `#aiSessionsPanel` 含 `#aiSessionNew`（＋ 新对话）、`#aiSessionExport`（导出 Markdown）、`#aiSessionClose`（收起）、`#aiSessionSearch`（搜索对话）、内联重命名输入/保存/取消与 `#aiSessionList`；行内提供切换、置顶/取消置顶、重命名、删除，带完整 ARIA 标签与键盘支持（Esc 清空搜索、Enter 保存/Esc 取消重命名）。
- 旧版单会话 localStorage `nova.ai.history` 在服务器无会话时自动迁移为第一个持久化会话；单会话消息上限 40 条，发送给模型的上下文仍取最近 20 条；回答进行中禁止切换/新建/删除。
- `aiWatchOperate` 记录任务发起会话 `sessionId`，任务结束经 `aiDeliverTaskMessage` 投递：非当前会话调用 `append`，不打断用户当前对话。
- 全量 **173 tests OK**（新增 `tests/test_v464_ai_sessions.py` 4 项）；QEMU/OVMF 真机 `verify_v464.py` **81/81 通过**：v4.59–v4.63 全量回归 + 面板打开、`ai-sessions.json` 权限 0600、新建第二对话并取消计划、置顶、重命名、搜索过滤、切换加载历史、删除非活动/删除活动自动回退、切工作区重开 AI 窗口后会话恢复。详见 `docs/REPORT-v4.64.md`。

## AI 任务计划预览、执行确认与取消（v4.63）

### 计划预览
- 新增只读 `POST /api/ai/plan {goal}`：规则命中时由 `plox_ir.nl_to_ir_rules + validate_ir` 展开步骤，未命中返回 3 步模型动态计划；响应包含 `plan_id`、`goal`、`source`（`rule`/`model`）、`steps`、`steps_count`、`write_count`、`effects`、`risk`；计划有效期 30 分钟、最多保留 30 条，预览不创建任务、不写历史、不改文件、不加载模型。
- AI 提问窗口操作模式新增「🧭 先预览计划」开关（`localStorage: nova.ai.planPreview`）；开启后发送目标先展示 `#aiPlanCard` 执行计划预览卡片，逐行显示步骤标题、应用与目标路径、只读/写入风险标签及预计影响文件列表；「确认执行」提交一次性 `plan_id`（`source: plan`），「取消计划」只清理本地 pending 并追加未执行说明，卡片消失、状态显示「计划已取消」。

### 任务取消
- 新增 `POST /api/ai/operate/cancel`：对运行中任务设置 `cancel_requested`、终止代理进程组、将任务状态收敛为 `cancelled`、写入 `cancelled` 历史并向前端推送 `ai_task_end`。
- 主桌面任务卡、AI 提问窗口与 AI 工作台运行中显示「取消任务 / 取消 AI 任务」；宿主桥接 `ploxAIEndTask` 优先调用取消接口并回退 `/api/ai/task/end`；任务在确认后取消不会继续写文件。
- 全量 **169 tests OK**（新增 `tests/test_v463_plan_confirm.py` 5 项）；QEMU/OVMF 真机 `verify_v463.py` **70/70 通过**：plan 规则/模型预览零副作用、计划卡片 4 步骤与确认/取消按钮、取消计划无副作用、确认后任务 `source=plan`、AI 工作台取消为 `cancelled` 历史且不落盘、再次确认 12.5s 完成生成 496 字节 `自我介绍.txt`、直接规则任务 12.5s 回归，以及 v4.59–v4.62 文件管理器多标签/批量重命名全套回归。详见 `docs/REPORT-v4.63.md`。

## 文件管理器多标签页与批量重命名（v4.62）

### 多标签页
- 文件管理器顶部标签栏：`Ctrl+T` 新建（默认 `/home/nova`）、`Ctrl+W` 关闭、`Ctrl+Tab` / `Shift+Ctrl+Tab` 循环切换；支持鼠标点击标签与关闭按钮 `×`、`复制当前路径为新标签`。
- 每个标签独立保存当前路径、后退/前进历史与搜索关键字/递归/排序/隐藏文件视图；切换标签恢复完整视图；关闭非活动标签保持当前目录与历史；关闭最后一个标签保留当前目录并重置为单标签空态（清空历史/前进栈、默认搜索排序视图）；状态仅在当前窗口会话内存中，不写磁盘。

### 批量重命名
- 多选后工具栏「批量重命名」或右键菜单打开 `.fm-rename-dialog`，支持查找替换（可取消「包含扩展名」）、前缀/后缀（默认保留扩展名）、连续编号（编号前缀/起始值/位数 1–8/默认保留扩展名）。
- 弹窗内实时展示逐项「旧名 → 新名」预览；空名、路径分隔符、重复目标名、目录中已存在同名项目等即时红色提示并禁用「确认批量重命名」；成功后关闭弹窗、刷新当前目录并选中新路径。
- 后端 `POST /api/fs/batch-rename` 支持显式 `items` 或 `mode+paths`（`preview:true` 只读预览）；上限 200 项，全量预检非法名/软链/受保护路径/父目录不可写/重复目标/同名冲突，任一错误整批拒绝不落盘；允许同批交换/链式改名；执行采用同目录临时名 `.plox-batchrename-<hex>-<i>.tmp` 两阶段落盘，失败先回退目标再恢复临时名并返回逐项结果与 `mapping`。
- 全量 **164 tests OK**（新增 `tests/test_v462_tabs_batchrename.py` 5 项）；QEMU/OVMF 真机 `verify_v462.py` **52/52 通过**：版本 4.62、29 个端点、v4.59/v4.60/v4.61 回归、多标签新建/切换/复制/搜索独立/关闭非活动标签与最后标签重置、批量重命名三种模式预览与真实落盘、冲突阻止与不覆盖、F2/Enter/Backspace/Ctrl+C/V/Ctrl+X/V、QMP 真实拖拽与 AI 规则任务 32.7s done 生成 496 字节 `自我介绍.txt`。详见 `docs/REPORT-v4.62.md`。

## 文件管理器批量操作与拖拽（v4.61）

### 多选、批量操作与回收站批量
- 文件管理器列表支持 Ctrl 点击多选、Shift 范围选择、Ctrl+A 全选、Esc 清除；`FM_SELECTION` 与批量栏 `fmBatchBar` 实时显示已选数量与名称；工具栏与右键菜单支持批量复制、剪切、复制路径、移入回收站。
- 回收站视图支持行多选（`FM_TRASH_SELECTION`），工具栏「恢复所选」「永久删除所选」调用 `POST /api/fs/trash/batch` 批量恢复（不覆盖原位置已有文件）或永久删除所选并刷新列表与侧栏角标。

### 剪贴板、冲突选择与批量 API
- 应用内剪贴板 `FM_CLIPBOARD` 保存路径与 `copy`/`cut` 模式；Ctrl+C / Ctrl+X 设置，Ctrl+V 或「粘贴」按钮把内容粘贴到当前目录；`cut` 正确映射为后端 `move`。
- `POST /api/fs/batch` 支持 `action:"trash"|"copy"|"move"`、`paths`（上限 200）、`dest`、`conflict:"ask"|"error"|"rename"|"skip"|"overwrite"`；同名冲突弹窗 `.fm-choice` 提供「保留两者（自动重命名）」「跳过目标项目」「覆盖目标项目」「取消」，覆盖/跳过/重命名后逐项汇报结果。
- 同卷移动直接 `rename`；跨卷移动先复制到目标卷 `.ploxos-stage-<hex>` 临时目录校验成功再删除源；目录递归复制；父项/子项同时选中时剪除子项；拒绝软链源、受保护目标、自身子目录、同名源覆盖与越界路径。

### 指针拖拽与快捷键
- 行支持自有 pointer 事件拖拽（`data-fm-drag="pointer"`、`FM_PTR_DRAG`、`fmPointerDropTargetAt`、`fmBindPointerDrag`、`fmEndPointerDrag`），可拖到文件夹行、侧栏快速访问/磁盘卷或当前目录空白处；按住 Ctrl 拖拽为复制；`.dragging`/`.fm-drop` 高亮，拖拽结束后短暂抑制误触单击/双击。
- 快捷键：↑/↓ 移动选择、Shift+↑/↓ 扩展选择、Enter 打开、F2 重命名、Delete 移入回收站（回收站内为永久删除所选）、Ctrl+C/X/V、Ctrl+A、Esc、Backspace 上一级；搜索框/输入框聚焦时不抢占。
- `ai_bridge.js` 修复组合键解析（`key` 含 `+` 始终拆分 ctrl/shift/alt/meta，即使 `plox_ai` 附带默认 `modifiers` 对象）。

### 自动锁屏持久化与真机
- `shell/app.js` 新增 `patchStoredPrefs(patch)`，`refreshLockLook()` 只合并写变化的 `lockWallpaper`，不再整包覆盖 `screenTimeout`；设置页修改自动锁屏/电源策略后通过 `prefs-patch` 通知桌面主壳，`wm.js` 合并 localStorage 并调用 `ploxReloadPrefs()` 重载偏好、`authStartIdle()` 重置空闲计时器。
- 全量 **159 tests OK**（新增 `tests/test_v461_file_batch.py` 5 项）；QEMU/OVMF 真机 `verify_v461.py` **43/43 通过**：版本 4.61、28 个端点、此电脑/存储卡片轮播回归、自动锁屏「永不」约 8 分钟不黑屏、多选/批量回收与恢复、复制粘贴与冲突四选项、F2、Enter/Backspace、Ctrl+X/V 移动、Ctrl+C/V 复制目录、QMP 真实拖拽移动、Delete 批量永久删除、AI 规则任务 20.9s done 并生成 496 字节 `自我介绍.txt`。详见 `docs/REPORT-v4.61.md`。

## 文件管理器文件操作与目录搜索（v4.60）

### 目录搜索、排序与隐藏文件
- `GET /api/fs/list` 新增参数 `hidden/q/sort/order/recursive/limit`，返回 `entries`（`name/path/type/size/mtime/hidden/ext/rel`）与 `show_hidden/q/sort/order/recursive/limit/total/truncated`；支持名称/大小/修改时间/类型升降序与当前目录或子文件夹递归搜索，超过 limit 时截断并提示。
- 文件管理器搜索框 300ms 防抖、Esc 清空；工具栏「含子文件夹」「显示隐藏文件」复选框与排序下拉/升降序按钮；空结果给出明确提示，搜索/排序状态在目录导航时保留。

### 新建、重命名、复制路径与属性
- `fs_mkdir/fs_touch/fs_rename/fs_properties` 统一走 `canon_user_path` 归一化与 `_fs_guard_write` 保护校验：拒绝空名、`/`、NUL、`.`/`..`、`/proc /sys /dev /run` 等受保护路径、realpath 软链逃逸；写操作不覆盖已有同名目标，非法输入返回明确中文错误；重命名保留扩展名提示并刷新列表/面包屑。
- `GET/POST /api/fs/properties` 返回名称、类型、大小、修改时间、权限、可写、所有者/组、挂载卷、文件系统与完整路径；前端属性弹窗含「复制路径」按钮（Clipboard API + 聚焦 textarea/选区 `execCommand('copy')` 回退，真机 QEMU 语义点击已显示「已复制」）。

### 回收站
- 删除改为 `POST /api/fs/trash` 移入 `~/.local/share/ploxOS/Trash`：文件保存在 `items/<trash-id>/<原文件名>`，`index.json` 记录 `id/name/original/original_dir/kind/size/deleted_at/stored`，目录 0700、manifest 0600 原子写入；索引写入失败自动回滚移动避免文件丢失。
- `GET /api/fs/trash/list` 仅列出存储仍存在的条目并汇总大小；`POST /api/fs/trash/restore` 恢复时不覆盖原位置已有文件；`POST /api/fs/trash/delete` 单条永久删除；`POST /api/fs/trash/empty` 清空并清理 items 目录；侧栏「回收站」实时显示数量，行内展示原位置、删除时间、大小与「恢复」「永久删除」按钮。
- 旧 `POST /api/fs/delete` 与 `/api/fs/trash` 并存：文件管理器 UI 走回收站，AI 适配器/旧接口仍按原有永久删除语义，避免破坏已发布行为。

### 测试与真机
- `tests/test_v460_file_ops.py` 6 项覆盖路径校验/保护/非法名/软链逃逸、mkdir/touch/rename 冲突、搜索排序隐藏递归/limit、回收站生命周期与 0600 manifest、防覆盖恢复/单条删除/清空、属性字段、路由/能力/UI 标记/版本；全量 **154 tests OK**。
- QEMU/OVMF 真机 `verify_v460.py` **37/37 项通过**：版本 4.60、26 项能力与 9 个新路由、此电脑/桌面存储卡片轮播/Deep Desktop 回归、新建文件夹 `v460验证` 与文本 `素材.txt`、搜索空结果/过滤/递归搜「深层笔记.txt」、隐藏文件开关、按大小降序、更多菜单重命名 `改名素材.txt`、属性弹窗与复制路径「已复制」、移入回收站→0600 manifest→侧栏「回收站 1」→恢复→单条永久删除→清空、关闭文件管理器后规则任务「在文本编辑器里写一段自我介绍」done（496 字节自我介绍.txt）；真实 1920×1080 截图 11 张。详见 `docs/REPORT-v4.60.md`。

## 文件管理器磁盘视图、桌面存储卡片与 AI 历史（v4.59）

### 文件管理器：此电脑 · 层层深入
- **多磁盘卷接口**：`GET /api/storage/volumes`（`/api/fs/volumes` 别名，`auto=0` 可禁用自动挂载）基于 lsblk/sysfs 列出系统盘、数据盘、可移动盘、Live 卷与未挂载分区/裸盘，返回 `id/name/label/kind/device/fstype/mountpoint/path/mounted/readonly/protected/total/used/free/pct/used_h/free_h/size_h` 与 `stats`；无 lsblk 时合成「系统盘」根卷回退，过滤 `[SWAP]`/swap/`zram*` 内存交换伪磁盘。
- **此电脑界面**：打开文件管理器默认进入「此电脑」：左侧「快速访问 + 此电脑 + 磁盘卷」导航，右侧「文件夹」快捷瓦片与「设备和驱动器」卡片（容量条、类型徽标、只读、未挂载虚线卡片）；点击已挂载卷进入根目录，双击文件夹或点击箭头逐层进入，支持后退/前进/上一级/此电脑/刷新与可点击面包屑（`此电脑 › 系统盘 › home › nova › Desktop`）。
- **未挂载卷挂载**：点击未挂载卡片/侧栏项调用 `POST /api/disk/mount`（udisksctl 优先，失败回退 sudo mount 到 `/media/<dev>` 并 chmod 777），成功后刷新卷列表并自动进入挂载根目录；`/api/fs/list` 补充 `name/parent/fallback/mount/fstype/total/truncated` 元数据。
- **桌面存储卡片**：主桌面「存储」卡片 6 秒轮播全部磁盘卷（圆点/←→ 切换，每 30 秒刷新），已挂载卷显示使用率/已用/剩余/只读，未挂载卷显示容量与点击挂载；`refreshStats` 仅在卷数据为空时回退。

### AI 任务历史升级
- `GET /api/ai/history` 支持 `q`（目标/摘要/编号）、`status`（done/error/failed/cancelled/unfinished）、`limit`；返回全量 `stats`（total/done/failed/cancelled/success_rate/avg_elapsed）。
- 新增 `POST /api/ai/history/delete` 单条原子删除；每条记录带唯一 `history_id`（兼容旧版重复任务 id），AI 工作台支持搜索、状态筛选、统计行、详情展开、重跑、单条删除；主桌面任务卡显示来源标签。
- **测试与真机**：`tests/test_v459_storage_files.py` 8 项，全量 148 项单测通过；QEMU/OVMF 真机 `verify_v459.py` 34/34 项通过（额外挂载 128 MB ext4 DATA 数据盘：此电脑 2 张驱动器卡片、系统盘逐层进入 Desktop、上一级/面包屑返回、DATA 未挂载→挂载 `/media/nova/DATA`→深入 `文档/ploxOS资料/发布说明.txt`、桌面存储卡片跨卷轮播、两次规则任务与历史搜索/筛选/删除 UI）；详见 `docs/REPORT-v4.59.md`。

## AI 操作层与 AI 精简工作台（v4.58）

### v4.58 新增：AI 任务历史 · 一键重跑 · 工作台历史列表

- **历史持久化**：`plox_ai.py` 的 `task_end()` 在 done/error/cancelled 结束时记录完整快照到 `~/.config/ploxos/ai-history.json`（版本 1、limit 30、items 最新在前；原子写入并设 0600）；`ai_history()` 返回 `ok/limit/total/items`，`ai_history_clear()` 清空并落盘。
- **历史接口**：`server.py` 新增 `GET /api/ai/history` 与 `POST /api/ai/history/clear`；`POST /api/ai/operate` 支持 `source`（默认 `ai_chat`，重跑 `history`）；代理进程调用 `/api/ai/task/start` 时复用已创建的 active 快照，避免覆盖来源与任务 ID。
- **AI 工作台任务历史**：左侧 `#aiDesk` 新增「任务历史」列表、「清空」与「收起/展开」按钮；每条显示状态徽章、时间、目标、摘要与「重跑」按钮，任务运行中禁用重跑；任务结束后自动刷新历史。
- **主桌面任务卡「再运行一次」**：无实时任务时任务卡自动拉取历史最近一条并展示结果摘要与时间；完成后提供「再运行一次」按钮直接调用 `/api/ai/operate {source:"history"}`，并同步对话记录与任务观察。
- **测试与真机**：140 项单测通过；QEMU/OVMF 真机执行「在文本编辑器里写一段自我介绍」两次（第二次经 `source=history` 重跑）并验证历史接口/文件与清空接口，留存 6 张 1920×1080 截图；详见 `docs/REPORT-v4.58.md`。

### v4.57 新增：保存链路修复 · 主桌面任务卡 · 灵动岛进度 · 单桌面默认

- **保存修复**：rootfs 将 `/home/nova` 递归归属 `1000:1000`，新增 `/home/user -> nova` 软链接；`server.py` 的 `canon_user_path()` 把 `/home/user...` 归一化到实际家目录；`editor.save()` 改为直接 `POST /api/fs/write` 并校验返回，不再只点击保存按钮后等待。
- **默认桌面与窗口**：`WS_DEFAULT_NAMES=["桌面 1"]`，AI 工作台自动追加为第 2 个；旧版未改动的 4 桌面默认配置自动迁移为单个普通桌面；AI 提问窗口默认在主桌面打开，输入区不再因切换桌面被销毁。
- **任务可见性**：主桌面 AI 窗口新增 `#aiTaskCard` 任务卡（目标、状态/百分比、进度条、当前步骤、最近 8 条步骤、查看 AI 工作台、结束任务）；灵动岛在任务进行时显示 `AI 任务 · 阶段/5 · 百分比` 与当前步骤和进度条。
- **确定性规则**：`在文本编辑器里写一段自我介绍` → `editor.write_text` 保存到 `/home/user/Desktop/自我介绍.txt`；`打开浏览器b站` → 浏览器打开并搜索 B 站，不再由小模型自由猜测 `save_links` 等命令；新增内置「自我介绍」文章模板。
- **测试**：129 项单测通过；QEMU/OVMF 真实启动验证默认单桌面 + AI 工作台、主桌面任务卡、灵动岛进度与规则驱动写文件；详见 `docs/REPORT-v4.57.md`。

### v4.56 新增：内置 0.8B 模型 · 联网搜索与来源 · 按需思考

- **模型升级**：`PloxAI-Qwen3.5-0.8B-v13F5-Q4_K_M.gguf` 内置到 `/usr/lib/novaos/ai/`，AI 提问窗口显示 `PloxAI-0.8B-v13F5 · Q4_K_M`。
- **联网搜索**：`GET /api/ai/search`（必应 RSS、缓存与关键词清洗）、`GET /api/ai/web_fetch`（公网限制与正文提取）、`GET /api/ai/capabilities`；提问窗口可切换联网三态与思考三态，回答附带来源卡片、`[n]` 引用、网页正文摘录并支持实时天气。
- **语义与 RAG**：浏览器新增 `web_search`/`web_fetch`，AI 助手新增 `set_web_search`/`set_think`/`search`；25 应用 / 226 动作 / 294 条 RAG 文档 + 4 条种子轨迹；新增 `plox_guard.py` 与 `plox_traj.py`。
- **测试**：118 项单测通过；0.8B 宿主实测联网回答 Python 3.15.3 与扬州实时天气；详见 `docs/REPORT-v4.56.md`。

### v4.55 新增：统一五阶段 AI 操作流程 · PloxIR v2

- **固定五阶段**：1）`plox_flow.compile_goal()` 先把自然语言编译为 PloxIR v2（规则优先，其次模型，最后自适应 RAG 兜底）；2）`_make_task_steps()` 判定步骤并绑定检查条件；3）`select_command()` / `resolve_dynamic_args()` 选取命令并分步执行（应用未打开自动补开）；4）每步校验失败重试最多 2 次，`_goal_check()` 目标级补齐最多 6 步，恢复成功后覆盖旧失败记录；5）`_build_summary()` 生成中文总结并 `finish`。每个阶段写入 `/api/ai/task/step` 与 `/tmp/plox_flow_trace.json`。
- **PloxIR v2 规则覆盖**：B 站搜索摘要、状态记录、PNG 连续重命名、音乐随机播放与音量、系统状态报告通知、卡片 HTML 预览、大文件清单、截图、批量设置、按主题写文章（秋天/春天/夏天/冬天与通用模板）及桌面整理/壁纸/标签页清理等复合任务；24 个以上规则 op 统一映射 `plox.ir.v2`。
- **修复**：PloxAI 默认 JSON 工具格式识别；仅含 `{"summary":"..."}`、代码块内 summary 的完成格式；计算表达式提取；壁纸规则误命中“把壁纸变暗”；“文件管理器”被“浏览”误触发浏览器；文章内容误用旧 RAG 测试说明；Phase 4 失败误报成功与 `checks` 为空。
- **RAG 通用打开应用**：未命中规则时，单应用“打开/启动/运行计算器、设置、记事本、文件管理器、浏览器、音乐、终端、截图、图片”等表达会映射为 `open_app`；已打开直接完成。
- **测试**：`tests/test_v455_unified_flow.py` 18/18；宿主真实端到端 14 项任务全部通过（五阶段齐全）；内置 PloxAI-0.5B-v7 真实模型走“模型无有效 IR → 自适应 RAG → 五阶段成功”通过；详见 `docs/REPORT-v4.55.md`。

### v4.54 新增：PloxAI-0.5B-v7 内置 · RAG 工具库 · PloxIR 自然语言工程语言

- **内置模型升级**：默认模型 `PloxAI-0.5B-v7-Q4_K_M.gguf` 内置到 `/usr/lib/novaos/ai/`，AI 工作台/模型库/浏览器 AI 标识统一为 `PloxAI-0.5B-v7 · Q4_K_M`；模型库下载列表首项保留 Qwen2.5-0.5B-Instruct · Q4_0 供回滚对比。
- **全语义接口**：25 个内置 Web 应用、219 个语义动作、15 个精细 UI 工具、17 个 Agent 工具；`GET /api/ai/app_actions?app=<id>` 可查询动作与参数，危险动作仍强制确认。
- **RAG 系统工具库**：`desktop-v2/plox_rag.py` + `desktop-v2/ai/rag/tools_index.json`，离线索引 25 应用 + 219 动作 + 17 工具 + 21 条系统知识 = 282 条文档；Agent 按目标检索并控制上下文预算。
- **PloxIR v1**：`desktop-v2/plox_ir.py` 定义受限 IR `{"ir":"plox.ir.v1","tasks":[{"title","op","args"}]}`，支持 `files.organize_desktop`、`wallpaper.create_set`、`browser.tidy_tabs`、`app.call`、`notify`；`--ir-mode auto` 模型输出 + 规则校验补齐。
- **默认开启**：`server.py` 在 AI 操作模式启动 Agent 时自动追加 `--rag --ir-mode auto`（可用 `PLOXOS_AGENT_RAG` / `PLOXOS_AGENT_IR_MODE` 覆盖）。
- **验证**：`tests/test_v454_bundle.py` 6 项 + v4.51/v4.52/v4.53 既有测试全部通过；QEMU/OVMF 真机确认启动、桌面、任务视图、AI 工作台/模型库显示 PloxAI-0.5B-v7、操作模式任务提交；详见 `docs/REPORT-v4.54.md` 与 `screenshots/v4.54/`。

### v4.52 新增：全应用语义接口 · 精细 UI 控制

- **23 个内置应用语义适配器**：在 6 个基础应用之外新增应用市场、应用中心、保密箱、文件互传、图片查看器、PPT 查看器、音乐、视频、磁盘管理、系统安装、打印、开发者、系统保护、默认应用、网络连接、Wine 兼容层、AI 提问窗口。`/api/ai/apps` 与 `/api/ai/app_actions?app=<id>` 提供动作与参数查询；`/api/ai/act` 的 `app_action` 在 AI 工作台 iframe 内执行真实界面操作。危险动作（删除保密箱、格式化磁盘、写盘安装、卸载软件、重启桌面、重置 Wine 前缀、互传发送等）要求显式确认参数。
- **精细键鼠与控件接口**：`click`（左/右/中键、1–3 次、ctrl/shift/alt/meta、控件内相对坐标 `at`、`hold_ms` 长按）、`hover`（悬停/移出）、`pointer`（mouse_move/down/up）、`drag`（到另一控件或像素偏移、步数/时长/鼠标键/修饰键）、`wheel`、`scroll_to`（上下左右或坐标）、`key`（组合键、真实文本编辑与 range 滑块 step）、`focus`、`set_checked`、`set_value`（下拉按 label/index/value）、`type`、`wait_for`（app/role/label_contains/text_contains/value_contains/absent/timeout_ms）。
- **语义目标采集**：`ai_bridge.js` 跳过 `html/body`，覆盖按钮/链接/输入/下拉/开关/标签页/卡片/文件行/PPT 缩略图/音视频轨道/互传设备/可拖拽元素，最多 240 个；上报 `role/checked/disabled/selected/expanded/value/options/min/max/step` 等字段；`.hs-switch` 映射为 `switch` 并带「深色模式 [darkTheme]」标签。
- **Agent 适配**：`plox_agent.py` 15 个工具新增 `scroll_to`、`focus`、`set_checked`，补全 `click/hover/drag/wheel/key` 参数；上下文只暴露已打开应用适配器并保留目标 `value/checked/disabled/options`。
- **验证**：`tests/test_ai_interfaces_v452.py` 12 项 + 既有 14 项共 26 项通过；宿主 Chromium 23 应用全量回归、精细键鼠测试与 mock LLM 端到端通过；QEMU/OVMF 真机验证见 `docs/REPORT-v4.52.md`、`docs/AI-CONTROL-LAYER.md` 与 `screenshots/v4.52/`。

### v4.51 新增：AI 提问窗口 · 模型库 · API 接口

- **AI 提问窗口**：进入「AI 工作台」后自动打开常驻提问窗口，左侧为任务侧栏、右侧为对话区；离开 AI 工作台或任务结束时窗口与 iframe 全部销毁。提供「对话模式 / 操作模式」切换、当前后端/模型徽标、清空与快捷提示。
- **本地模型库**：`模型 / API → 本地模型` 列出已安装 GGUF 模型（使用 / 删除，内置 Qwen 受保护）、推荐模型（Qwen2.5-0.5B 409 MB / Qwen2.5-1.5B 1120 MB / TinyLlama-1.1B 669 MB）、GGUF 直链下载（进度/速度/取消）与本地 `.gguf` 路径导入。后端接口：`/api/ai/models`、`/api/ai/models/{download,import,select,remove,job}`。
- **OpenAI 兼容 API**：`模型 / API → API 接口` 支持切换本地/API 后端，配置 Base URL、模型名、API Key（仅保存在 `~/.config/ploxos/ai.json`，0600，不回显），支持保存、测试接口、清除密钥；对话模式与操作模式均可使用 API。
- **本地模型操作模式**：操作模式在本地后端会先懒启动 `llama-server`，再由 `plox_agent.py --timeout 300` 驱动工具调用；无窗口时不暴露 `targets` 并在动作完成后自动收敛摘要，兼容 Qwen2.5-0.5B 小模型；慢机等待放宽（本地对话 300s、操作任务 900s）。
- **验证**：`tests/test_ai_chat_models_v451.py` 5 项 + 既有 9 项共 14 项通过；QEMU/OVMF 真机完成提问窗口、真实本地模型对话、模型库下载/导入/切换/删除、API 配置/测试/对话与操作模式闭环；详见 `docs/AI-CONTROL-LAYER.md`、`docs/REPORT-v4.51.md` 与 `screenshots/v4.51/`。

### v4.50 基础：隔离式 AI 工作台

为了让 AI 不靠截图猜坐标也能稳定理解和操作电脑，同时不打扰宿主用户，`desktop-v2` 提供结构化 AI 控制层与隔离的「AI 工作台」：

- **独立 AI 工作台**：多工作桌面末尾固定保留 `AI 工作台`（kind=ai），最多 12 个桌面包含它；不能删除/排序/放入用户窗口；空闲时不创建任何 AI 窗口、iframe 或应用进程，任务开始才后台按需启动，任务结束立即释放。
- **不切走用户桌面**：`POST /api/ai/task/start` 后台启动任务并返回 `switched:false`；AI 窗口在宿主自己的桌面上保持 `left:-20000px` 离屏渲染、不抢焦点；宿主点击底部工作桌面面板的「AI 工作台」即可查看任务目标、步骤和 AI 当前窗口。
- **语义 UI 地图**：`GET /api/ai/context` 任务中只暴露 AI 窗口与 `ai=true` 目标、内置应用适配器、任务快照；`POST /api/ai/act` 支持 `open_app`、`app_action`、`click`、`type`、`set_value`、`window`、`wait`、`screenshot` 等；任务态禁止切桌面、坐标点击、全局按键、打开宿主浏览器和操作非 `ai:` 窗口。
- **内置应用接口**：设置（打开 22 个设置页）、文件（目录导航）、编辑器（读写保存文本）、终端（执行命令）、计算器（表达式求值）、关于（系统信息）共 6 个适配器，前端 `window.ploxAIAppCmd` 与后端 `AI_DESK_APPS` 对齐。
- **极简自研 Agent**：`desktop-v2/plox_agent.py`（零第三方依赖，不依赖 OpenClaw）通过任意 OpenAI 兼容 API 驱动，支持原生 `tool_calls` 与 JSON 回退，自动完成 `task/start → context → act → task/end` 全流程。

v4.51 在以上基础上增加提问窗口、模型库与 API 后端；v4.52 扩展到 23 个内置应用与精细键鼠控制；v4.54 进一步内置 PloxAI-0.5B-v7、扩展为 25 个应用 / 219 个动作并默认启用 RAG 与 PloxIR；v4.55 把所有操作统一为五阶段流程并升级 PloxIR v2；宿主回归与 QEMU 真机验证见 `docs/AI-CONTROL-LAYER.md`、`docs/REPORT-v4.55.md`、`docs/REPORT-v4.54.md` 与 `screenshots/v4.55/`。

## 兼容命名说明

产品已更名为 ploxOS，但以下内部名称暂未改动，以免破坏已有镜像和安装数据：

- 用户：`nova`
- 系统路径：`/usr/lib/novaos`、`/etc/novaos-release`
- 分区卷标：`NOVAOS`、`NOVAOS-DATA`
- systemd 服务/脚本：`nova-*`

如果要从源码构建一个完全去除旧命名的新镜像，需要同步修改安装器、GRUB、持久化挂载和升级逻辑，不能只替换显示文字。

## 已知限制

- 安装版目前只写 UEFI 引导；Live ISO 支持 UEFI/BIOS。
- PDF、文档、表格分别依赖系统内的 Evince、AbiWord、Gnumeric。
- AI 助手使用 CPU 推理；首次打开需加载约 380 MB 模型，低配机器可能等待十几秒到几十秒。
- 默认用户 `nova` 配置免密 sudo，仅适合演示/测试环境，正式使用前应修改。
- 工作区中的 `tests/`、`v2/`、`v2-root/`、`v2-iso/` 和 ISO 属于构建/测试产物，不进入源码仓库。

## 链接

- GitHub：<https://github.com/sishangqu/ploxOS>
- 版本记录：[docs/CHANGELOG-v4.64.md](docs/CHANGELOG-v4.64.md) · [docs/CHANGELOG-v4.63.md](docs/CHANGELOG-v4.63.md) · [docs/CHANGELOG-v4.62.md](docs/CHANGELOG-v4.62.md) · [docs/CHANGELOG-v4.61.md](docs/CHANGELOG-v4.61.md) · [docs/CHANGELOG-v4.60.md](docs/CHANGELOG-v4.60.md) · [docs/CHANGELOG-v4.59.md](docs/CHANGELOG-v4.59.md) · [docs/CHANGELOG-v4.58.md](docs/CHANGELOG-v4.58.md) · [docs/CHANGELOG-v4.57.md](docs/CHANGELOG-v4.57.md) · [docs/CHANGELOG-v4.56.md](docs/CHANGELOG-v4.56.md) · [docs/CHANGELOG-v4.55.md](docs/CHANGELOG-v4.55.md) · [docs/CHANGELOG-v4.54.md](docs/CHANGELOG-v4.54.md) · [docs/CHANGELOG-v4.52.md](docs/CHANGELOG-v4.52.md)
- 上一版：[docs/CHANGELOG-v4.10.md](docs/CHANGELOG-v4.10.md)
