# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.54 (Vega)** · 2026-12-27
- 下载按钮：直连 GitHub Release v4.54 单文件 zip
  `https://github.com/sishangqu/ploxOS/releases/download/v4.54/ploxOS-v4.54-amd64.zip`
- `site/_redirects`：`/download` → 同上单文件 zip（Cloudflare Pages 生效）
- 单文件 / 分卷说明：zip 为 2,121,005,916 bytes（1.975 GiB，低于 GitHub 单文件 2 GiB 上限，余量 26,477,732 bytes）；同时提供 `ploxOS-v4.54-amd64.zip.001`（1,468,006,400 bytes，1.367 GiB）与 `ploxOS-v4.54-amd64.zip.002`（652,999,516 bytes，0.608 GiB）供应用内更新器使用；zip SHA256 为 `58db6aaefa8cd0ee45e310c5cdc05593c3a1a6c0841d7700c4f713f4d112e1c6`。ISO 为 2,128,103,424 bytes（1.982 GiB，卷标 `NOVAOS_V4`）。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.54
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.54/ploxOS-v4.54-site.zip`
- 状态备注：2026-12-27 随 v4.54 更新官网：内置 PloxAI-0.5B-v7（Q4_K_M，约 380 MB）、25 个内置应用 / 219 个语义动作、RAG 工具库（282 条索引文档）与 PloxIR v1 自然语言→工程语言；新增 QEMU 真机截图资产 `v454-ai-model-library.webp`、`v454-ai-workspace.webp`、`v454-desktop.webp`、`v454-taskview-ai-card.webp`；功能/日志/下载/FAQ 同步，`_redirects` 指向 v4.54 zip。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.54-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。