from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from routes.auth import role_required
from models import Student, Prediction, CounselingSession, Recommendation, db
from datetime import datetime

counselor_bp = Blueprint('counselor', __name__)

@counselor_bp.route('/counselor/dashboard')
@login_required
@role_required('counselor')
def dashboard():
    # Show only students assigned to this counselor
    students = Student.query.filter_by(counselor_id=current_user.id).all()
    
    # Calculate risks for assigned students
    student_risks = {}
    total_assigned = len(students)
    high_risk_count = 0
    med_risk_count = 0
    low_risk_count = 0
    unassessed_count = 0
    
    for s in students:
        latest_pred = Prediction.query.filter_by(student_id=s.id).order_by(Prediction.prediction_date.desc()).first()
        if latest_pred:
            student_risks[s.id] = {
                'level': latest_pred.risk_level,
                'probability': f"{latest_pred.risk_probability * 100:.1f}%"
            }
            if latest_pred.risk_level == 'High':
                high_risk_count += 1
            elif latest_pred.risk_level == 'Medium':
                med_risk_count += 1
            else:
                low_risk_count += 1
        else:
            student_risks[s.id] = {
                'level': 'Not Assessed',
                'probability': 'N/A'
            }
            unassessed_count += 1
            
    # Get upcoming sessions for this counselor
    upcoming_sessions = CounselingSession.query.filter(
        CounselingSession.counselor_id == current_user.id,
        CounselingSession.status == 'Scheduled'
    ).order_by(CounselingSession.session_date.asc()).all()
    
    # Pending follow-ups
    pending_followups = CounselingSession.query.filter(
        CounselingSession.counselor_id == current_user.id,
        CounselingSession.status == 'Follow-up Required'
    ).order_by(CounselingSession.session_date.desc()).all()

    return render_template(
        'counselor_dashboard.html',
        students=students,
        student_risks=student_risks,
        total_assigned=total_assigned,
        high_risk_count=high_risk_count,
        med_risk_count=med_risk_count,
        low_risk_count=low_risk_count,
        unassessed_count=unassessed_count,
        upcoming_sessions=upcoming_sessions,
        pending_followups=pending_followups
    )


@counselor_bp.route('/student/<int:id>')
@login_required
@role_required('admin', 'counselor')
def student_details(id):
    student = Student.query.get_or_404(id)
    
    # Check counselor access
    if current_user.role == 'counselor' and student.counselor_id != current_user.id:
        flash("Unauthorized access. This student is not assigned to you.", "danger")
        return redirect(url_for('counselor.dashboard'))
        
    latest_pred = Prediction.query.filter_by(student_id=student.id).order_by(Prediction.prediction_date.desc()).first()
    predictions_history = Prediction.query.filter_by(student_id=student.id).order_by(Prediction.prediction_date.desc()).all()
    recommendations = Recommendation.query.filter_by(student_id=student.id).all()
    sessions = CounselingSession.query.filter_by(student_id=student.id).order_by(CounselingSession.session_date.desc()).all()
    
    # Get list of counselors for dropdown (if admin views details, they can re-assign)
    counselors = User.query.filter_by(role='counselor').all()
    
    return render_template(
        'student_details.html',
        student=student,
        latest_pred=latest_pred,
        predictions_history=predictions_history,
        recommendations=recommendations,
        sessions=sessions,
        counselors=counselors
    )


@counselor_bp.route('/counseling', methods=['GET'])
@login_required
@role_required('admin', 'counselor')
def list_sessions():
    if current_user.role == 'counselor':
        sessions = CounselingSession.query.filter_by(counselor_id=current_user.id).order_by(CounselingSession.session_date.desc()).all()
        students = Student.query.filter_by(counselor_id=current_user.id).all()
    else:
        # Admin can view all sessions
        sessions = CounselingSession.query.order_by(CounselingSession.session_date.desc()).all()
        students = Student.query.all()
        
    return render_template('counseling.html', sessions=sessions, students=students)


@counselor_bp.route('/counseling/add', methods=['POST'])
@login_required
@role_required('admin', 'counselor')
def add_session_note():
    form = request.form
    student_id = form.get('student_id')
    session_id = form.get('session_id') # If updating an existing scheduled session
    
    try:
        session_date_str = form.get('session_date')
        session_date = datetime.strptime(session_date_str, '%Y-%m-%d') if session_date_str else datetime.utcnow()
        
        if session_id:
            # Updating a scheduled session to complete/follow-up
            session = CounselingSession.query.get(session_id)
            if not session:
                flash("Session not found.", "danger")
                return redirect(url_for('counselor.list_sessions'))
                
            session.discussion_points = form.get('discussion_points')
            session.counselor_notes = form.get('counselor_notes')
            session.intervention_plan = form.get('intervention_plan')
            session.status = form.get('status', 'Completed')
            session.session_date = session_date
        else:
            # Creating a new session log
            if not student_id:
                flash("Student must be specified.", "danger")
                return redirect(url_for('counselor.list_sessions'))
                
            session = CounselingSession(
                student_id=int(student_id),
                counselor_id=current_user.id,
                session_date=session_date,
                discussion_points=form.get('discussion_points'),
                counselor_notes=form.get('counselor_notes'),
                intervention_plan=form.get('intervention_plan'),
                status=form.get('status', 'Completed')
            )
            db.session.add(session)
            
        db.session.commit()
        flash("Counseling session saved successfully.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error logging counseling session: {str(e)}", "danger")
        
    if student_id:
        return redirect(url_for('counselor.student_details', id=student_id))
    return redirect(url_for('counselor.list_sessions'))


