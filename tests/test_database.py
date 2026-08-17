import pytest
from models import db, Student, User, Prediction, CounselingSession
from datetime import datetime

def test_student_creation(app):
    with app.app_context():
        # Get seed counselor
        counselor = User.query.filter_by(role='counselor').first()
        
        # Create a new student
        new_student = Student(
            student_id='STU2222',
            name='Jane Doe',
            age=22,
            gender='Female',
            department='Information Technology',
            year=4,
            semester=7,
            current_cgpa=9.1,
            prev_cgpa=8.9,
            backlogs=0,
            internal_marks=88.0,
            assignment_completion=95.0,
            exam_performance=90.0,
            attendance_pct=96.0,
            absent_days=2,
            consecutive_absent_days=0,
            scholarship_status='Yes',
            fee_payment_status='Paid',
            financial_difficulty='No',
            lms_login_freq=22,
            assignment_submission_rate=98.0,
            extracurricular_participation='No',
            class_participation=9,
            library_usage=8,
            prev_warnings=0,
            disciplinary_issues='No',
            counseling_history='No',
            family_support='High',
            academic_difficulty='No',
            counselor_id=counselor.id
        )
        db.session.add(new_student)
        db.session.commit()
        
        # Query and assert
        student = Student.query.filter_by(student_id='STU2222').first()
        assert student is not None
        assert student.name == 'Jane Doe'
        assert student.department == 'Information Technology'
        assert student.current_cgpa == 9.1
        assert student.counselor_id == counselor.id

def test_student_to_dict(app):
    with app.app_context():
        student = Student.query.filter_by(student_id='STU9999').first()
        data_dict = student.to_dict()
        assert isinstance(data_dict, dict)
        assert data_dict['student_id'] == 'STU9999'
        assert data_dict['name'] == 'Test Student'
        assert data_dict['current_cgpa'] == 8.2
        assert 'id' not in data_dict # Verify only model features are in dict

def test_relationships(app):
    with app.app_context():
        student = Student.query.filter_by(student_id='STU9999').first()
        counselor = User.query.filter_by(email='test_counselor@example.com').first()
        
        # Add prediction record
        pred = Prediction(
            student_id=student.id,
            risk_probability=0.15,
            risk_level='Low'
        )
        db.session.add(pred)
        
        # Add counseling session
        session = CounselingSession(
            student_id=student.id,
            counselor_id=counselor.id,
            session_date=datetime.utcnow(),
            discussion_points="Routine checkin",
            counselor_notes="Doing fine.",
            status='Completed'
        )
        db.session.add(session)
        db.session.commit()
        
        # Query relationships
        assert len(student.predictions) == 1
        assert student.predictions[0].risk_level == 'Low'
        
        assert len(student.counseling_sessions) == 1
        assert student.counseling_sessions[0].discussion_points == "Routine checkin"
        assert student.counseling_sessions[0].counselor.name == 'Test Counselor'
