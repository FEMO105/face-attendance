"""تسجيل الطلاب (Enrollment) - بعد الموافقة المكتوبة فقط.

أمثلة:
  python enroll.py add --code 1001 --name "Ahmed" --consent-file consents/ahmed.pdf
  python enroll.py add --code 1002 --name "Sara" --consent-file consents/sara.pdf --source folder --folder photos/sara --delete-images
  python enroll.py list
  python enroll.py remove --code 1001      # سحب الموافقة: يمسح كل بيانات الطالب
"""
import argparse
import os
import sys

import cv2

import db
from config import CAMERA_INDEX
from face_engine import FaceEngine, largest_face

IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp")


def from_camera(engine, count):
    cap = cv2.VideoCapture(CAMERA_INDEX)
    embs = []
    print(f"SPACE = التقاط ({count} صور، غيّر الإضاءة والزاوية بين كل صورة) | Q = إلغاء")
    while len(embs) < count:
        ok, frame = cap.read()
        if not ok:
            break
        faces = engine.analyze(frame)
        view = frame.copy()
        for f in faces:
            x1, y1, x2, y2 = f.bbox
            cv2.rectangle(view, (x1, y1), (x2, y2), (0, 200, 0), 2)
        cv2.putText(view, f"captured {len(embs)}/{count}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
        cv2.imshow("Enroll", view)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == 32:
            if len(faces) != 1:
                print("لازم وش واحد بس في الصورة.")
                continue
            embs.append(faces[0].embedding)  # بنحفظ الـ embedding بس، مفيش صورة بتتحفظ
            print(f"تم التقاط {len(embs)}/{count}")
    cap.release()
    cv2.destroyAllWindows()
    return embs


def from_folder(engine, folder, delete_images):
    embs = []
    for fn in sorted(os.listdir(folder)):
        if not fn.lower().endswith(IMG_EXT):
            continue
        path = os.path.join(folder, fn)
        img = cv2.imread(path)
        faces = engine.analyze(img) if img is not None else []
        if not faces:
            print(f"  تخطي (مفيش وش): {fn}")
            continue
        embs.append(largest_face(faces).embedding)
        if delete_images:
            os.remove(path)  # مسح الصورة الأصلية بعد الاستخراج
    return embs


def cmd_add(args):
    if not os.path.isfile(args.consent_file):
        sys.exit("لازم ملف الموافقة المكتوبة يكون موجود (--consent-file).")
    db.init_db()
    engine = FaceEngine()
    embs = from_camera(engine, args.count) if args.source == "camera" else from_folder(
        engine, args.folder, args.delete_images)
    if len(embs) < 3:
        sys.exit(f"عدد الصور الصالحة ({len(embs)}) قليل. محتاج 3 على الأقل (والأفضل 5+).")
    sid = db.add_student(args.code, args.name, args.consent_file)
    db.add_embeddings(sid, embs)
    print(f"تم تسجيل {args.name} ({args.code}) بـ {len(embs)} embeddings.")


def cmd_remove(args):
    db.init_db()
    print("تم المسح الكامل." if db.delete_student(args.code) else "الكود مش موجود.")


def cmd_list(_):
    db.init_db()
    for s in db.list_students():
        print(f"{s['code']:>8}  {s['name']:<25} موافقة: {s['consent_ref']}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add")
    a.add_argument("--code", required=True)
    a.add_argument("--name", required=True)
    a.add_argument("--consent-file", required=True, help="ملف/صورة الموافقة المكتوبة")
    a.add_argument("--source", choices=["camera", "folder"], default="camera")
    a.add_argument("--folder")
    a.add_argument("--count", type=int, default=5)
    a.add_argument("--delete-images", action="store_true")
    a.set_defaults(func=cmd_add)

    r = sub.add_parser("remove")
    r.add_argument("--code", required=True)
    r.set_defaults(func=cmd_remove)

    l = sub.add_parser("list")
    l.set_defaults(func=cmd_list)

    args = ap.parse_args()
    if args.cmd == "add" and args.source == "folder" and not args.folder:
        sys.exit("حدد --folder")
    args.func(args)


if __name__ == "__main__":
    main()
