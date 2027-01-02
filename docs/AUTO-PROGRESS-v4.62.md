# ploxOS v4.62 (Yuki) 自动推进进度

## 目标（2027-01-02 07:18 启动）

按 ROADMAP-v5.md 的 v4.62 规划，在 v4.61 批量操作基础上补齐「多标签页 + 批量重命名」：

- 后端：`POST /api/fs/batch-rename`（显式 `items` 映射与 `mode: replace|affix|number` 规则生成，`preview` 只读预览；上限 200 项；全量预检非法名/重名/已有目标/受保护路径/软链/不存在源；同批交换与覆盖同批源允许；两阶段 temp rename、失败回滚；逐项结果）；`ai_capabilities.endpoints` 追加 29 项。
- 前端：文件管理器标签栏（Ctrl+T 新建、Ctrl+W 关闭、Ctrl+Tab/Shift+Ctrl+Tab 切换、点击切换、关闭按钮、复制当前路径为新标签；每标签独立 loc/hist/fut/view；关闭最后一个标签保留当前目录并重置历史/视图）；批量重命名弹窗（查找替换 / 前缀后缀 / 连续编号起始值位数保留扩展名、实时预览、应用后刷新并选中新名称）；样式与语义目标暴露。
- 版本统一 4.62 / Yuki；新增 `tests/test_v462_tabs_batchrename.py`，更新既有版本断言。
- 同步 rootfs，重建 zstd-12 squashfs 与 BIOS+UEFI ISO，QEMU/OVMF 真机运行 `verify_v462.py` 通过并保存真实截图。
- 通过后完成文档、zip/分卷/SHA256、双备份、GitHub main/tag/gh-pages/Release v4.62、官网同步与交付。

## 检查点

- [x] 后端 batch-rename + 单测
- [x] 前端多标签 + 批量重命名 + 版本号 4.62/Yuki
- [x] 全量单测与 JS 语法检查
- [x] 同步 rootfs 与重建 squashfs/ISO
- [x] QEMU/OVMF 真机验证 0 失败与截图
- [ ] 文档/官网/打包/双备份/GitHub Release 发布


## 执行记录（2027-01-02）

- 07:18 启动：读 ROADMAP/进度文档，确认 v4.61 已发布，进入 v4.62（Yuki）实现。
- 后端：`POST /api/fs/batch-rename`（items / mode=replace|affix|number + preview，200 项全量预检，临时名两阶段 rename + 回滚），caps 29 endpoints；新增 `tests/test_v462_tabs_batchrename.py` 5 项；全量 164 tests OK。
- 前端：文件管理器多标签栏（Ctrl+T/W/Tab、点击切换、复制路径、每标签独立 loc/hist/view、最后标签重置）与批量重命名弹窗（三模式实时预览、冲突禁用）；本地 Playwright 辅助通过。
- rootfs 同步（.js/.js.gz gzip -9 -n 成对），zstd-12 squashfs 2,449,506,304 B SHA256 `7a100417...f2d58f`，ISO 2,558,539,776 B SHA256 `c596532d...3e91c5`，BIOS+UEFI 双入口（卷标 NOVAOS_V4）。
- 真机：QEMU 6.2 + OVMF 4M（q35/TCG/2G/1920×1080）运行 `verify_v462.py` 最终 **52/52 PASS**（`/tmp/v462-verify.log`、`/tmp/v462-verify/report.json`）；版本 4.62、29 endpoints、16 张真实截图；规则任务 32.7s done 生成 496 字节 `自我介绍.txt`。
- 文档与官网：CHANGELOG/REPORT 主体、README/SITE/SITE.md、site/index.html 与 `_redirects` 更新为 v4.62/Yuki + 9 张 `v462-*.webp`；update.json `zip_bytes=2545042936` 并同步 rootfs；回填后复跑全量单测 **164 tests OK**（`/tmp/v462-unittest-final.log`）。
- 打包：zip 2,545,042,936 B SHA256 `b3511d26...4b9c65e1`；`.001` 1,468,006,400 B / `.002` 1,077,036,536 B，concat 校验与 zip 一致，`unzip -t` 通过。
- 待完成：site/docs/src.zip、SHA256 清单、双备份与 LATEST、git commit/tag/push、gh-pages、Release v4.62、REPORT 发布记录回填与 present_files 交付。
