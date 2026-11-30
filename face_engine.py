"""اكتشاف الوشوش + استخراج الـ embedding (InsightFace/ArcFace) + المقارنة."""
from dataclasses import dataclass

import numpy as np

from config import DET_SIZE, MODEL_NAME


@dataclass
class Face:
    bbox: np.ndarray        # [x1, y1, x2, y2]
    embedding: np.ndarray   # 512 قيمة، normalized
    score: float            # ثقة الاكتشاف


class FaceEngine:
    def __init__(self):
        # import هنا عشان باقي الملفات تشتغل من غير تثبيت insightface (للاختبار مثلاً)
        from insightface.app import FaceAnalysis

        self.app = FaceAnalysis(name=MODEL_NAME, providers=["CPUExecutionProvider"])
        self.app.prepare(ctx_id=-1, det_size=DET_SIZE)

    def analyze(self, frame_bgr):
        faces = self.app.get(frame_bgr)
        return [
            Face(f.bbox.astype(int), f.normed_embedding.astype(np.float32), float(f.det_score))
            for f in faces
        ]


def largest_face(faces):
    return max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))


class Matcher:
    """مقارنة embedding بقاعدة المسجلين عن طريق cosine similarity."""

    def __init__(self, codes, names, matrix):
        self.codes, self.names, self.matrix = codes, names, matrix

    def match(self, embedding):
        if len(self.codes) == 0:
            return None, None, -1.0
        sims = self.matrix @ embedding  # الاتنين normalized => dot = cosine
        i = int(np.argmax(sims))
        return self.codes[i], self.names[i], float(sims[i])
