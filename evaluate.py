"""قياس دقة النظام (الجزء الأهم في العرض).

جهّز مجلد اختبار منفصل عن صور التسجيل:
  test_images/
    1001/  img1.jpg  img2_dark.jpg  img3_glasses.jpg  img4_far.jpg ...
    1002/  ...
    unknown/  صور لناس مش مسجلين (لقياس false accept)

اكتب في اسم الملف كلمة الحالة (dark / glasses / far ...) عشان يتحسب تأثيرها.
  python evaluate.py --folder test_images --threshold 0.45
"""
import argparse
import csv
import os

import cv2
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import db  # noqa: E402
from config import THRESHOLD  # noqa: E402
from face_engine import FaceEngine, Matcher, largest_face  # noqa: E402

IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp")


def collect(engine, matcher, folder):
    rows = []
    for label in sorted(os.listdir(folder)):
        d = os.path.join(folder, label)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if not fn.lower().endswith(IMG_EXT):
                continue
            img = cv2.imread(os.path.join(d, fn))
            faces = engine.analyze(img) if img is not None else []
            if not faces:
                rows.append(dict(label=label, file=fn, pred=None, score=-1.0, detected=False))
                continue
            code, _, score = matcher.match(largest_face(faces).embedding)
            rows.append(dict(label=label, file=fn, pred=code, score=score, detected=True))
    return rows


def metrics(rows, t):
    tp = fr = mis = fa = tn = 0
    for r in rows:
        accepted = r["detected"] and r["score"] >= t
        if r["label"] != "unknown":
            if accepted and r["pred"] == r["label"]:
                tp += 1
            elif accepted:
                mis += 1     # اتعرف على شخص غلط
            else:
                fr += 1      # false reject
        else:
            fa += (1 if accepted else 0)   # false accept
            tn += (0 if accepted else 1)
    n_known = tp + fr + mis
    n_unknown = fa + tn
    n = n_known + n_unknown
    return dict(threshold=round(t, 2), accuracy=(tp + tn) / max(n, 1),
                FAR=fa / max(n_unknown, 1), FRR=fr / max(n_known, 1),
                misid=mis / max(n_known, 1), TP=tp, FR=fr, MIS=mis, FA=fa, TN=tn)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default="test_images")
    ap.add_argument("--threshold", type=float, default=THRESHOLD)
    ap.add_argument("--tags", default="dark,glasses,far,near,bright")
    args = ap.parse_args()

    db.init_db()
    codes, names, matrix = db.load_gallery()
    matcher = Matcher(codes, names, matrix)
    rows = collect(FaceEngine(), matcher, args.folder)
    print(f"عدد صور الاختبار: {len(rows)} | بدون وش مكتشف: {sum(not r['detected'] for r in rows)}")

    # 1) sweep على الـ threshold
    sweep = [metrics(rows, t) for t in np.arange(0.20, 0.81, 0.05)]
    print(f"\n{'thr':>5} {'acc':>7} {'FAR':>7} {'FRR':>7} {'misid':>7}")
    for m in sweep:
        print(f"{m['threshold']:>5} {m['accuracy']:>7.1%} {m['FAR']:>7.1%} {m['FRR']:>7.1%} {m['misid']:>7.1%}")
    with open("threshold_report.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sweep[0].keys()))
        w.writeheader()
        w.writerows(sweep)

    ts = [m["threshold"] for m in sweep]
    plt.figure(figsize=(7, 4))
    plt.plot(ts, [m["accuracy"] for m in sweep], label="Accuracy")
    plt.plot(ts, [m["FAR"] for m in sweep], label="False Accept Rate")
    plt.plot(ts, [m["FRR"] for m in sweep], label="False Reject Rate")
    plt.axvline(args.threshold, color="gray", linestyle="--")
    plt.xlabel("Threshold")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig("threshold_plot.png", dpi=150)

    # 2) confusion matrix عند الـ threshold المختار
    labels = list(codes) + ["unknown"]
    idx = {l: i for i, l in enumerate(labels)}
    cm = np.zeros((len(labels), len(labels)), dtype=int)
    for r in rows:
        if r["label"] not in idx:
            continue
        pred = r["pred"] if (r["detected"] and r["score"] >= args.threshold) else "unknown"
        cm[idx[r["label"]], idx[pred]] += 1
    with open("confusion_matrix.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["true\\pred"] + labels)
        for l in labels:
            w.writerow([l] + cm[idx[l]].tolist())

    # 3) تأثير الإضاءة/النظارة/البعد
    print(f"\nنسبة التعرف الصحيح عند threshold={args.threshold} حسب الحالة:")
    for tag in [t.strip() for t in args.tags.split(",") if t.strip()]:
        sub = [r for r in rows if r["label"] != "unknown" and tag in r["file"].lower()]
        if sub:
            ok = sum(1 for r in sub if r["detected"] and r["score"] >= args.threshold and r["pred"] == r["label"])
            print(f"  {tag:<8} {ok}/{len(sub)} = {ok / len(sub):.0%}")

    print("\nتم حفظ: threshold_report.csv, threshold_plot.png, confusion_matrix.csv")


if __name__ == "__main__":
    main()
