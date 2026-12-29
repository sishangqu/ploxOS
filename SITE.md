# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.56 (Lyra)** · 2026-12-29
- 下载按钮：指向 v4.56 Release 分卷 `.zip.001`（1.37 GiB）与 `.zip.002`（0.73 GiB）
  `https://github.com/sishangqu/ploxOS/releases/download/v4.56/ploxOS-v4.56-amd64.zip.001`
  `https://github.com/sishangqu/ploxOS/releases/download/v4.56/ploxOS-v4.56-amd64.zip.002`
- `site/_redirects`：`/download` → `https://github.com/sishangqu/ploxOS/releases/tag/v4.56`（Cloudflare Pages 生效）
- 单文件 / 分卷说明：完整 zip 为 2,249,664,339 bytes（2.095 GiB，超过 GitHub 单文件 2 GiB 上限 98,368,515 bytes），Release 上传 `.zip.001`（1,468,006,400 bytes，1.367 GiB）与 `.zip.002`（781,657,939 bytes，0.728 GiB）；合并后与完整 zip 一致，zip SHA256 为 `f8dc6a3f773dd5aad9c444fd1ff543f9722987276369bd3348d11aec5d4791f5`。ISO 为 2,257,254,400 bytes（2.102 GiB，卷标 `NOVAOS_V4`，SHA256 `a6c2173cdfe25220f09fb066badd5e61158827659110a0e5525a8b921ed62906`）；squashfs 为 2,148,220,928 bytes（2.001 GiB，SHA256 `23504740c81d9edcbeaac0eded9a3c7d7ec625a92ee5d958e4a37f916d0efb4e`）。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.56
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.56/ploxOS-v4.56-site.zip`
- 状态备注：2026-12-29 随 v4.56 更新官网：内置模型 PloxAI-0.8B-v13F5（32K 上下文）、联网搜索三态、按需深度思考、来源卡片与引用角标；25 个内置应用 / 226 个语义动作 / 294 条 RAG 文档 + 4 条种子轨迹；替换为 `v456-desktop.webp`、`v456-taskview.webp`、`v456-ai-workspace.webp`、`v456-ai-agent-mode.webp` 真实 QEMU 截图资产；下载区与 FAQ 改为分卷说明，`_redirects` 指向 v4.56 Release。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.56-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。
