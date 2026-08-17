from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
import json

db = SQLAlchemy()

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False)  # 'admin', 'counselor', 'student'
    name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    # A counselor User can be assigned to multiple students
    students = db.relationship('Student', backref='counselor', foreign_keys='Student.counselor_id', lazy=True)
    # A counselor User can have multiple counseling sessions
    sessions = db.relationship('CounselingSession', backref='counselor', lazy=True)
    
    def __repr__(self):
        return f"<User {self.email} ({self.role})>"


class Student(db.Model):
    __tablename__ = 'students'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(50), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True) # Linked User account for Student login
    counselor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True) # Assigned Counselor User
    
    # Personal Info
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(20), nullable=False)
    department = db.Column(db.String(100), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    semester = db.Column(db.Integer, nullable=False)
    
    # Academic Info
    current_cgpa = db.Column(db.Float, nullable=False)
    prev_cgpa = db.Column(db.Float, nullable=False)
    backlogs = db.Column(db.Integer, default=0)
    internal_marks = db.Column(db.Float, nullable=False)
    assignment_completion = db.Column(db.Float, nullable=False) # percentage (0-100)
    exam_performance = db.Column(db.Float, nullable=False) # score/pct
    
    # Attendance Info
    attendance_pct = db.Column(db.Float, nullable=False) # percentage (0-100)
    absent_days = db.Column(db.Integer, default=0)
    consecutive_absent_days = db.Column(db.Integer, default=0)
    
    # Financial Info
    scholarship_status = db.Column(db.String(50), nullable=False) # 'Yes', 'No'
    fee_payment_status = db.Column(db.String(50), nullable=False) # 'Paid', 'Unpaid', 'Partial'
    financial_difficulty = db.Column(db.String(20), nullable=False) # 'Yes', 'No'
    
    # Engagement Info
    lms_login_freq = db.Column(db.Integer, nullable=False) # times per week
    assignment_submission_rate = db.Column(db.Float, nullable=False) # percentage (0-100)
    extracurricular_participation = db.Column(db.String(20), nullable=False) # 'Yes', 'No'
    class_participation = db.Column(db.Integer, nullable=False) # score 1-10 or 1-5
    library_usage = db.Column(db.Integer, nullable=False) # times per week/month
    
    # Support/Behavioral Info
    prev_warnings = db.Column(db.Integer, default=0)
    disciplinary_issues = db.Column(db.String(20), nullable=False) # 'Yes', 'No'
    counseling_history = db.Column(db.String(20), nullable=False) # 'Yes', 'No'
    family_support = db.Column(db.String(20), nullable=False) # 'Yes', 'No' (or High/Medium/Low)
    academic_difficulty = db.Column(db.String(20), nullable=False) # 'Yes', 'No'
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Linked User relationship
    user = db.relationship('User', foreign_keys=[user_id], backref=db.backref('student_profile', uselist=False))
    
    # Predictions, Counseling Sessions and Recommendations
    predictions = db.relationship('Prediction', backref='student', cascade='all, delete-orphan', lazy=True)
    counseling_sessions = db.relationship('CounselingSession', backref='student', cascade='all, delete-orphan', lazy=True)
    recommendations = db.relationship('Recommendation', backref='student', cascade='all, delete-orphan', lazy=True)

    def to_dict(self):
        """Convert student record to dictionary, useful for predictions and API responses."""
        return {
            'student_id': self.student_id,
            'name': self.name,
            'age': self.age,
            'gender': self.gender,
            'department': self.department,
            'year': self.year,
            'semester': self.semester,
            'current_cgpa': self.current_cgpa,
            'prev_cgpa': self.prev_cgpa,
            'backlogs': self.backlogs,
            'internal_marks': self.internal_marks,
            'assignment_completion': self.assignment_completion,
            'exam_performance': self.exam_performance,
            'attendance_pct': self.attendance_pct,
            'absent_days': self.absent_days,
            'consecutive_absent_days': self.consecutive_absent_days,
            'scholarship_status': self.scholarship_status,
            'fee_payment_status': self.fee_payment_status,
            'financial_difficulty': self.financial_difficulty,
            'lms_login_freq': self.lms_login_freq,
            'assignment_submission_rate': self.assignment_submission_rate,
            'extracurricular_participation': self.extracurricular_participation,
            'class_participation': self.class_participation,
            'library_usage': self.library_usage,
            'prev_warnings': self.prev_warnings,
            'disciplinary_issues': self.disciplinary_issues,
            'counseling_history': self.counseling_history,
            'family_support': self.family_support,
            'academic_difficulty': self.academic_difficulty
        }

    def __repr__(self):
        return f"<Student {self.student_id} - {self.name}>"


class Prediction(db.Model):
    __tablename__ = 'predictions'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    prediction_date = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    risk_probability = db.Column(db.Float, nullable=False) # e.g. 0.78
    risk_level = db.Column(db.String(50), nullable=False)  # 'Low', 'Medium', 'High'
    risk_factors_json = db.Column(db.Text, nullable=True)  # JSON string of important features
    model_version = db.Column(db.String(50), default="1.0")
    
    @property
    def risk_factors(self):
        if self.risk_factors_json:
            try:
                return json.loads(self.risk_factors_json)
            except Exception:
                return []
        return []
        
    @risk_factors.setter
    def risk_factors(self, val):
        self.risk_factors_json = json.dumps(val)

    def __repr__(self):
        return f"<Prediction {self.student_id} - Risk: {self.risk_level} ({self.risk_probability:.2%})>"


class CounselingSession(db.Model):
    __tablename__ = 'counseling_sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    counselor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    session_date = db.Column(db.DateTime, nullable=False, index=True)
    discussion_points = db.Column(db.Text, nullable=True)
    counselor_notes = db.Column(db.Text, nullable=True)
    intervention_plan = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default="Scheduled") # 'Scheduled', 'Completed', 'Follow-up Required', 'Closed'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<CounselingSession Student: {self.student_id} - Status: {self.status}>"


class Recommendation(db.Model):
    __tablename__ = 'recommendations'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    text = db.Column(db.Text, nullable=False)
    risk_factor = db.Column(db.String(100), nullable=True) # feature name (e.g. 'attendance_pct')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Recommendation Student: {self.student_id}>"
