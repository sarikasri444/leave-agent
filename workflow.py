from __future__ import annotations
from typing import TypedDict
from langgraph.graph import StateGraph, END
from mcp_tools import mcp

class LeaveState(TypedDict, total=False):
    student_id: str
    days_requested: int
    reason: str
    simulate_failure: bool
    request_id: str
    attendance: int
    leave_balance: int
    status: str
    decision: str
    notes: str
    retry_count: int
    max_retries: int
    error: str

def planner(state: LeaveState) -> LeaveState:
    state["retry_count"] = 0
    state["max_retries"] = 2
    res = mcp.execute("create_leave_request", {
        "student_id": state["student_id"],
        "days_requested": state["days_requested"],
        "reason": state.get("reason",""),
        "simulate_failure": state.get("simulate_failure", False)
    })
    if not res.ok:
        state["decision"] = "ESCALATE"
        state["notes"] = f"Failed to create request: {res.error}"
        return state
    
    # Extract request_id from response
    request = res.data.get("request", {})
    request_id = request.get("request_id")
    
    if not request_id:
        state["decision"] = "ESCALATE"
        state["notes"] = f"Request created but no request_id found. Response: {res.data}"
        return state
    
    state["request_id"] = request_id
    return state

def attendance_agent(state: LeaveState) -> LeaveState:
    res = mcp.execute("get_attendance", {"student_id": state["student_id"], "simulate_failure": state.get("simulate_failure", False)})
    if not res.ok:
        state["decision"] = "ESCALATE"
        state["notes"] = f"Failed to fetch attendance: {res.error}"
        return state
    state["attendance"] = int(res.data["attendance"])
    return state

def balance_agent(state: LeaveState) -> LeaveState:
    res = mcp.execute("get_leave_balance", {"student_id": state["student_id"], "simulate_failure": state.get("simulate_failure", False)})
    if not res.ok:
        state["decision"] = "ESCALATE"
        state["notes"] = f"Failed to fetch leave balance: {res.error}"
        return state
    state["leave_balance"] = int(res.data["leave_balance"])
    return state

def decider(state: LeaveState) -> LeaveState:
    # If already decided (e.g., from error), skip
    if state.get("decision"):
        return state
    
    att = int(state.get("attendance", 0))
    bal = int(state.get("leave_balance", 0))
    days = int(state.get("days_requested", 0))
    
    if att < 75:
        state["decision"] = "ESCALATE"
        state["notes"] = "Attendance below 75% requires HOD approval."
    elif bal < days:
        state["decision"] = "REJECT"
        state["notes"] = f"Insufficient leave balance. Requested: {days}, Available: {bal}"
    else:
        state["decision"] = "APPROVE"
        state["notes"] = "Meets policy checks."
    return state

def updater(state: LeaveState) -> LeaveState:
    decision = state.get("decision","UNKNOWN")
    status = {"APPROVE":"APPROVED","REJECT":"REJECTED","ESCALATE":"ESCALATED"}.get(decision, "PENDING")
    mcp.execute("update_request", {"request_id": state["request_id"],
                                  "updates": {"status": status, "decision": decision, "notes": state.get("notes","")},
                                  "simulate_failure": state.get("simulate_failure", False)})
    state["status"] = status
    return state

def notifier(state: LeaveState) -> LeaveState:
    mcp.execute("send_email", {"student_id": state["student_id"],
                              "message": f"Request {state.get('request_id')} is {state.get('status')}. Notes: {state.get('notes','')}",
                              "simulate_failure": state.get("simulate_failure", False)})
    return state

def route(state: LeaveState) -> str:
    # Simple routing: always go to update, no loops
    return "update"

def build_graph():
    g = StateGraph(LeaveState)
    g.add_node("planner", planner)
    g.add_node("attendance", attendance_agent)
    g.add_node("balance", balance_agent)
    g.add_node("decide", decider)
    g.add_node("update", updater)
    g.add_node("notify", notifier)

    g.set_entry_point("planner")
    g.add_edge("planner","attendance")
    g.add_edge("attendance","balance")
    g.add_edge("balance","decide")
    g.add_edge("decide", "update")  # No conditional edges - always go to update
    g.add_edge("update","notify")
    g.add_edge("notify", END)
    return g.compile()
