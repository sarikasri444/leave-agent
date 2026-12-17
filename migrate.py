"""
Migration script: Load data from JSON files into SQLAlchemy database
Run this once to populate the database with existing data
"""
import json
import os
from datetime import datetime
from database import SessionLocal, Student, LeaveRequest, AuditLog

def migrate_from_json():
    """Migrate students and requests from JSON to database"""
    db = SessionLocal()
    try:
        data_dir = os.path.join(os.path.dirname(__file__), "data")
        
        # ===== Load Students =====
        students_path = os.path.join(data_dir, "students.json")
        if os.path.exists(students_path):
            print("Loading students from JSON...")
            with open(students_path, 'r') as f:
                students_data = json.load(f)
            
            for student_id, info in students_data.items():
                existing = db.query(Student).filter(Student.student_id == student_id).first()
                if not existing:
                    student = Student(
                        student_id=student_id,
                        name=info.get("name"),
                        dept=info.get("dept"),
                        year=info.get("year"),
                        attendance=info.get("attendance", 0),
                        leave_balance=info.get("leave_balance", 0)
                    )
                    db.add(student)
                    print(f"  Added student: {student_id} - {info.get('name')}")
            
            db.commit()
            print(f"{len(students_data)} students migrated\n")
        
        # ===== Load Requests =====
        requests_path = os.path.join(data_dir, "leave_requests.json")
        if os.path.exists(requests_path):
            print("Loading requests from JSON...")
            with open(requests_path, 'r') as f:
                requests_data = json.load(f)
            
            for req in requests_data:
                existing = db.query(LeaveRequest).filter(
                    LeaveRequest.request_id == req.get("request_id")
                ).first()
                if not existing:
                    # Parse ISO datetime if it's a string
                    created_at = req.get("created_at")
                    if isinstance(created_at, str):
                        created_at = datetime.fromisoformat(created_at)
                    
                    leave_req = LeaveRequest(
                        request_id=req.get("request_id"),
                        student_id=req.get("student_id"),
                        days_requested=req.get("days_requested"),
                        reason=req.get("reason"),
                        status=req.get("status", "PENDING"),
                        created_at=created_at
                    )
                    db.add(leave_req)
                    print(f"  Added request: {req.get('request_id')}")
            
            db.commit()
            print(f"{len(requests_data)} requests migrated\n")
        
        # ===== Load Audit Logs =====
        audit_path = os.path.join(data_dir, "audit_log.json")
        if os.path.exists(audit_path):
            print("Loading audit logs from JSON...")
            with open(audit_path, 'r') as f:
                audit_data = json.load(f)
            
            for log in audit_data:
                # Map old field names to new ones
                timestamp = log.get("ts")
                if isinstance(timestamp, str):
                    timestamp = datetime.fromisoformat(timestamp)
                mapped_log = {
                    "event_type": log.get("event"),
                    "request_id": log.get("request_id"),
                    "student_id": log.get("student_id"),
                    "details": str(log.get("details", {})),
                    "timestamp": timestamp
                }
                audit = AuditLog(**mapped_log)
                db.add(audit)
            
            db.commit()
            print(f"{len(audit_data)} audit logs migrated\n")
        
        print("Migration complete!")
        
    except Exception as e:
        db.rollback()
        print(f"Migration failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    migrate_from_json()
