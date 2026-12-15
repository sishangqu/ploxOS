# ploxOS v4.12 更新说明

版本：ploxOS v4.12 · Aurora AI  
日期：2026-12-13

## 本轮重点：本地 AI 提速

- 模型由 Q4_K_M 改为 **Q4_0**：体积从约 469MB 降到约 409MB，生成速度明显提高。
- 新增 **AVX2 专用运行时**，同时保留 **SSE2 通用运行时**；启动时读取 `/proc/cpuinfo` 自动选择，老 CPU 不会崩溃。
- 线程数改为按逻辑核心数的一半计算，最多 4 个；避免在小机器上线程过多反而变慢。
- 批大小从 256 提高到 512，提升长提示词处理速度。
- 保持 llama.cpp + llama-server 的本机离线架构，不引入 Python/PyTorch 依赖。

## 实测数据（2 vCPU 测试机）

| 方案 | 生成速度 |
|---|---:|
| v4.11 通用运行时 + Q4_K_M，2 线程 | 约 7.7 token/s |
| v4.12 AVX2 + Q4_0，1 线程 | 约 15.0 token/s |
| v4.12 AVX2 + Q4_0，2 线程 | 约 12.3 token/s |

- 预热后普通问答实测 0.88–1.28 秒返回。
- 首次提问包含模型加载，实测约 9 秒；之后模型常驻。
- 实际机器为 4 核 8 线程时自动使用 4 线程。

## 兼容性

- 有 AVX2 的 CPU：使用 `runtime/avx2`。
- 无 AVX2 的 CPU：自动退回 `runtime/base`（SSE2）。
- 模型文件：`qwen2.5-0.5b-instruct-q4_0.gguf`，约 409MB，Apache-2.0。

## 说明

Q4_0 的速度优先于 Q4_K_M，0.5B 模型本身仍只适合轻量问答、系统说明和简单终端命令；复杂推理能力有限。

## 兼容性修正（发布前）

- 初版 SSE2 回退运行时仍启用了 BMI2/CPU REPACK，在 QEMU 默认 `qemu64` 这类不支持 BMI2 的 CPU 上会在模型加载阶段触发 `Illegal instruction`。
- 已用 `GGML_BMI2=OFF`、`GGML_CPU_REPACK=OFF` 重新编译 `runtime/base`，并在 `qemu-x86_64 -cpu qemu64` 下确认模型可以加载、服务可以启动。
