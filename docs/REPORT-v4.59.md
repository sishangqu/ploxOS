# ploxOS v4.59 (Vela) 验证与发布报告

日期：2027-01-01

## 概述

v4.59（Vela）完成用户 2027-01-01 新增的两个核心需求，并合入原计划的 AI 任务历史管理升级：

1. **文件管理器 Windows 风格磁盘视图与层层深入**：新增多磁盘卷接口与「此电脑」界面，主区域展示设备与驱动器卡片、左侧快速访问与磁盘卷导航、可点击面包屑；支持从系统盘/数据盘逐层进入任意目录、返回/前进/上一级/回此电脑，未挂载磁盘一键挂载后自动进入。
2. **桌面存储卡片多磁盘轮播**：不再固定根盘，6 秒自动轮播全部卷（圆点/键盘可切换），已挂载卷显示容量与使用率、未挂载卷可点击挂载。
3. **AI 任务历史管理升级**：搜索/状态筛选/全量统计/详情展开/单条删除/唯一 `history_id`，修复旧历史重复任务 id 导致的串条问题。

## 核心改动

- **后端（`desktop-v2/server.py`）**：
  - 新增 `storage_volumes(auto=False)`：基于 `_disk_tree()` 的 lsblk 树遍历分区与无分区整盘，分类 `system` / `data` / `removable` / `live` / `unmounted`，挂载卷用 `_fs_usage()` 计算真实容量；无 lsblk 或未发现根挂载时合成「系统盘」回退；过滤 `[SWAP]`、swap 与 `zram*` 内存交换伪磁盘（真机首轮验证发现 zram0 被误显示为 0 B 可用的只读数据盘，已在最终 ISO 修复并补单测）。
  - 新增 `GET /api/storage/volumes` 与别名 `GET /api/fs/volumes`（`auto` 默认开，`auto=0/false` 关闭）；`/api/ai/capabilities` 增加 `storage.volumes_endpoint` 与端点列表。
  - `list_dir()` 增加 `ok/requested/fallback/name/parent/mount/fstype/total/truncated` 元数据；挂载/卸载沿用 `/api/disk/mount`（udisksctl 优先，失败回退 sudo mount 至 `/media/<dev>` 并 chmod 777）。
  - `GET /api/ai/history` 支持 `q`、`status`、`limit` 参数并保持旧参数兼容；新增 `POST /api/ai/history/delete {"id"}` 单条删除。
- **AI 历史（`desktop-v2/plox_ai.py`）**：
  - `ai_history(q,status,limit)` 返回全量 `stats`（total/done/failed/cancelled/success_rate/avg_elapsed）与筛选后的 `items/total/applied_limit`；非法状态返回错误；`ai_history_delete()` 原子读写 `ai-history.json`（0600），优先按唯一 `history_id` 删除单条，兼容按旧任务 id 取第一条。
  - 每条记录带唯一 `history_id`（新记录 `h-<ms>-<uuid10>`；旧记录加载时生成去重 `legacy-<ms>-<taskid>`），修复跨进程重启后 `ai-task-1` 复用导致详情/删除/重跑串条。
