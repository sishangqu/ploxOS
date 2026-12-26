# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.50 (Vega)** · 2026-12-26
- 下载按钮：直连 GitHub Release v4.50 单文件 zip
  `https://github.com/sishangqu/ploxOS/releases/download/v4.50/ploxOS-v4.50-amd64.zip`
- `site/_redirects`：`/download` → 同上单文件 zip（Cloudflare Pages 生效）
- 单文件 / 分卷说明：zip 为 2,102,753,329 bytes（1.96 GiB，低于 GitHub 单文件 2 GiB 上限）；同时提供 `ploxOS-v4.50-amd64.zip.001`（1,468,006,400 bytes，1.37 GiB）与 `ploxOS-v4.50-amd64.zip.002`（634,746,929 bytes，0.59 GiB）供应用内更新器使用；zip SHA256 为 `025a40a5758ed843a186d98143260570f931e281f34ff9e33381f09ffecb8bda`。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.50
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.50/ploxOS-v4.50-site.zip`
- 状态备注：2026-12-26 随 v4.50 更新源码、下载链接、功能说明（隔离式 AI 工作台 / AI 操作层 / 6 个内置应用语义接口 / 极简自研 Agent）与 gh-pages 镜像；新增 QEMU AI 工作台真机截图资产 `v450-*.webp`。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.50-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。
