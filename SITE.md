# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.66 (Lumen)** · 2027-01-02
- 下载按钮：指向 v4.66 Release 分卷 `.zip.001`（1.37 GiB）与 `.zip.002`（1.00 GiB）
  `https://github.com/sishangqu/ploxOS/releases/download/v4.66/ploxOS-v4.66-amd64.zip.001`
  `https://github.com/sishangqu/ploxOS/releases/download/v4.66/ploxOS-v4.66-amd64.zip.002`
- `site/_redirects`：`/download` → `https://github.com/sishangqu/ploxOS/releases/tag/v4.66`（302，Cloudflare Pages 生效）
- 单文件 / 分卷说明：完整 zip 为 2,545,656,088 bytes（2.37 GiB，超过 GitHub 单文件 2 GiB 上限），Release 上传 `.zip.001`（1,468,006,400 bytes，1.37 GiB）与 `.zip.002`（1,077,649,688 bytes，1.00 GiB）；合并后与完整 zip 一致（拼接 SHA256 已验证），zip SHA256 为 `8ccbd1be881b3ea1ca217568665e71322f85acaa0d81b05f39b84e2bc10a4a46`，`.001` SHA256 `4bc17cd65e141a84fee7375a6398ce93bd2b02957372363ca32a0a58e9636d1c`，`.002` SHA256 `fdd0613364704d5dd1f0f8491ca1bdda9511b2fa4c42a824238231f9c698e60b`。ISO 为 2,558,580,736 bytes（2.38 GiB，卷标 `NOVAOS_V4`，SHA256 `cf4307b920a7fc4537db295ea0377887c8d0b376c3db01e15a57d3b688e8a4fa`）；squashfs 为 2,449,547,264 bytes（2.28 GiB，SHA256 `d30959cfdd9f6996a599c043fde3b423c44c0870fa21f397c2f831a6e8cf9abe`）。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.66
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.66/ploxOS-v4.66-site.zip`
- 状态备注：2027-01-02 随 v4.66 更新官网：首页 hero、截图库与性能区改为「鸿蒙 / OpenHarmony HAP 兼容层 Phase 2（官方编译资源 resources.index 解码 + ArkTS 静态诊断，不执行字节码）」，新增 3 张真实 QEMU 截图资产（`v466-clock-inspect.webp`、`v466-clock-installed.webp`、`v466-clock-preview.webp`，站点展示 `v466-clock-preview.webp` 与 `v466-clock-inspect.webp`），保留 v4.65 Phase 1 与 v4.62 历史回归图；日志区新增 v4.66 LUMEN；下载区、FAQ、sitemap 与 `_redirects` 更新为最终体积/哈希并指向 v4.66 Release。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.66-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。
- 远程校验：发布完成后再核对 Release `v4.66` 资产 digest、`origin/main`、tag `v4.66` 与 `origin/gh-pages` 同步状态（见 docs/REPORT-v4.66.md 发布记录）。