- **文件管理器前端（`shell/app.js`、`shell/index.html`、`shell/style.css`）**：`fmFetchVolumes()` 读取 `/api/storage/volumes?auto=1` 并缓存；「此电脑」双栏视图与驱动器卡片（容量条/徽标/只读/未挂载虚线）；工具栏 后退/前进/上一级/此电脑/刷新 + 可点击面包屑；`fmMountAndOpen()` 调 `/api/disk/mount` 后刷新卷并进入挂载点；双击目录逐层进入；`/home/nova` 不再被面包屑特判覆盖，路径按 `此电脑 › 系统盘 › home › nova › Desktop` 或 `此电脑 › DATA › 文档 › ploxOS资料` 逐级显示。
- **桌面存储卡片（`shell/app.js`）**：`initStorageCard()` 每 6 秒轮播 `STORAGE_VOLS` 全部卷，圆点 `data-store-idx` 可点击、卡片聚焦后 ←/→ 切换、Enter/空格点击打开当前卷或挂载未挂载卷；每 30 秒刷新卷数据；`refreshStats` 仅在卷数据为空时回退，不覆盖轮播结果；未挂载卷显示「未挂载 · 容量 · 点击挂载」。
- **AI 工作台历史面板（`shell/wm.js`、`shell/index.html`、`shell/style.css`）**：搜索框（240ms 防抖）、状态下拉筛选、统计行、来源 chip、详情展开（步骤列表/错误/编号/用时）、重跑与单条删除按钮；行键与重跑/删除键改为 `history_id || id`；请求代次防竞态。
- **AI 桥接（`shell/ai_bridge.js`）**：非 AI 工作台的 `open_app` 传递 `arg` 给 `window.openApp(id, {arg})`，支持打开文件管理器指定目录等自动化/深链。
- **版本统一 4.59 / Vela**：`server.py`、`plox_ai.py`、`plox_extras.py`、`plox_guard.py`、`shell/ai_adapters.js`、`shell/wm.js`、`app.js`、`index.html`、`update.json`、rootfs `/etc/issue*`、`/etc/motd` 全部更新；`.js/.css/.html` 与同名 `.gz` 成对刷新。

## 测试结果

- **全量单元测试**：`cd ploxOS && python3 -m unittest discover -s tests -p "test_*.py"` → **148 tests OK**（日志 `/tmp/v459-unittest.log`）。
- **新增 `tests/test_v459_storage_files.py`（8 项）**：多卷分类（系统/数据/可移动/未挂载）与 zram 过滤、无 lsblk 合成根卷回退、存储路由与 capabilities、list_dir 导航元数据、历史筛选/统计/limit/非法状态、单条删除持久化与 0600、旧历史重复任务 id 的唯一 `history_id` 与单条删除、路由/UI/版本元数据断言（含 `ai_bridge` arg 深链与 gzip 配对）。
- **更新既有断言**：版本断言更新到 4.59 / Vela；`test_v458_ai_history.py` 路由字面断言更新为参数化解析。
- **本地无头浏览器实测**（Playwright + 本地 server 8766，`PLOXOS_AI_DISABLED=1`）：桌面存储卡片 6.8 秒内由「系统盘」切换到第二卷，圆点数量随卷数变化；文件管理器此电脑→系统盘→home→返回/上一级点击通过；AI 工作台历史搜索/状态筛选/详情展开正常。本地过程截图 `/tmp/v459-local-*.png`（非发布资产）。

## rootfs 同步与构建校验

- 同步 `desktop-v2` 到 `NovaOS/v2-root/usr/lib/novaos/`：`server.py, plox_ai.py, plox_extras.py, plox_guard.py, update.json, plox_browser.py`；`shell/` 下 `app.js(.gz), wm.js(.gz), index.html(.gz), style.css(.gz), ai_adapters.js(.gz), ai_bridge.js(.gz)`；`usr/share/ploxos/browser/home.html`；`etc/issue, issue.net, motd` 更新为 v4.59 (Vela)；清理 `__pycache__`；逐文件 SHA256 校验一致（含最终 zram 过滤修改后的 `server.py`）。
- **squashfs**：`cd NovaOS && sudo -n ./tools/mksquashfs v2-root /tmp/filesystem-v4.59.squashfs -comp zstd -Xcompression-level 12 -b 1M -noappend -no-xattrs -mem 512M -processors 2` → 2,449,461,248 字节，SHA256 `15fe7ed9a101a4f642ba69216e23bc44ead498b0ca213a8740b4919c0a2e348a`。
- **ISO**：`./tools/xorriso -as mkisofs -o v2/ploxOS-v4.59-amd64.iso -V NOVAOS_V4 -J -joliet-long -l -r -b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -isohybrid-gpt-basdat v2-iso` → 2,558,494,720 字节；`xorriso -indev ... -report_el_torito plain` 确认 BIOS `/isolinux/isolinux.bin` 与 UEFI `/boot/grub/efi.img` 双入口。

