from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from routes.auth import role_required
from models import Student, Prediction, CounselingSession, Recommendation, User, db
from werkzeug.security import generate_password_hash

student_bp = Blueprint('student', __name__)

@student_bp.route('/student/dashboard')
@login_required
@role_required('student')
def dashboard():
    # Find student profile linked to the logged-in user
    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        flash("Student profile not found. Please contact the administrator.", "danger")
        return redirect(url_for('auth.logout'))
        
    latest_pred = Prediction.query.filter_by(student_id=student.id).order_by(Prediction.prediction_date.desc()).first()
    recommendations = Recommendation.query.filter_by(student_id=student.id).all()
    
    # Upcoming sessions
    sessions = CounselingSession.query.filter_by(student_id=student.id).order_by(CounselingSession.session_date.desc()).all()
    upcoming_sessions = [s for s in sessions if s.status == 'Scheduled']
    completed_sessions = [s for s in sessions if s.status in ['Completed', 'Closed']]
    
    return render_template(
        'student_dashboard.html',
        student=student,
        latest_pred=latest_pred,
        recommendations=recommendations,
        upcoming_sessions=upcoming_sessions,
        completed_sessions=completed_sessions
    )

@student_bp.route('/student/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """Allow any logged-in user to see and update their profile details (such as password)."""
    student = None
    if current_user.role == 'student':
        student = Student.query.filter_by(user_id=current_user.id).first()
        
    if request.method == 'POST':
        # Password update
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if not current_password or not new_password or not confirm_password:
            flash("All password fields are required.", "danger")
            return redirect(url_for('student.profile'))
            
        from werkzeug.security import check_password_hash
        if not check_password_hash(current_user.password_hash, current_password):
            flash("Incorrect current password.", "danger")
            return redirect(url_for('student.profile'))
            
        if new_password != confirm_password:
            flash("New passwords do not match.", "danger")
            return redirect(url_for('student.profile'))
            
        try:
            current_user.password_hash = generate_password_hash(new_password)
            db.session.commit()
            flash("Password updated successfully.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Error updating password: {str(e)}", "danger")
            
        return redirect(url_for('student.profile'))
        
    return render_template('profile.html', student=student)
