from datetime import datetime
from typing import Any, Dict, List
from database import SessionLocal, Student, LeaveRequest, AuditLog, init_db
from sqlalchemy import desc

# Initialize database on import
init_db()


def load_students() -> Dict[str, Dict[str, Any]]:
    """Load all students from database as dictionary"""
    db = SessionLocal()
    try:
        students = db.query(Student).all()
        return {s.student_id: s.to_dict() for s in students}
    finally:
        db.close()


def load_requests() -> List[Dict[str, Any]]:
    """Load all leave requests from database"""
    db = SessionLocal()
    try:
        requests = db.query(LeaveRequest).order_by(LeaveRequest.created_at).all()
        return [r.to_dict() for r in requests]
    finally:
        db.close()


def save_requests(items: List[Dict[str, Any]]):
    """Bulk save requests (for batch updates)"""
    db = SessionLocal()
    try:
        # Clear existing requests
        db.query(LeaveRequest).delete()
        # Add new requests
        for item in items:
            req = LeaveRequest(**item)
            db.add(req)
        db.commit()
    finally:
        db.close()


def append_request(req: Dict[str, Any]) -> Dict[str, Any]:
    """Add a new leave request to database"""
    db = SessionLocal()
    try:
        req = dict(req)
        
        # Generate request ID if not provided
        if "request_id" not in req:
            count = db.query(LeaveRequest).count()
            req["request_id"] = f"REQ-{count+1:04d}"
        
        # Set created_at timestamp
        if "created_at" not in req:
            req["created_at"] = datetime.now()
        
        new_request = LeaveRequest(**req)
        db.add(new_request)
        db.commit()
        db.refresh(new_request)
        return new_request.to_dict()
    finally:
        db.close()


def update_request(request_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing leave request"""
    db = SessionLocal()
    try:
        request = db.query(LeaveRequest).filter(LeaveRequest.request_id == request_id).first()
        if not request:
            raise KeyError(f"Request not found: {request_id}")
        
        for key, value in updates.items():
            setattr(request, key, value)
        
        request.updated_at = datetime.now()
        db.commit()
        db.refresh(request)
        return request.to_dict()
    finally:
        db.close()


def get_latest_request_for_student(student_id: str):
    """Get the most recent request for a student"""
    db = SessionLocal()
    try:
        request = db.query(LeaveRequest).filter(
            LeaveRequest.student_id == student_id
        ).order_by(desc(LeaveRequest.created_at)).first()
        return request.to_dict() if request else None
    finally:
        db.close()


def append_audit(event: Dict[str, Any]):
    """Add an audit log entry"""
    db = SessionLocal()
    try:
        event = dict(event)
        timestamp = event.get("timestamp") or event.get("ts")
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)

        details = event.get("details")
        if isinstance(details, dict):
            details = str(details)

        audit = AuditLog(
            event_type=event.get("event_type") or event.get("event"),
            request_id=event.get("request_id"),
            student_id=event.get("student_id"),
            details=details,
            timestamp=timestamp or datetime.now()
        )
        db.add(audit)
        db.commit()
    finally:
        db.close()


def load_audit() -> List[Dict[str, Any]]:
    """Load all audit logs"""
    db = SessionLocal()
    try:
        logs = db.query(AuditLog).order_by(AuditLog.timestamp).all()
        return [log.to_dict() for log in logs]
    finally:
        db.close()
