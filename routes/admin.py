from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, Response
from flask_login import login_required, current_user
from routes.auth import role_required
from models import Student, Prediction, CounselingSession, User, db
from werkzeug.security import generate_password_hash
from sqlalchemy import func
from datetime import datetime, timedelta
import csv
import io
import json

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/admin/dashboard')
@login_required
@role_required('admin')
def dashboard():
    return render_template('dashboard.html')


@admin_bp.route('/admin/students')
@login_required
@role_required('admin', 'counselor')
def list_students():
    # Filter/Search implementation
    dept = request.args.get('department', '')
    year = request.args.get('year', '')
    search = request.args.get('search', '')
    
    query = Student.query
    
    if dept:
        query = query.filter(Student.department == dept)
    if year:
        query = query.filter(Student.year == int(year))
    if search:
        query = query.filter(Student.name.ilike(f"%{search}%") | Student.student_id.ilike(f"%{search}%"))
        
    students = query.all()
    counselors = User.query.filter_by(role='counselor').all()
    
    # Calculate latest risk for each student to display in the list
    student_risks = {}
    for student in students:
        latest_pred = Prediction.query.filter_by(student_id=student.id).order_by(Prediction.prediction_date.desc()).first()
        if latest_pred:
            student_risks[student.id] = {
                'level': latest_pred.risk_level,
                'probability': f"{latest_pred.risk_probability * 100:.1f}%"
            }
        else:
            student_risks[student.id] = {
                'level': 'Not Assessed',
                'probability': 'N/A'
            }
            
    return render_template('students.html', students=students, counselors=counselors, student_risks=student_risks, selected_dept=dept, selected_year=year, search_query=search)


@admin_bp.route('/admin/students/add', methods=['POST'])
@login_required
@role_required('admin')
def add_student():
    form = request.form
    try:
        # Check unique student ID
        student_id = form.get('student_id')
        if Student.query.filter_by(student_id=student_id).first():
            flash(f"Student ID {student_id} already exists.", "danger")
            return redirect(url_for('admin.list_students'))
            
        # Create Student User Account if Email is provided
        email = form.get('email')
        user_id = None
        if email:
            if User.query.filter_by(email=email).first():
                flash(f"User email {email} already exists.", "danger")
                return redirect(url_for('admin.list_students'))
                
            new_user = User(
                email=email,
                name=form.get('name'),
                password_hash=generate_password_hash('Student123'), # Default student password
                role='student'
            )
            db.session.add(new_user)
            db.session.commit()
            user_id = new_user.id
            
        # Create Student Record
        new_student = Student(
            student_id=student_id,
            user_id=user_id,
            counselor_id=int(form.get('counselor_id')) if form.get('counselor_id') else None,
            name=form.get('name'),
            age=int(form.get('age', 20)),
            gender=form.get('gender'),
            department=form.get('department'),
            year=int(form.get('year', 1)),
            semester=int(form.get('semester', 1)),
            current_cgpa=float(form.get('current_cgpa', 7.0)),
            prev_cgpa=float(form.get('prev_cgpa', 7.0)),
            backlogs=int(form.get('backlogs', 0)),
            internal_marks=float(form.get('internal_marks', 70.0)),
            assignment_completion=float(form.get('assignment_completion', 80.0)),
            exam_performance=float(form.get('exam_performance', 70.0)),
            attendance_pct=float(form.get('attendance_pct', 85.0)),
            absent_days=int(form.get('absent_days', 10)),
            consecutive_absent_days=int(form.get('consecutive_absent_days', 2)),
            scholarship_status=form.get('scholarship_status', 'No'),
            fee_payment_status=form.get('fee_payment_status', 'Paid'),
            financial_difficulty=form.get('financial_difficulty', 'No'),
            lms_login_freq=int(form.get('lms_login_freq', 10)),
            assignment_submission_rate=float(form.get('assignment_submission_rate', 80.0)),
            extracurricular_participation=form.get('extracurricular_participation', 'No'),
            class_participation=int(form.get('class_participation', 7)),
            library_usage=int(form.get('library_usage', 5)),
            prev_warnings=int(form.get('prev_warnings', 0)),
            disciplinary_issues=form.get('disciplinary_issues', 'No'),
            counseling_history=form.get('counseling_history', 'No'),
            family_support=form.get('family_support', 'High'),
            academic_difficulty=form.get('academic_difficulty', 'No')
        )
        
        db.session.add(new_student)
        db.session.commit()
        
        flash(f"Student {new_student.name} added successfully.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error adding student: {str(e)}", "danger")
        
    return redirect(url_for('admin.list_students'))


