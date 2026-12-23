# ploxOS 官方网站

- 线上地址：https://ploxos.pages.dev/
- 托管：Cloudflare Pages（项目名 `ploxos`，直接上传）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 下载跳转：`site/_redirects` 的 `/download` → GitHub Release 附件
  `https://github.com/sishangqu/ploxOS/releases/download/v4.31/ploxOS-v4.31-amd64.zip`
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.31
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.31/ploxOS-v4.31-site.zip`
