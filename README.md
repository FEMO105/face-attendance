# مشروع الحضور والغياب بالكاميرا (Face Attendance)

نظام تسجيل حضور تلقائي بالتعرف على الوش: كاميرا ← اكتشاف وش + embedding (InsightFace/ArcFace) ← مقارنة بالمسجلين (cosine similarity) ← تسجيل في SQLite ← لوحة تحكم.

## الملفات

| الملف | وظيفته |
|---|---|
| `config.py` | الإعدادات (threshold، الكاميرا، الموديل) |
| `db.py` | قاعدة البيانات SQLite (embeddings فقط) |
| `face_engine.py` | اكتشاف الوشوش + embedding + المقارنة |
| `enroll.py` | تسجيل الطلاب (بعد الموافقة المكتوبة) أو سحب الموافقة |
| `recognize.py` | التعرف بالكاميرا وتسجيل الحضور |
| `evaluate.py` | قياس الدقة: accuracy / FAR / FRR / confusion matrix |
| `api.py` | FastAPI backend |
| `dashboard.py` | لوحة Streamlit + تصدير CSV |

## التثبيت

```bash
python -m venv .venv
.venv\Scripts\activate        # ويندوز   (ماك/لينكس: source .venv/bin/activate)
pip install -r requirements.txt
```
يفضل Python 3.9 إلى 3.11. أول تشغيل بينزّل موديل InsightFace تلقائياً (محتاج نت مرة واحدة). لو `pip install insightface` فشل على ويندوز، ثبّت Microsoft C++ Build Tools.

## التشغيل خطوة بخطوة

```bash
# 1) تسجيل متطوع (لازم ملف الموافقة المكتوبة)
python enroll.py add --code 1001 --name "Ahmed" --consent-file consents/ahmed.pdf
#    SPACE = التقاط صورة (5 صور، بإضاءات وزوايا مختلفة)

#    أو من مجلد صور (وبيمسح الصور بعد الاستخراج):
python enroll.py add --code 1002 --name "Sara" --consent-file consents/sara.pdf --source folder --folder photos/sara --delete-images

python enroll.py list

# 2) تسجيل الحضور بالكاميرا (Q للخروج، وبيطلع session_N.csv)
python recognize.py --session "Math - Week 1"

# 3) قياس الدقة
python evaluate.py --folder test_images --threshold 0.45

# 4) لوحة التحكم
streamlit run dashboard.py

# 5) (اختياري) الـ API
uvicorn api:app --reload      # http://127.0.0.1:8000/docs

# سحب الموافقة ومسح كل بيانات متطوع
python enroll.py remove --code 1001
```

## ألوان المربعات في الكاميرا
- أخضر: اتعرف عليه (فوق الـ threshold).
- أصفر `REVIEW?`: حالة شك، لازم مراجعة بشرية.
- أحمر `Unknown`: مش متعرف عليه.

الحضور بيتسجل بعد `CONFIRM_HITS` تعرّفات متتالية (يقلل الأخطاء العابرة)، ومرة واحدة بس لكل طالب في المحاضرة.

## تجهيز بيانات الاختبار (`evaluate.py`)
```
test_images/
  1001/  a1.jpg  a2_dark.jpg  a3_glasses.jpg  a4_far.jpg
  1002/  ...
  unknown/  صور ناس مش مسجلين (لقياس false accept)
```
استخدم صور مختلفة عن صور التسجيل. اكتب `dark` أو `glasses` أو `far` في اسم الملف وهيتحسب تأثيرها لوحدها. المخرجات: `threshold_report.csv` و`threshold_plot.png` و`confusion_matrix.csv`، واختار الـ threshold من المنحنى (توازن بين FAR وFRR) وحطه في `config.py`.

## الخصوصية
- موافقة مكتوبة قبل أي تصوير، والمسح الكامل بأمر `remove`.
- بنخزن embeddings فقط، ويفضل استخدام `--delete-images`.
- كل شيء على جهازك فقط. شفّر القرص أو المجلد، ومتنشرش وشوش حقيقية في الشرائح من غير إذن.
- النظام الحقيقي محتاج موافقة الكلية وقانون حماية البيانات الشخصية المصري 151 لسنة 2020، وفيه بدائل (كارت/QR). والموديل بيغلط أحياناً فلازم مراجعة بشرية.

## ملاحظات
- أسماء الطلاب العربي مش بتتعرض على الكاميرا (OpenCV مش بيرسم عربي)، بيظهر الكود، والاسم بيظهر في الـ terminal والـ dashboard.
- تطوير اختياري: liveness (كشف رمشة العين) لمنع التزوير بصورة على موبايل.

## خطة الأسابيع
1. أسبوع 1: تثبيت + جرّب `enroll.py` وجمع الصور والموافقات.
2. أسبوع 2: `evaluate.py` وضبط الـ threshold.
3. أسبوع 3: `recognize.py` + `dashboard.py` (+ `api.py`).
4. أسبوع 4: اختبار حقيقي، فيديو ديمو احتياطي، الشرائح.
