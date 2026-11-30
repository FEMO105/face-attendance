"""لوحة التحكم (Streamlit).   streamlit run dashboard.py"""
import pandas as pd
import streamlit as st

import db
from config import ABSENCE_ALERT_RATE

st.set_page_config(page_title="لوحة الحضور", layout="wide")
db.init_db()
st.title("لوحة الحضور والغياب")

tab1, tab2 = st.tabs(["حضور محاضرة", "نسب الغياب"])

with tab1:
    sessions = db.list_sessions()
    sessions = [dict(s) for s in sessions]
    if not sessions:
        st.info("مفيش محاضرات لسه. شغّل recognize.py.")
    else:
        choice = st.selectbox(
            "اختر المحاضرة", sessions,
            format_func=lambda s: f"#{s['id']} - {s['name']} ({s['started_at']})")
        df = pd.DataFrame([dict(r) for r in db.session_status(choice["id"])])
        df["status"] = df["ts"].apply(lambda x: "حاضر" if pd.notna(x) else "غايب")
        present = int((df["status"] == "حاضر").sum())
        c1, c2, c3 = st.columns(3)
        c1.metric("حاضر", present)
        c2.metric("غايب", len(df) - present)
        c3.metric("نسبة الحضور", f"{100 * present / max(len(df), 1):.0f}%")
        st.dataframe(df.rename(columns={"code": "الكود", "name": "الاسم", "ts": "الوقت",
                                        "score": "التشابه", "status": "الحالة"}),
                     use_container_width=True)
        st.download_button("تصدير CSV", df.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"session_{choice['id']}.csv", mime="text/csv")

with tab2:
    rep = pd.DataFrame(db.absence_report())
    if rep.empty:
        st.info("مفيش بيانات.")
    else:
        st.bar_chart(rep.set_index("name")["absence_rate"])
        risk = rep[rep["absence_rate"] >= ABSENCE_ALERT_RATE]
        st.subheader(f"معرّضون للحرمان (غياب ≥ {ABSENCE_ALERT_RATE:.0f}%)")
        st.dataframe(risk, use_container_width=True)
        st.subheader("كل الطلاب")
        st.dataframe(rep, use_container_width=True)
        st.download_button("تصدير تقرير الغياب CSV", rep.to_csv(index=False).encode("utf-8-sig"),
                           file_name="absence_report.csv", mime="text/csv")
