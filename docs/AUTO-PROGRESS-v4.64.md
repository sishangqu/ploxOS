# ploxOS v4.64（Juno）自动推进进度

版本目标：AI 多会话对话中心与本地持久化（`GET/POST /api/ai/sessions`、AI 提问窗口会话面板、新建/切换/置顶/重命名/搜索/删除/导出、旧单会话迁移、后台任务通知按发起会话投递）。
本轮启动：2027-01-02 15:34（+08）。上一版本：v4.63（Zora）已验收并发布（Release latest，main `1cbd232`）。

## 检查清单

- [x] 后端 `plox_ai.py` 会话存储/净化/上限/原子写与 `append` 动作（`ai_sessions_list`、`ai_sessions_action`）
- [x] `/api/ai/sessions` GET/POST 路由；`ai_capabilities` endpoints 32、`agent.sessions/session_persistence`
- [x] 前端 AI 提问窗口多会话面板、当前对话标签、导出 Markdown、清空当前会话、后台任务完成消息按发起会话投递
- [x] 版本号 4.64 / Juno，根目录与 desktop-v2 `update.json`（zip_bytes 待打包后回填）；rootfs `/etc/os-release`、`/etc/issue`、update.json 副本
- [x] 新增 `tests/test_v464_ai_sessions.py`（4 项），既有版本断言更新为 4.64 / Juno / 32 endpoints
- [x] 全量单测 173 tests OK（/tmp/v464-unittest-pre.log 与回填后 final 日志）
- [x] 同步 rootfs（server.py/plox_ai.py/plox_extras.py/plox_guard.py/shell/*.js|css|html 与 .gz/update.json）
- [x] 重建 squashfs / ISO，BIOS+UEFI 入口校验（zstd-12 squashfs 2,449,526,784 B；ISO 2,558,560,256 B；卷标 NOVAOS_V4 + BIOS/UEFI 双入口）
- [x] QEMU/OVMF `verify_v464.py` 真机验证与截图（81/81 PASS，VERIFY_RC=0；26 张 PNG；`/tmp/v464-verify.log`、`/tmp/v464-verify/report.json`）
- [x] CHANGELOG / REPORT / SITE / 官网 v4.64 资产与页面更新（v464-*.webp 5 张；index.html、_redirects、sitemap）
- [x] zip 单文件 + .001/.002 分卷 + SHA256 清单（zip SHA256 99fab1cb…；.001 edbe3700…；.002 c858d184…）
- [ ] 双备份（ploxOS-backup/v4.64 + workplace_backup）与 LATEST（归档脚本执行中）
- [ ] main/tag/gh-pages/Release v4.64 发布与资产核查（待推送与发布）
- [ ] present_files 交付 ISO / REPORT / site.zip

## 检查点/下一步

- 当前检查点：最终 ISO 已通过 81/81 真机验证，zip/分卷/SHA256、文档与官网已完成；剩余：打包 docs/src/site.zip、双备份与 LATEST、git commit/tag/gh-pages 推送、`ploxos-github-release v4.64` 发布并回填 REPORT/AUTO/ROADMAP 发布记录、present_files 交付。
- 下一版本计划：v4.65（Kestrel）AI 对话中心增强（服务端全文搜索、会话备份导入导出、消息复制/删除/重发）。
