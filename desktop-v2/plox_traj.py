#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ploxOS 真实轨迹数据闭环与拒绝采样工具（v4.57）

- TrajectoryStore：把真实宿主/ploxOS 中成功任务的逐步状态→动作写入 JSONL；
- TrajectoryStore.export_sft()：过滤成功轨迹并导出与训练脚本一致的 SFT JSONL；
- record_rejection()：保存拒绝采样的多候选与得分，供后续偏好/筛选训练；
- 无第三方依赖，路径可通过环境变量 PLOXOS_TRAJ_STORE 指定。
"""
from __future__ import annotations

import copy
import json
import os
import time

DEFAULT_STORE = os.path.expanduser("~/.local/share/ploxos/ai/trajectories.jsonl")
DEFAULT_REJECTION_STORE = os.path.expanduser("~/.local/share/ploxos/ai/rejection_samples.jsonl")


def _ensure_dir(path):
    d = os.path.dirname(os.path.abspath(path))
    if d:
        os.makedirs(d, exist_ok=True)


def _append_jsonl(path, obj):
    _ensure_dir(path)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def trajectory_summary(record, max_steps=8):
    """把轨迹压缩成给 RAG 检索/提示用的短文本。"""
    goal = str(record.get("goal") or "")
    steps = []
    for s in (record.get("steps") or [])[-max_steps:]:
        if not isinstance(s, dict) or not s.get("ok", True):
            continue
        act = s.get("action") or {}
        if not act and s.get("name"):
            act = {"tool": s.get("name"), "args": s.get("args") or {}}
        steps.append(json.dumps(act, ensure_ascii=False, separators=(",", ":")))
    return {"goal": goal, "actions": steps, "summary": str(record.get("summary") or "")[:160]}


class TrajectoryStore:
    def __init__(self, path=None):
        self.path = path or os.environ.get("PLOXOS_TRAJ_STORE", "").strip() or DEFAULT_STORE

    def append(self, record):
        rec = dict(record or {})
        rec.setdefault("ts", time.time())
        rec.setdefault("source", "runtime")
        if not rec.get("goal") or not isinstance(rec.get("steps"), list):
            return False
        _append_jsonl(self.path, rec)
        return True

    def load(self, limit=500, only_success=True):
        out = []
        if not os.path.isfile(self.path):
            return out
        try:
            with open(self.path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except Exception:
                        continue
                    if only_success and not rec.get("success"):
                        continue
                    out.append(rec)
        except Exception:
            return []
        return out[-limit:] if limit else out

    def export_sft(self, out_path, system_prompt, limit=500):
        """导出真实成功轨迹为 SFT JSONL（与 train_lora.py 的 messages 格式一致）。"""
        recs = self.load(limit=limit, only_success=True)
        n = 0
        _ensure_dir(out_path)
        with open(out_path, "w", encoding="utf-8") as fo:
            for rec in recs:
                goal = str(rec.get("goal") or "")
                progress = []
                for i, s in enumerate(rec.get("steps") or [], 1):
                    if not isinstance(s, dict):
                        continue
                    state = s.get("state")
                    act = s.get("action") or {}
                    if not isinstance(act, dict) and s.get("name"):
                        act = {"tool": s.get("name"), "args": s.get("args") or {}}
                    if not isinstance(act, dict) or not act.get("tool") or not isinstance(state, dict):
                        continue
                    # 只为成功且非重复的动作产出监督样本
                    if s.get("ok") is False or s.get("duplicate"):
                        progress.append("#%d %s %s → 失败" % (i, act.get("tool"), json.dumps(act.get("args") or {}, ensure_ascii=False)[:90]))
                        continue
                    body = "\n".join(str(x)[:90] for x in progress[-6:]) or "（尚无动作；多任务请先 update_plan 列出全部子任务，再逐项执行）"
                    msgs = [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": "目标：" + goal + "\n历史动作摘要（已完成步骤，请继续）：\n" + body},
                        {"role": "user", "content": "当前 AI 工作台状态：" + json.dumps(state, ensure_ascii=False, separators=(",", ":"))},
                        {"role": "assistant", "content": json.dumps(act, ensure_ascii=False, separators=(",", ":"))},
                    ]
                    fo.write(json.dumps({"id": "%s-step%02d" % (rec.get("id") or ("rt-%d" % n), i),
                                         "tag": "replay_traj", "messages": msgs}, ensure_ascii=False) + "\n")
                    n += 1
                    progress.append("#%d %s %s → ok：%s" % (i, act.get("tool"),
                                                           json.dumps(act.get("args") or {}, ensure_ascii=False)[:90],
                                                           str(s.get("detail") or "")[:80]))
        return n


def record_rejection(path, record):
    """记录拒绝采样候选（goal/state/候选列表/选中项），默认不启用。"""
    if not path:
        return False
    rec = copy.deepcopy(record or {})
    rec.setdefault("ts", time.time())
    _append_jsonl(path, rec)
    return True