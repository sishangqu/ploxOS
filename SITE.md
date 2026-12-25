# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.49 (Vega)** · 2026-12-25
- 下载按钮：直连 GitHub Release v4.49 分卷 1
  `https://github.com/sishangqu/ploxOS/releases/download/v4.49/ploxOS-v4.49-amd64.zip.001`
- `site/_redirects`：`/download` → 同上分卷 1（Cloudflare Pages 生效）
- 分卷说明：GitHub Release 单文件上限 2 GB，镜像 zip（2,730,981,570 bytes）拆为 `ploxOS-v4.49-amd64.zip.001`（1,468,006,400 bytes）与 `ploxOS-v4.49-amd64.zip.002`（1,262,975,170 bytes），合并后 zip SHA256 为 `21dc7fff3777ef08307f7c97d484e0957f9bbe9105d98f76888afd10aa4f3c87`。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.49
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.49/ploxOS-v4.49-site.zip`
- 状态备注：2026-12-25 随 v4.49 更新源码、下载链接、功能说明（24 小时制 / 应用内更新 / bubblewrap 沙箱）与 gh-pages 镜像；Cloudflare Pages 部署见下方“Cloudflare 同步尝试”。
- Cloudflare 同步尝试（2026-12-25）：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 仍只能由 Dashboard 手动上传 `ploxOS-v4.49-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。