## QEMU/OVMF 真机验证

- **环境**：本机重新安装 QEMU 6.2 + OVMF（临时阿里云源 `/tmp/ubuntu-aliyun.list`，未改系统 sources.list）；`ploxOS-hosttest/qemu_v459_start.sh`（在 v4.58 参数上增加 `-drive file=/tmp/v459-data.img,if=virtio,format=raw`：128 MB ext4 卷标 `DATA`，含 `/文档/ploxOS资料/发布说明.txt`、`/项目/2027/路线.txt`、`/README.txt`、`/图片/`）。验证脚本 `ploxOS-hosttest/verify_v459.py` 全自动执行并留存 `/tmp/v459-verify/{report.json, volumes-initial.json, volumes-after-mount.json, *.ppm}` 与日志 `/tmp/v459-verify.log`。
- **首轮真机（发现并修复）**：
  1. 真实 `/api/storage/volumes` 暴露 zram0 被分类为「数据盘 zram0 /dev/zram0 · 只读 0 B/980 MB / 0% · 剩 0 B」并出现在桌面存储卡片与文件管理器驱动器；已修复 `storage_volumes()` 过滤 swap/zram 并补单测重新构建。
  2. 验证脚本本身修正：存储卡片已挂载/未挂载 title 不同、目标 id 随轮播不变、TCG 下文件管理器 iframe 首帧较慢、AI 历史按钮语义 label 优先取 title（「查看任务步骤与结果」「删除这条历史记录」等），并等待真实卡片数据加载与搜索防抖后再断言。
