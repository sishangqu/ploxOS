# ploxOS v4.62 (Yuki) 验证与发布报告

日期：2027-01-02（Asia/Shanghai）
版本：**v4.62 · Yuki**
主题：文件管理器多标签页、批量重命名（查找替换 / 前缀后缀 / 连续编号）与两阶段安全落盘

## 概述

v4.62 在 v4.61 多选/剪贴板/拖拽/快捷键基础上，把文件管理器升级为带 **浏览器式多标签页** 与 **批量重命名** 的完整工作流：每个标签独立保存路径、后退/前进历史与搜索/排序/隐藏文件视图，支持 Ctrl+T/W/Tab、点击切换、复制当前路径为新标签，关闭最后一个标签保持当前目录并重置空态。批量重命名弹窗提供查找替换、前缀/后缀与连续编号（起始值/位数/保留扩展名）三种模式，实时旧名→新名预览并即时阻止非法名/重复名/已存在同名项目；新增后端 `POST /api/fs/batch-rename`，全量预检后使用同目录临时名两阶段落盘，任一失败自动回滚，支持同批交换/链式改名并逐项返回结果。最终 ISO 经 QEMU/OVMF 真机 **52/52** 项通过。

## 核心改动

- **后端（`desktop-v2/server.py`）**：
  - 新增 `POST /api/fs/batch-rename` 路由、`fs_batch_rename(data)`、`_fs_batch_rename_gen(...)` 与 `_FS_RENAME_MODES=("replace","affix","number")`；`ai_capabilities.endpoints` 增加该路由，共 **29 项**。
  - 支持显式 `items:[{path,name|new_name}]` 与规则生成 `mode+paths`：`replace`（`find`/`replace`/`include_ext`，默认保留扩展名）、`affix`（`prefix`/`suffix`/`keep_ext`，默认保留扩展名）、`number`（`prefix`/`start`/`digits` 1–8/`keep_ext`，默认保留扩展名）；`preview:true` 只读返回逐项预览。
  - 全量预检：`_FS_BATCH_MAX=200`；校验参数、路径 guard（`reject_common=True`）、存在性、软链、重复源、`_fs_name_ok`、同目录、父目录可写、同批重复目标名、目标已存在同名项目等；允许源同时作为同批其它项目标（交换/链式改名）；任一错误整批 `ok:false` 不落盘，HTTP 400 返回 `conflict`、`conflicts`、`errors`、逐项 `items` 与 `failed`。
  - 执行阶段先全部重命名为同目录临时名 `.plox-batchrename-<hex>-<i>.tmp`，再统一落到最终名；中途失败先回退已落盘目标、再恢复所有临时名，返回逐项结果与 `mapping`。
