# ploxOS PloxIR 自然语言 → 工程语言闭环测试报告

测试日期：2026-12-27  
测试环境：云主机直连（非 QEMU），Xvfb `:99` 1920×1080 + Chromium 有头窗口，ploxOS `server.py` 8774，llama.cpp b13721 8797  
测试结论：**可以。已经为 AI 操作层实现 PloxIR v1 工程语言编译闭环。同一条复合自然语言，旧版直接 ReAct 工具调用 0.5B / 2B 都是 0/3；接入 PloxIR 后 0.5B 10.01 秒完成 3/3（模型 IR + 规则校对），2B 14.01 秒完成 3/3（模型原生完整 IR，无需规则补充）。**

## 1. 做了什么：给模型加一层“工程语言”

原来的链路是：

> 自然语言 → 模型逐步猜工具与参数 → 直接执行

模型每一步都要同时负责理解意图、记住任务、选择工具名、拼参数，0.5B / 2B 很容易在长复合任务里跳步或重复。

现在的链路是：

> 自然语言 → **PloxIR**（`plox.ir.v1` 受限工程语言）→ 校验 / 校对 → 确定性展开为应用语义动作 → 执行 → 汇总

PloxIR 示例（2B 实际输出）：

```json
{
  "ir": "plox.ir.v1",
  "tasks": [
    {"title": "整理桌面文件", "op": "files.organize_desktop",
     "args": {"root": "/home/user/Desktop", "report_path": "/home/user/Desktop/整理结果.txt", "cleanup_temp": true}},
    {"title": "找代码背景图", "op": "wallpaper.create_set",
     "args": {"dir": "/home/user/Desktop/壁纸", "count": 3, "query": "柔和代码背景"}},
    {"title": "清理浏览器标签页", "op": "browser.tidy_tabs",
     "args": {"duplicates": true, "unused_days": 7, "links_out": "/home/user/Desktop/浏览器链接清单.txt"}}
  ]
}
```

模型只需要负责“把自然语言翻译成这份结构化意图”；至于打开哪个应用、调用哪个内部接口、传什么安全路径，全部由确定性编译器完成。

### PloxIR v1 支持的 op

| op | 含义 | 展开动作 |
|---|---|---|
| `files.organize_desktop` | 桌面分类整理 + 清理临时文件 + 写整理报告 | `open_app files` → `files.organize` |
| `wallpaper.create_set` | 生成柔和代码主题壁纸并生成预览 | `open_app image` → `image.create_wallpapers` → `image.open_path` |
| `browser.tidy_tabs` | 清理重复/长期未用标签页并导出有用链接 | `open_app browser` → `browser.close_tabs` → `browser.save_links` |
| `app.call` | 调用任意已登记的内置应用语义动作 | `open_app` → `app_action` |
| `notify` | 发送系统通知 | 通知动作 |

### 核心机制

