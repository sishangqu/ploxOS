# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.63 (Zora)** · 2027-01-02
- 下载按钮：指向 v4.63 Release 分卷 `.zip.001`（1.37 GiB）与 `.zip.002`（1.00 GiB）
  `https://github.com/sishangqu/ploxOS/releases/download/v4.63/ploxOS-v4.63-amd64.zip.001`
  `https://github.com/sishangqu/ploxOS/releases/download/v4.63/ploxOS-v4.63-amd64.zip.002`
- `site/_redirects`：`/download` → `https://github.com/sishangqu/ploxOS/releases/tag/v4.63`（302，Cloudflare Pages 生效）
- 单文件 / 分卷说明：完整 zip 为 2,545,623,069 bytes（2.37 GiB，超过 GitHub 单文件 2 GiB 上限），Release 上传 `.zip.001`（1,468,006,400 bytes，1.37 GiB）与 `.zip.002`（1,077,616,669 bytes，1.00 GiB）；合并后与完整 zip 一致，zip SHA256 为 `18d88b77611c6d15cd99ebbb4a5f2de1f309b80df59076c9bea775cad0f4e05e`。ISO 为 2,558,547,968 bytes（2.38 GiB，卷标 `NOVAOS_V4`，SHA256 `e84677f9c31b8b5d82554745b64304e396158e149a379e531f291bf310436a08`）；squashfs 为 2,449,514,496 bytes（2.28 GiB，SHA256 `40b31804e01ae508b5851735152d17aae96b0518be9db3a0ffd4c2057523985f`）。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.63
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.63/ploxOS-v4.63-site.zip`
- 状态备注：2027-01-02 随 v4.63 更新官网：首页 hero、截图库与性能区改为「AI 任务计划预览与执行确认 + 运行中任务取消」，新增 5 张真实 QEMU 截图资产（`v463-plan-preview.webp`、`v463-plan-cancelled.webp`、`v463-ai-workspace-cancel.webp`、`v463-plan-done.webp`、`v463-direct-done.webp`），保留 2 张 v4.62 多标签/批量重命名回归图；日志区新增 v4.63 ZORA；下载区、FAQ、sitemap 与 `_redirects` 更新为最终体积/哈希并指向 v4.63 Release。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.63-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。
- 远程校验：发布完成后再核对 Release `v4.63` 资产 digest、`origin/main`、tag `v4.63` 与 `origin/gh-pages` 同步状态（见 docs/REPORT-v4.63.md 发布记录）。
