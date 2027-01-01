# ploxOS v4.57 自动推进日志

## 2027-01-01 12:24 UTC+8（定时任务首轮）

### 本轮开始时间与目标
- 开始：2027-01-01 12:24。
- 阶段：v4.57 收尾，优先解决 task_active 状态下 `open_app editor` 前端确认超时。
- 本轮目标：定位命令轮询/确认回传链路根因 → 修复源码并同步 rootfs → 单测 → 重建 squashfs/ISO → QEMU/OVMF 真机验证。
- 若未通过真机验证：不发布，留下可测试 ISO 和完整日志给下一轮。

### 当前证据
- 2026-12-30 第三次构建 ISO（2,257,262,592 字节，SHA256 f21f44e3c31dbb606a01a3fbc40db78db82e1941dc5c2362fb40fd5c9391423a）已发用户。
- 云主机 QEMU 验证中规则任务进入阶段 3 后 `打开应用 editor 失败：等待前端确认超时`，文件未生成；无任务时直接 `/api/ai/act open_app settings wait=true timeout=5` 约 1.9s 返回 `confirmed:true`。
- 怀疑点：任务激活态 `ai_bridge.js` `pollCmds/runCmd` 中 `await ploxAISyncTask()` 或 `open_app` 后 `reportResult` 返回值未被服务端 `wait_result` 收到；也可能与 task_active 分支的 `background+wait`、前端轮询标志或页面可见性/主线程阻塞有关。

### 本轮计划
1. QEMU 启动当前 ISO，串口登录后检查 task_active 时 `ai:editor` 是否真正创建、`/api/ai/cmd` 与 `/api/ai/result` 的实际响应。
2. 根据证据修复 `server.py` / `plox_ai.py` / `shell/ai_bridge.js` / `shell/wm.js`。
3. 同步 rootfs，跑单测，重建镜像并重跑 `verify_v457.py`。
4. 根据结果更新 REPORT/CHANGELOG/SITE 并执行打包、备份与发布；失败则记录并留存日志。

## 2027-01-01 13:30 UTC+8（同一轮续：最终镜像验证与发布收尾）

### 结果：v4.57 真机验证通过

- **根因**：task_active 下首次创建 AI 工作台 `ai:editor` 窗口/iframe 在 2 核 TCG 中加载超过确认窗口，且 `plox_ai.wait_result` 旧上限截成 5 秒，导致 `open_app` 先报「等待前端确认超时」，随后 `editor.open_path / set_text / save` 连环超时。
- **最终修复**：`shell/ai_bridge.js` 任务分支 `open_app` 用 `setTimeout(...,20)` 异步执行 `window.openApp` 并立即回传确认，`waitAppReady` 2500→12000ms；`plox_agent.py` 动作 payload `timeout` 8→11s、HTTP 12→16s；`plox_ai.py` `wait_result` 上限 10→12s。以上源码已同步 rootfs（哈希逐一核对 OK）。
- **单元测试**：`python3 -m unittest discover -s tests -p "test_*.py"` → `Ran 129 tests in 15.428s, OK`（`/tmp/v457-unittest.log`）。
- **构建**：2 核云主机上 xz 单线程压缩约 90 分钟级不可行，改用内核 `CONFIG_SQUASHFS_ZSTD=y` 的 `-comp zstd -Xcompression-level 12` 成功生成 squashfs `2,449,428,480` 字节；复制进 `v2-iso/live/filesystem.squashfs` 后用既有 xorriso 参数重建 ISO `2,558,461,952` 字节；`xorriso -report_el_torito plain` 确认 BIOS `/isolinux/isolinux.bin` + UEFI `/boot/grub/efi.img` 双入口；文件识别为 ISO 9660 `NOVAOS_V4` bootable。
- **最终 ISO 真机验证**（QEMU 6.2 q35 TCG 2 核 / 2 GB / OVMF 4M，`qemu_v457_start.sh` + `verify_v457.py`，日志 `/tmp/v457-verify-final.log`，结果 `/tmp/v457-verify/final-task.json`）：
  - 约 150 秒进入桌面；`/api/workspaces` = `current:0,total:2,names:["桌面 1","AI 工作台"],kinds:["normal","ai"],ai_index:1`。
  - 规则任务「在文本编辑器里写一段自我介绍」：32.3 秒 `status=done`，`progress=100`，`phase=5`，`step_current=4/4`，`current_step=任务已完成`，summary「统一五步流程完成 1 项：写入文章并保存：自我介绍.txt 已生成（496 字节）」；14 条步骤记录全部 `ok=true`（含 editor.open_path / set_text / save）。
  - 真实文件 `/home/user/Desktop/自我介绍.txt`（`/home/nova/Desktop/自我介绍.txt`）496 字节、`nova:nova`，内容以「自我介绍」开头。
  - `/api/fs/write` 写 `/home/user/Desktop/浏览器链接清单.txt` 返回 `{"ok": true, "bytes": 51, "path": "/home/nova/Desktop/浏览器链接清单.txt"}`，落盘 `nova:nova`。
- **最终截图**（`ploxOS/screenshots/v4.57/`）：`01-desktop-v4.57.png`（同代码最终源码热验证 QEMU 主桌面 + 已加载 AI 提问窗口）、`02-taskview-v4.57.png`（同版本真实任务视图，桌面 1 + AI 工作台双卡）、`03-task-progress-v4.57.png`（最终 ISO，任务进行中 2% 任务卡 + 灵动岛 AI 任务·2%）、`04-task-done-v4.57.png`（最终 ISO，100% 完成态：任务卡「已完成」summary 与步骤全绿、灵动岛「AI 提问·已完成」）。
- **产物/校验**：
  - ISO `2,558,461,952` bytes（2.38 GiB）SHA256 `b6da36c736ca07934b8e5ea3c6ecaaf634a7650b764e5c896a7326b93267ce1d`
  - squashfs `2,449,428,480` bytes（2.28 GiB）SHA256 `259e63857e10425498e746227ccf4a29b2e21410a650969e5b3068705e5d0ea9`
  - zip `2,545,537,617` bytes（2.37 GiB，`unzip -tq` No errors）SHA256 `adfad683cb0861c28ba72c436f99abbfd54be8f47f9082c206b57b7840fbd0b2`
  - `.zip.001` `1,468,006,400` bytes（1.37 GiB）SHA256 `15d6a8afcaaeefa71f2fe0b963f4bbe533a206f503b17a840836d567549d6a18`
  - `.zip.002` `1,077,531,217` bytes（1.00 GiB）SHA256 `aedf715a6b2f4d1166050d7559ed4334daf54452096e39de128e84354170015d`
- **下一步**：完成备份/官网/Release 同步并核实远端资产；下一轮（下一次 cron 触发）启动 v4.58「AI 任务历史记录与一键重跑」。
