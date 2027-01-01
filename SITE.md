# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.61 (Xenia)** · 2027-01-02
- 下载按钮：指向 v4.61 Release 分卷 `.zip.001`（1.37 GiB）与 `.zip.002`（1.00 GiB）
  `https://github.com/sishangqu/ploxOS/releases/download/v4.61/ploxOS-v4.61-amd64.zip.001`
  `https://github.com/sishangqu/ploxOS/releases/download/v4.61/ploxOS-v4.61-amd64.zip.002`
- `site/_redirects`：`/download` → `https://github.com/sishangqu/ploxOS/releases/tag/v4.61`（302，Cloudflare Pages 生效）
- 单文件 / 分卷说明：完整 zip 为 2,545,046,065 bytes（2.37 GiB，超过 GitHub 单文件 2 GiB 上限），Release 上传 `.zip.001`（1,468,006,400 bytes，1.37 GiB）与 `.zip.002`（1,077,039,665 bytes，1.00 GiB）；合并后与完整 zip 一致，zip SHA256 为 `0960fe7aadfced0cc21219f09d14c2e988210fecdad64fadc5ccecb97bc5e4e8`。ISO 为 2,558,527,488 bytes（2.38 GiB，卷标 `NOVAOS_V4`，SHA256 `f127cbea5bf30b19b2561082d4d2fbbb9e5bac681d0049b9ffdc2e97a8f253c4`）；squashfs 为 2,449,494,016 bytes（2.28 GiB，SHA256 `85fd09728850cf0cfe3a2a4c336e29033b2ea505943335b4c87dec71e27358db`）。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.61
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.61/ploxOS-v4.61-site.zip`
- 状态备注：2027-01-02 随 v4.61 更新官网：首页 hero、截图库与性能区改为「文件管理器批量操作 + 剪贴板 + 拖拽 + 冲突选择 + 快捷键」，替换/新增 9 张真实 QEMU 截图资产（`v461-multiselect.webp`、`v461-conflict.webp`、`v461-keep-both.webp`、`v461-f2-rename.webp`、`v461-move-cut.webp`、`v461-copy-dir.webp`、`v461-drag.webp`、`v461-trash-multiselect.webp`、`v461-desktop-done.webp`），日志区新增 v4.61 XENIA；下载区、FAQ、sitemap 与 `_redirects` 更新为最终体积/哈希并指向 v4.61 Release。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.61-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。
- 远程校验（2027-01-02 已完成）：Release `v4.61` 为 latest，资产 `.zip.001` digest `sha256:e9b0aec6…`、`.zip.002` digest `sha256:49aaadb7…`、`SHA256.txt` digest `sha256:da1a5d74…` 均与本地一致；`origin/main` `28b8c4a`+docs 收尾提交、tag `v4.61`、`origin/gh-pages` 已复核同步（含说明文件更新）。