1. **受限 Schema**：`{"ir":"plox.ir.v1","tasks":[{"title","op","args"}]}`，op 必须在白名单内，参数按 op 校验与归一化。
2. **容错解析**：`parse_ir_text` 容忍模型输出前后解释、```json 代码块、缺少右花括号等常见格式问题。
3. **规则编译器兜底**：`nl_to_ir_rules` 用确定性规则从自然语言提取意图与参数（路径、数量、未用天数等），模型 IR 无效时直接接管。
4. **语义校对**：`reconcile_ir` 用规则 IR 校对模型 IR，去掉重复/无效 op（例如把“预览整理结果”误识别成第二次整理），补齐模型遗漏的意图并记录 `IR 来源=model+rules`。
5. **确定性执行**：`compile_task_actions` 把每条 IR 固定展开为 `open_app` + `app_action` 序列，执行阶段不再让模型猜 UI 操作。
6. **真实接口**：本轮补齐了桌面整理、壁纸生成预览、AI 浏览器标签页管理所需的原生后端与前端适配器，不是模拟数据。

## 2. 本轮代码改动

| 文件 | 改动 |
|---|---|
| `plox_ir.py`（新增） | PloxIR v1 定义、校验、容错解析、规则编译器、动作展开、语义校对 |
| `plox_agent.py` | 新增 `--ir-mode {off,auto,model,rules}`（默认 off，可用 `PLOXOS_AGENT_IR_MODE`）；新增 `ask_ir` / `build_ir` / `run_ir_mode`，模型原始 IR 追加记录到 `/tmp/plox_agent_ir_raw.txt` |
| `server.py` | 新增 `fs_organize_desktop()` + `/api/fs/organize`、`wallpaper_generate_set()` + `/api/wallpaper/set`；`AI_DESK_APPS` 增加 `files.organize`、`image.create_wallpapers`、`browser.list_tabs/close_tabs/save_links` |
| `shell/ai_adapters.js` | 新增 `filesAdapter.organize`、`imageAdapter.create_wallpapers`、`browserAdapter.list_tabs/close_tabs/save_links`；结果把 `detail` 提到最前，避免 600 字截断丢失摘要 |
| `shell/app.js` | AI 轻量浏览器标签页持久化（localStorage `plox.ai.browser.tabs`）与清理；暴露 `window.__ploxAIBrowserTabs`、`window.__ploxAIBrowserTidy` |
| `plox_rag.py` + `ai/rag/tools_index.json` | 新增 `system.ir_language` / `system.organize` / `system.wallpaper` / `system.browser_tabs` RAG 文档并重建索引（25 apps / 282 docs） |
| `ir_test.py`（hosttest） | 新增 PloxIR 闭环测试脚本（桌面夹具、壁纸验收、标签页验收、桌面自动恢复） |

## 3. 测试方法

使用与上一轮完全相同的复合自然语言，原样作为单条 `--goal` 发送：

> 帮我整理一下桌面上比较乱的文件，按文件大概用途分好类，不重要的临时文件可以清理掉，最后给我一份整理结果。找几个适合写代码的背景图，挑观感舒服柔和的，保存到专门的文件夹里，顺便帮我预览看看效果。检查一下浏览器里堆积的标签页，把重复、很久没用的关掉，有用的链接汇总成一个清单存起来。

| 参数 | 值 |
|---|---|
| 模式 | `--ir-mode auto`（先模型输出 IR，规则校验/校对/兜底） |
| tool_format | json |
| context | 8192 |
| max_tokens | 512（IR 调用上限 448） |
| max_steps | 12 |
| rag | 开启，rag_budget=1400 |
| Agent 时限 | 420s |
| 每个模型运行前 | 独立启动 llama-server，恢复同一份桌面夹具，独立跑一次任务 |

桌面夹具在原有桌面基础上注入 13 个样本（文档/代码/图片/临时文件），并准备 7 条 AI 浏览器标签页（含重复 URL 2 组、超过 7 天未用 2 条、有用近期 3 条）。

## 4. 测试结果对比

| 指标 | 0.5B（ploxOS 对话微调版 Q4_K_M） | 2B（Qwen3.5-2B Q4_K_M） |
|---|---|---|
| 旧版直接 ReAct（上一轮） | 0/3，38.03s，3 次非 JSON 失败 | 0/3，297.33s，重复空参数 `files.navigate` 卡住 |
| **PloxIR v1 模式** | **3/3 完成，10.01s** | **3/3 完成，14.01s** |
| IR 来源 | `model+rules`（模型 IR + 规则校对） | `model`（模型原生完整 IR） |
| 模型原始 IR 是否有效 | 合法 JSON，但有语义问题 | 合法且完整 |
| 模型原始 IR 问题 | 漏掉 `browser.tidy_tabs`；“预览整理结果”误输出为第二次 `files.organize_desktop` | 无 |
| 规则校对动作 | 去掉重复 organize，补齐 `browser.tidy_tabs` | 不需要校对 |
| 常驻内存 RSS | 540,492 KB（约 528 MB） | 2,005,704 KB（约 1.91 GB） |
| 执行步骤 | 8 步（open_app / app_action） | 8 步（open_app / app_action） |
| 桌面整理验收 | 通过：归档 19 个文件，清理 5 个临时文件，生成 `整理结果.txt` | 通过：归档 19 个文件，清理 5 个临时文件，生成 `整理结果.txt` |
| 壁纸验收 | 通过：生成 3 张壁纸 + `preview.png`，图片查看器加载预览 | 通过：生成 3 张壁纸 + `preview.png`，图片查看器加载预览 |
| 浏览器验收 | 通过：7 个标签页清理为 3 个（关闭重复 2、过期未用 2），链接清单保存成功 | 通过：7 个标签页清理为 3 个（关闭重复 2、过期未用 2），链接清单保存成功 |

### 模型原始 IR 输出对照

0.5B 原始输出（合法但漏任务、重复整理）：

```json
{"ir":"plox.ir.v1","tasks":[
  {"title":"整理桌面/分类/清理临时文件","op":"files.organize_desktop","args":{"root":"/home/user/Desktop","report_path":"/home/user/Desktop/整理结果.txt","cleanup_temp":true}},
  {"title":"找代码背景图","op":"wallpaper.create_set","args":{"dir":"/home/user/Desktop/壁纸","count":3,"query":"柔和代码背景"}},
  {"title":"预览桌面/整理结果","op":"files.organize_desktop","args":{"root":"/home/user/Desktop","report_path":"/home/user/Desktop/整理结果.txt"}}
]}
```

2B 原始输出（一次到位）：

```json
{"ir":"plox.ir.v1","tasks":[
  {"title":"整理桌面文件","op":"files.organize_desktop","args":{"root":"/home/user/Desktop","report_path":"/home/user/Desktop/整理结果.txt","cleanup_temp":true}},
  {"title":"找代码背景图","op":"wallpaper.create_set","args":{"dir":"/home/user/Desktop/壁纸","count":3,"query":"柔和代码背景"}},
  {"title":"清理浏览器标签页","op":"browser.tidy_tabs","args":{"duplicates":true,"unused_days":7,"links_out":"/home/user/Desktop/浏览器链接清单.txt"}}
]}
```

### 实际落盘结果（两个模型一致）

- 临时文件清理 5 个：`cache_dump.log`、`download.part`、`~$会议纪要_1128.docx`、`新建文本文档 (2).txt`、`未命名-1.tmp`
- 分类归档 19 个：代码 3、图片 2、文档 14；已有子目录 `文档/`、`screenshot/` 保持不动
- 壁纸目录：`/home/user/Desktop/壁纸`，含 `coding_wallpaper_01.png`、`coding_wallpaper_02.png`、`coding_wallpaper_03.png`、`preview.png`（118,811 字节）
- 链接清单：`/home/user/Desktop/浏览器链接清单.txt`，保留 3 条有用链接（B 站教程、MDN 渐变、ploxOS 主页）
- 测试结束后桌面已从夹具快照恢复，`diff -qr` 校验与测试前一致

## 5. 结论与边界

1. **工程语言路线成立**：把“理解”和“执行”拆开后，同一条复合任务从 0/3 提升到 2/2 模型均 3/3 完成，且不再依赖模型逐步猜点击。
2. **0.5B 可用但需要规则校对**：它已经能输出合法 PloxIR 并正确识别前两项任务，但会漏掉第三项、把“预览”误解为重复整理；`model+rules` 后稳定完成。对 0.5B 来说，PloxIR 是“受限模板输出 + 规则校对”，不是完全独立推理。
3. **2B 原生 IR 完整**：14.01 秒，无需规则补充，但内存约 1.9GB，是 0.5B 的 3.8 倍。
4. **当前 op 覆盖 3 个高频复合场景 + 通用 app.call**，后续可以把整理/壁纸/标签页扩展成更多 op（如文档生成、设置批处理、截图整理），并给 0.5B 做 IR 轨迹 SFT，让它逐步摆脱规则兜底。
5. 本轮是宿主直连闭环验证，未重建 2GB 级 ISO；源码已改动，构建完整镜像时可带上。

## 6. 复现命令

```bash
cd /home/user/Doubao/chats/38457393446376706/ploxOS-hosttest
python3 ir_test.py --models 0.5b,2b > ir-test-run.log 2>&1

# 规则 IR 直出 / 校验
cd /home/user/Doubao/chats/38457393446376706/ploxOS/desktop-v2
python3 plox_ir.py "帮我整理一下桌面，并生成3张代码壁纸"
python3 plox_ir.py --check '<PloxIR JSON>'

# 重建 RAG 索引
python3 plox_rag.py build
```

产物位置：`ploxOS-hosttest/ir-test/ir-test-results.json`，日志 `ploxOS-hosttest/ir-test/logs/`，截图 `ploxOS-hosttest/ir-test/shots/`。