- **前端（`desktop-v2/shell/app.js`、`style.css`、`ai_bridge.js`、`index.html`、`wm.js`、`ai_adapters.js`）**：
  - 多标签：`fmDefaultView()`、`FM_TABS`、`FM_TAB_ACTIVE`、`FM_RENAME`；辅助函数 `fmTabLabel/fmEnsureTabs/fmSaveActiveTab/fmLoadActiveTab/fmClearTabSelection/fmTabsBarHtml/fmBindTabs/fmNewTab/fmDuplicateTab/fmSwitchTab/fmCloseTab/fmCycleTab`；标签栏注入 `fmVolumesHtml/fmDirHtml/fmTrashHtml`；`openFiles` 改为异步 wrapper + `fmOpenFilesCore`，`fmRefreshDirList` 起始与核心更新 loc 后 `fmSaveActiveTab()`；状态仅内存会话不写磁盘；新标签默认 `/home/nova`；复制标签复制当前路径与 view；关闭最后标签保留当前目录并重置历史/视图；`fmKeydown` 顶部处理 Ctrl+T/W/Tab（Shift+Ctrl+Tab 反向）。
  - 批量重命名：工具栏 `#fmBatchRename`（无选中或回收站禁用）、右键菜单批量项、`fmRenameSelectedEntries/fmRenameExtOf/fmBatchRenamePlan/fmBatchRenameUpdatePreview/fmBatchRenameOpen/fmBatchRenameApply`；弹窗 `#fmOverlay`（`role=dialog`，`aria-label="批量重命名"`）、模式按钮 `data-rename-mode="replace|affix|number"`、输入 `#fmRenameFind/#fmRenameReplace/#fmRenameIncludeExt`、`#fmRenamePrefix/#fmRenameSuffix/#fmRenameKeepExt`、`#fmRenameNumPrefix/#fmRenameStart/#fmRenameDigits/#fmRenameNumKeepExt`、`.fm-rename-row`（`role=listitem`，`aria-label="旧名 → 新名（错误）"`）、`#fmRenameSummary/#fmRenameError/#fmRenameCancel/#fmRenameApply`（aria-label `确认批量重命名`）；前端实时检测空名/非法字符/重复名/已存在同名项目并禁用应用；成功后关闭弹窗、刷新目录并选中新路径。
  - 样式与语义目标：`shell/style.css` 追加 `.fm-tabs/.fm-tab/.fm-tab.on/.fm-tab-close/.fm-tab-add/.fm-rename-dialog/.fm-rename-modes/.fm-rename-preview/.fm-rename-row/.fm-rename-bad/.fm-rename-error` 等（含暗色）；`shell/ai_bridge.js` SELECTOR 增加 `.fm-rename-row`，语义目标可读取批量重命名预览行。
  - 版本字符串统一 4.62 / Yuki；`shell/*` 与 `.gz` 使用 `gzip -9 -n` 成对更新。
- **rootfs 与系统版本**：`/usr/lib/novaos/{server.py,plox_extras.py,plox_guard.py,plox_browser.py,update.json}`、`shell/{app.js,app.js.gz,ai_bridge.js,ai_bridge.js.gz,wm.js,wm.js.gz,ai_adapters.js,ai_adapters.js.gz,style.css,style.css.gz,index.html,index.html.gz}`、`/etc/ploxos/update.json`、`/etc/os-release`（4.62 / Yuki）、`/etc/issue`（`ploxOS v4.62 (Yuki) — x86_64`）全部同步；`chown -R root:root` 并清理 `__pycache__`。
- **测试**：新增 `tests/test_v462_tabs_batchrename.py`（5 项）；更新既有版本断言到 4.62 / Yuki；全量 **164 tests OK**。

## 测试结果

- **全量单元测试（构建前）**：`cd ploxOS && python3 -m unittest discover -s tests -p "test_*.py"` → **164 tests OK**（日志 `/tmp/v462-unittest-2.log`）。
- **新增 `tests/test_v462_tabs_batchrename.py`（5 项）**：三种模式与 `preview` 只读、交换/链式/多目录、冲突/非法名/软链/受保护路径/无部分落盘、mock rename 两阶段失败回滚、路由/capabilities 29 项/UI 标记/版本断言。
- **本地开发交互校验（Playwright，仅辅助，不替代真机）**：宿主临时 server `PLOXOS_HOME=/tmp/v462-localhome PLOXOS_SHELL_PORT=18865` + headless Chromium；验证 `?embed=files` 与主壳 WM 文件窗口的 Ctrl+T 新建、切换、复制标签、独立搜索、Ctrl+W、Ctrl+Tab、关闭按钮与最后标签重置，以及批量重命名查找替换/连续编号/前缀后缀实际落盘与冲突禁用；console/pageerror 为空。

## rootfs 同步与构建校验

