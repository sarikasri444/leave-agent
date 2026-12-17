from __future__ import annotations
import os, re
import storage
from mcp_tools import mcp

def _get_llm():
    if not os.getenv("GOOGLE_API_KEY","").strip():
        return None
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0.2)
    except Exception:
        return None

LLM = _get_llm()

def _offline(user_text: str) -> str:
    t = user_text.lower()
    m = re.search(r"(s\d{3})", t)
    if not m:
        return "Mention a student ID like S001/S002/S003."
    sid = m.group(1).upper()

    if "balance" in t:
        r = mcp.execute("get_leave_balance", {"student_id": sid})
        return f"{sid} leave balance is {r.data.get('leave_balance')} days." if r.ok else "Could not fetch balance."
    if "status" in t:
        r = mcp.execute("get_latest_status", {"student_id": sid})
        if not r.ok: return "Could not fetch status."
        if r.data.get("status") == "NO_REQUESTS": return f"{sid} has no leave requests yet."
        req = r.data.get("request") or {}
        return f"Latest status for {sid} is {r.data.get('status')} (Request: {req.get('request_id')})."
    if "why" in t or "reason" in t:
        req = storage.get_latest_request_for_student(sid)
        if not req: return f"{sid} has no requests yet."
        return f"{req.get('request_id')} is {req.get('status')}. Notes: {req.get('notes') or 'No notes'}"
    return "Try: 'leave balance of S001' or 'status of S002' or 'why S002 escalated?'"

def answer(user_text: str) -> str:
    if LLM is None:
        return _offline(user_text)
    students = storage.load_students()
    m = re.search(r"(S\d{3})", user_text, flags=re.IGNORECASE)
    sid = m.group(1).upper() if m else None
    context = {}
    if sid and sid in students:
        context = {"student_id": sid, "student": students[sid], "latest_request": storage.get_latest_request_for_student(sid)}
    prompt = f"You are a leave assistant. Use this context JSON to answer accurately: {context}\nQuestion: {user_text}"
    try:
        resp = LLM.invoke(prompt)
        return getattr(resp, "content", str(resp))
    except Exception:
        return _offline(user_text)
