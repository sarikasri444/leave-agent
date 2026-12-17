from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable, Dict
from datetime import datetime
import random
import storage

class ToolError(RuntimeError): pass

@dataclass
class ToolResult:
    ok: bool
    data: Dict[str, Any]
    error: str | None = None

class MCPRegistry:
    """
    MCP-style idea (teaching version):
    - stable tool name (contract)
    - dict in / dict out
    - tools can be swapped without changing the agent workflow
    """
    def __init__(self):
        self._tools: Dict[str, Callable[[Dict[str, Any]], ToolResult]] = {}

    def register(self, name: str, fn: Callable[[Dict[str, Any]], ToolResult]):
        self._tools[name] = fn

    def execute(self, name: str, payload: Dict[str, Any]) -> ToolResult:
        if name not in self._tools:
            return ToolResult(False, {}, f"Tool not registered: {name}")
        try:
            return self._tools[name](payload)
        except Exception as e:
            return ToolResult(False, {}, str(e))

mcp = MCPRegistry()

def _maybe_fail(payload: Dict[str, Any]):
    if payload.get("simulate_failure") and random.random() < 0.35:
        raise ToolError("Simulated tool failure (timeout/network).")

def get_attendance(payload: Dict[str, Any]) -> ToolResult:
    _maybe_fail(payload)
    s = storage.load_students()[payload["student_id"]]
    return ToolResult(True, {"attendance": s["attendance"]})

def get_leave_balance(payload: Dict[str, Any]) -> ToolResult:
    _maybe_fail(payload)
    s = storage.load_students()[payload["student_id"]]
    return ToolResult(True, {"leave_balance": s["leave_balance"]})

def create_leave_request(payload: Dict[str, Any]) -> ToolResult:
    _maybe_fail(payload)
    req = storage.append_request({
        "student_id": payload["student_id"],
        "days_requested": int(payload["days_requested"]),
        "reason": payload.get("reason",""),
        "status": "APPLIED",
        "decision": None,
        "notes": ""
    })
    storage.append_audit({"ts": datetime.now().isoformat(timespec="seconds"),
                         "event":"REQUEST_CREATED",
                         "request_id": req["request_id"],
                         "student_id": req["student_id"],
                         "details":{"days_requested": req["days_requested"]}})
    return ToolResult(True, {"request": req})

def update_request(payload: Dict[str, Any]) -> ToolResult:
    _maybe_fail(payload)
    req = storage.update_request(payload["request_id"], payload["updates"])
    storage.append_audit({"ts": datetime.now().isoformat(timespec="seconds"),
                         "event":"REQUEST_UPDATED",
                         "request_id": req["request_id"],
                         "student_id": req["student_id"],
                         "details": payload["updates"]})
    return ToolResult(True, {"request": req})

def get_latest_status(payload: Dict[str, Any]) -> ToolResult:
    _maybe_fail(payload)
    req = storage.get_latest_request_for_student(payload["student_id"])
    if not req:
        return ToolResult(True, {"status":"NO_REQUESTS","request":None})
    return ToolResult(True, {"status": req.get("status"), "request": req})

def send_email(payload: Dict[str, Any]) -> ToolResult:
    _maybe_fail(payload)
    storage.append_audit({"ts": datetime.now().isoformat(timespec="seconds"),
                         "event":"EMAIL_SENT",
                         "student_id": payload["student_id"],
                         "details":{"message": payload.get("message","")[:200]}})
    return ToolResult(True, {"sent": True})

mcp.register("get_attendance", get_attendance)
mcp.register("get_leave_balance", get_leave_balance)
mcp.register("create_leave_request", create_leave_request)
mcp.register("update_request", update_request)
mcp.register("get_latest_status", get_latest_status)
mcp.register("send_email", send_email)
