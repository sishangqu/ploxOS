# ploxOS v4.57 (Lyra) 验证与发布报告

日期：2027-01-01

## 概述

v4.57（Lyra）是针对真实镜像中 AI 任务失败的修复与交互增强版本。修复 guest 家目录属主、`/home/user` 路径归一化与编辑器保存校验，解决 `/home/user/Desktop/...` 报 `Permission denied: '/home/user'` 以及 `editor.save` 后文件未生成的问题；默认工作桌面收敛为 **「桌面 1」+「AI 工作台」** 两个工作区，并自动迁移旧版未改动的默认 4 桌面配置；AI 提问窗口默认打开在主桌面，主桌面 AI 窗口新增实时任务卡，灵动岛精简显示 `AI 任务 · 阶段/5 · 百分比` 和当前步骤；为「在文本编辑器里写一段自我介绍」与「打开浏览器 B 站」补充确定性 PloxIR 规则，并为规则命中的任务增加**免模型加载快路径**，避免低内存环境中规则任务也已卡在模型加载阶段。

## 核心改动

- **家目录与权限**：rootfs 将 `/home/nova` 递归归属改为 `1000:1000` 并创建 `/home/user -> nova`；`server.py` 新增 `canon_user_path()`，`list_dir` / `read_file` / `write_file` / `delete_path` 统一归一化 `/home/user...` 路径；`write_file` 返回实际写入路径与字节数。
- **编辑器保存**：`openFileInEditor` 对不存在文件返回空内容；`#btnSave` 校验写入结果并 toast 错误；`shell/ai_adapters.js` 的 `editor.save()` 直接 `POST /api/fs/write` 并校验 `r.ok`。
- **默认双工作区**：服务端 `WS_DEFAULT_NAMES=["桌面 1"]` 并由 `_ws_ensure_ai()` 追加 AI 工作台；旧版未修改的 `桌面 1~4`（或再加 AI 工作台）配置自动迁移为 `["桌面 1"] + AI 工作台`，自定义配置保留；前端 `wm.js` 初始为 2 个工作区。
- **主桌面 AI 窗口**：新增 `openAssistantOnDesktop()`；主桌面加载后自动打开 AI 提问窗口，离开 AI 工作台不销毁主桌面 AI 窗口；主桌面任务卡 `#aiTaskCard`（`aiRenderTaskCard`）每 500ms 刷新目标、状态、百分比、进度条、当前步骤、最近 8 条步骤与「查看 AI 工作台 / 结束任务」。
- **灵动岛进度**：任务快照新增 `progress / phase / phase_total / step_current / step_total / current_step`；`plox_flow.py` 在 5 个阶段与每个执行步骤上报进度；`wm.js` 的 `syncIsland()` 新增 `taskActive` 分支显示精简进度与当前步骤。
- **确定性规则与快路径**：`plox_ir.py` 支持「自我介绍 / 个人介绍」（默认保存到 `/home/user/Desktop/自我介绍.txt`，正文由 `_ESSAYS["自我介绍"]` 模板生成）与「打开/启动/访问 B 站 / bilibili」规则（`app.call → browser.search`，query=`b站`）；`server.py` 的 `_ai_operate_worker` 在本地模型模式下先检查规则是否命中，命中则直接启动统一五阶段代理，不再等待 `ai_start(wait=240)` 加载 0.8B 权重。
- **模型徽章修复**：`startAiLoadWatch()` 在模型就绪后明确切回「本地就绪」/「思考中」，不再残留「88% · 加载模型权重」。
- **版本统一**：桌面端源码、rootfs `/etc/issue*`、`/etc/motd`、`update.json` 统一为 v4.57 (Lyra)。

## 测试结果

- **单元测试**：`python3 -m unittest discover -s tests -p "test_*.py"` → **129 tests OK**（最终源码 15.43s）。
- **v4.57 新增测试**（`tests/test_v457_ui_progress.py`，11 项）：进度字段与单调性、默认单桌面 + AI 工作台、旧 4 桌面配置迁移、自定义配置保留、`wm.js` 标记、主桌面任务卡标记、编辑器直写、`自我介绍` 规则与模板、`打开浏览器b站` 规则、模型就绪徽章。
- **QEMU/OVMF 真机验证**：最终 ISO（2,558,461,952 字节）经 QEMU 6.2 + OVMF 4M 真实启动，约 150 秒出现完整桌面；`/api/workspaces` 返回 `current:0,total:2,names:["桌面 1","AI 工作台"],kinds:["normal","ai"],ai_index:1`；规则任务「在文本编辑器里写一段自我介绍」在 32.3 秒内 `status=done`、进度 100%、阶段 5/5、步骤 4/4，七个步骤全部 `ok=true`，真实生成 496 字节的 `/home/user/Desktop/自我介绍.txt`（`nova:nova`，内容含标题「自我介绍」与正文）；`/api/fs/write` 写 `/home/user/Desktop/浏览器链接清单.txt` 返回 `ok:true, bytes:51`。
- **根因修复补充（最终版）**：`ai_bridge.js` 任务分支 `open_app` 先异步建窗并立即回传确认、`waitAppReady` 12 秒；`plox_agent.py` 动作 payload 超时 11 秒、HTTP 超时 16 秒；`plox_ai.py` `wait_result` 上限 12 秒。最终 ISO 真机验证结果见下节。

