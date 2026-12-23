# ploxOS v4.43 (Vega) 测试报告

日期：2026-12-23

## 本次优化：顶部灵动岛（Dynamic Island）全面升级
1. **重做灵动岛动画与形态切换**
   - 统一弹性缓动曲线（`--isl-ease`），宽度 / 高度 / 圆角 / 背景 / 阴影 / 透明度约 0.46s 过渡，切换模式时叠加 `island-pop` 弹性缩放与文本 `swap-in` 入场，避免忽快忽慢。
   - 定义完整状态优先级：AI 加载 > 系统通知 > AI 思考 > 媒体控制 > AI 就绪 > 快捷面板 > 当前应用 > 收起态。
   - 收起态保持 68×26 居中胶囊，移除灵动岛内全部原生 `title`（改用 `aria-label`），避免 WebKitGTK 在 QEMU 中弹出黑色原生 tooltip；收起态隐藏均衡器柱子并修正圆点略偏左的问题。
   - 支持 `data-motion="lite"` 与 `data-anim-island="0"` 统一禁/降级动画，视频全屏时灵动岛自动隐藏。
2. **快捷控制面板（hub）**
   - 点击灵动岛展开约 432×120 深色圆角面板：左侧大号时间、日期与电量，右侧 AI 助手 / 音乐 / 控制中心 / 锁屏 四个快捷按钮。
   - 鼠标移入或移动时重置 7 秒自动收起计时，移出后 1 秒自动收起；点击面板、执行快捷动作或超时后自动收回。
   - 面板滚动事件阻止穿透；重新绑定事件时保留全部交互（克隆后 `hydrate` + 重新绑定）。
3. **系统通知提示**
   - 所有 `toast()` 通知同步进入灵动岛：显示图标徽标（✓ / ! / i）、标题“系统通知”与消息正文，按 ok / warn / info 使用不同渐变徽标颜色，自动过期后回到上一状态；点击通知可立即关闭。
4. **统一音乐 / 视频媒体控制**
   - 灵动岛媒体态显示曲名、播放状态、4 根跳动均衡器柱、上一首 / 播放暂停 / 下一首按钮，以及可拖动的底部进度条（热区加大，`setPointerCapture` 捕获拖动，松手才提交跳转，避免进度回弹）。
   - 通过 iframe `postMessage` 统一控制音乐和视频窗口：`toggle` / `prev` / `next` / `media-seek`（按比例设置 `audio.currentTime` 或 `video.currentTime`）。
   - 上一首 / 下一首图标由缺字的 Unicode 字符改为内联 SVG 路径，音乐应用与灵动岛同步修复“方框缺字”问题。
   - 修复关闭音乐/视频窗口后灵动岛媒体状态残留：`embed-state` 消息现在会校验 `event.source` 对应窗口仍存在，丢弃已关闭 iframe 的延迟状态消息。
5. **AI 动效**
   - 模型加载时显示“AI 助手 / 阶段 · 百分比”与带流光扫过动画的渐变进度条；模型 100% 就绪后自动退出加载条，不再显示进度条。
   - 就绪后灵动岛显示一对小眼睛：空闲时缓慢眨眼，思考时左右张望，配合 orb 动效；AI 窗口打开/使用时切换为小眼睛态。
6. **版本号**：源码、rootfs（`/etc/issue` 等）、ISO 引导配置与 `update.json` 更新说明统一为 v4.43 (Vega)。

