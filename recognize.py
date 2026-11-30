"""التعرف على الوشوش بالكاميرا وتسجيل الحضور تلقائياً.

  python recognize.py --session "Math - Week 1"
اضغط Q للخروج، وهيتصدّر ملف CSV للمحاضرة.
"""
import argparse
import csv
import sys
from collections import defaultdict

import cv2

import db
from config import (CAMERA_INDEX, CONFIRM_HITS, PROCESS_EVERY_N_FRAMES,
                    REVIEW_MARGIN, THRESHOLD)
from face_engine import FaceEngine, Matcher

GREEN, YELLOW, RED = (0, 200, 0), (0, 200, 255), (0, 0, 255)


def export_csv(session_id):
    path = f"session_{session_id}.csv"
    with open(path, "w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig عشان الإكسل يقرأ العربي
        w = csv.writer(f)
        w.writerow(["code", "name", "status", "time", "score"])
        for r in db.session_status(session_id):
            w.writerow([r["code"], r["name"], "present" if r["ts"] else "absent",
                        r["ts"] or "", f"{r['score']:.3f}" if r["score"] else ""])
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", required=True, help="اسم المحاضرة")
    ap.add_argument("--camera", type=int, default=CAMERA_INDEX)
    ap.add_argument("--threshold", type=float, default=THRESHOLD)
    args = ap.parse_args()

    db.init_db()
    codes, names, matrix = db.load_gallery()
    if not codes:
        sys.exit("مفيش طلاب مسجلين. شغّل enroll.py الأول.")
    matcher = Matcher(codes, names, matrix)
    engine = FaceEngine()
    ids = {s["code"]: s["id"] for s in db.list_students()}
    name_of = dict(zip(codes, names))

    session_id = db.create_session(args.session)
    hits, marked = defaultdict(int), set()
    cap = cv2.VideoCapture(args.camera)
    frame_i, last = 0, []
    print(f"بدأت المحاضرة #{session_id}. اضغط Q للإنهاء.")

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if frame_i % PROCESS_EVERY_N_FRAMES == 0:
            last = []
            for f in engine.analyze(frame):
                code, _, score = matcher.match(f.embedding)
                if score >= args.threshold:
                    status = "ok"
                    hits[code] += 1
                    if hits[code] >= CONFIRM_HITS and code not in marked:
                        marked.add(code)
                        if db.mark_attendance(session_id, ids[code], score):
                            print(f"حضور: {name_of[code]} ({code}) score={score:.2f}")
                elif score >= args.threshold - REVIEW_MARGIN:
                    status = "review"   # حالة شك -> مراجعة بشرية
                else:
                    status = "unknown"
                last.append((f.bbox, code, score, status))
        frame_i += 1

        for (x1, y1, x2, y2), code, score, status in last:
            color = {"ok": GREEN, "review": YELLOW, "unknown": RED}[status]
            label = {"ok": f"{code} {score:.2f}", "review": f"REVIEW? {code} {score:.2f}",
                     "unknown": "Unknown"}[status]
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(frame, label, (x1, max(y1 - 8, 15)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        cv2.putText(frame, f"Present: {len(marked)}/{len(codes)}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
        cv2.imshow("Attendance", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("تم تصدير:", export_csv(session_id))


if __name__ == "__main__":
    main()
