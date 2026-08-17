import os
from flask import Flask, render_template, redirect, url_for, flash
from flask_login import LoginManager
from dotenv import load_dotenv

from config import Config
from models import db, User, Student, Prediction, CounselingSession, Recommendation
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta

# Load env variables
load_dotenv()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize DB
    db.init_app(app)
    
    # Initialize Login Manager
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'warning'
    login_manager.init_app(app)
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
        
    # Register blueprints
    from routes.auth import auth_bp
    from routes.admin import admin_bp
    from routes.counselor import counselor_bp
    from routes.student import student_bp
    from routes.prediction import prediction_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(counselor_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(prediction_bp)
    
    # Inject helpers to templates
    from utils.helpers import format_percentage, get_risk_badge_class, format_datetime
    @app.context_processor
    def inject_helpers():
        return {
            'format_percentage': format_percentage,
            'get_risk_badge_class': get_risk_badge_class,
            'format_datetime': format_datetime
        }
        
    # Error Handlers
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('404.html'), 404

    @app.errorhandler(403)
    def forbidden_error(error):
        return render_template('404.html', error_msg="Access Denied. You do not have permissions for this resource."), 403

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('500.html'), 500
        
    # Root Route redirection
    @app.route('/')
    def index():
        return redirect(url_for('auth.login'))
        
    # Initialize database tables and seed data
    with app.app_context():
        # Ensure database directory exists
        db_uri = app.config['SQLALCHEMY_DATABASE_URI']
        if db_uri.startswith('sqlite:///'):
            db_path = db_uri.replace('sqlite:///', '')
            # Handle absolute vs relative paths
            if not os.path.isabs(db_path):
                db_path = os.path.join(app.config['BASE_DIR'], db_path)
            db_dir = os.path.dirname(db_path)
            os.makedirs(db_dir, exist_ok=True)
            
        db.create_all()
        seed_database()
        
    return app


def seed_database():
    """Seed default roles and demo accounts if database is empty."""
    # Seed Admin User
    admin = User.query.filter_by(role='admin').first()
    if not admin:
        admin = User(
            email='admin@example.com',
            name='System Administrator',
            password_hash=generate_password_hash('Password123'),
            role='admin'
        )
        db.session.add(admin)
        
    # Seed Counselor User
    counselor = User.query.filter_by(role='counselor').first()
    if not counselor:
        counselor = User(
            email='counselor@example.com',
            name='Sarah Jenkins (Senior Counselor)',
            password_hash=generate_password_hash('Password123'),
            role='counselor'
        )
        db.session.add(counselor)
        
    db.session.commit()
    
    # Recalculate counselor reference
    counselor = User.query.filter_by(email='counselor@example.com').first()
    
    # Seed Student User and Student Profile
    student_user = User.query.filter_by(role='student').first()
    if not student_user:
        student_user = User(
            email='student@example.com',
            name='John Doe',
            password_hash=generate_password_hash('Password123'),
            role='student'
        )
        db.session.add(student_user)
        db.session.commit()
        
        # Create corresponding Student Profile for John Doe
        student_profile = Student(
            student_id='STU1001',
            user_id=student_user.id,
            counselor_id=counselor.id,
            name='John Doe',
            age=20,
            gender='Male',
            department='Computer Science',
            year=2,
            semester=3,
            current_cgpa=5.8, # Underperforming
            prev_cgpa=6.2,
            backlogs=2, # Risk factor
            internal_marks=55.0,
            assignment_completion=60.0, # Risk factor
            exam_performance=58.0,
            attendance_pct=68.5, # Risk factor (<75%)
            absent_days=28,
            consecutive_absent_days=6,
            scholarship_status='No',
            fee_payment_status='Unpaid', # Risk factor
            financial_difficulty='Yes', # Risk factor
            lms_login_freq=4, # Risk factor (<6)
            assignment_submission_rate=62.0,
            extracurricular_participation='No',
            class_participation=4,
            library_usage=2,
            prev_warnings=1, # Risk factor
            disciplinary_issues='No',
            counseling_history='No',
            family_support='Low', # Risk factor
            academic_difficulty='Yes'
        )
        db.session.add(student_profile)
        db.session.commit()
        
        # Create an initial prediction history for John Doe
        pred = Prediction(
            student_id=student_profile.id,
            prediction_date=datetime.utcnow() - timedelta(days=10),
            risk_probability=0.78, # High Risk
            risk_level='High',
            model_version='1.0'
        )
        # Mock explainability factors
        pred.risk_factors = [
            {'feature': 'attendance_pct', 'label': 'Attendance Rate', 'value': '68.5%', 'impact': 'High', 'impact_score': 0.32},
            {'feature': 'backlogs', 'label': 'Number of Backlogs', 'value': '2', 'impact': 'High', 'impact_score': 0.20},
            {'feature': 'current_cgpa', 'label': 'Current CGPA', 'value': '5.8', 'impact': 'Medium', 'impact_score': 0.15},
            {'feature': 'financial_difficulty', 'label': 'Financial Difficulty Status', 'value': 'Yes', 'impact': 'Medium', 'impact_score': 0.10}
        ]
        db.session.add(pred)
        
        # Seed initial recommendations
        recs = [
            Recommendation(
                student_id=student_profile.id,
                text="Provide attendance counseling. The student's attendance is low (68.5%). Identify personal, transit, or health-related barriers, and establish an attendance improvement contract.",
                risk_factor="attendance_pct"
            ),
            Recommendation(
                student_id=student_profile.id,
                text="Create a backlog-clearing schedule for the 2 active backlogs. Pair the student with a peer tutor or academic mentor.",
                risk_factor="backlogs"
            ),
            Recommendation(
                student_id=student_profile.id,
                text="Refer the student to the college Financial Aid Office. Help them explore emergency bursaries or monthly installment plans for fees.",
                risk_factor="financial_difficulty"
            )
        ]
        for r in recs:
            db.session.add(r)
            
        # Seed counseling session history
        session = CounselingSession(
            student_id=student_profile.id,
            counselor_id=counselor.id,
            session_date=datetime.utcnow() - timedelta(days=5),
            discussion_points="John discussed struggle with commute times causing morning class absences. Also mentioned stress about financial payment deadlines.",
            counselor_notes="John seems motivated but overwhelmed. Financial difficulty is a major stressor.",
            intervention_plan="1. Apply for transport subsidy. 2. Contact finance office for payment plan. 3. Join peer study group.",
            status='Completed'
        )
        db.session.add(session)
        
        # Seed a scheduled upcoming session
        upcoming = CounselingSession(
            student_id=student_profile.id,
            counselor_id=counselor.id,
            session_date=datetime.utcnow() + timedelta(days=3, hours=2),
            discussion_points="Follow-up on study plan and financial aid progress.",
            counselor_notes="",
            intervention_plan="",
            status='Scheduled'
        )
        db.session.add(upcoming)
        db.session.commit()
        
    print("Database seeding completed.")

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000)
