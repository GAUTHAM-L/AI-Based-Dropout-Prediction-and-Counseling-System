import json
import pytest
from models import db, Student, Prediction, CounselingSession

def test_api_predict_success(client):
    # Prepare realistic student data payload
    student_payload = {
        'age': 20,
        'gender': 'Male',
        'department': 'Computer Science',
        'year': 2,
        'semester': 3,
        'current_cgpa': 5.5,
        'prev_cgpa': 6.0,
        'backlogs': 2,
        'internal_marks': 50.0,
        'assignment_completion': 60.0,
        'exam_performance': 52.0,
        'attendance_pct': 65.0,
        'absent_days': 30,
        'consecutive_absent_days': 6,
        'scholarship_status': 'No',
        'fee_payment_status': 'Unpaid',
        'financial_difficulty': 'Yes',
        'lms_login_freq': 3,
        'assignment_submission_rate': 60.0,
        'extracurricular_participation': 'No',
        'class_participation': 3,
        'library_usage': 1,
        'prev_warnings': 1,
        'disciplinary_issues': 'No',
        'counseling_history': 'No',
        'family_support': 'Low',
        'academic_difficulty': 'Yes'
    }
    
    response = client.post('/api/predict', 
                           data=json.dumps(student_payload), 
                           content_type='application/json')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'success'
    assert 'prediction' in data
    assert 'risk_probability' in data['prediction']
    assert 'risk_level' in data['prediction']
    assert data['prediction']['risk_level'] in ['Low', 'Medium', 'High']
    assert 'explanations' in data
    assert 'recommendations' in data
    
    # Check that high risk factors are listed in explanations
    exps = data['explanations']
    assert len(exps) > 0
    assert any(exp['feature'] == 'attendance_pct' for exp in exps)
    assert any(exp['feature'] == 'backlogs' for exp in exps)

def test_api_predict_invalid_data(client):
    # Missing/invalid data types (current_cgpa as string that can't convert to float)
    bad_payload = {
        'current_cgpa': 'extremely_low',
        'attendance_pct': 'none'
    }
    response = client.post('/api/predict', 
                           data=json.dumps(bad_payload), 
                           content_type='application/json')
    assert response.status_code == 400
    data = json.loads(response.data)
    assert data['status'] == 'error'

def test_api_list_students_protection(client):
    # Anonymous request should return redirect to login due to @login_required
    response = client.get('/api/students')
    assert response.status_code == 302 # Redirect to login

def test_api_list_students_authorized(client, auth_client):
    # Log in as counselor
    auth_client.login(email='test_counselor@example.com', password='Password123')
    response = client.get('/api/students')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert isinstance(data, list)
    assert len(data) > 0
    # Check that database ID is included in API response
    stu_9999 = next((s for s in data if s['student_id'] == 'STU9999'), None)
    assert stu_9999 is not None
    assert 'id' in stu_9999

def test_api_get_student_details(client, auth_client):
    auth_client.login(email='test_counselor@example.com', password='Password123')
    # Lookup by student_id code
    response = client.get('/api/students/STU9999')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['name'] == 'Test Student'
    assert data['current_cgpa'] == 8.2
    
    # Lookup by database integer ID
    db_id = data['id']
    response_db = client.get(f'/api/students/{db_id}')
    assert response_db.status_code == 200
    data_db = json.loads(response_db.data)
    assert data_db['student_id'] == 'STU9999'

def test_api_get_student_unauthorized_role(client, auth_client):
    # Log in as student
    auth_client.login(email='test_student@example.com', password='Password123')
    # Students cannot see list of all students
    response = client.get('/api/students')
    assert response.status_code == 403 # Forbidden (role_required enforcement)

def test_api_get_student_own_record(client, auth_client, app):
    auth_client.login(email='test_student@example.com', password='Password123')
    # Student can query their own details
    response = client.get('/api/students/STU9999')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['name'] == 'Test Student'

def test_api_get_student_other_record(client, auth_client, app):
    # Let's seed another student profile not owned by test_student
    with app.app_context():
        other_student = Student(
            student_id='STU8888',
            name='Other Student',
            age=20,
            gender='Female',
            department='Computer Science',
            year=1,
            semester=1,
            current_cgpa=9.0,
            prev_cgpa=9.0,
            backlogs=0,
            internal_marks=90.0,
            assignment_completion=90.0,
            exam_performance=90.0,
            attendance_pct=95.0,
            absent_days=1,
            consecutive_absent_days=0,
            scholarship_status='No',
            fee_payment_status='Paid',
            financial_difficulty='No',
            lms_login_freq=15,
            assignment_submission_rate=95.0,
            extracurricular_participation='No',
            class_participation=9,
            library_usage=5,
            prev_warnings=0,
            disciplinary_issues='No',
            counseling_history='No',
            family_support='High',
            academic_difficulty='No'
        )
        db.session.add(other_student)
        db.session.commit()
        
    auth_client.login(email='test_student@example.com', password='Password123')
    # Student attempts to query other student STU8888
    response = client.get('/api/students/STU8888')
    assert response.status_code == 403 # Forbidden for student role

def test_api_predictions_history(client, auth_client, app):
    # Create prediction record for STU9999
    with app.app_context():
        student = Student.query.filter_by(student_id='STU9999').first()
        pred = Prediction(
            student_id=student.id,
            risk_probability=0.25,
            risk_level='Low',
            model_version='1.0'
        )
        db.session.add(pred)
        db.session.commit()
        
    auth_client.login(email='test_counselor@example.com', password='Password123')
    response = client.get('/api/predictions/STU9999')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['student_id'] == 'STU9999'
    assert len(data['history']) == 1
    assert data['history'][0]['risk_level'] == 'Low'

def test_api_add_counseling_session(client, auth_client, app):
    auth_client.login(email='test_counselor@example.com', password='Password123')
    
    payload = {
        'student_id': 'STU9999',
        'session_date': '2026-08-20',
        'discussion_points': 'API tested discussion points',
        'counselor_notes': 'API notes',
        'intervention_plan': 'Follow-up in one week',
        'status': 'Follow-up Required'
    }
    
    response = client.post('/api/counseling',
                           data=json.dumps(payload),
                           content_type='application/json')
    assert response.status_code == 201
    data = json.loads(response.data)
    assert data['status'] == 'success'
    assert data['session']['student_id'] == 'STU9999'
    assert data['session']['status'] == 'Follow-up Required'
    
    # Confirm DB insertion
    with app.app_context():
        session = CounselingSession.query.filter_by(discussion_points='API tested discussion points').first()
        assert session is not None
        assert session.status == 'Follow-up Required'
        assert session.counselor_notes == 'API notes'
        assert session.student.student_id == 'STU9999'
