# ploxOS v4.27 (Nexus) 发布说明

发布日期：2026-12-18

## 亮点
- 窗口分屏布局锁、拖拽磁吸分屏预览、置顶/置底、最小化不参与自动铺屏。
- Wine 组件面板、前缀隔离备份重置、PE 32/64 位检测。
- 保密箱审计日志、空闲强锁、流式加密进度；互传网卡端口设置、断点续传、文件夹打包。
- 插电/电池电源策略、独立锁屏壁纸、动画细分开关、高刷同步、任务栏缩略预览。
- 蓝牙完整面板、CUPS 打印机（HP M132a）、手绘板、全局媒体控制、视频字幕/倍速/画中画。
- 系统监视器/日志/开发者面板、配置导入导出、自身更新检测、可选 Wayland 会话与共享内存快路径。

## 已知限制
- 精简 Live 镜像默认未预装 `bluez`、`cups`、`hplip`、`xsetwacom`、`weston` / `labwc`；相关面板会明确提示缺失并给出安装入口，网络隔离能力随内核环境而定。
- Wayland 会话为可选实验能力，默认仍使用 X11 + Openbox。

## 下载
- GitHub Release：https://github.com/sishangqu/ploxOS/releases/tag/v4.27
- 镜像压缩包：`ploxOS-v4.27-amd64.zip`
- 解压后得到 `ploxOS-v4.27-amd64.iso`

## 校验值
- ISO：`ploxOS-v4.27-amd64.iso`，2,061,348,864 字节，SHA256 `8319b412a2db9e6fb056e5b725a984c91fb43ee06ce905da0bc8e2c027b09a52`
- ZIP：`ploxOS-v4.27-amd64.zip`，2,061,349,058 字节，SHA256 `cd3a72ac4983cd896ff741c7f243d4585ea0eff650ea954f6ac78223733957bc`
