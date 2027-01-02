# ploxOS v4.62 (Yuki) 更新日志

发布日期：2027-01-02

v4.62「Yuki」在 v4.61 批量操作、剪贴板、拖拽与快捷键基础上，为文件管理器补齐 **多标签页** 与 **批量重命名** 两项高频工作流：浏览器式标签管理让多个目录与搜索视图互不干扰，批量重命名弹窗支持查找替换、前缀/后缀与连续编号，并在落盘前完成全量预检与实时旧名→新名预览。

## 新增与改进

### 多标签页

- 文件管理器顶部新增标签栏：`Ctrl+T` 新建标签页（默认 `/home/nova`）、`Ctrl+W` 关闭标签页、`Ctrl+Tab` / `Shift+Ctrl+Tab` 循环切换，也支持鼠标点击标签、关闭按钮 `×` 与「复制标签」按钮把当前路径与新标签页打开。
- 每个标签独立保存 **当前路径、后退/前进历史、搜索关键字（含递归开关）、排序字段/方向与隐藏文件开关**；切换标签恢复完整视图，搜索互不串扰。
- 关闭非活动标签保持当前目录与历史；关闭最后一个标签保留当前目录并重置为单标签空态（清空历史/前进栈、默认搜索排序视图），避免误关丢失位置。
- 标签状态仅保存在当前窗口会话内存中，不写入磁盘或用户偏好；文件管理器重开自动回到单标签。

### 批量重命名

- 多选条目后通过工具栏「批量重命名」或右键菜单打开 `.fm-rename-dialog` 弹窗，提供三种模式：
  - **查找替换**：按 `查找` → `替换为` 修改名称主体；可勾选/取消「包含扩展名」（默认不替换扩展名）。
  - **前缀/后缀**：为名称添加前缀 `前缀` 与后缀 `后缀`；默认「保留扩展名」，扩展名保持在末尾。
  - **连续编号**：设置编号前缀、起始值与位数（1–8 位），按选中顺序生成连续编号；默认「保留扩展名」。
- 弹窗内实时展示逐项预览（旧名 → 新名）；空名、路径分隔符、重复目标名、目录中已存在同名项目等非法情况即时红色提示并禁用「确认批量重命名」，不会发生部分覆盖。
- 应用成功后关闭弹窗、刷新当前目录并自动选中重命名后的新路径，状态栏与批量栏同步更新。

### 后端 `POST /api/fs/batch-rename`

- 支持两种请求：
  - 显式映射：`{"items":[{"path":"/home/nova/Desktop/a.txt","name":"b.txt"}]}`；
  - 规则生成：`{"mode":"replace|affix|number","paths":[...],"preview":true|false,"find":...,"replace":...,"include_ext":true,"prefix":...,"suffix":...,"keep_ext":true,"start":1,"digits":2}`。
- 单批上限 `_FS_BATCH_MAX=200`；`preview:true` 仅只读预检并返回逐项预览，不触碰磁盘。
- 全量预检：空名/非法字符、重复源路径、软链、受保护路径、不存在源、跨目录目标、目标父目录不可写、同批重复目标名、目标已存在同名项目均整批拒绝（`ok:false`、`conflict`/`conflicts`/`errors`、HTTP 400），任一错误不落盘；允许同批交换/链式改名（源同时也是另一项目标）。
- 执行阶段采用同目录两阶段临时名 `.plox-batchrename-<hex>-<i>.tmp` 先重命名全部源，再统一落到最终名；若中途失败，先回退已落盘目标、再恢复全部临时名，返回逐项结果与 `mapping`。
- `ai_capabilities.endpoints` 增加 `POST /api/fs/batch-rename`，共 **29 项**。

### 版本与测试

- 版本统一至 **v4.62 / Yuki**：`server.py`、`plox_extras.py`、`plox_guard.py`、`plox_browser.py`、`shell/{app.js,index.html,wm.js,ai_adapters.js,ai_bridge.js,style.css}` 及 `.gz`、`browser/{home.html,plox_browser.py}`、`update.json`、rootfs `/etc/os-release`、`/etc/issue`、`/etc/ploxos/update.json` 与 `/usr/lib/novaos/update.json`。
- 新增 `tests/test_v462_tabs_batchrename.py`（5 项）：三种模式与 `preview` 只读、同批交换/链式/多目录、冲突/非法名/软链/受保护路径/无部分落盘、两阶段失败回滚、路由/capabilities 29 项/UI 标记/版本断言；既有版本断言同步 4.62 / Yuki。

## 测试与验证

- **单元测试**：`cd ploxOS && python3 -m unittest discover -s tests -p "test_*.py"` → **164 tests OK**（日志 `/tmp/v462-unittest-2.log`）。
- **真实镜像验证**：QEMU/OVMF（q35、TCG 2 核、2 GB、1920×1080、usb-tablet）启动最终 ISO 并挂载 128 MB ext4 `DATA` 数据盘；`ploxOS-hosttest/verify_v462.py` 验证结果见 `docs/REPORT-v4.62.md`。
