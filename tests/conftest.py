import pytest
import os
import sys

# Ensure project root is in path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from models import db, User, Student
from werkzeug.security import generate_password_hash

class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = 'test_secret_key'
    # Use real model paths since they are already trained
    BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    MODEL_PATH = os.path.join(BASE_DIR, 'models', 'dropout_model.pkl')
    PREPROCESSOR_PATH = os.path.join(BASE_DIR, 'models', 'preprocessor.pkl')
    RISK_THRESHOLD_LOW = 40.0
    RISK_THRESHOLD_HIGH = 70.0

@pytest.fixture
def app():
    app = create_app(TestConfig)
    
    with app.app_context():
        db.create_all()
        
        # Seed test users
        admin = User(
            email='test_admin@example.com',
            name='Test Admin',
            password_hash=generate_password_hash('Password123'),
            role='admin'
        )
        counselor = User(
            email='test_counselor@example.com',
            name='Test Counselor',
            password_hash=generate_password_hash('Password123'),
            role='counselor'
        )
        student_user = User(
            email='test_student@example.com',
            name='Test Student',
            password_hash=generate_password_hash('Password123'),
            role='student'
        )
        db.session.add(admin)
        db.session.add(counselor)
        db.session.add(student_user)
        db.session.commit()
        
        # Seed test student profile linked to student_user
        student_profile = Student(
            student_id='STU9999',
            user_id=student_user.id,
            counselor_id=counselor.id,
            name='Test Student',
            age=21,
            gender='Female',
            department='Computer Science',
            year=3,
            semester=5,
            current_cgpa=8.2,
            prev_cgpa=8.0,
            backlogs=0,
            internal_marks=80.0,
            assignment_completion=90.0,
            exam_performance=82.0,
            attendance_pct=92.5,
            absent_days=3,
            consecutive_absent_days=0,
            scholarship_status='No',
            fee_payment_status='Paid',
            financial_difficulty='No',
            lms_login_freq=18,
            assignment_submission_rate=95.0,
            extracurricular_participation='Yes',
            class_participation=8,
            library_usage=5,
            prev_warnings=0,
            disciplinary_issues='No',
            counseling_history='No',
            family_support='High',
            academic_difficulty='No'
        )
        db.session.add(student_profile)
        db.session.commit()
        
        yield app
        
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def auth_client(client):
    """Helper class to authenticate during tests."""
    class AuthActions:
        def login(self, email='test_admin@example.com', password='Password123'):
            return client.post('/login', data={'email': email, 'password': password}, follow_redirects=True)
        def logout(self):
            return client.get('/logout', follow_redirects=True)
    return AuthActions()
