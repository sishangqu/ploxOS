# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.62 (Yuki)** · 2027-01-02
- 下载按钮：指向 v4.62 Release 分卷 `.zip.001`（1.37 GiB）与 `.zip.002`（1.00 GiB）
  `https://github.com/sishangqu/ploxOS/releases/download/v4.62/ploxOS-v4.62-amd64.zip.001`
  `https://github.com/sishangqu/ploxOS/releases/download/v4.62/ploxOS-v4.62-amd64.zip.002`
- `site/_redirects`：`/download` → `https://github.com/sishangqu/ploxOS/releases/tag/v4.62`（302，Cloudflare Pages 生效）
- 单文件 / 分卷说明：完整 zip 为 2,545,042,936 bytes（2.37 GiB，超过 GitHub 单文件 2 GiB 上限），Release 上传 `.zip.001`（1,468,006,400 bytes，1.37 GiB）与 `.zip.002`（1,077,036,536 bytes，1.00 GiB）；合并后与完整 zip 一致，zip SHA256 为 `b3511d26d5329b955b0c532902ea79db5267457ef9ae955a6118e3fc4b9c65e1`。ISO 为 2,558,539,776 bytes（2.38 GiB，卷标 `NOVAOS_V4`，SHA256 `c596532d6dd4d9c0a557dbccd5c81ceeb90046d8df714685fdeb79e5fe3e91c5`）；squashfs 为 2,449,506,304 bytes（2.28 GiB，SHA256 `7a100417636e815bfd102cd39a35850ff46e6d0f3433bb7779a03eca78f2d58f`）。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.62
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.62/ploxOS-v4.62-site.zip`
- 状态备注：2027-01-02 随 v4.62 更新官网：首页 hero、截图库与性能区改为「文件管理器多标签页 + 批量重命名（查找替换 / 前缀后缀 / 连续编号）」，替换/新增 9 张真实 QEMU 截图资产（`v462-tabs-search.webp`、`v462-tabs.webp`、`v462-rename-replace.webp`、`v462-rename-number.webp`、`v462-renamed-number.webp`、`v462-rename-affix.webp`、`v462-rename-conflict.webp`、`v462-renamed-replace.webp`、`v462-desktop-done.webp`），日志区新增 v4.62 YUKI；下载区、FAQ、sitemap 与 `_redirects` 更新为最终体积/哈希并指向 v4.62 Release。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.62-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。
- 远程校验：发布完成后再核对 Release `v4.62` 资产 digest、`origin/main`、tag `v4.62` 与 `origin/gh-pages` 同步状态（见 docs/REPORT-v4.62.md 发布记录）。
