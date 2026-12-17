
import streamlit as st
import os
from dotenv import load_dotenv
from langgraph.graph import StateGraph, END

# =============================
# 🔐 Secure API Key Loading
# =============================
load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# =============================
# Sample Student Data (Loaded from JSON)
# =============================
import json
from workflow import build_graph
import storage
from mcp_tools import mcp
import llm_chat

STUDENTS = storage.load_students()


# Use advanced workflow
workflow = build_graph()

# =============================

# Streamlit UI

st.title("🎓 Leave Approval Multi-Agent System")
tabs = st.tabs(["Leave Request", "LLM Chatbot"])

with tabs[0]:
    student_id = st.selectbox("Select Student", list(STUDENTS.keys()))
    student_info = STUDENTS.get(student_id, {})
    st.markdown(f"**Name:** {student_info.get('name', '-')}")
    st.markdown(f"**Department:** {student_info.get('dept', '-')}")
    st.markdown(f"**Year:** {student_info.get('year', '-')}")
    st.markdown(f"**Attendance:** {student_info.get('attendance', '-')}")
    st.markdown(f"**Leave Balance:** {student_info.get('leave_balance', '-')}")
    days_requested = st.number_input("Days Requested", 1, 10)
    if st.button("Submit Request"):
        try:
            state = {
                "student_id": student_id,
                "days_requested": days_requested,
                "reason": "Demo leave request"
            }
            st.write("Debug: Initial state", state)
            result = workflow.invoke(state)
            st.write("Debug: Workflow result", result)
        except Exception as e:
            st.error(f"Error occurred: {e}")
            st.stop()
        st.subheader("Leave Application Result")
        status = result.get("status", "UNKNOWN")
        decision = result.get("decision", "UNKNOWN")
        notes = result.get("notes", "")
        request_id = result.get("request_id", "-")
        st.markdown(f"**Request ID:** {request_id}")
        st.markdown(f"**Decision:** {decision}")
        st.markdown(f"**Status:** {status}")
        st.markdown(f"**Notes:** {notes}")
        if decision == "ESCALATE":
            st.warning("Status: ESCALATED. Approval required in Admin tab.")
        elif decision == "REJECT":
            st.error("Status: REJECTED. Insufficient leave balance.")
        elif decision == "APPROVE":
            st.success("Status: APPROVED. Leave granted.")
        elif decision == "RETRY":
            st.error(f"Status: RETRY. Error: {result.get('error','')}")
        elif decision == "ERROR":
            st.error(f"Status: ERROR. Error: {result.get('error','')}")
        st.write("Debug: Full workflow state", result)

with tabs[1]:
    st.subheader("LLM Chatbot: Ask about leave balance/status")
    user_query = st.text_input("Ask a question (e.g. 'leave balance of S001'):")
    if user_query:
        answer = llm_chat.answer(user_query)
        st.markdown(f"**Bot Answer:** {answer}")

st.markdown("---")
st.subheader("🔐 API Key Status")

if GOOGLE_API_KEY:
    st.success("Google API Key Loaded Successfully")
else:
    st.warning("No GOOGLE_API_KEY found. Add it in .env file.")