@admin_bp.route('/admin/students/edit/<int:id>', methods=['POST'])
@login_required
@role_required('admin')
def edit_student(id):
    student = Student.query.get_or_404(id)
    form = request.form
    try:
        student.name = form.get('name')
        student.age = int(form.get('age', student.age))
        student.gender = form.get('gender')
        student.department = form.get('department')
        student.year = int(form.get('year', student.year))
        student.semester = int(form.get('semester', student.semester))
        student.counselor_id = int(form.get('counselor_id')) if form.get('counselor_id') else None
        
        # Academic
        student.current_cgpa = float(form.get('current_cgpa', student.current_cgpa))
        student.prev_cgpa = float(form.get('prev_cgpa', student.prev_cgpa))
        student.backlogs = int(form.get('backlogs', student.backlogs))
        student.internal_marks = float(form.get('internal_marks', student.internal_marks))
        student.assignment_completion = float(form.get('assignment_completion', student.assignment_completion))
        student.exam_performance = float(form.get('exam_performance', student.exam_performance))
        
        # Attendance
        student.attendance_pct = float(form.get('attendance_pct', student.attendance_pct))
        student.absent_days = int(form.get('absent_days', student.absent_days))
        student.consecutive_absent_days = int(form.get('consecutive_absent_days', student.consecutive_absent_days))
        
        # Financial
        student.scholarship_status = form.get('scholarship_status')
        student.fee_payment_status = form.get('fee_payment_status')
        student.financial_difficulty = form.get('financial_difficulty')
        
        # Engagement
        student.lms_login_freq = int(form.get('lms_login_freq', student.lms_login_freq))
        student.assignment_submission_rate = float(form.get('assignment_submission_rate', student.assignment_submission_rate))
        student.extracurricular_participation = form.get('extracurricular_participation')
        student.class_participation = int(form.get('class_participation', student.class_participation))
        student.library_usage = int(form.get('library_usage', student.library_usage))
        
        # Behavioral
        student.prev_warnings = int(form.get('prev_warnings', student.prev_warnings))
        student.disciplinary_issues = form.get('disciplinary_issues')
        student.counseling_history = form.get('counseling_history')
        student.family_support = form.get('family_support')
        student.academic_difficulty = form.get('academic_difficulty')
        
        db.session.commit()
        flash(f"Student {student.name} updated successfully.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error updating student: {str(e)}", "danger")
        
    return redirect(url_for('admin.list_students'))


