def generate_recommendations(student_dict, explanations):
    """
    Generate rule-based counseling recommendations based on the student's raw data 
    and identified risk explanations.
    
    Parameters:
    - student_dict: dict of student attributes
    - explanations: list of dicts from explain_prediction()
    
    Returns:
    - list of dicts: [{'risk_factor': 'category', 'text': 'recommendation text'}]
    """
    recommendations = []
    
    # Track which factors are high/medium risk
    high_med_factors = {exp['feature']: exp['impact'] for exp in explanations if exp['impact'] in ['High', 'Medium']}
    
    # 1. Attendance Recommendation
    attendance_pct = student_dict.get('attendance_pct', 100)
    if attendance_pct < 75.0 or 'attendance_pct' in high_med_factors:
        recommendations.append({
            'risk_factor': 'Attendance Rate',
            'text': f"Provide attendance counseling. The student's attendance is low ({attendance_pct}%). Identify personal, transit, or health-related barriers, and establish an attendance improvement contract aiming for at least 80% attendance."
        })
    elif attendance_pct < 85.0:
        recommendations.append({
            'risk_factor': 'Attendance Rate',
            'text': "Send a friendly warning notification about declining attendance. Encourage class participation and check if they need support for missing coursework."
        })
        
    # 2. CGPA & Backlogs Recommendation
    current_cgpa = student_dict.get('current_cgpa', 10)
    backlogs = student_dict.get('backlogs', 0)
    academic_difficulty = student_dict.get('academic_difficulty', 'No')
    
    if current_cgpa < 6.0 or backlogs > 0 or 'current_cgpa' in high_med_factors or 'backlogs' in high_med_factors:
        recs = []
        if backlogs > 0:
            recs.append(f"Create a backlog-clearing schedule for the {backlogs} active backlog(s). Provide subject-specific remedial worksheets.")
        if current_cgpa < 6.0:
            recs.append(f"Pair the student with a peer tutor or academic mentor. Schedule weekly check-ins to monitor course understanding.")
        if academic_difficulty == 'Yes':
            recs.append("Recommend that the student consults with course coordinators during office hours for core subjects.")
            
        combined_text = " ".join(recs) if recs else "Assign academic mentoring and design a weekly study schedule."
        recommendations.append({
            'risk_factor': 'Academic Performance',
            'text': combined_text
        })
        
    # 3. Financial Difficulty Recommendation
    financial_difficulty = student_dict.get('financial_difficulty', 'No')
    fee_payment_status = student_dict.get('fee_payment_status', 'Paid')
    
    if financial_difficulty == 'Yes' or fee_payment_status in ['Unpaid', 'Partial'] or 'financial_difficulty' in high_med_factors:
        payment_text = ""
        if fee_payment_status == 'Unpaid':
            payment_text = " Note that fee status is currently unpaid."
        elif fee_payment_status == 'Partial':
            payment_text = " Note that fee status is currently partially paid."
            
        recommendations.append({
            'risk_factor': 'Financial Indicators',
            'text': f"Refer the student to the college Financial Aid Office. Help them explore emergency bursaries, work-study options, or monthly installment plans for fees.{payment_text}"
        })
        
    # 4. Engagement Recommendation
    lms_login_freq = student_dict.get('lms_login_freq', 10)
    assignment_completion = student_dict.get('assignment_completion', 100)
    
    if lms_login_freq < 6 or assignment_completion < 70.0 or 'lms_login_freq' in high_med_factors or 'assignment_completion' in high_med_factors:
        recommendations.append({
            'risk_factor': 'Digital & Class Engagement',
            'text': f"Encourage digital LMS portal interaction. Currently, LMS activity is low ({lms_login_freq} times/week) or assignment completion is lacking ({assignment_completion}%). Help the student set calendar alerts for coursework deadlines."
        })
        
    # 5. Emotional / Support recommendation
    family_support = student_dict.get('family_support', 'High')
    disciplinary_issues = student_dict.get('disciplinary_issues', 'No')
    
    if family_support == 'Low' or disciplinary_issues == 'Yes':
        recs = []
        if family_support == 'Low':
            recs.append("Provide supportive active listening. Suggest joining student-led study groups or peer networks to boost their local support system.")
        if disciplinary_issues == 'Yes':
            recs.append("Address the recent disciplinary issue through a constructive, non-punitive dialogue to understand the underlying behavioral triggers.")
        
        recommendations.append({
            'risk_factor': 'Social & Behavioral Support',
            'text': " ".join(recs)
        })
        
    # 6. Fallback or general recommendation if no risk factors are prominent
    if not recommendations:
        recommendations.append({
            'risk_factor': 'General Wellness',
            'text': "Acknowledge the student's solid performance. Encourage them to maintain their positive habits, check on their general career counseling requirements, and offer optional skill-building workshops."
        })
        
    return recommendations
