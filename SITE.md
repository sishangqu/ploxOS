# ploxOS 官方网站

- 官方线上地址：https://ploxos.pages.dev/（Cloudflare Pages，项目名 `ploxos`）
- GitHub Pages 镜像：https://sishangqu.github.io/ploxOS/（分支 `gh-pages`，与 `site/` 同步）
- 源码：`site/index.html`（内联 CSS/JS）+ `site/assets/`（WebP 截图、SVG 图标、分享封面）
- 当前版本：**v4.55 (Orion)** · 2026-12-27
- 下载按钮：直连 GitHub Release v4.55 单文件 zip
  `https://github.com/sishangqu/ploxOS/releases/download/v4.55/ploxOS-v4.55-amd64.zip`
- `site/_redirects`：`/download` → 同上单文件 zip（Cloudflare Pages 生效）
- 单文件 / 分卷说明：zip 为 2,120,653,027 bytes（1.975 GiB，低于 GitHub 单文件 2 GiB 上限，余量 26,830,621 bytes）；同时提供 `ploxOS-v4.55-amd64.zip.001`（1,468,006,400 bytes，1.367 GiB）与 `ploxOS-v4.55-amd64.zip.002`（652,646,627 bytes，0.608 GiB）供应用内更新器使用；zip SHA256 为 `4714f0e47b4d6ba00f0cecb995267068cf66bb6fe5098e1edb817cf82f355de0`。ISO 为 2,128,123,904 bytes（1.982 GiB，卷标 `NOVAOS_V4`，SHA256 `f48370a2aa06fc61e2d871284e57f1508d3d54c2656f536036cc34f7a157122a`）；squashfs 为 2,019,090,432 bytes（1.880 GiB，SHA256 `58e62087c6eea3a1423df1ed59038933f16da626fa51360761b52374256718c6`）。
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.55
- 更新部署：把 `site/` 打包为 zip（根目录为 `index.html` 等）→ Cloudflare Dashboard → Workers 和 Pages → `ploxos` → 创建部署 → 生产 → 上传 zip → 保存并部署；或把 `site/` 内容推到 `gh-pages` 分支（GitHub Pages 自动构建）。
- 本地备份：`/home/user/Doubao/ploxOS-backup/v4.55/ploxOS-v4.55-site.zip`
- 状态备注：2026-12-27 随 v4.55 更新官网：AI 操作层统一五阶段流程（自然语言→PloxIR v2 工程语言 → 判定步骤 → 选取命令分步执行 → 分步检查/自动修复/收尾 → 总结），覆盖 14 项宿主真实端到端任务；保留 25 个内置应用 / 219 个语义动作 / 282 条 RAG 文档索引；新增/更新 QEMU 真机截图资产 `v455-desktop.webp`、`v455-taskview.webp`、`v455-ai-workspace.webp` 与宿主端到端截图 `v455-ai-flow.webp`；功能/日志/下载/FAQ 同步，`_redirects` 指向 v4.55 zip。
- Cloudflare 同步：本环境没有 Cloudflare API 令牌 / wrangler 登录态，`ploxos.pages.dev` 需要由 Dashboard 手动上传 `ploxOS-v4.55-site.zip`；GitHub Pages 镜像随 `gh-pages` 同步更新。