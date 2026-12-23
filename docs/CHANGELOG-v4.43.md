# ploxOS v4.43 (Vega) 更新日志

## 灵动岛（Dynamic Island）升级
- **动画与状态**：重写 `shell/style.css` 灵动岛样式，统一弹性曲线 `--isl-ease`，宽/高/圆角/阴影/透明度约 0.46s 过渡；切换模式叠加 `island-pop` 弹入与文本 `swap-in` 入场；新增完整状态优先级；收起态居中胶囊、隐藏均衡器柱；移除岛内原生 `title` 改用 `aria-label`，消除 QEMU/WebKitGTK 黑色原生 tooltip；支持精简动画与关闭灵动岛动画。
- **快捷控制面板 hub**：`shell/index.html` 新增 `.island-hub`、`#islandHubTime`、`#islandHubMeta` 与 AI 助手 / 音乐 / 控制中心 / 锁屏 四个按钮；`shell/app.js` 新增 `openIslandHub()`、`closeIslandHub()`、`scheduleIslandHubClose()`、`updateIslandHubInfo()`；默认 7 秒自动收起，鼠标移入重置、移出 1 秒收起。
- **系统通知**：`toast()` 自动调用 `islandNotify()`，按 ok / warn / info 显示不同徽标颜色与“系统通知”文案，自动过期；点击通知可关闭；支持 `dismissIslandNotice()`。
- **统一媒体控制**：灵动岛显示曲名、播放状态、均衡器柱、上一首 / 播放暂停 / 下一首按钮及可拖动进度条；`shell/wm.js` 新增 `sendMusicCmd()`、`sendMusicSeek()`、`handleIslandMainClick()`、`runIslandHubAct()`；`shell/app.js` 嵌入消息新增 `media-seek` 并扩充 `music/video` 状态字段（`currentTime/duration/index/total`），音乐和视频统一接管。
- **图标修复**：灵动岛、控制中心与音乐应用中的上一首/下一首（原 `⏮` / `⏭` 在无符号字体下显示方框）改为内联 SVG 图标并补充样式。
- **关闭残留修复**：`wm.js` 处理 `embed-state` 时校验 `event.source` 对应窗口仍存在，丢弃已关闭 iframe 的延迟状态消息，关闭音乐/视频窗口后灵动岛正确回到收起态。
- **AI 动效**：加载时显示进度条与流光动画（就绪后自动退出）；就绪后显示双眼，空闲眨眼、思考时左右张望，替代旧版单点/方块眼睛。

## 版本与元数据
- 版本号统一提升为 v4.43 (Vega)：源码、rootfs `/etc/issue` `/etc/issue.net` `/etc/motd` `/etc/os-release` 以及 ISO `isolinux/isolinux.cfg`、`boot/grub/grub.cfg`。
- `update.json` 更新为 v4.43 灵动岛增强说明（2026-12-23）。

## 构建与验证
- rootfs 同步 shell 与版本文件并生成 gzip；清理 `/tmp` `/var/tmp` 后重建 squashfs：2,486,865,920 bytes；ISO：2,675,591,168 bytes（约 2.5 GiB）。
- QEMU 真机（1920×1080）验证：收起态居中、hub 展开与 7 秒自动收起、媒体播放与进度拖动、系统通知、AI 加载进度条与思考态双眼，关闭媒体窗口后灵动岛正确收起；串口日志无内核 Oops。
- ISO SHA256：`fc1a60599c4320fba82912473c0e0d0885d519814e0a0911e52286dc9b580f3b`
- 源码 / 文档 / 截图见发布包与 `ploxOS-backup/v4.43/`。