- **最终 ISO 真机结果（34/34 PASS，VERIFY_EXIT=0）**：
  - 启动约 80 秒 shell ready；`GET /api/storage/volumes`：`count=2, mounted=1, unmounted=1, total_bytes=1,027,993,600`，卷为 `root 系统盘 overlay overlay /`（2% 已用）与 `vol-vda DATA /dev/vda ext4 unmounted`（128 MB）；zram 已不出现；`/api/fs/volumes?auto=0` 别名一致。
  - **桌面存储卡片**：检测到 2 个圆点 `查看系统盘`、`查看DATA`；真实轮播在不同卷之间切换：抓取到 `DATA · 未挂载 · 128 MB 点击管理磁盘`（文本「存储 未挂载 -- 未挂载 DATA 未挂载 · 128 MB · 点击挂载」）→ 6 秒级切换到 `系统盘（overlay · overlay）· 19.8 MB / 980 MB 点击打开文件管理`（「存储 系统盘 2% 已用 系统盘 19.8 MB / 980 MB · 剩 961 MB」）；挂载 DATA 后另抓取桌面存储卡片显示 `DATA · 只读 9% 已用 9.0 MB / 104 MB`（数据盘已挂载状态）。
  - **文件管理器此电脑**：`open_app files` 后默认根为「此电脑」，2 张驱动器卡片：系统盘（overlay · overlay，19.8 MB 已用 / 980 MB，2% · 剩 961 MB）与 DATA（/dev/vda · ext4，未挂载 · 128 MB，点击挂载并打开）。
  - **系统盘逐层深入**：点击系统盘 → 面包屑 `['此电脑','系统盘']`，行含 `home`；双击 `home` → `['此电脑','系统盘','home']`，行含 `nova,user`；双击 `nova` → `['此电脑','系统盘','home','nova']`，行含 Desktop/Downloads/Music/Pictures/Videos；双击 `Desktop` → 面包屑 `['此电脑','系统盘','home','nova','Desktop']`，行含 `ploxOS-演示文稿示例.pptx、欢迎.txt、示例数据.csv`。
  - **返回/上一级/面包屑**：点击「上一级」回到 `['此电脑','系统盘','home','nova']` 并见 Desktop；点击面包屑「此电脑」回到驱动器视图并见系统盘卡片。
  - **DATA 未挂载盘挂载与深入**：点击 DATA 卡片（`DATA /dev/vda · ext4 未挂载 未挂载 · 128 MB 点击挂载并打开`）→ 真实挂载到 `/media/nova/DATA`（`GET /api/storage/volumes` 变为 `mounted:true, kind:data, path:/media/nova/DATA, total_h:104 MB, free_h:94.9 MB, pct:9`，`mounted=2,unmounted=0`）；自动进入 DATA 根（面包屑 `['此电脑','DATA']`，行 `lost+found、图片、文档、项目、README.txt`）；guest 内 `cat /media/nova/DATA/文档/ploxOS资料/发布说明.txt` 返回「ploxOS v4.59 数据盘深层文件验证：从这里逐层进入文档/ploxOS资料/发布说明.txt」；双击 `文档` → `['此电脑','DATA','文档']` 行 `ploxOS资料`；双击 `ploxOS资料` → 面包屑 `['此电脑','DATA','文档','ploxOS资料']` 行 `发布说明.txt`（101 B）。
  - **真实 AI 任务与历史**：清空历史后，任务 1「在文本编辑器里写一段自我介绍」`POST /api/ai/operate` → `done`，进度 100%、阶段 5/5、步骤 4/4，耗时 28.0 秒，`source=ai_chat`，摘要「统一五步流程完成 1 项：写入文章并保存：自我介绍.txt 已生成（496 字节）」；guest 真实文件 `-rw-r--r-- 1 nova nova 496 /home/nova/Desktop/自我介绍.txt`（`/home/user/Desktop/自我介绍.txt` 同路径）内容以「自我介绍」开头。任务 2 以 `source=history` 重跑 → `done`，耗时 27.9 秒，`source=history`。
  - **历史接口/统计/筛选/删除**：历史 `total=2`，唯一 `history_id=['h-1798797331948-92beec6979','h-1798797301008-710e5f12fc']`，来源 `['history','ai_chat']`，`stats={total:2, done:2, failed:0, cancelled:0, success_rate:100.0, avg_elapsed:27.6}`；`q=自我介绍&status=done` 返回 2 条且 stats.total=2；`status=error` 返回 0 条但 stats.total=2；不存在关键词返回 0 条；`status=done&limit=1` 返回 1 条且 `applied_limit=1`；历史文件 `/home/nova/.config/ploxos/ai-history.json` 为 `-rw------- nova:nova`（8273 字节，2 条，含 `history_id` 等 23 字段）；`POST /api/ai/history/delete` 删除最新一条（`deleted:1, total:1`），剩余 `history_id` 不同且文件 0600 更新为 4175 字节 1 条。
  - **AI 工作台历史 UI**：切到 AI 工作台后语义目标识别到 6 个历史按钮（2 条记录 × 详情/重跑/删除，label 分别为「查看任务步骤与结果」「使用相同目标重新运行」「删除这条历史记录」）；搜索输入 `搜索目标、摘要或编号…` 语义 set_value 不存在的关键词 → 删除按钮 0；清空搜索 → 恢复 2 个删除按钮；状态下拉 `按状态筛选` 设为 `error` → 删除按钮 0；随后恢复全部。

## 真实截图