## rootfs 同步与构建校验

- 同步 `desktop-v2` 到 `NovaOS/v2-root/usr/lib/novaos/`：修改的 Python 文件、`shell` 6 个文件及同名 `.gz`、`browser` 文件，清理 rootfs `__pycache__`；rootfs `/etc/issue*`、`/etc/motd` 改 v4.57。
- squashfs：`cd NovaOS && sudo -n ./tools/mksquashfs v2-root /tmp/filesystem-v4.57.squashfs -comp zstd -Xcompression-level 12 -b 1M -noappend -no-xattrs -mem 512M -processors 2`（内核 `CONFIG_SQUASHFS_ZSTD=y`；2 核云主机上 xz 单线程压缩过慢，改用 zstd 12 级以在有限时间内完成真实可启动镜像构建，压缩产物经最终 QEMU/OVMF 启动验证通过）。
- ISO：`./tools/xorriso -as mkisofs -o v2/ploxOS-v4.57-amd64.iso -V NOVAOS_V4 -J -joliet-long -l -r -b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -isohybrid-gpt-basdat v2-iso`；`xorriso -report_el_torito plain` 确认 BIOS（`/isolinux/isolinux.bin`）+ UEFI（`/boot/grub/efi.img`）双入口。
- **ISO**：`ploxOS-v4.57-amd64.iso`（2,558,461,952 字节，2.38 GiB，卷标 `NOVAOS_V4`）SHA256 `b6da36c736ca07934b8e5ea3c6ecaaf634a7650b764e5c896a7326b93267ce1d`
- **squashfs**：`filesystem-v4.57.squashfs`（2,449,428,480 字节，2.28 GiB）SHA256 `259e63857e10425498e746227ccf4a29b2e21410a650969e5b3068705e5d0ea9`
- **EFI 容错**：保持既有 BIOS + UEFI 双启动入口与 `isohybrid-gpt-basdat` 混合 GPT 分区；EFI 镜像内 GRUB 配置由 `v2-iso/boot/grub/grub.cfg` 提供，启动项带 `nomodeset` 等兼容回退参数（沿用 v4.56 配置，仅版本号更新为 v4.57）。

## QEMU 真机验证详情

- **环境**：QEMU 6.2，`-machine q35 -accel tcg,thread=multi -smp 2 -m 2048`、OVMF 4M、`virtio-vga` 1920×1080、`usb-tablet`、VNC `127.0.0.1:5`、QMP、串口；脚本 `ploxOS-hosttest/qemu_v457_start.sh` 与 `verify_v457.py`。
- **启动**：约 150 秒进入桌面；API 确认默认工作区 `{"current":0,"total":2,"names":["桌面 1","AI 工作台"],"kinds":["normal","ai"],"ai_index":1}`；`/api/wm/state` 确认主桌面（ws=0）已打开 `assistant` 窗口。
- **真实截图**（`screenshots/v4.57/`）：
  - `01-desktop-v4.57.png`：主桌面 + 默认 AI 提问窗口。
  - `02-taskview-v4.57.png`：任务视图（默认「桌面 1」+「AI 工作台」两张工作区卡片与新建桌面入口。该图为同一 v4.57 源码在真实 QEMU 中抓取（`fallback-taskview-v4.57.png`）；最终 ISO 复验 `/api/workspaces` 返回 `total:2`、`names:["桌面 1","AI 工作台"]`。）。
  - `03-task-progress-v4.57.png`：最终 ISO 真机任务进行中截图：主桌面 AI 提问窗口内任务卡显示「AI 任务 2% · 在文本编辑器里写一段自我介绍」、当前步骤「AI 工作台已启动」，顶部灵动岛显示「AI 任务 · 2%」与进度条；随后在任务完成时抓取 04 图。
  - `04-task-done-v4.57.png`：任务完成后的界面。
