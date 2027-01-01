# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.57 (Lyra)** · 2027-01-01
- 下载按钮：指向 v4.57 Release 分卷 `.zip.001`（1.37 GiB）与 `.zip.002`（1.00 GiB）
  `https://github.com/sishangqu/ploxOS/releases/download/v4.57/ploxOS-v4.57-amd64.zip.001`
  `https://github.com/sishangqu/ploxOS/releases/download/v4.57/ploxOS-v4.57-amd64.zip.002`
- `site/_redirects`：`/download` → `https://github.com/sishangqu/ploxOS/releases/tag/v4.57`（Cloudflare Pages 生效）
- 单文件 / 分卷说明：完整 zip 为 2,545,537,617 bytes（2.37 GiB，超过 GitHub 单文件 2 GiB 上限），Release 上传 `.zip.001`（1,468,006,400 bytes，1.37 GiB）与 `.zip.002`（1,077,531,217 bytes，1.00 GiB）；合并后与完整 zip 一致，zip SHA256 为 `adfad683cb0861c28ba72c436f99abbfd54be8f47f9082c206b57b7840fbd0b2`。ISO 为 2,558,461,952 bytes（2.38 GiB，卷标 `NOVAOS_V4`，SHA256 `b6da36c736ca07934b8e5ea3c6ecaaf634a7650b764e5c896a7326b93267ce1d`）；squashfs 为 2,449,428,480 bytes（2.28 GiB，SHA256 `259e63857e10425498e746227ccf4a29b2e21410a650969e5b3068705e5d0ea9`）。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.57
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.57/ploxOS-v4.57-site.zip`
- 状态备注：2027-01-01 随 v4.57 更新官网：真实镜像 AI 任务修复（家目录权限归一化、编辑器直写校验、open_app 先回传再异步建窗与 12 秒确认上限）、默认「桌面 1 + AI 工作台」双工作区、主桌面默认 AI 提问窗口与实时任务卡、灵动岛 AI 任务阶段/百分比与当前步骤、规则免模型快路径；替换为 `v457-desktop.webp`、`v457-taskview.webp`、`v457-task-progress.webp`、`v457-task-done.webp` 真实 QEMU 截图资产；下载区与 FAQ 更新为最终体积/哈希，`_redirects` 指向 v4.57 Release。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.57-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。
- 远程校验：GitHub Release 资产与 `gh-pages` 在发布脚本执行后由 `gh release view` / `git ls-remote` 复核。