目录 `ploxOS/screenshots/v4.59/`（最终 ISO 经 QEMU/OVMF 真实 1920×1080 抓屏转 PNG）：
- `desktop-storage-system-v4.59.png`：主桌面存储卡片显示系统盘（圆环 2%、19.8 MB 已用 / 980 MB、剩 961 MB、2 个卷指示点）。
- `desktop-storage-data-v4.59.png`：主桌面存储卡片轮播显示 DATA 数据盘（挂载后圆环 9%、9.0 MB 已用 / 104 MB）。
- `files-this-pc-v4.59.png`：文件管理器「此电脑」：左侧快速访问 + 此电脑 / 系统盘 / DATA 卷列表；右侧文件夹磁贴与「设备和驱动器」两张卡片（系统盘容量条、DATA 未挂载虚线卡片）。
- `files-system-root-v4.59.png`：系统盘根目录与面包屑 `此电脑 › 系统盘`，目录逐行列表（bin/boot/dev/etc/home…）。
- `files-system-deep-v4.59.png`：系统盘深层 Desktop，面包屑 `此电脑 › 系统盘 › home › nova › Desktop`，文件列表含 ploxOS-演示文稿示例.pptx、欢迎.txt、示例数据.csv。
- `files-data-root-v4.59.png`：点击 DATA 卡片挂载后自动进入数据盘根，面包屑 `此电脑 › DATA`，列表 lost+found、图片、文档、项目、README.txt。
- `files-data-deep-v4.59.png`：数据盘深层 `此电脑 › DATA › 文档 › ploxOS资料`，显示 `发布说明.txt`。
- `ai-history-v4.59.png`：AI 工作台任务历史面板，搜索框/状态筛选/统计行 `共 2 条 · 完成率 100% · 平均 27.6s`，两条已完成记录（历史重跑与 AI 对话）及详情/重跑/删除按钮。
- `ai-history-search-empty-v4.59.png`：AI 历史搜索不存在的关键词后空态「没有符合筛选条件的任务」与筛选计数。

官网 WebP 资产（`site/assets/`）：`v459-files-this-pc.webp`、`v459-files-deep.webp`、`v459-files-data.webp`、`v459-storage-card.webp`、`v459-ai-history.webp`（均来自上述真实 QEMU 截图，1920×1080）。

## 产物与校验

- **ISO**：`ploxOS-v4.59-amd64.iso`（2,558,494,720 字节，2.38 GiB，卷标 `NOVAOS_V4`）SHA256 `b48ae170959ddba80f16b606750255b32930a34a023798cb95bab13defd43c74`
- **squashfs**：`filesystem-v4.59.squashfs`（2,449,461,248 字节，2.28 GiB）SHA256 `15fe7ed9a101a4f642ba69216e23bc44ead498b0ca213a8740b4919c0a2e348a`
- **zip**：`ploxOS-v4.59-amd64.zip`（2,545,011,540 字节，2.37 GiB，`unzip -tq` 无错误）SHA256 `072b3673098cdfdb09dac4407ef9a29fdf9bd762943320c0c5e14b09f4b6d56b`
- **分卷**：`.zip.001`（1,468,006,400 字节，1.37 GiB）SHA256 `3c1441ba6c52948b32cc526e3e683a5fe575f6ed77fbf98191915352d8928ed1` + `.zip.002`（1,077,005,140 字节，1.00 GiB）SHA256 `2baff97b6d0ad7fcd5f52b00d16f22298eb9f5c4e9ef6e128c44fd00daab57bb`；`cat .001 .002` 合并后与完整 zip 一致。
- **SHA256 清单**：`ploxOS-v4.59-SHA256.txt` / `ploxOS-v4.59-zip-SHA256.txt`（ISO、squashfs、zip、.001、.002 五条）。
- **本地备份**：`/home/user/Doubao/ploxOS-backup/v4.59/`（ISO、squashfs、zip、分卷、SHA256、docs、screenshots、docs.zip、src.zip、site.zip、LATEST 标记；`ploxOS-v4.59.LATEST.txt`）。
- **workplace 持久备份**：`/home/user/workplace_backup/ploxOS-v4.59-20270101/`（9.5 GB，与本地备份额 8 个归档逐一 SHA256 一致），标记 `/home/user/workplace_backup/ploxOS-v4.59.LATEST.txt`；旧版本备份保留不删。
- **GitHub Release**：https://github.com/sishangqu/ploxOS/releases/tag/v4.59 （发布与资产见下方「发布记录」）。
- **Git 同步**：`main` 与 `gh-pages` 推送复核见发布记录。
- **官网**：`ploxOS/site/index.html`、`site/_redirects`（302 → v4.59 Release）、`site/SITE.md`、`SITE.md`、`site/sitemap.xml`（lastmod 2027-01-01）更新；Cloudflare Pages `ploxos.pages.dev` 无 API 凭据，需在 Dashboard 手动上传 `ploxOS-v4.59-site.zip`；GitHub Pages `gh-pages` 同步推送。
- **已知说明**：ISO 与 squashfs 内嵌的 `/usr/lib/novaos/update.json` 为构建时的 v4.59 链接与 `zip_bytes:0`（zip 尚未生成前构建）；构建完成后已把实测 `zip_bytes:2545011540` 回填到 `ploxOS/update.json`、`desktop-v2/update.json` 与 rootfs 磁盘文件，与 v4.58 处理一致，不阻塞在线更新。