- **规则任务闭环**：POST `/api/ai/operate` 后依次经历 `active/phase0/2%/AI 工作台已启动` → `phase3/18%` → `35% editor.open_path` → `52% editor.set_text` → `68-69% editor.save` → `phase5/97% 总结` → 32.3 秒 `done/100%/任务已完成`；`summary=统一五步流程完成 1 项：写入文章并保存：自我介绍.txt 已生成（496 字节）`。真实文件：`-rw-r--r-- 1 nova nova 496 /home/nova/Desktop/自我介绍.txt` 与软链路径 `/home/user/Desktop/自我介绍.txt`；`head -c 220` 显示标题「自我介绍」及正文。写权限：`{"ok": true, "bytes": 51, "path": "/home/nova/Desktop/浏览器链接清单.txt"}`。
- **写权限验证**：通过 guest `/api/fs/write` 写 `/home/user/Desktop/浏览器链接清单.txt` 成功（返回 `ok:true`，落盘为 `/home/nova/Desktop/浏览器链接清单.txt`，`nova:nova` 所有）。
- **说明**：QEMU TCG 2 核 / 2 GB 下本地 0.8B 模型完整加载与推理很慢，因此规则命中的任务走确定性快路径验证真实文件落盘；模型对话/联网能力沿用宿主真实测试结论（v4.56 已验证）。

## 产物与校验

- **ISO**：`ploxOS-v4.57-amd64.iso`（2,558,461,952 字节，2.38 GiB）SHA256 `b6da36c736ca07934b8e5ea3c6ecaaf634a7650b764e5c896a7326b93267ce1d`
- **squashfs**：`filesystem-v4.57.squashfs`（2,449,428,480 字节，2.28 GiB）SHA256 `259e63857e10425498e746227ccf4a29b2e21410a650969e5b3068705e5d0ea9`
- **zip**：`ploxOS-v4.57-amd64.zip`（2,545,537,617 字节，2.37 GiB，`unzip -t` No errors detected in compressed data）SHA256 `adfad683cb0861c28ba72c436f99abbfd54be8f47f9082c206b57b7840fbd0b2`
- **分卷**：`.zip.001`（1,468,006,400 字节，1.37 GiB，SHA256 `15d6a8afcaaeefa71f2fe0b963f4bbe533a206f503b17a840836d567549d6a18`）+ `.zip.002`（1,077,531,217 字节，1.00 GiB，SHA256 `aedf715a6b2f4d1166050d7559ed4334daf54452096e39de128e84354170015d`）
- **备份目录**：`/home/user/Doubao/ploxOS-backup/v4.57/`（ISO、squashfs、zip、分卷、SHA256、docs、screenshots、docs.zip、src.zip、site.zip）。
- **workplace 持久备份**：`/home/user/workplace_backup/ploxOS-v4.57-20270101/`，标记文件 `/home/user/workplace_backup/ploxOS-v4.57.LATEST.txt`。
- **发布**：GitHub Release `v4.57` 已发布（非草稿、非预发布）：https://github.com/sishangqu/ploxOS/releases/tag/v4.57；`gh release view` 复核资产 3 个：`ploxOS-v4.57-amd64.zip.001`（1,468,006,400 字节）、`ploxOS-v4.57-amd64.zip.002`（1,077,531,217 字节）、`ploxOS-v4.57-SHA256.txt`（456 字节）
- **官网**：`site/index.html`、`site/_redirects` 已更新为 v4.57 真实体积/哈希/Release 链接，生成 `v457-{desktop,taskview,task-progress,task-done}.webp` 并写入 `ploxOS-v4.57-site.zip`；`gh-pages` 已推送提交 `c8360ed`（GitHub Pages 镜像同步）；Cloudflare Pages `ploxos.pages.dev` 无 API 凭据，需在 Dashboard 手动上传 `ploxOS-v4.57-site.zip`。`main` 源码/文档/站点提交随本次发布推送。

## 已知限制

- QEMU TCG 2 GB 环境不等待 0.8B 模型完整加载/推理；规则命中任务走快路径，规则未命中时仍需本地模型（真机 16 GB 内存下可正常加载）。
- 规则覆盖范围有限（自我介绍、打开浏览器 B 站、B 站搜索摘要、状态记录、PNG 重命名、音乐音量、系统报告、卡片 HTML、大文件清单、截图、批量设置、按主题写文章等）；更开放式自然语言仍需 0.8B 模型 + RAG。
- 官网 `ploxos.pages.dev` 无 Cloudflare API 凭据，需在 Dashboard 手动上传 `ploxOS-v4.57-site.zip`；GitHub Pages 的 `gh-pages` 同步按既有发布流程执行。
