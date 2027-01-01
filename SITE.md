# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.59 (Vela)** · 2027-01-01
- 下载按钮：指向 v4.59 Release 分卷 `.zip.001`（1.37 GiB）与 `.zip.002`（1.00 GiB）
  `https://github.com/sishangqu/ploxOS/releases/download/v4.59/ploxOS-v4.59-amd64.zip.001`
  `https://github.com/sishangqu/ploxOS/releases/download/v4.59/ploxOS-v4.59-amd64.zip.002`
- `site/_redirects`：`/download` → `https://github.com/sishangqu/ploxOS/releases/tag/v4.59`（302，Cloudflare Pages 生效）
- 单文件 / 分卷说明：完整 zip 为 2,545,547,180 bytes（2.37 GiB，超过 GitHub 单文件 2 GiB 上限），Release 上传 `.zip.001`（1,468,006,400 bytes，1.37 GiB）与 `.zip.002`（1,077,540,780 bytes，1.00 GiB）；合并后与完整 zip 一致，zip SHA256 为 `c5fa21bace3ba4622a35c28f6106555622cb166f912b79ae91d73163d3ec761f`。ISO 为 2,558,470,144 bytes（2.38 GiB，卷标 `NOVAOS_V4`，SHA256 `be5b7fa87d1c97935c75fc4f39bc7ee907a169ca202c03a1f7b6952777f3cd89`）；squashfs 为 2,449,436,672 bytes（2.28 GiB，SHA256 `0b225477c12553532bf81f86ffe51de79d5f97acd54c8f1ca7c94a222760c791`）。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.59
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.59/ploxOS-v4.59-site.zip`
- 状态备注：2027-01-01 随 v4.59 更新官网：文件管理器 Windows 风格「此电脑」磁盘视图（驱动器卡片、系统盘/数据盘/未挂载卷、逐层面包屑深入、未挂载盘一键挂载）、桌面存储卡片 6 秒多卷轮播、AI 任务历史搜索/状态筛选/统计/详情/单条删除与唯一 history_id；替换为 `v459-files-this-pc.webp`、`v459-storage-card.webp`、`v459-files-deep.webp`、`v459-files-data.webp`、`v459-ai-history.webp` 真实 QEMU 截图资产；下载区与 FAQ 更新为最终体积/哈希（zip 2,545,011,540 字节 SHA256 `072b3673…`、ISO 2,558,494,720 字节），`_redirects` 指向 v4.59 Release。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.59-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。
- 远程校验：GitHub Release 资产与 `gh-pages` 在发布脚本执行后由 `gh release view` / `git ls-remote` 复核。
