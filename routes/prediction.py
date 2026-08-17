from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from routes.auth import role_required
from models import Student, Prediction, Recommendation, db
from ml.predict import predict_dropout
from utils.explainability import explain_prediction
from utils.recommendations import generate_recommendations
from datetime import datetime

prediction_bp = Blueprint('prediction', __name__)

@prediction_bp.route('/prediction', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'counselor')
def run_prediction():
    student_id = request.args.get('student_id')
    student_data = None
    
    if student_id:
        student_data = Student.query.filter_by(student_id=student_id).first()
        if not student_data:
            flash(f"Student with ID {student_id} not found.", "warning")
            
    if request.method == 'POST':
        # Retrieve form data
        form_data = request.form.to_dict()
        
        # Verify required numeric and categorical fields
        try:
            # Reconstruct dict with appropriate types
            student_dict = {
                'age': int(form_data.get('age', 20)),
                'gender': form_data.get('gender', 'Male'),
                'department': form_data.get('department', 'Computer Science'),
                'year': int(form_data.get('year', 1)),
                'semester': int(form_data.get('semester', 1)),
                'current_cgpa': float(form_data.get('current_cgpa', 7.0)),
                'prev_cgpa': float(form_data.get('prev_cgpa', 7.0)),
                'backlogs': int(form_data.get('backlogs', 0)),
                'internal_marks': float(form_data.get('internal_marks', 70.0)),
                'assignment_completion': float(form_data.get('assignment_completion', 80.0)),
                'exam_performance': float(form_data.get('exam_performance', 70.0)),
                'attendance_pct': float(form_data.get('attendance_pct', 85.0)),
                'absent_days': int(form_data.get('absent_days', 10)),
                'consecutive_absent_days': int(form_data.get('consecutive_absent_days', 2)),
                'scholarship_status': form_data.get('scholarship_status', 'No'),
                'fee_payment_status': form_data.get('fee_payment_status', 'Paid'),
                'financial_difficulty': form_data.get('financial_difficulty', 'No'),
                'lms_login_freq': int(form_data.get('lms_login_freq', 10)),
                'assignment_submission_rate': float(form_data.get('assignment_submission_rate', 80.0)),
                'extracurricular_participation': form_data.get('extracurricular_participation', 'No'),
                'class_participation': int(form_data.get('class_participation', 7)),
                'library_usage': int(form_data.get('library_usage', 5)),
                'prev_warnings': int(form_data.get('prev_warnings', 0)),
                'disciplinary_issues': form_data.get('disciplinary_issues', 'No'),
                'counseling_history': form_data.get('counseling_history', 'No'),
                'family_support': form_data.get('family_support', 'High'),
                'academic_difficulty': form_data.get('academic_difficulty', 'No')
            }
        except ValueError as e:
            flash(f"Data entry error: Invalid input data types. {str(e)}", "danger")
            return redirect(url_for('prediction.run_prediction', student_id=student_id))
            
        # Run ML model
        try:
            prediction_res = predict_dropout(student_dict)
        except Exception as e:
            flash(f"ML Model error: Could not load or run prediction. Have you trained the model? Details: {str(e)}", "danger")
            return redirect(url_for('prediction.run_prediction', student_id=student_id))
            
        prob = prediction_res['risk_probability']
        prob_pct = prediction_res['risk_probability_pct']
        risk_level = prediction_res['risk_level']
        
        # Explain prediction
        explanations = explain_prediction(prediction_res)
        
        # Recommendations
        recs = generate_recommendations(student_dict, explanations)
        
        # Save to DB if student ID matches an existing student
        db_student = None
        form_student_id = form_data.get('student_id_val')
        if form_student_id:
            db_student = Student.query.filter_by(student_id=form_student_id).first()
            if db_student:
                # Store prediction record
                pred_record = Prediction(
                    student_id=db_student.id,
                    risk_probability=prob,
                    risk_level=risk_level,
                    model_version="1.0"
                )
                pred_record.risk_factors = explanations
                db.session.add(pred_record)
                
                # Update recommendations
                # Clear old recommendations for this student
                Recommendation.query.filter_by(student_id=db_student.id).delete()
                for r in recs:
                    rec_record = Recommendation(
                        student_id=db_student.id,
                        text=r['text'],
                        risk_factor=r['risk_factor']
                    )
                    db.session.add(rec_record)
                    
                db.session.commit()
                
        return render_template(
            'prediction_result.html',
            risk_level=risk_level,
            risk_probability=prob_pct,
            explanations=explanations,
            recommendations=recs,
            student_id=form_student_id,
            student_name=form_data.get('student_name', 'Manual Entry Student'),
            student_data=student_dict,
            db_student=db_student
        )
        
    return render_template('prediction.html', student=student_data)