- **同步校验**：`desktop-v2` 的 `server.py, plox_extras.py, plox_guard.py, plox_browser.py, update.json, shell/{app.js,app.js.gz,ai_bridge.js,ai_bridge.js.gz,wm.js,wm.js.gz,ai_adapters.js,ai_adapters.js.gz,style.css,style.css.gz,index.html,index.html.gz}` 同步到 `NovaOS/v2-root/usr/lib/novaos/`；逐文件 SHA256 核对：`server.py` `a41b42fb08daf3da638b8453f38438a39d0406bbb707ea74f29d30d8475440df`、`shell/app.js` `99c22f7a6a36ad9e10d449ece2ebace67afcf57c5015bf9fc9deef86574be8ec`、`shell/app.js.gz` `27a9b47c00b85542cf0ee9a2daf67133e84663adceeab52f4f3cc53ff9d122bd`。
- **squashfs**：`cd NovaOS && sudo -n ./tools/mksquashfs v2-root /tmp/filesystem-v4.62.squashfs -comp zstd -Xcompression-level 12 -b 1M -noappend -no-xattrs -mem 512M -processors 2` → **2,449,506,304 字节**，SHA256 `7a100417636e815bfd102cd39a35850ff46e6d0f3433bb7779a03eca78f2d58f`（日志 `/tmp/v462-mksquashfs.log`）。
- **ISO**：`./tools/xorriso -as mkisofs -o v2/ploxOS-v4.62-amd64.iso -V NOVAOS_V4 -J -joliet-long -l -r -b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table -eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -isohybrid-gpt-basdat v2-iso` → **2,558,539,776 字节**，SHA256 `c596532d6dd4d9c0a557dbccd5c81ceeb90046d8df714685fdeb79e5fe3e91c5`；`xorriso -indev ... -report_el_torito plain` 确认卷标 `NOVAOS_V4`、El Torito boot img 1 BIOS `/isolinux/isolinux.bin`、boot img 2 UEFI `/boot/grub/efi.img` 双入口（日志 `/tmp/v462-xorriso.log`、`/tmp/v462-el-torito.log`）。

## QEMU/OVMF 真机验证

- **环境**：QEMU 6.2.0 + OVMF 4M（`/usr/share/OVMF/OVMF_CODE_4M.fd` / `OVMF_VARS_4M.fd`），q35、TCG 2 核、2 GB 内存、1920×1080、`virtio-vga` + `usb-tablet`、VNC :5、串口 `/tmp/plox-v457-serial.sock`、QMP `/tmp/plox-v457-qmp.sock`、hostfwd 18767→8765；数据盘 `/tmp/v462-data.img`（128 MB ext4 卷标 DATA，干净重建）；启动脚本 `ploxOS-hosttest/qemu_v462_start.sh`，验证脚本 `ploxOS-hosttest/verify_v462.py`，最终输出 `/tmp/v462-verify/{report.json,volumes-initial.json,*.ppm}` 与日志 `/tmp/v462-verify.log`。
- **验证脚本迭代（真实失败与根因）**：
  1. 首轮运行 51/52 前即出现多项脚本误判：`crumb_list()` 把新增的标签关闭按钮 `×` 与搜索清空按钮计入面包屑，导致 `files_enter_system_root`/`files_deep_desktop` 前缀比较失败；同时固定 `time.sleep(0.4–0.7s)` 在 TCG 慢渲染下短于前端快照刷新间隔，切标签/搜索检查读到上一状态。修复验证脚本：过滤 `×`/关闭标签与清空搜索按钮，改用 `wait_active_tab`/`wait_cond` 轮询语义目标直到活动标签、面包屑、搜索值与行集合全部满足，并给操作目标加入带重试的 `click_pred`。
  2. 第 2 轮 51/52：`tab_close_last_reset` 失败，原因是脚本的等待条件只检查「单标签 + Desktop + 搜索为空」，这些状态在按 Ctrl+W 前已成立，导致在重置完成前就读到 `backDisabled=False`。修复为条件中包含 `back` 按钮 `disabled=true` 后再校验；同时修正上一轮第一次尝试点击最后标签时找到旧状态的问题。
  3. 第 3 轮完整执行 **52/52 PASS（`CHECK_SUMMARY: 52 passed, 0 failed`，`VERIFY_EXIT=0`）**；未发现应用功能缺陷。
