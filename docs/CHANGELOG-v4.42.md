# ploxOS v4.42 (Vega) 更新日志

## 任务栏高亮增强
- `nova-taskbar.py` 新增 `DockButton` 自绘按钮与 `draw_dock_icon()`：
  - **聚焦应用**：图标 40px → 46px 并向上顶到任务栏顶部；蓝白渐变高亮底板、蓝色 1.8px 描边、26×3.4px 加粗下划线。
  - **运行中应用**：图标 40px → 43px 略微上浮，浅蓝圆角底板 + 居中短指示条。
  - **悬停**：普通图标显示浅色圆角底；任务视图 desk 图标修正为居中绘制。
  - 固定栏与右侧非固定窗口按钮共用同一套绘制，多窗口数字徽标保留在右上角。
  - 所有底部栏按钮固定 48×52 点击区，状态切换不会挤动相邻图标。
- 底部任务栏高度 48px → 52px；`openbox-rc.xml` 工作区底部让位 52px；`server.py` 铺屏底部保留 52+10px。
- 移除底部任务栏原生 GTK tooltip（其会弹出到屏幕外形成黑色裁切矩形）及仅为 tooltip 服务的 `/api/desk` 15 秒轮询；窗口按钮悬停缩略预览保留。

## 版本
- 统一提升为 v4.42 (Vega)：源码、rootfs `/etc/issue` `/etc/issue.net` `/etc/os-release` `/etc/motd` `/etc/skel/.face*`、`update.json` 与 ISO 引导配置同步更新。

## 构建与验证
- rootfs 清理缓存后重建 squashfs：2,487,771,136 bytes；ISO：2,676,496,384 bytes（约 2.5 GiB）。
- QEMU 真机（1920×1080）验证：应用市场聚焦时明显放大上浮并高亮描边；切换到文件窗口后文件聚焦弹起、市场转为运行中轻浮态；底部无黑色 tooltip 残留；串口日志无 Oops / traceback。
- 源码 / 文档 / 截图见发布包与 `ploxOS-backup/v4.42/`。