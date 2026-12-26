# ploxOS v4.45 (Vega) 更新日志

## 工作桌面版面（单按钮 → 3×4 面板）
- 任务栏左下角由原来的 4 个编号按钮改为只保留最左侧一个工作桌面按钮（46×46，左侧带 8px 边距，不显示原生 tooltip）：按钮绘制叠放窗口图标，右下角徽标显示当前桌面编号。
- 点击按钮后，从按钮所在的左下角位置向右上角拉出一个 408×470 的工作桌面版面（0.21 秒展开/收回动画，按窗口裁剪呈现拉出效果）。
- 版面内部采用 3 列 × 4 行排版，最多容纳 12 个工作桌面；每张桌面卡片显示编号、名称与窗口数量，当前桌面蓝白高亮。
- 支持点击任意桌面卡片直接切换并收回版面；点击当前桌面卡片也会收回。
- 空位显示虚线「新建桌面」卡片，点击即可新建；顶栏「+ 新建」同样可用，最多 12 个（达到上限时禁用/提示）。
- 顶栏「管理 / 完成」进入编辑模式：每张卡片显示「改名」「前移 / 后移」控件与右上角「×」删除按钮；删除需要确认，至少保留 1 个工作桌面。
- 重命名/新建使用原生 GTK 文本对话框（自动聚焦输入框、支持回车确认与 Esc 取消，名称最多 20 个字符）。
- 支持 Esc 关闭版面、点击版面外自动收回、再次点击任务栏工作桌面按钮切换展开/收回。
- 默认保留 4 个工作桌面（工作桌面 1–4），名称、顺序与当前桌面持久化到 `~/.config/ploxos/workspaces.json`。

## 后端与窗口同步
- `server.py` 动态工作桌面：`WS_MAX = 12`，默认 4 个；`GET /api/workspaces` 返回 `{ok,current,total,names,ver}`。
- 新增 API：`POST /api/workspaces/switch`（`to` / `delta`）、`add`（`name`，自动切换到新桌面）、`rename`（`index,name`）、`delete`（`index`，至少保留 1 个，窗口迁移到相邻桌面）、`reorder`（`from,to`）。
- 所有变更通过 `WM_CMD_QUEUE` 下发 `workspace` / `workspace_sync`（携带 `names/current/map`）；`shell/wm.js` 每 400ms 消费，按 `map` 重映射每个 Web 窗口的桌面索引，并同步 `/api/wm/state` 的 `workspace` 状态。
- 原生 X11 / Wine 窗口的 `_WS_NATIVE` 映射在新增、删除、排序后按 `map` 重排，当前桌面的原生窗口自动恢复、离开桌面的窗口继续隐藏。
- 任务栏每 700ms 从 `/api/wm/state` 同步 `workspace`，按钮徽标、版面名称与当前高亮实时更新。

## 修复
- 修复 `WorkspacePanel` 继承 `Gtk.Window` 却调用不存在的 `move_resize()` 导致点击按钮抛 `AttributeError` 的问题，改用 `resize()` + `move()`。
- 修复 `WorkspacePanel` 设置 `set_resizable(False)` + `set_size_request(1,1)` 后程序化 `resize()` 被 GTK 锁定为 1×1、版面在实际桌面上不可见的问题（移除 resizable 锁定与窗口最小尺寸限制）。
- 修复焦点误关闭：实际 Openbox 环境中 `present()` 后立即失焦会触发 160ms 焦点检查自动收回面板；最终移除失焦自动收回，面板保持打开，直到点击卡片切换/再次点击按钮/Esc 关闭，实测点击后持续显示正常。
- 移除工作桌面按钮的原生 GTK tooltip，避免左下角黑色提示框遮挡按钮。
- `/etc/issue`、`/etc/issue.net`、`/etc/os-release`、`/etc/motd`、ISO 菜单、`update.json`、浏览器首页统一为 v4.45 (Vega)。
