#!/usr/bin/python3
"""ploxOS 轻量人脸特征工具。

不依赖深度学习模型：Haar 人脸检测 + LBP 网格直方图 + 余弦相似度。
定位是「本机便捷登录」，不是高安全等级的生物识别；指纹与密码仍是主认证方式。
用法：
  ploxos-face.py enroll model.json shot1.jpg shot2.jpg shot3.jpg
  ploxos-face.py verify model.json shot.jpg
输出最后一行固定为 JSON。
"""
import json
import os
import sys

try:
    import cv2
    import numpy as np
except Exception as e:  # pragma: no cover
    print(json.dumps({"ok": False, "error": "OpenCV 不可用：" + str(e)}, ensure_ascii=False))
    sys.exit(0)


def face_box(path):
    img = cv2.imread(path)
    if img is None:
        return None
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    base = getattr(getattr(cv2, "data", None), "haarcascades", None)
    if not base or not os.path.exists(os.path.join(base, "haarcascade_frontalface_default.xml")):
        base = "/usr/share/opencv4/haarcascades"
    cascade = cv2.CascadeClassifier(os.path.join(base, "haarcascade_frontalface_default.xml"))
    faces = cascade.detectMultiScale(gray, scaleFactor=1.12, minNeighbors=5,
                                     minSize=(80, 80))
    if len(faces) == 0:
        return None
    x, y, w, h = max(faces, key=lambda r: r[2] * r[3])
    mx, my = int(w * 0.16), int(h * 0.18)
    x0, y0 = max(0, x - mx), max(0, y - my)
    x1, y1 = min(gray.shape[1], x + w + mx), min(gray.shape[0], y + h + my)
    crop = cv2.resize(gray[y0:y1, x0:x1], (128, 128), interpolation=cv2.INTER_AREA)
    return cv2.equalizeHist(crop)


def descriptor(path):
    gray = face_box(path)
    if gray is None:
        return None
    center = gray[1:-1, 1:-1].astype(np.int16)
    code = np.zeros(center.shape, dtype=np.uint8)
    offsets = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]
    h, w = gray.shape
    for i, (dy, dx) in enumerate(offsets):
        nb = gray[1 + dy:h - 1 + dy, 1 + dx:w - 1 + dx]
        code |= ((nb >= center).astype(np.uint8) << i)
    parts = []
    cell = code.shape[0] // 8
    for gy in range(8):
        for gx in range(8):
            block = code[gy * cell:(gy + 1) * cell, gx * cell:(gx + 1) * cell]
            hist = np.bincount(block.ravel(), minlength=256).astype(np.float32)
            hist /= (hist.sum() + 1e-6)
            parts.append(hist)
    vec = np.concatenate(parts)
    vec /= (np.linalg.norm(vec) + 1e-6)
    return vec


def main():
    if len(sys.argv) < 4:
        print(json.dumps({"ok": False, "error": "参数不足"}, ensure_ascii=False))
        return
    action, model = sys.argv[1], sys.argv[2]
    shots = sys.argv[3:]
    if action == "enroll":
        vecs, bad = [], 0
        for p in shots:
            v = descriptor(p)
            if v is None:
                bad += 1
                continue
            vecs.append([round(float(x), 5) for x in v])
        if len(vecs) < 2:
            print(json.dumps({"ok": False, "error": "有效人脸不足 2 张（失败 %d 张），请正对摄像头重试" % bad},
                             ensure_ascii=False))
            return
        os.makedirs(os.path.dirname(model), mode=0o700, exist_ok=True)
        with open(model, "w", encoding="utf-8") as f:
            json.dump({"version": 1, "vectors": vecs}, f)
        os.chmod(model, 0o600)
        print(json.dumps({"ok": True, "samples": len(vecs), "failed": bad}, ensure_ascii=False))
        return
    if action == "verify":
        try:
            with open(model, encoding="utf-8") as f:
                saved = json.load(f).get("vectors") or []
        except Exception:
            print(json.dumps({"ok": False, "error": "人脸模型损坏"}, ensure_ascii=False))
            return
        v = descriptor(shots[0]) if shots else None
        if v is None:
            print(json.dumps({"ok": False, "error": "未检测到人脸，请正对摄像头"}, ensure_ascii=False))
            return
        best = 0.0
        for raw in saved:
            b = np.asarray(raw, dtype=np.float32)
            score = float(np.dot(v, b) / (np.linalg.norm(v) * np.linalg.norm(b) + 1e-6))
            best = max(best, score)
        ok = best >= 0.72
        print(json.dumps({"ok": ok, "score": round(best, 4),
                          "error": "" if ok else "人脸相似度不足（%.0f%%），请调整光线后重试" % (best * 100)},
                         ensure_ascii=False))
        return
    print(json.dumps({"ok": False, "error": "未知操作"}, ensure_ascii=False))


if __name__ == "__main__":
    main()