@admin_bp.route('/admin/students/delete/<int:id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_student(id):
    student = Student.query.get_or_404(id)
    try:
        # Delete student record
        name = student.name
        user_id = student.user_id
        
        db.session.delete(student)
        
        # Delete linked user account if it exists
        if user_id:
            user = User.query.get(user_id)
            if user:
                db.session.delete(user)
                
        db.session.commit()
        flash(f"Student {name} deleted successfully.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error deleting student: {str(e)}", "danger")
        
    return redirect(url_for('admin.list_students'))


@admin_bp.route('/admin/counselors', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def manage_counselors():
    if request.method == 'POST':
        email = request.form.get('email')
        name = request.form.get('name')
        password = request.form.get('password', 'Counselor123') # Default password
        
        if User.query.filter_by(email=email).first():
            flash("User with this email already exists.", "danger")
        else:
            try:
                new_counselor = User(
                    email=email,
                    name=name,
                    password_hash=generate_password_hash(password),
                    role='counselor'
                )
                db.session.add(new_counselor)
                db.session.commit()
                flash(f"Counselor {name} registered successfully.", "success")
            except Exception as e:
                db.session.rollback()
                flash(f"Error creating counselor: {str(e)}", "danger")
                
        return redirect(url_for('admin.manage_counselors'))
        
    counselors = User.query.filter_by(role='counselor').all()
    # Count students assigned to each counselor
    counselor_stats = {}
    for c in counselors:
        counselor_stats[c.id] = Student.query.filter_by(counselor_id=c.id).count()
        
    return render_template('counselors.html', counselors=counselors, stats=counselor_stats)


@admin_bp.route('/admin/reports')
@login_required
@role_required('admin')
def reports():
    return render_template('reports.html')


@admin_bp.route('/admin/reports/export/<report_type>')
@login_required
@role_required('admin')
def export_csv(report_type):
    output = io.StringIO()
    writer = csv.writer(output)
    
    filename = f"report_{report_type}_{datetime.utcnow().strftime('%Y%m%d')}.csv"
    
    if report_type == 'all_risk':
        writer.writerow(['Student ID', 'Name', 'Department', 'Year', 'CGPA', 'Attendance %', 'Latest Risk Level', 'Probability'])
        students = Student.query.all()
        for student in students:
            latest_pred = Prediction.query.filter_by(student_id=student.id).order_by(Prediction.prediction_date.desc()).first()
            risk = latest_pred.risk_level if latest_pred else 'Not Assessed'
            prob = f"{latest_pred.risk_probability * 100:.1f}%" if latest_pred else 'N/A'
            writer.writerow([student.student_id, student.name, student.department, student.year, student.current_cgpa, student.attendance_pct, risk, prob])
            
    elif report_type == 'high_risk':
        writer.writerow(['Student ID', 'Name', 'Department', 'Year', 'CGPA', 'Attendance %', 'Risk Probability'])
        students = Student.query.all()
        for student in students:
            latest_pred = Prediction.query.filter_by(student_id=student.id).order_by(Prediction.prediction_date.desc()).first()
            if latest_pred and latest_pred.risk_level == 'High':
                writer.writerow([student.student_id, student.name, student.department, student.year, student.current_cgpa, student.attendance_pct, f"{latest_pred.risk_probability * 100:.1f}%"])
                
    elif report_type == 'counseling':
        writer.writerow(['Session Date', 'Student ID', 'Student Name', 'Counselor', 'Discussion Points', 'Intervention Plan', 'Status'])
        sessions = CounselingSession.query.order_by(CounselingSession.session_date.desc()).all()
        for s in sessions:
            writer.writerow([s.session_date.strftime('%Y-%m-%d'), s.student.student_id, s.student.name, s.counselor.name, s.discussion_points, s.intervention_plan, s.status])
            
    elif report_type == 'predictions':
        writer.writerow(['Prediction Date', 'Student ID', 'Student Name', 'Risk Level', 'Probability', 'Model Version'])
        preds = Prediction.query.order_by(Prediction.prediction_date.desc()).all()
        for p in preds:
            writer.writerow([p.prediction_date.strftime('%Y-%m-%d %H:%M:%S'), p.student.student_id, p.student.name, p.risk_level, f"{p.risk_probability * 100:.1f}%", p.model_version])
            
    else:
        return "Invalid report type", 400
        
    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-disposition": f"attachment; filename={filename}"}
    )


@admin_bp.route('/high-risk-students')
@login_required
@role_required('admin', 'counselor')
def high_risk_queue():
    # Render page for high risk student list
    return render_template('high_risk.html')


# Dashboard and Queue API Endpoints
@admin_bp.route('/api/dashboard-stats')
@login_required
def api_dashboard_stats():
    """Retrieve aggregations for dashboard rendering."""
    # Subquery for latest prediction date per student
    subquery = db.session.query(
        Prediction.student_id,
        func.max(Prediction.prediction_date).label('max_date')
    ).group_by(Prediction.student_id).subquery()
    
    # Latest predictions for all students
    latest_preds = db.session.query(Prediction).join(
        subquery,
        (Prediction.student_id == subquery.c.student_id) & 
        (Prediction.prediction_date == subquery.c.max_date)
    ).all()
    
    # Count totals
    total_students = Student.query.count()
    low_risk = sum(1 for p in latest_preds if p.risk_level == 'Low')
    med_risk = sum(1 for p in latest_preds if p.risk_level == 'Medium')
    high_risk = sum(1 for p in latest_preds if p.risk_level == 'High')
    unassessed = total_students - (low_risk + med_risk + high_risk)
    
    # Students requiring counseling: High-risk or Medium-risk students who don't have completed sessions
    high_med_student_ids = [p.student_id for p in latest_preds if p.risk_level in ['High', 'Medium']]
    
    completed_sessions_sub = db.session.query(CounselingSession.student_id).filter(
        CounselingSession.status == 'Completed'
    ).distinct().subquery()
    
    req_counseling = db.session.query(Student).filter(
        Student.id.in_(high_med_student_ids),
        ~Student.id.in_(completed_sessions_sub)
    ).count()
    
    # Recent Predictions
    recent_preds_query = Prediction.query.order_by(Prediction.prediction_date.desc()).limit(5).all()
    recent_predictions = []
    for rp in recent_preds_query:
        recent_predictions.append({
            'student_id': rp.student.student_id,
            'name': rp.student.name,
            'risk_level': rp.risk_level,
            'probability': rp.risk_probability,
            'date': rp.prediction_date.strftime('%Y-%m-%d %H:%M')
        })
        
    # Department risk distribution
    dept_distribution = {}
    students = Student.query.all()
    student_latest_risk = {p.student_id: p.risk_level for p in latest_preds}
    
    for s in students:
        dept = s.department
        if dept not in dept_distribution:
            dept_distribution[dept] = {'Low': 0, 'Medium': 0, 'High': 0, 'Unassessed': 0}
            
        risk = student_latest_risk.get(s.id, 'Unassessed')
        dept_distribution[dept][risk] += 1
        
    # CGPA/Attendance Scatter Data (latest prediction vs attendance & CGPA)
    scatter_data = []
    for s in students:
        latest_p = next((p for p in latest_preds if p.student_id == s.id), None)
        prob = latest_p.risk_probability * 100 if latest_p else 0
        scatter_data.append({
            'name': s.name,
            'cgpa': s.current_cgpa,
            'attendance': s.attendance_pct,
            'risk_prob': prob,
            'risk_level': latest_p.risk_level if latest_p else 'Unassessed'
        })
        
    # Monthly predictions/counseling trend (last 6 months)
    months = []
    predictions_trend = []
    counseling_trend = []
    
    for i in range(5, -1, -1):
        target_date = datetime.utcnow() - timedelta(days=i*30)
        month_label = target_date.strftime('%B')
        months.append(month_label)
        
        # Count predictions in this month
        start_date = datetime(target_date.year, target_date.month, 1)
        if target_date.month == 12:
            end_date = datetime(target_date.year + 1, 1, 1)
        else:
            end_date = datetime(target_date.year, target_date.month + 1, 1)
            
        p_count = Prediction.query.filter(Prediction.prediction_date >= start_date, Prediction.prediction_date < end_date).count()
        c_count = CounselingSession.query.filter(CounselingSession.session_date >= start_date, CounselingSession.session_date < end_date).count()
        
        predictions_trend.append(p_count)
        counseling_trend.append(c_count)
        
    return jsonify({
        'total_students': total_students,
        'low_risk': low_risk,
        'medium_risk': med_risk,
        'high_risk': high_risk,
        'unassessed': unassessed,
        'requiring_counseling': req_counseling,
        'recent_predictions': recent_predictions,
        'dept_distribution': dept_distribution,
        'scatter_data': scatter_data,
        'trends': {
            'months': months,
            'predictions': predictions_trend,
            'counseling': counseling_trend
        }
    }), 200


@admin_bp.route('/api/high-risk-students')
@login_required
def api_high_risk_students():
    """Retrieve only high-risk students with details."""
    subquery = db.session.query(
        Prediction.student_id,
        func.max(Prediction.prediction_date).label('max_date')
    ).group_by(Prediction.student_id).subquery()
    
    latest_high_preds = db.session.query(Prediction).join(
        subquery,
        (Prediction.student_id == subquery.c.student_id) & 
        (Prediction.prediction_date == subquery.c.max_date)
    ).filter(Prediction.risk_level == 'High').all()
    
    result = []
    for pred in latest_high_preds:
        s = pred.student
        result.append({
            'db_id': s.id,
            'student_id': s.student_id,
            'name': s.name,
            'department': s.department,
            'cgpa': s.current_cgpa,
            'attendance': s.attendance_pct,
            'risk_level': pred.risk_level,
            'probability': f"{pred.risk_probability * 100:.1f}%"
        })
        
    return jsonify(result), 200
