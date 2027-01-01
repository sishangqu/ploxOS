# ploxOS v4.61 (Xenia) 更新日志

发布日期：2027-01-02

v4.61「Xenia」延续文件管理器体验主线，把 v4.60 的「单文件操作」升级为 Windows 资源管理器常用的 **批量操作 + 剪贴板 + 拖拽 + 快捷键** 工作流，并修复了自动锁屏持久化、语义组合键与拖拽稳定性等真实问题。

## 新增与改进

### 多选与批量操作

- 文件管理器列表支持 **Ctrl 点击多选 / Shift 范围选择 / Ctrl+A 全选 / Esc 清除选择**；工具栏与批量栏实时显示「已选择 N 项」与选中名称摘要，批量按钮随选择状态启用/禁用。
- 工具栏、行右键菜单与批量栏支持对所选项目 **批量复制、剪切、复制路径、移入回收站**；回收站视图支持 **批量选择、批量恢复、批量永久删除所选**；单文件原有右键与行内操作保留。
- 多选样式 `.frow.sel`、待剪切样式 `.frow.cut`、拖拽中 `.dragging` 与放置目标 `.fm-drop` 高亮。

### 剪贴板：复制 / 剪切 / 粘贴

- 新增应用内剪贴板 `FM_CLIPBOARD`（工具栏复制/剪切、Ctrl+C / Ctrl+X），批量栏显示「剪贴板：复制/剪切 N 项」；Ctrl+V 或「粘贴」按钮把剪贴板内容粘贴到当前目录。
- 支持跨目录与跨卷复制/移动：同卷移动直接 `rename`，跨卷移动先复制到目标卷临时目录 `.ploxos-stage-<hex>` 校验成功后再删除源；目录递归复制；父项与子项同时选中时自动剪枝避免重复操作。
- 剪贴板模式 `cut`/`copy` 在调用批量 API 时正确映射为 `move`/`copy`，粘贴成功移动后清空剪贴板。

### 冲突选择与安全校验

- 目标位置存在同名项目时弹出 `.fm-choice` 冲突选择对话框：**保留两者（自动改名 `名称 (2)`）/ 跳过 / 覆盖目标项目 / 取消**；批量粘贴逐个汇报成功、跳过、失败数量，不中断整批。
- 后端新增 `POST /api/fs/batch`：`{action:"trash"|"copy"|"move", paths, dest, conflict:"ask"|"error"|"rename"|"skip"|"overwrite"}`，单批上限 200 项；拒绝软链源、受保护路径、目标位于源自身子目录、同名源覆盖与越界路径；`conflict:"ask"` 遇到同名先返回 `conflict:true` 与冲突清单由前端选择策略。
- 后端新增 `POST /api/fs/trash/batch`：`{action:"restore"|"delete", ids}`，批量恢复不覆盖原位置已有文件，批量永久删除清理回收站条目与索引；`failed` 计数按预校验错误正确统计。
- `ai_capabilities.endpoints` 追加 2 个新路由（共 28 项）。

### 拖拽复制 / 移动

- 文件管理器行支持指针拖拽（`data-fm-drag="pointer"`）：拖到文件夹行、侧栏快速访问/磁盘卷、当前目录空白处完成移动；按住 Ctrl 拖拽为复制；拖拽阈值 6px，拖拽结束抑制误触单击/双击。
- 采用自定义 pointer 事件实现而非 WebKitGTK 原生 HTML5 DnD，兼容真实鼠标、触控板、QEMU 指针与 AI 语义 `drag` 动作；拖拽悬停目标高亮 `.fm-drop`，松手后复用批量冲突选择流程。

### 键盘快捷键

- 文件管理器内支持：`↑/↓` 移动选择、`Shift+↑/↓` 扩展选择、`Enter` 打开选中目录/文件、`F2` 重命名、`Delete` 移入回收站（回收站内为永久删除所选）、`Ctrl+C/X/V` 复制/剪切/粘贴、`Ctrl+A` 全选、`Esc` 关闭菜单/清除选择、`Backspace` 返回上一级；焦点在搜索框/输入框时不抢占输入。
- AI 语义按键修复：`ctrl+x`/`ctrl+c`/`ctrl+v` 等组合键字符串在 `plox_ai` 始终附带 `modifiers` 对象时也能被正确解析为修饰键 + 主键。

### 自动锁屏与偏好持久化修复

- 修复长会话中「安全 → 自动锁屏 → 永不」被桌面外壳每分钟 `refreshLockLook()` 用过期 `SET_PREFS` 整包写回 `screenTimeout:"5"` 的问题：新增 `patchStoredPrefs(patch)` 只合并写入 `lockWallpaper` 等变化键；设置 iframe 修改自动锁屏/电源策略后通过 `prefs-patch` 消息通知主壳；主壳 `ploxReloadPrefs()` 重载偏好并调用 `authStartIdle()` 重置空闲锁定计时器。
- 同步修复设置页点击「永不」后实际 5 分钟仍黑屏锁定的真机问题。

### 系统与版本

- 版本统一至 **v4.61 / Xenia**：`server.py`、`plox_extras.py`、`plox_guard.py`、`plox_browser.py`、`shell/{app.js,index.html,wm.js,ai_adapters.js,ai_bridge.js,style.css}` 及 `.gz`、`browser/{home.html,plox_browser.py}`、`update.json`、rootfs `/etc/issue` `/etc/issue.net` `/etc/motd` `/etc/os-release` `/etc/novaos-release` `/etc/ploxos/update.json` 与 `/usr/lib/novaos/update.json`。

## 测试与验证

- **单元测试**：`python3 -m unittest discover -s tests -p "test_*.py"` → **159 tests OK**；新增 `tests/test_v461_file_batch.py` 覆盖批量复制/移动/回收站/永久删除、冲突策略、软链与路径保护、跨卷 stage、UI 标记、自动锁屏显式 0 与 prefs-patch 修复断言。
- **真机验证**：QEMU/OVMF（q35、TCG 2 核、2 GB、1920×1080、usb-tablet）启动最终 ISO 并挂载 128 MB ext4 `DATA` 数据盘，`verify_v461.py` **43/43 项通过**（`VERIFY_EXIT=0`）：版本 4.61、28 项能力端点、此电脑/磁盘视图/桌面存储卡片轮播回归、Ctrl 多选、批量移入回收站→回收站多选→批量恢复、复制粘贴到子目录、冲突四选项与保留两者/跳过/覆盖实际内容校验、F2 重命名、Enter/Backspace、Ctrl+X/Ctrl+V 移动、Ctrl+C/Ctrl+V 复制目录、QMP 真实鼠标拖拽移动、Delete 批量永久删除、AI 规则任务回归与 496 字节 `自我介绍.txt`、真机截图 17 张。
- **产物**：ISO、zstd 12 级 squashfs、单文件 zip 与 `.001/.002` 分卷、SHA256 清单、双备份与 GitHub Release v4.61，详见 `docs/REPORT-v4.61.md`。
- **已知说明**：ISO 内嵌的 `update.json` 为构建时 `zip_bytes:0`（zip 尚未生成），构建完成后已把实测 `zip_bytes` 回填到 `ploxOS/update.json`、`desktop-v2/update.json` 与 rootfs 磁盘文件；Cloudflare Pages `ploxos.pages.dev` 仍需在 Dashboard 手动上传 `ploxOS-v4.61-site.zip`。
