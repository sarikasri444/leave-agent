"""
Script to add multiple students to the database
Can generate n number of students
"""
from database import SessionLocal, Student
import random

def add_students_bulk(num_students: int = 100):
    """Add n number of students to database"""
    db = SessionLocal()
    try:
        # Check if students already exist
        existing = db.query(Student).count()
        print(f"📊 Current students in DB: {existing}")
        
        departments = ["CSE", "ECE", "IT", "MECH", "CIVIL", "AERO", "CHEM"]
        years = [1, 2, 3, 4]
        
        new_students = []
        for i in range(1, num_students + 1):
            student_id = f"S{i:04d}"  # S0001, S0002, etc
            
            # Check if already exists
            existing_student = db.query(Student).filter(Student.student_id == student_id).first()
            if existing_student:
                print(f"⏭️  {student_id} already exists, skipping...")
                continue
            
            student = Student(
                student_id=student_id,
                name=f"Student {i}",
                dept=random.choice(departments),
                year=random.choice(years),
                attendance=random.randint(65, 95),
                leave_balance=random.randint(1, 10)
            )
            new_students.append(student)
            
            if i % 10 == 0:
                print(f"  ✓ Created {i} students...")
        
        # Add all to database
        db.add_all(new_students)
        db.commit()
        
        print(f"\n✅ Added {len(new_students)} new students!")
        total = db.query(Student).count()
        print(f"📊 Total students in DB: {total}")
        
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
    finally:
        db.close()


def show_students_count():
    """Show total students in database"""
    db = SessionLocal()
    try:
        count = db.query(Student).count()
        students = db.query(Student).all()
        
        print(f"\n📊 Database contains {count} students:\n")
        for s in students[:10]:  # Show first 10
            print(f"  • {s.student_id}: {s.name} ({s.dept}) - Attendance: {s.attendance}%")
        
        if count > 10:
            print(f"  ... and {count - 10} more students\n")
    finally:
        db.close()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        num = int(sys.argv[1])
        print(f"🚀 Adding {num} students to database...\n")
        add_students_bulk(num)
    else:
        print("Usage: python add_students.py <number_of_students>")
        print("Example: python add_students.py 100")
        print("\nOr show existing students:")
        show_students_count()