@counselor_bp.route('/counseling/schedule', methods=['POST'])
@login_required
@role_required('admin', 'counselor')
def schedule_session():
    form = request.form
    student_id = form.get('student_id')
    session_date_str = form.get('session_date')
    
    if not student_id or not session_date_str:
        flash("Student and session date must be specified.", "danger")
        return redirect(url_for('counselor.list_sessions'))
        
    try:
        # Check datetime-local format: YYYY-MM-DDTHH:MM
        session_date = datetime.strptime(session_date_str, '%Y-%m-%dT%H:%M')
        
        new_session = CounselingSession(
            student_id=int(student_id),
            counselor_id=current_user.id,
            session_date=session_date,
            status='Scheduled',
            discussion_points="Upcoming counseling session.",
            counselor_notes="",
            intervention_plan=""
        )
        db.session.add(new_session)
        db.session.commit()
        flash("Counseling session scheduled successfully.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error scheduling session: {str(e)}", "danger")
        
    return redirect(url_for('counselor.student_details', id=student_id))


# API Endpoints
@counselor_bp.route('/api/students', methods=['GET'])
@login_required
@role_required('admin', 'counselor')
def api_list_students():
    students = Student.query.all()
    result = []
    for s in students:
        d = s.to_dict()
        d['id'] = s.id  # Include database primary key for API users
        result.append(d)
    return jsonify(result), 200


@counselor_bp.route('/api/students/<id>', methods=['GET'])
@login_required
@role_required('admin', 'counselor', 'student')
def api_get_student_details(id):
    student = None
    if id.isdigit():
        student = Student.query.get(int(id))
    if not student:
        student = Student.query.filter_by(student_id=id).first()
        
    if not student:
        return jsonify({'status': 'error', 'message': 'Student not found'}), 404
        
    if current_user.role == 'student' and student.user_id != current_user.id:
        return jsonify({'status': 'error', 'message': 'Unauthorized'}), 403
        
    d = student.to_dict()
    d['id'] = student.id
    return jsonify(d), 200


@counselor_bp.route('/api/counseling', methods=['POST'])
@login_required
@role_required('admin', 'counselor')
def api_add_counseling_session():
    data = request.get_json() or {}
    
    student_id_val = data.get('student_id')
    if not student_id_val:
        return jsonify({'status': 'error', 'message': 'student_id is required'}), 400
        
    # Lookup student
    student = None
    if str(student_id_val).isdigit():
        student = Student.query.get(int(student_id_val))
    if not student:
        student = Student.query.filter_by(student_id=str(student_id_val)).first()
        
    if not student:
        return jsonify({'status': 'error', 'message': 'Student not found'}), 404
        
    session_date_str = data.get('session_date')
    try:
        if session_date_str:
            if 'T' in session_date_str:
                session_date = datetime.strptime(session_date_str, '%Y-%m-%dT%H:%M')
            else:
                session_date = datetime.strptime(session_date_str, '%Y-%m-%d')
        else:
            session_date = datetime.utcnow()
    except ValueError as e:
        return jsonify({'status': 'error', 'message': f'Invalid date format: {str(e)}'}), 400
        
    status = data.get('status', 'Completed')
    if status not in ['Scheduled', 'Completed', 'Follow-up Required', 'Closed']:
        return jsonify({'status': 'error', 'message': 'Invalid session status'}), 400
        
    try:
        new_session = CounselingSession(
            student_id=student.id,
            counselor_id=current_user.id,
            session_date=session_date,
            discussion_points=data.get('discussion_points', ''),
            counselor_notes=data.get('counselor_notes', ''),
            intervention_plan=data.get('intervention_plan', ''),
            status=status
        )
        db.session.add(new_session)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Counseling session logged successfully',
            'session': {
                'id': new_session.id,
                'student_id': student.student_id,
                'student_name': student.name,
                'counselor_name': current_user.name,
                'session_date': new_session.session_date.isoformat(),
                'status': new_session.status
            }
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'status': 'error', 'message': f'Database error: {str(e)}'}), 500