- **最终 ISO 真机结果（52/52 PASS）**：
  - 启动约 85 秒 shell ready；`/etc/issue` 为 `ploxOS v4.62 (Yuki) — x86_64`，`/api/ai/capabilities` 返回 `version=4.62` 且 `endpoints=29`；`/api/storage/volumes` 返回 2 卷（系统盘 overlay + 未挂载 DATA `/dev/vda` ext4 128 MB）；自动锁屏「永不」设置生效。
  - **v4.59/v4.60 回归**：桌面存储卡片显示系统盘/DATA 两圆点并真实轮播；文件管理器「此电脑」2 张驱动器卡片；逐层 `此电脑 › 系统盘 › home › nova › Desktop › v462验证`，12 个 fixture 行完整。
  - **多标签页**：初始单标签 `标签页 1 · v462验证`；Ctrl+T 新建 `标签页 2 · nova`（`/home/nova`）；新标签侧栏进入 Desktop 有独立历史（后退可用）；点击 `标签页 1` 回到 `v462验证` 保留 `报告A.txt`；点击 `标签页 2` 回 Desktop；Ctrl+Tab 两次在 `标签页 1 · v462验证` ↔ `标签页 2 · Desktop` 之间循环；tab2 独立后退到 `nova`、前进回 `Desktop`；复制当前路径生成 `标签页 3 · v462验证`；标签 3 搜索「报告」过滤为 `报告A/B/C.txt` 并出现清空搜索按钮，标签 1 保持空搜索 12 行，切回标签 3 搜索值与 3 行结果保留，清空恢复 12 行。
  - **关闭标签**：Ctrl+W 关闭活动标签 3 回到 `标签页 2 · Desktop`（剩余标签标签页 1/2）；点击非活动 `关闭标签页 1` 后仅剩 `标签页 1 · Desktop` 且路径仍为 Desktop；在最后标签按 Ctrl+W 后仍为 `标签页 1 · Desktop`、路径 Desktop、搜索为空、后退按钮 `disabled=true`、截图验证单标签重置。
  - **批量重命名预览**：无选中时工具栏批量重命名禁用；Ctrl 多选 `报告A/B/C.txt` 后启用；弹窗含三种模式与「确认批量重命名」；查找替换预览 `报告A.txt → 总结A.txt`、`报告B.txt → 总结B.txt`、`报告C.txt → 总结C.txt`；切换到连续编号并设置前缀 `文档_`、起始值 1、位数 2 后预览 `报告A.txt → 文档_01.txt`、`报告B.txt → 文档_02.txt`、`报告C.txt → 文档_03.txt`。
  - **批量重命名实际落盘**：连续编号应用后目录出现 `文档_01/02/03.txt`，原 `报告A.txt` 消失，`文档_01.txt` 内容为 `报告A内容 v4.62`、`文档_03.txt` 为 `报告C内容 v4.62`，三项新路径保持选中；前缀/后缀（`前缀=已选_`、`后缀=_终`、保留扩展名）预览 `图片A/B.png → 已选_图片A/B_终.png` 并实际落盘，改后内容 `PNG-A v4.62` 正确、原名消失；冲突预检 `冲突A.txt → 占用.txt` 显示 `已存在同名项目`、应用按钮禁用、`占用.txt` 内容仍为 `占用原内容 v4.62` 未被覆盖；查找替换实际应用 `文档_01.txt → 总结_01.txt` 落盘且 `文档_02/03.txt` 保留。
  - **v4.61 文件管理器回归**：F2 弹窗改名 `回归.txt → 回归改名.txt`（新存在旧不存在）；选中 `回归改名.txt` Ctrl+C、Enter 打开 `子目录`、Ctrl+V 粘贴得到 `子目录/回归改名.txt`（内容 `回归内容 v4.62`，原位置保留）；Backspace 返回 `v462验证`；Ctrl+X/Ctrl+V 移动 `待移动.txt` 到 `子目录/`（目标存在、源消失、内容 `移动内容 v4.62`）；Backspace 返回后 QMP 真实鼠标拖拽 `拖拽源.txt` 到 `拖拽目标` 文件夹行，`拖拽目标/拖拽源.txt` 存在、源消失。
  - **AI 规则任务回归**：关闭文件管理器窗口后 `POST /api/ai/operate {"goal":"在文本编辑器里写一段自我介绍"}` → 任务 **32.7 秒**完成（`status=done, progress=100, phase=5, summary=统一五步流程完成 1 项：写入文章并保存：自我介绍.txt 已生成（496 字节）`）；guest `/home/nova/Desktop/自我介绍.txt` 存在且内容含「自我介绍」，历史 total=1；主桌面截图 16 正常。
