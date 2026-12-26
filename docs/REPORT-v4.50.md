# ploxOS v4.50 (Vega) 测试报告

日期：2026-12-26

## 本次改动

1. **隔离式 AI 工作台**
   - `desktop-v2/server.py`、`plox_ai.py`：AI 工作台固定在工作桌面末尾（`kind=ai`）；新增 `/api/ai/task`、`/api/ai/task/start`、`/api/ai/task/step`、`/api/ai/task/end` 任务生命周期接口；任务态只允许操作 AI 工作台窗口与 6 个内置应用。
   - `desktop-v2/shell/wm.js`、`ai_bridge.js`、`app.js`：AI 窗口 `ai:<app>` 在后台离屏运行（`left:-20000px`）；任务结束销毁全部 AI 窗口与 iframe；AI 工作台侧栏展示目标、耗时、步骤、结束与返回按钮。
   - 工作桌面保护：禁止删除 AI 工作台、禁止排序或移入用户窗口；新增桌面插入 AI 前；删除当前桌面优先回到前一个普通桌面；至少保留一个普通桌面。
2. **AI 操作层与语义接口**
   - `server.py`：`AI_DESK_APPS` 定义设置、文件、编辑器、终端、计算器、关于 6 个内置应用适配器；任务态 `/api/ai/act` 校验 `target_id`、`app_id`、`app_action` 与窗口 id，拒绝全局键鼠、切换用户桌面、打开外部 URL 与后台全屏截图。
   - `shell/app.js`：`window.ploxAIAppCmd` 实现 6 个应用的语义动作；`shell/ai_bridge.js` 等待函数就绪并回传执行结果；`plox_ai.py` 拒绝非法 `ws` 参数。
3. **极简自研 Agent**
   - `desktop-v2/plox_agent.py`：零第三方依赖，任务 API + OpenAI 兼容 tool calling；默认端口修正为 8765；rootfs 新增 `/usr/local/bin/plox-agent`。
4. **版本、文档与 rootfs**
   - 版本统一为 **4.50 (Vega)**：`server.py`、`plox_extras.py`、`update.json`、前端关于/页脚、rootfs `/etc/os-release`、`/etc/issue`、`/etc/issue.net`、`/etc/motd`、`/etc/novaos-release`、`/etc/ploxos/update.json`、`/usr/lib/novaos/update.json`、GRUB / ISOLINUX 配置与 EFI 内嵌 `grub.cfg`。
   - `docs/AI-CONTROL-LAYER.md` 重写至 v4.50；`README.md` 更新顶部基线与 AI 操作层章节；新增 `tests/test_ai_workspace_task.py`（6 项），`tests/test_ai_control_layer.py`（3 项）全部通过。
   - 同步全部运行文件到 `NovaOS/v2-root/usr/lib/novaos/` 及 5 个前端 `.gz`；`/usr/local/bin/plox-agent` 因宿主误写已删除，仅保留 rootfs 内正确文件。

## 宿主机验证（Linux + 测试 server / Chromium）

- 后端单测：`tests/test_ai_control_layer.py`（3 项）+ `tests/test_ai_workspace_task.py`（6 项）全部通过。
- 宿主回归（`/tmp/test_v450_ext.py`，1920×1080）：
  - 设置搜索框 `set_value` 过滤并点击成功；编辑器 `set_text / save / get_text` 落盘 `~/ai-note.txt`；文件管理器 `navigate /tmp` 返回目录摘要；计算器 `6*7=42`；终端 `echo plox-ai-ok` 返回输出。
  - 工作桌面：默认 5 个（`桌面1..4 / AI 工作台`，`ai_index=4`）；空闲 `.win.ai-win` 数量 0；AI 工作台禁止删除；新增桌面插入 AI 之前；`reorder` 对 AI 拒绝；删除当前普通桌面回到前一个普通桌面（`current=3`，AI 仍在末尾）。
  - 任务生命周期：`task/start` 返回 `switched:false`，用户桌面保持 0；`open_app settings` 生成 `ai:settings` 离屏窗口；`/api/ai/context` 仅返回 AI 窗口目标；任务结束 AI 窗口与 iframe 数量归零。
  - 任务态权限拒绝：切换工作桌面、无 `target_id` 坐标点击、`open_url`、打开未允许应用、操作非 `ai:` 窗口均返回明确错误。
  - 极简 Agent：stub OpenAI tool-calling 服务端到端完成 `open_app settings → settings.open_page appearance → finish`，任务记录 4 条步骤，状态 `done`。
