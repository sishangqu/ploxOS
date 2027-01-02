# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.67 (Mira)** · 2027-01-03
- 下载按钮：指向 v4.67 Release 分卷 `.zip.001`（1.37 GiB）与 `.zip.002`（1.00 GiB）
  `https://github.com/sishangqu/ploxOS/releases/download/v4.67/ploxOS-v4.67-amd64.zip.001`
  `https://github.com/sishangqu/ploxOS/releases/download/v4.67/ploxOS-v4.67-amd64.zip.002`
- `site/_redirects`：`/download` → `https://github.com/sishangqu/ploxOS/releases/tag/v4.67`（302，Cloudflare Pages 生效）
- 单文件 / 分卷说明：完整 zip 为 2,545,658,867 bytes（2.37 GiB，超过 GitHub 单文件 2 GiB 上限），Release 上传 `.zip.001`（1,468,006,400 bytes，1.37 GiB）与 `.zip.002`（1,077,652,467 bytes，1.00 GiB）；合并后与完整 zip 一致（拼接 SHA256 已验证），zip SHA256 为 `93b0440725e740719f4f5d49793a8f078ebb133169135d887e08452035ac716e`，`.001` SHA256 `d0e81b2f6b8abded3c99ee3b4aede86f8cc1c838371daa1ef4fe237bebddee9a`，`.002` SHA256 `e9a0f1ec1cc57ce57abe4d8699b8257d04a59a6d0c3e18c42eb0756bca09cf51`。ISO 为 2,558,584,832 bytes（2.38 GiB，卷标 `NOVAOS_V4`，SHA256 `f1d4e26c3eaa0089665ebaa161ed4bd4e6e19189d7d611f15f32c886ec41917e`）；squashfs 为 2,449,551,360 bytes（2.28 GiB，SHA256 `8236f90770c5d619d316285d0c5c40ea38330a49f12e81ace8bb4f1adab9717f`）。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.67
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.67/ploxOS-v4.67-site.zip`
- 状态备注：2027-01-03 随 v4.67 更新官网：首页 hero、截图库与性能区改为「鸿蒙 / OpenHarmony HAP 兼容层 Phase 2.5（多语言资源切换 + 批量 HAP 兼容性报告 + ArkTS 运行时可行性评估，仍不执行字节码）」；新增 3 张真实 QEMU 截图资产（`v467-batch-report.webp` 作为 hero，`v467-locale-en.webp` 与 `v467-clock-installed.webp` 进入截图库），保留 v4.66 Phase 2 与 v4.65 Phase 1 历史回归图；日志区新增 v4.67 MIRA；下载区、FAQ、sitemap 与 `_redirects` 更新为最终体积/哈希并指向 v4.67 Release。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.67-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。
- 远程校验：发布完成后再核对 Release `v4.67` 资产 digest、`origin/main`、tag `v4.67` 与 `origin/gh-pages` 同步状态（见 docs/REPORT-v4.67.md 发布记录）。
- 截图归档：`ploxOS/screenshots/v4.67/` 共 42 张 1920×1080 PNG（与 `ploxOS/docs/` 同名副本一致），完整真机日志 `docs/verify-v4.67.log`（125/125 passed，0 failed）与 `docs/verify-v4.67-report.json`。
