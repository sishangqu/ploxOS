# ploxOS 官方网站

- 线上地址：https://ploxos.pages.dev/
- 托管：Cloudflare Pages（项目名 `ploxos`，直接上传）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.43 (Vega)** · 2026-12-23
- 下载跳转：`site/_redirects` 的 `/download` → GitHub Release 附件分卷 1
  `https://github.com/sishangqu/ploxOS/releases/download/v4.43/ploxOS-v4.43-amd64.zip.001`
- 分卷说明：GitHub Release 单文件上限 2 GB，镜像 zip（2,675,591,362 bytes）拆为 `ploxOS-v4.43-amd64.zip.001`（1,468,006,400 bytes）与 `ploxOS-v4.43-amd64.zip.002`（1,207,584,962 bytes），合并后 zip SHA256 为 `6695b63b00689d95a58cbea72c34488cdf4e8677f49a651f5a2d1e0eeb8eab9b`。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.43
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.43/ploxOS-v4.43-site.zip`
