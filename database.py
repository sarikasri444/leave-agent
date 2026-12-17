import os
from sqlalchemy import create_engine, Column, String, Integer, DateTime, Text, Float
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

# Database configuration
DATABASE_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(DATABASE_DIR, exist_ok=True)
DATABASE_URL = f"sqlite:///{os.path.join(DATABASE_DIR, 'leaveagent.db')}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ==================== Database Models ====================

class Student(Base):
    __tablename__ = "students"
    
    student_id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    dept = Column(String)
    year = Column(Integer)
    attendance = Column(Float, default=0.0)
    leave_balance = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)
    
    def to_dict(self):
        return {
            "student_id": self.student_id,
            "name": self.name,
            "dept": self.dept,
            "year": self.year,
            "attendance": self.attendance,
            "leave_balance": self.leave_balance,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class LeaveRequest(Base):
    __tablename__ = "leave_requests"
    
    request_id = Column(String, primary_key=True, index=True)
    student_id = Column(String, index=True, nullable=False)
    days_requested = Column(Integer, nullable=False)
    reason = Column(Text)
    status = Column(String, default="PENDING")
    decision = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    def to_dict(self):
        return {
            "request_id": self.request_id,
            "student_id": self.student_id,
            "days_requested": self.days_requested,
            "reason": self.reason,
            "status": self.status,
            "decision": self.decision,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }


class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    event_type = Column(String)
    request_id = Column(String, index=True)
    student_id = Column(String, index=True)
    details = Column(Text)
    timestamp = Column(DateTime, default=datetime.now, index=True)
    
    def to_dict(self):
        return {
            "id": self.id,
            "event_type": self.event_type,
            "request_id": self.request_id,
            "student_id": self.student_id,
            "details": self.details,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None
        }


# ==================== Initialize Database ====================

def init_db():
    """Create all tables in the database"""
    Base.metadata.create_all(bind=engine)
    print(f"Database initialized at: {DATABASE_URL}")


# ==================== Session Management ====================

def get_db():
    """Dependency for getting database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_session():
    """Get a new database session"""
    return SessionLocal()
