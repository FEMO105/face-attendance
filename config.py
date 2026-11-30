"""إعدادات المشروع - عدّل القيم من هنا فقط."""
import os

DB_PATH = os.environ.get("ATTENDANCE_DB", "attendance.db")

# موديل InsightFace. buffalo_l أدق، buffalo_s أسرع على الأجهزة الضعيفة.
MODEL_NAME = "buffalo_l"
DET_SIZE = (640, 640)

CAMERA_INDEX = 0

# حد التشابه (cosine similarity). أعلى = أكثر صرامة (false accept أقل، false reject أكتر).
# اضبطه بعد تشغيل evaluate.py على بياناتك.
THRESHOLD = 0.45

# منطقة الشك: لو التشابه أقل من THRESHOLD بمقدار صغير يظهر "REVIEW" للمراجعة البشرية.
REVIEW_MARGIN = 0.10

# معالجة فريم من كل N فريم لتخفيف الحمل.
PROCESS_EVERY_N_FRAMES = 2

# لازم نفس الشخص يتعرف عليه عدة مرات متتالية قبل تسجيل الحضور (يقلل الأخطاء العابرة).
CONFIRM_HITS = 3

# نسبة الغياب (%) اللي بعدها الطالب يتحط في قائمة "معرّض للحرمان".
ABSENCE_ALERT_RATE = 25.0
