# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.64 (Juno)** · 2027-01-02
- 下载按钮：指向 v4.64 Release 分卷 `.zip.001`（1.37 GiB）与 `.zip.002`（1.00 GiB）
  `https://github.com/sishangqu/ploxOS/releases/download/v4.64/ploxOS-v4.64-amd64.zip.001`
  `https://github.com/sishangqu/ploxOS/releases/download/v4.64/ploxOS-v4.64-amd64.zip.002`
- `site/_redirects`：`/download` → `https://github.com/sishangqu/ploxOS/releases/tag/v4.64`（302，Cloudflare Pages 生效）
- 单文件 / 分卷说明：完整 zip 为 2,545,633,684 bytes（2.37 GiB，超过 GitHub 单文件 2 GiB 上限），Release 上传 `.zip.001`（1,468,006,400 bytes，1.37 GiB）与 `.zip.002`（1,077,627,284 bytes，1.00 GiB）；合并后与完整 zip 一致（拼接 SHA256 已验证），zip SHA256 为 `99fab1cbb809301913302723cc105f282f4a6488a17022fcbe4c5e33a0c50288`，`.001` SHA256 `edbe37003b0604450dd03a2ed4ad37340fcd5d882b04c9a186c989581c183f1c`，`.002` SHA256 `c858d184cedfb9a70d1fef456da79310a380ec67ebba5d965072cc625e131a7f`。ISO 为 2,558,560,256 bytes（2.38 GiB，卷标 `NOVAOS_V4`，SHA256 `bd7bbe129bd296385af576ffd958a9b7035a5347ca41c5339d130711d5dccd5f`）；squashfs 为 2,449,526,784 bytes（2.28 GiB，SHA256 `51efd7fd9d09b86846ba17d730f077f1c986a3bdb63e064f622e5d9aa85ab705`）。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.64
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.64/ploxOS-v4.64-site.zip`
- 状态备注：2027-01-02 随 v4.64 更新官网：首页 hero、截图库与性能区改为「AI 多会话对话中心与本地持久化」，新增 5 张真实 QEMU 截图资产（`v464-sessions-panel.webp`、`v464-second-conversation.webp`、`v464-session-search.webp`、`v464-switch-history.webp`、`v464-reopened.webp`），保留 2 张 v4.62 多标签/批量重命名回归图与 2 张历史回归图；日志区新增 v4.64 JUNO；下载区、FAQ、sitemap 与 `_redirects` 更新为最终体积/哈希并指向 v4.64 Release。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.64-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。
- 远程校验：发布完成后再核对 Release `v4.64` 资产 digest、`origin/main`、tag `v4.64` 与 `origin/gh-pages` 同步状态（见 docs/REPORT-v4.64.md 发布记录）。
