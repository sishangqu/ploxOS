# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.48 (Vega)** · 2026-12-25
- 下载按钮：直连 GitHub Release v4.48 分卷 1
  `https://github.com/sishangqu/ploxOS/releases/download/v4.48/ploxOS-v4.48-amd64.zip.001`
- `site/_redirects`：`/download` → 同上分卷 1（Cloudflare Pages 生效）
- 分卷说明：GitHub Release 单文件上限 2 GB，镜像 zip（2,730,973,184 bytes）拆为 `ploxOS-v4.48-amd64.zip.001`（1,468,006,400 bytes）与 `ploxOS-v4.48-amd64.zip.002`（1,262,966,784 bytes），合并后 zip SHA256 为 `34984afe0ed057bfa29fd2b1da8a0a353a2087b24ef1d13252bf9b073d31e033`。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.48
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.48/ploxOS-v4.48-site.zip`
- 状态备注：2026-12-25 随 v4.48 更新源码、下载链接与 gh-pages 镜像；`ploxos.pages.dev` 若仍显示 v4.43，需在 Cloudflare Dashboard 上传 `ploxOS-v4.48-site.zip` 后切到 v4.48。
