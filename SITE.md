# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.60 (Wisp)** · 2027-01-01
- 下载按钮：指向 v4.60 Release 分卷 `.zip.001`（1.37 GiB）与 `.zip.002`（1.00 GiB）
  `https://github.com/sishangqu/ploxOS/releases/download/v4.60/ploxOS-v4.60-amd64.zip.001`
  `https://github.com/sishangqu/ploxOS/releases/download/v4.60/ploxOS-v4.60-amd64.zip.002`
- `site/_redirects`：`/download` → `https://github.com/sishangqu/ploxOS/releases/tag/v4.60`（302，Cloudflare Pages 生效）
- 单文件 / 分卷说明：完整 zip 为 2,545,028,829 bytes（2.37 GiB，超过 GitHub 单文件 2 GiB 上限），Release 上传 `.zip.001`（1,468,006,400 bytes，1.37 GiB）与 `.zip.002`（1,077,022,429 bytes，1.00 GiB）；合并后与完整 zip 一致，zip SHA256 为 `0e0572c02adc66ed67e17d2049158ba882f8d4b5bc9ad5b402fede994c22cfda`。ISO 为 2,558,507,008 bytes（2.38 GiB，卷标 `NOVAOS_V4`，SHA256 `724f9716d795eeea58a12748b8f6d8aa841341aeff87b8422667aea349acae65`）；squashfs 为 2,449,473,536 bytes（2.28 GiB，SHA256 `57da66ca321df5010d45448cb9c4f136ababa2e690f2f55d38562c6d22b07cca`）。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.60
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.60/ploxOS-v4.60-site.zip`
- 状态备注：2027-01-01 随 v4.60 更新官网：文件管理器在 v4.59「此电脑」多磁盘视图/逐层深入/存储卡片多卷轮播基础上新增目录即时搜索（含子文件夹递归）、排序与隐藏文件开关、新建文件夹/文本、重命名、复制路径、属性弹窗与完整回收站（移入/恢复/单条永久删除/清空），并保留 AI 工作台任务历史；替换为 `v460-files-props.webp`、`v460-files-search.webp`、`v460-files-trash.webp`、`v460-files-this-pc.webp`、`v460-storage-card.webp`、`v460-desktop-done.webp` 真实 QEMU 截图资产；下载区与 FAQ 更新为最终体积/哈希（zip 2,545,028,829 字节 SHA256 `0e0572c0…`、ISO 2,558,507,008 字节），`_redirects` 指向 v4.60 Release。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.60-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。
- 远程校验：GitHub Release 资产与 `gh-pages` 在发布脚本执行后由 `gh release view` / `git ls-remote` 复核。
