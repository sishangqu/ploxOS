# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.65 (Kestrel)** · 2027-01-02
- 下载按钮：指向 v4.65 Release 分卷 `.zip.001`（1.37 GiB）与 `.zip.002`（1.00 GiB）
  `https://github.com/sishangqu/ploxOS/releases/download/v4.65/ploxOS-v4.65-amd64.zip.001`
  `https://github.com/sishangqu/ploxOS/releases/download/v4.65/ploxOS-v4.65-amd64.zip.002`
- `site/_redirects`：`/download` → `https://github.com/sishangqu/ploxOS/releases/tag/v4.65`（302，Cloudflare Pages 生效）
- 单文件 / 分卷说明：完整 zip 为 2,545,653,597 bytes（2.37 GiB，超过 GitHub 单文件 2 GiB 上限），Release 上传 `.zip.001`（1,468,006,400 bytes，1.37 GiB）与 `.zip.002`（1,077,647,197 bytes，1.00 GiB）；合并后与完整 zip 一致（拼接 SHA256 已验证），zip SHA256 为 `c80b9172e4751f04643ff7fd041ae7493f79c70cd3be33d57b2a5c2f1f036715`，`.001` SHA256 `9321cfa112d6936495206a41c9c1be741fed6cfad44d7d89416c1d608a67ef67`，`.002` SHA256 `d34732b53d7e691d2fc8f158afca33630d8ff473121709420eb6ab9d32966140`。ISO 为 2,558,576,640 bytes（2.38 GiB，卷标 `NOVAOS_V4`，SHA256 `915b61406bdc12c0a93c3565316525d9c498d71e88fe8768a1667f0dcc6ccabc`）；squashfs 为 2,449,543,168 bytes（2.28 GiB，SHA256 `71d80db303fbb2ff1ff3850ca04ab9b7b82a503b1c91392fc5d610c58a5a8cf0`）。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.65
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.65/ploxOS-v4.65-site.zip`
- 状态备注：2027-01-02 随 v4.65 更新官网：首页 hero、截图库与性能区改为「鸿蒙 / OpenHarmony HAP 兼容层 Phase 1」，新增 5 张真实 QEMU 截图资产（`v465-webability-running.webp`、`v465-inspect-web.webp`、`v465-two-apps.webp`、`v465-arkts-inspect.webp`、`v465-arkts-preview.webp`），保留 2 张 v4.62 多标签/批量重命名回归图与 2 张历史回归图；日志区新增 v4.65 KESTREL；下载区、FAQ、sitemap 与 `_redirects` 更新为最终体积/哈希并指向 v4.65 Release。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.65-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。
- 远程校验：发布完成后再核对 Release `v4.65` 资产 digest、`origin/main`、tag `v4.65` 与 `origin/gh-pages` 同步状态（见 docs/REPORT-v4.65.md 发布记录）。
