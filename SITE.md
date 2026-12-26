# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.52 (Vega)** · 2026-12-26
- 下载按钮：直连 GitHub Release v4.52 单文件 zip
  `https://github.com/sishangqu/ploxOS/releases/download/v4.52/ploxOS-v4.52-amd64.zip`
- `site/_redirects`：`/download` → 同上单文件 zip（Cloudflare Pages 生效）
- 单文件 / 分卷说明：zip 为 2,138,320,377 bytes（1.99 GiB，低于 GitHub 单文件 2 GiB 上限，余量 9,163,271 bytes）；同时提供 `ploxOS-v4.52-amd64.zip.001`（1,468,006,400 bytes，1.37 GiB）与 `ploxOS-v4.52-amd64.zip.002`（670,313,977 bytes，0.62 GiB）供应用内更新器使用；zip SHA256 为 `aa096c166d8172d13875cc9e7a91b1eb6a7204567745a2b0200d0660fdc55069`。ISO 为 2,144,985,088 bytes（1.998 GiB，卷标 `NOVAOS_V4`）。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.52
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.52/ploxOS-v4.52-site.zip`
- 状态备注：2026-12-26 随 v4.52 更新官网：23 个内置应用语义接口、精细键鼠/拖拽/滚轮/下拉/勾选/等待控制、15 个 Agent 工具、AI 提问窗口/本地 GGUF 模型库/OpenAI 兼容 API，及 QEMU 真机截图资产 `v452-ai-workspace.webp`（取自 `screenshots/v4.52/03-ai-workspace-ask-v4.52.png`）；功能/日志/下载/FAQ 同步，`_redirects` 指向 v4.52 zip，gh-pages 镜像同步更新。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.52-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。
