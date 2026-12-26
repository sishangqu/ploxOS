# ploxOS v4.45 (Vega) 测试报告

日期：2026-12-24

## 本次功能：单按钮拉出 3×4 工作桌面版面
1. **任务栏左下角单按钮**
   - 只保留最左侧一个 46×46 工作桌面按钮；图标为叠放窗口，右下角圆形徽标显示当前桌面编号。
   - 已移除原生 GTK tooltip，避免左下角出现黑色提示框遮挡按钮。
2. **3×4 工作桌面版面**
   - 面板尺寸 408×470，3 列 × 4 行，最多 12 个桌面；从按钮位置向左上方/右上方拉出（窗口锚定左下角，裁剪绘制呈现拉出动画）。
   - 顶栏显示「工作桌面 / 3 × 4 排版 · 最多 12 个」、管理/完成、+ 新建。
   - 卡片显示桌面编号、名称、窗口数量，当前桌面蓝白高亮；空位显示虚线「新建桌面」。
   - 管理模式下提供改名、前移、后移、删除；删除有确认弹窗，至少保留 1 个桌面。
3. **后端动态工作桌面**
   - 持久化文件 `~/.config/ploxos/workspaces.json`，默认 4 个、最多 12 个。
   - API：`GET /api/workspaces`、`POST /api/workspaces/switch|add|rename|delete|reorder`。
   - `workspace_sync` 下发 `names/current/map`，Web 窗口管理器与原生 X11/Wine 窗口按其重映射归属桌面。
4. **版本统一为 v4.45 (Vega)**：源码、rootfs `/etc/issue` `/etc/issue.net` `/etc/os-release` `/etc/motd`、ISO 引导配置、浏览器首页、安装器、`update.json`。

## 修复记录
- `Gtk.Window` 不存在 `move_resize()` → 改用 `resize()` + `move()`。
- `set_resizable(False)` + `set_size_request(1,1)` 导致面板被 GTK 固定为 1×1 不可见 → 移除该锁定与最小尺寸限制，Xvfb 单元测试面板实际尺寸达到 408×470、位置 (12,548)。
- 焦点误关闭：增加 `_ever_active` 保护，面板真正激活后才允许失焦收回；Xvfb 模拟测试打开、点击桌面 2 发出 `/api/workspaces/switch {to:1}`、管理按钮、重命名弹窗与 Esc 收回均通过。
- 移除工作桌面按钮原生 tooltip。

## 真机验证（QEMU，非无头渲染）
- 启动参数：`qemu-system-x86_64 -machine q35 -accel tcg,thread=multi -cpu max,-smap,-smep -m 1280 -smp 2 -drive file=NovaOS/v2/ploxOS-v4.45-amd64.iso,format=raw,media=cdrom,readonly=on,cache=none -boot d -vga none -device virtio-vga,xres=1920,yres=1080 -device qemu-xhci -device usb-tablet -vnc 127.0.0.1:4 -nic user,model=e1000`。
- `01-desktop-v4.45.png`：正常进入 1920×1080 桌面，左下角只保留一个工作桌面按钮（图标 + 当前桌面编号徽标）。
- `02-workspace-panel-v4.45.png`：点击左下角按钮后，从按钮位置向右上拉出 408×470 工作桌面版面，3×4 排版，显示 4 个默认桌面与 8 个虚线新建空位，左下角拉出动画与裁剪正常；面板保持打开不误关。
- `03-manage-v4.45.png`：点击「管理」进入编辑模式，每张卡片显示改名、前移/后移三角与右上角删除 ×；标题变为「完成」。
- `04-rename-dialog-v4.45.png`：点击工作桌面 2 的「改名」，弹出原生 GTK 重命名对话框，输入框已聚焦并全选旧名称。
- `05-renamed-v4.45.png`：输入 Browser 回车后，卡片 2 显示 Browser，底部提示「已重命名」。
- `06-reordered-v4.45.png`：点击卡片 1 的「后移」三角，Browser 与工作桌面 1 交换位置，当前桌面随迁移高亮，底部提示「顺序已更新」。
- `07-add-dialog-v4.45.png`：点击「+ 新建」，弹出新建工作桌面对话框，默认预填「工作桌面 5」并全选。
- `08-new-desktop-v4.45.png`：输入 Testing 回车后，自动切换到新桌面并显示顶部 HUD「Testing」，左下角按钮徽标更新为 5。
- `09-five-desktops-v4.45.png`：再次展开版面，显示 5 个工作桌面（3×4 网格），Testing 为第 5 个且高亮为当前桌面，其余空位仍可新建。
- `10-switched-browser-v4.45.png`：点击 Browser 卡片切换并收回面板，按钮徽标更新为 1，HUD 显示 Browser。
- `11-delete-confirm-v4.45.png`：管理模式下点击 Testing 卡片右上角 ×，弹出删除确认对话框「删除工作桌面 Testing？该桌面上的窗口会移动到相邻工作桌面…」。
- `12-deleted-v4.45.png`：点击「删除」后 Testing 被移除，版面恢复 4 个工作桌面，提示「已删除工作桌面」，当前桌面 Browser 保持不变。
- 真机串口日志无内核 Oops / panic；单文件最大 12 个、至少保留 1 个的限制由后端 `WS_MAX` 与界面提示共同保证（Xvfb 单元逻辑验证通过）。

## 代码级验证
- `python3 -m py_compile server.py plox_extras.py nova-taskbar.py` 通过。
- `node --check shell/app.js shell/wm.js` 通过。
- Xvfb 中加载 `nova-taskbar.py` 实际实例化 `WorkspacePanel` 验证：展开后 `get_size()=(408,470)`、`get_position()=(12,548)`；点击第 2 个桌面调用 switch；管理模式进入、改名弹窗创建、Esc 收回均正常。

## 构建产物
- squashfs：`NovaOS/v2/filesystem-v4.45.squashfs`，2,542,092,288 bytes，mksquashfs zstd level 6 / 1M block / 512M 内存 / 2 线程（受容器 10 分钟生命周期限制，降低等级确保稳定完成构建）。
- ISO：`NovaOS/v2/ploxOS-v4.45-amd64.iso`，2,730,817,536 bytes，卷标 `PLOXOS_4.45`，BIOS isolinux + UEFI GRUB 双引导。
- 备份目录：`/home/user/Doubao/ploxOS-backup/v4.45/`。
