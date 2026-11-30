"""Backend بسيط بـ FastAPI.   uvicorn api:app --reload   ثم افتح /docs"""
import csv
import io

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response

import db

db.init_db()
app = FastAPI(title="Face Attendance API")


@app.get("/students")
def students():
    return [{"code": s["code"], "name": s["name"]} for s in db.list_students()]


@app.get("/sessions")
def sessions():
    return [dict(s) for s in db.list_sessions()]


@app.get("/sessions/{session_id}/attendance")
def attendance(session_id: int):
    rows = db.session_status(session_id)
    return [{"code": r["code"], "name": r["name"],
             "status": "present" if r["ts"] else "absent", "time": r["ts"]} for r in rows]


@app.get("/reports/absence")
def absence():
    return db.absence_report()


@app.get("/reports/absence.csv")
def absence_csv():
    rows = db.absence_report()
    if not rows:
        raise HTTPException(404, "no data")
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
    return Response(buf.getvalue().encode("utf-8-sig"), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=absence_report.csv"})


@app.delete("/students/{code}")
def remove_student(code: str):
    """سحب الموافقة: مسح كل بيانات الطالب."""
    if not db.delete_student(code):
        raise HTTPException(404, "not found")
    return {"deleted": code}
