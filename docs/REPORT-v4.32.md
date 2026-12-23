# ploxOS v4.32 (Lumina) 验证报告

## 构建产物
- ISO：`NovaOS/v2/ploxOS-v4.32-amd64.iso`
- 根文件系统：`NovaOS/v2/filesystem-v4.32.squashfs`（gzip，1 MiB block）
- 内核引导项：GRUB / ISOLINUX 更新为 ploxOS v4.32 (Lumina)
- 系统版本：`/etc/os-release`、`/etc/novaos-release`、`/etc/issue`、`update.json`、设置关于页均为 v4.32

## 本轮改动
1. 默认 1920×1080 分辨率
   - `nova-session` 的 `xrandr` 模式优先级改为 `1920x1080 → 1600x900 → 1366x768 → 1280x720`。
   - 真机验证：QEMU 使用 `virtio-vga,xres=1280,yres=720` 以 1280×720 初始分辨率启动，桌面会话自动切换到 1920×1080；VNC 抓屏确认为 1920×1080。
2. 1920×1080 主屏布局重排
   - 改为主屏两行四列：时钟（2 列宽）+ 性能 + 存储 / 快捷 + 天气 + 日历 + 便签，正好铺满 2×4 网格。
   - 卡片高度按 `calc(100vh - 330px)` 自适应，平均分配两行；修复旧布局顶部大块空白与两行高度不均。
   - 时钟、性能、存储、快捷、天气、日历、便签内容分别垂直居中/铺满，时钟默认 2 列；卡片布局存储键升级到 `nova.widgets.v2` 以应用新默认宽度。
   - 快捷卡片 5 个按钮改为 2 列布局，最后一项横跨两列。
3. 删除无用文字
   - 顶栏：删除「桌面/主页」页名与分隔符。
   - 主页：删除「系统已就绪」、`已运行 …` / `kernel …` 胶囊、「小组件」标题、主屏最近应用说明（「主屏只保留最近使用的 4 个应用…」）、天气来源与风速/湿度脚注。
   - 文件桌面：删除「双击打开 · 右键新建 · 拖动排列图标」副标题与 `~/Desktop` 路径提示。
   - 主页时钟、天气卡片同步移除对应占位节点，JS 保留空值保护，不产生控制台错误。
4. 选择默认桌面
   - 设置首页「显示与声音」新增「默认桌面」入口；「显示和亮度」页顶部亦提供入口。
   - 默认桌面页提供两张带预览图的选择卡片：「主页（时钟、天气、性能等小组件）」与「桌面（文件与文件夹图标）」。
   - 保存后调用 `POST /api/desk/default {desktop: 0|1}`：写入 `~/.config/ploxos/desktop.json` 的 `default_desktop`，并立即切换当前工作区；页面提示「已保存，下次开机直接进入『…』」。
   - `GET /api/desk` 新增 `default` 字段；`nova-session` 启动 Openbox 后读取 `desktop.json` 并执行 `wmctrl -s <默认桌面>`，开机直接进入所选桌面。
   - 配置文件位于 `~/.config/ploxos/desktop.json`，已被配置导出/导入白名单 `desktop.json` 覆盖。

## 真机验证（真实 QEMU TCG 启动 ISO）
- `ploxOS-v4.32-amd64.iso` 从光盘启动到桌面，串口显示 `ploxOS v4.32 (Lumina) — x86_64`。
- 抓屏尺寸 1920×1080；主屏两行四列排版正常，无卡片溢出/滚动条。
- 打开「设置」：新增「默认桌面」入口正常显示（`v4.32-01-settings.png`）。
- 打开「默认桌面」：两张选择卡片显示正常（`v4.32-02-default-desktop.png`）。
- 选择「桌面」并点击「设为默认桌面」：页面显示「已保存，下次开机直接进入『桌面』」（`v4.32-03-default-desktop-saved.png`）。
- 关闭设置窗口：立即切换到文件桌面，界面仅保留「桌面」标题与欢迎.txt / 示例数据.csv 图标（`v4.32-04-file-desktop.png`）。

## 截图
- `v4.32-00-desktop.png`：1920×1080 主页布局（默认进入）
- `v4.32-01-settings.png`：设置首页中的「默认桌面」入口
- `v4.32-02-default-desktop.png`：默认桌面选择页（主页选中）
- `v4.32-03-default-desktop-saved.png`：选择桌面并保存成功
- `v4.32-04-file-desktop.png`：切换后的文件桌面