- 截图：`screenshots/v4.50/05-host-ai-desk-v4.50.png`（宿主 AI 工作台运行态）。

## QEMU UEFI 真机验证（非无头）

- **镜像**：`ploxOS-v4.50-amd64.iso`（2,109,800,448 字节，1.96 GiB，卷标 `NOVAOS_V4`）；QEMU q35 TCG、2 核、1536 MB、OVMF 4M、`virtio-vga,xres=1920,yres=1080`、`usb-tablet`、VNC `:5`、用户态网络。
- **启动**：串口输出 `ploxOS v4.50 (Vega) — x86_64` 与 `novaos login:`；开机动画 `VEGA EDITION` 正常，约 47 秒进入 1920×1080 完整桌面。截图 `00-boot-v4.50.png`、`01-desktop-v4.50.png`。
- **任务视图**：真实 QEMU 桌面左下角任务视图按钮打开 Win11 风格全屏任务视图，底部显示 **5/12** 个工作桌面卡片：`桌面 1`、`桌面 2`、`桌面 3`、`桌面 4`、`AI 工作台`（紫色渐变 + AI 标记）与「新建桌面」。截图 `02-taskview-ai-card-v4.50.png`。
- **AI 任务 API（QEMU 桌面内置终端 curl）**：
  - `POST /api/ai/task/start {"goal":"qemu ai workspace","source":"qemu"}` 返回 `ok:true`、`task.status="active"`、`workspace=4`、`switched:false`，`hint` 说明 AI 工作台已在后台按需启动不会切换用户当前桌面；`workspace` 快照为 `current:0,total:5,names:["桌面 1","桌面 2","桌面 3","桌面 4","AI 工作台"]`。
  - 首次传 `app` 字段被 `/api/ai/act` 拒绝并提示允许的 6 个应用；改传 `app_id:"settings"` 返回 `{"ok":true,"seq":1}`，后台在 AI 工作台创建 `ai:settings`。
  - 切到 AI 工作台后截图 `03-ai-workspace-running-v4.50.png`：左侧「AI 工作台」显示任务运行中、目标 `qemu ai workspace`、耗时、步骤「AI 工作台已启动」「打开应用 settings」及「结束 AI 任务」按钮；右侧显示 AI 的「显示和亮度」设置窗口，用户原桌面未受影响。
  - 点击「结束 AI 任务」后截图 `04-ai-workspace-idle-v4.50.png`：状态「任务已取消 · 窗口已释放」，步骤新增「已取消：宿主手动结束任务」，右侧窗口全部销毁，只剩空桌面与任务记录。
- 说明：QEMU 为 TCG 软件模拟，桌面切换与设置加载有数秒等待；VNC 键盘输入大写字母与特殊字符需逐键处理（已用自写 VNC 输入脚本验证）。未在 QEMU 内运行真实 Qwen 模型驱动 plox_agent（stub 端到端已在宿主完成）。

## 产物与校验

- ISO：`ploxOS-v4.50-amd64.iso`（2,109,800,448 bytes）SHA256 `e24849df4c77b63190574a49d32a70f5b65bba3f667056a70530d85241669ec1`
- squashfs：`filesystem-v4.50.squashfs`（2,000,396,288 bytes）SHA256 `605b046e38e877e871e4d6a1366f7cad52fd1d913bbbbf29e15d3a030293f55c`
- zip：`ploxOS-v4.50-amd64.zip`（2,102,753,329 bytes，1.96 GiB）SHA256 `025a40a5758ed843a186d98143260570f931e281f34ff9e33381f09ffecb8bda`
- 分卷：`ploxOS-v4.50-amd64.zip.001`（1,468,006,400 bytes，1.37 GiB）+ `.002`（634,746,929 bytes，0.59 GiB）
- 备份目录：`/home/user/Doubao/ploxOS-backup/v4.50/`（ISO、squashfs、zip、分卷、CHANGELOG、REPORT、SHA256、截图）
- 源码/文档/官网/截图 zip 与 SHA256 清单见备份目录 `ploxOS-v4.50-zip-SHA256.txt`。

## 已知限制

- AI 工作台仅覆盖 6 个 Web 内置应用，原生 GTK / Wine / 浏览器尚未接入语义接口。
- `plox_agent.py` 真实模型闭环未在 QEMU 内验证；stub 端到端通过。
- 随镜像的 `/etc/ploxos/update.json` 与 `/usr/lib/novaos/update.json` 的 `zip_bytes` 在构建 squashfs 前为占位 0；远端 `update.json` 与仓库清单已填实际值 2,102,753,329。