# API Endpoints
@prediction_bp.route('/api/predict', methods=['POST'])
def api_predict():
    data = request.get_json() or {}
    try:
        # Check for required properties (fall back to default values if missing)
        student_dict = {
            'age': int(data.get('age', 20)),
            'gender': data.get('gender', 'Male'),
            'department': data.get('department', 'Computer Science'),
            'year': int(data.get('year', 1)),
            'semester': int(data.get('semester', 1)),
            'current_cgpa': float(data.get('current_cgpa', 7.0)),
            'prev_cgpa': float(data.get('prev_cgpa', 7.0)),
            'backlogs': int(data.get('backlogs', 0)),
            'internal_marks': float(data.get('internal_marks', 70.0)),
            'assignment_completion': float(data.get('assignment_completion', 80.0)),
            'exam_performance': float(data.get('exam_performance', 70.0)),
            'attendance_pct': float(data.get('attendance_pct', 85.0)),
            'absent_days': int(data.get('absent_days', 10)),
            'consecutive_absent_days': int(data.get('consecutive_absent_days', 2)),
            'scholarship_status': data.get('scholarship_status', 'No'),
            'fee_payment_status': data.get('fee_payment_status', 'Paid'),
            'financial_difficulty': data.get('financial_difficulty', 'No'),
            'lms_login_freq': int(data.get('lms_login_freq', 10)),
            'assignment_submission_rate': float(data.get('assignment_submission_rate', 80.0)),
            'extracurricular_participation': data.get('extracurricular_participation', 'No'),
            'class_participation': int(data.get('class_participation', 7)),
            'library_usage': int(data.get('library_usage', 5)),
            'prev_warnings': int(data.get('prev_warnings', 0)),
            'disciplinary_issues': data.get('disciplinary_issues', 'No'),
            'counseling_history': data.get('counseling_history', 'No'),
            'family_support': data.get('family_support', 'High'),
            'academic_difficulty': data.get('academic_difficulty', 'No')
        }
        
        prediction_res = predict_dropout(student_dict)
        explanations = explain_prediction(prediction_res)
        recs = generate_recommendations(student_dict, explanations)
        
        # Prepare clean JSON output
        result = {
            'status': 'success',
            'prediction': {
                'risk_probability': prediction_res['risk_probability'],
                'risk_probability_pct': prediction_res['risk_probability_pct'],
                'risk_level': prediction_res['risk_level']
            },
            'explanations': [
                {
                    'feature': exp['feature'],
                    'label': exp['label'],
                    'value': exp['value'],
                    'impact': exp['impact'],
                    'score': exp['impact_score']
                } for exp in explanations
            ],
            'recommendations': recs
        }
        return jsonify(result), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 400


@prediction_bp.route('/api/predictions/<student_id>', methods=['GET'])
@login_required
def api_predictions_history(student_id):
    """API endpoint to get prediction history for a student."""
    student = Student.query.filter_by(student_id=student_id).first()
    if not student:
        return jsonify({'status': 'error', 'message': 'Student not found'}), 404
        
    # Check permissions (student can only access their own history)
    if current_user.role == 'student' and student.user_id != current_user.id:
        return jsonify({'status': 'error', 'message': 'Unauthorized'}), 403
        
    history = Prediction.query.filter_by(student_id=student.id).order_by(Prediction.prediction_date.desc()).all()
    
    history_list = []
    for pred in history:
        history_list.append({
            'prediction_date': pred.prediction_date.isoformat(),
            'risk_probability': pred.risk_probability,
            'risk_probability_pct': pred.risk_probability * 100,
            'risk_level': pred.risk_level,
            'risk_factors': pred.risk_factors,
            'model_version': pred.model_version
        })
        
    return jsonify({
        'student_id': student_id,
        'student_name': student.name,
        'history': history_list
    }), 200