## 真机验证（QEMU，非无头渲染）
- 启动参数：`qemu-system-x86_64 -machine q35 -accel tcg,thread=multi -cpu max,-smap,-smep -m 3072 -smp 2 -cdrom NovaOS/v2/ploxOS-v4.43-amd64.iso -boot d -vga none -device virtio-vga,xres=1920,yres=1080 -device qemu-xhci -device usb-tablet -vnc 127.0.0.1:4 -nic user,model=e1000`（第二轮 AI 完整加载测试使用 `-m 2048`，避免 3.9G 宿主机内存上限导致 QEMU 被系统回收）。
- 桌面（`01-desktop-v4.43.png`）：1920×1080 正常进入桌面，灵动岛收起为顶部居中黑胶囊，无原生 tooltip。
- 展开 hub（`02-hub-v4.43.png`）：深色圆角面板显示 ploxOS / 快捷控制·点击收起、大号时间 14:44、日期“12月23日 周三 · 100%”与 AI 助手/音乐/控制中心/锁屏四按钮；静置 8 秒后自动收起回胶囊（第二轮截图确认）。
- 媒体岛（`03-media-music-v4.43.png`）：打开音乐窗口并播放示例曲目，灵动岛显示曲名“为你揭晓.mp3 / 正在播放”、均衡器动效、完整 SVG 上一首/暂停/下一首按钮与进度条；音乐窗口内按钮同步变为暂停态。
- 拖动进度（`04-media-seek-v4.43.png`）：在灵动岛底部进度条从约 50% 拖到约 55%，松手后音乐窗口进度条同步跳转到相同位置，无回弹；后续还验证了拖到 75% 的同步效果。
- 系统通知（`05-notice-v4.43.png`）：点击窗口管理“自动铺屏”触发“当前没有可见窗口（最小化的窗口不会参与铺屏）”，灵动岛立即显示系统通知与 i 徽标，同时底部 toast 正常显示。
- AI 加载（`06-ai-loading-v4.43.png`）：点击 AI 建议问题后，灵动岛显示“AI 助手 / 首次本地模型 · 8%”与流光进度条；另一次截图为“加载模型权重 · 58%”。
- AI 思考（`07-ai-thinking-v4.43.png`）：模型加载完成后灵动岛自动退出进度条，切换为“AI 助手 / 思考中…”与双眼张望动效。
- 关闭音乐窗口后约 2.5 秒截图确认：灵动岛回落为收起胶囊，媒体状态不再残留；QEMU 串口日志无内核 Oops / panic，测试结束通过 monitor `quit` 正常退出。

## 代码级验证
- `node --check shell/app.js shell/wm.js` 通过。
- Playwright + Chromium 本地静态页 + mock API 测试：hub 展开/点击、通知自动过期、媒体状态模拟与进度拖动、AI 思考双眼、快捷按钮打开控制中心均通过，页面无脚本错误（仅 mock 空数据引发 iframe 文件列表的无关报错）。
- 构建前确认 rootfs 内 `/mnt/iso`、`/mnt/out` 无残留 bind mount，避免 mksquashfs 递归计入构建目录；shell 资源同步为 `.gz`。

## 构建产物
- squashfs：2,486,865,920 bytes（mksquashfs zstd level 12，1M block，58,139 个文件），已清理 rootfs `/tmp` `/var/tmp` 与缓存。
- ISO：`ploxOS-v4.43-amd64.iso`，2,675,591,168 bytes（约 2.5 GiB）；保留 El Torito BIOS isolinux + UEFI GRUB 双引导。
- 说明：最终一次重建仅更新 `update.json` 的版本说明（日期 2026-12-23 与 v4.43 更新文案），运行时功能代码与已通过 QEMU 验证的版本完全一致。

## 校验
- ISO SHA256：`fc1a60599c4320fba82912473c0e0d0885d519814e0a0911e52286dc9b580f3b`
- squashfs SHA256：`5467d797fd8726d8deddd16c4d9eded66dcbc46080686e93656d4ffe17c1ce6f`

## 截图
- `01-desktop-v4.43.png`：v4.43 桌面与收起态灵动岛
- `02-hub-v4.43.png`：灵动岛快捷控制面板展开
- `03-media-music-v4.43.png`：灵动岛统一媒体控制（音乐播放中）
- `04-media-seek-v4.43.png`：拖动灵动岛进度条跳转播放进度
- `05-notice-v4.43.png`：灵动岛系统通知提示
- `06-ai-loading-v4.43.png`：AI 模型加载进度条
- `07-ai-thinking-v4.43.png`：AI 就绪思考态双眼动效
- `boot-serial-v4.43.log`：QEMU 启动串口日志