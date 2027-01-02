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
- [x] 双备份（/home/user/Doubao/ploxOS-backup/v4.64 + /home/user/workplace_backup/ploxOS-v4.64-20270102）与 LATEST（逐项 SHA256 一致）
- [x] main/tag/gh-pages/Release v4.64 发布与资产核查（main da06873 + docs 收尾；tag v4.64；gh-pages 49571c0；Release id 507395948 latest，3 资产 digest 与本地一致）
- [x] present_files 交付 ISO / REPORT / site.zip（已交付 3 项）

## 检查点/下一步

- 当前检查点：v4.64 已完成 81/81 真机验证、打包、双备份、GitHub Release 与官网同步；present_files 已交付 ISO / REPORT / site.zip，本轮 v4.64 全部完成。
- 下一版本计划：v4.65（Kestrel）AI 对话中心增强（服务端全文搜索、会话备份导入导出、消息复制/删除/重发）。