- **真机截图**：`ploxOS/screenshots/v4.62/` 共 **16 张** 1920×1080 PNG：`01-desktop-storage-card`、`02-files-this-pc`、`03-files-verify-dir`、`04-files-multitab`、`05-files-tabs-search`、`06-files-single-tab-reset`、`07-files-batch-rename-replace`、`08-files-batch-rename-number-preview`、`09-files-batch-renamed-number`、`10-files-batch-renamed-affix`、`11-files-batch-rename-conflict`、`12-files-batch-renamed-replace`、`13-files-f2-rename`、`14-files-copied-subdir`、`15-files-drag-moved`、`16-desktop-ai-done`。
- **官网资产**：`ploxOS/site/assets/` 9 张 `v462-*.webp`（`v462-tabs`、`v462-tabs-search`、`v462-rename-replace`、`v462-rename-number`、`v462-renamed-number`、`v462-rename-affix`、`v462-rename-conflict`、`v462-renamed-replace`、`v462-desktop-done`）。

## 发布记录

- **GitHub Release**：https://github.com/sishangqu/ploxOS/releases/tag/v4.62 （标题 `ploxOS v4.62 — Yuki`，发布时间 2027-01-02T04:11:07Z，当前 latest）。资产 3 个：`ploxOS-v4.62-amd64.zip.001`（1,468,006,400 B，digest `sha256:0527710692bdd4f82bb1b7016601ca13776ca188b6fa01f7c3606b668e684432`）、`ploxOS-v4.62-amd64.zip.002`（1,077,036,536 B，digest `sha256:cf5341f6cf9e18de813752f336c7411ef77f6a76e7ea1f302dc36e5076d99926`）、`ploxOS-v4.62-SHA256.txt`（456 B，digest `sha256:ac479024568476a74b67ec7ec30339ddc39ce783e4b28966384d458f04c2c9c7`）。首轮 `ploxos-github-release 4.62` 上传返回 HTTP 503，但草稿 Release（id `507075730`）实际已上传全部 3 个资产；随后通过 GitHub Releases API `PATCH` 将草稿发布并设为 latest，资产 digest 与本地 SHA256 完全一致。
- **Git 同步**：main 提交 `af2062e`（v4.62 源码/文档/截图/官网/update.json）→ 后续 docs 收尾提交（本文件所在提交，含发布记录、ROADMAP 与 AUTO-PROGRESS）；annotated tag `v4.62` 指向 `af2062e`（tag object `2f336216cf2fa250a2852b15186255c526a4902b`）；`gh-pages` 提交 `5ca0b81`（site: publish v4.62 Yuki website），`origin/main`、`origin/v4.62`、`origin/gh-pages` 均已推送。
- **官网**：`ploxOS/site/` 更新到 v4.62 Yuki（9 张 `v462-*.webp` 真实截图、下载体积/哈希、`_redirects` → v4.62 Release、`sitemap.xml` lastmod 2027-01-02），`ploxOS-v4.62-site.zip`（2,797,613 B，SHA256 `d76464802c5379ba150f0bc47916e5872b0bf10f7825dafa0daa5a975c1bb783`）已备份；Cloudflare Pages `ploxos.pages.dev` 无 API 凭据需手动上传该 zip，GitHub Pages 随 `gh-pages` 已同步。
- **归档与双备份**：`ploxOS-v4.62-docs.zip`、`ploxOS-v4.62-src.zip`、`ploxOS-v4.62.LATEST.txt` 与 ISO/squashfs/zip/分卷/site.zip/docs/screenshots 同时归档到 `/home/user/Doubao/ploxOS-backup/v4.62/` 与 `/home/user/workplace_backup/ploxOS-v4.62-20270102/`，逐项 SHA256 一致；`/home/user/workplace_backup/ploxOS-v4.62.LATEST.txt` 标明最新版。