## 发布记录（2027-01-01）

- **最终单测（回填 zip_bytes 后复跑）**：`python3 -m unittest discover -s tests -p "test_*.py"` → **148 tests OK**，日志 `/tmp/v459-unittest-final.log`。
- **GitHub Release**：https://github.com/sishangqu/ploxOS/releases/tag/v4.59 （tag `v4.59`，标题 `ploxOS v4.59 — Vela`，`draft=false`，已设为 latest；release API 确认 latest 指向 v4.59）。
  - 资产 `ploxOS-v4.59-amd64.zip.001`：1,468,006,400 字节，GitHub 资产 digest `sha256:3c1441ba6c52948b32cc526e3e683a5fe575f6ed77fbf98191915352d8928ed1`（与本地一致）。
  - 资产 `ploxOS-v4.59-amd64.zip.002`：1,077,005,140 字节，GitHub 资产 digest `sha256:2baff97b6d0ad7fcd5f52b00d16f22298eb9f5c4e9ef6e128c44fd00daab57bb`（与本地一致）。
  - 资产 `ploxOS-v4.59-SHA256.txt`：456 字节，含 ISO / squashfs / zip / .001 / .002 五条校验，供应用内更新校验使用。
- **Git 同步**：`main` 功能提交 `6bcf41a`（v4.59 源码/测试断言/文档/截图/官网/update.json），tag `v4.59` → `6bcf41a`；随后 `main` 追加本轮报告/ROADMAP/AUTO-PROGRESS 收尾提交。`gh-pages` 提交 `095fc09`（site/ 全量同步，含 `v459-*.webp` 5 张新资产、index/_redirects/SITE.md）。`git ls-remote` 复核 remote refs 一致。
- **双备份**：`/home/user/Doubao/ploxOS-backup/v4.59/` 与 `/home/user/workplace_backup/ploxOS-v4.59-20270101/` 均含 ISO、squashfs、zip、.001/.002、SHA256 清单、docs/、screenshots/（9 张 PNG）、docs.zip、src.zip（3.5 MB，源码/测试/README/SITE/update.json）、site.zip（2.0 MB）；8 个归档逐文件 SHA256 两处一致；`ploxOS-v4.59.LATEST.txt` 标记最新版并指向旧备份 `/home/user/workplace_backup/ploxOS-v4.58-20270101/`。
- **官网**：`site/index.html` 更新到 v4.59 Vela（meta/OG、hero、下载体积/哈希/Release 链接、5 张 v4.59 画廊 WebP、性能区、FAQ、更新日志、footer），`_redirects` 302 → `releases/tag/v4.59`，`SITE.md`/`site/SITE.md` 同步；GitHub Pages `gh-pages` 已推送。`ploxos.pages.dev`（Cloudflare Pages）仍无 API 凭据，需在 Dashboard 手动上传 `ploxOS-v4.59-site.zip`。
- **已知限制**：udisks 挂载的 ext4 DATA 根目录默认 `root:root 755`，服务端 `os.access(W_OK)` 为 false，桌面存储卡片与文件管理器会显示「只读」徽标，但可正常浏览与读取（回退 sudo mount 路径会 chmod 777）；如需写入可后续在 v4.60 文件操作中处理属主/权限。ISO 内嵌 `update.json` 保持构建时 `zip_bytes:0`，磁盘 rootfs 文件已回填 `2545011540`（同 v4.58 处理，不影响应用内更新校验）。
