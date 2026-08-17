import os
import csv
import random
import pandas as pd
import numpy as np

def generate_synthetic_data(num_records=1000):
    # Set random seed for reproducibility
    random.seed(42)
    np.random.seed(42)
    
    departments = ['Computer Science', 'Information Technology', 'Electronics', 'Mechanical', 'Civil']
    genders = ['Male', 'Female']
    yes_no = ['Yes', 'No']
    fee_statuses = ['Paid', 'Unpaid', 'Partial']
    family_supports = ['High', 'Medium', 'Low']
    
    first_names_m = ['Aarav', 'Vihaan', 'Aditya', 'Arjun', 'Sai', 'Krishna', 'Ishaan', 'Shaurya', 'Kabir', 'Rohan']
    first_names_f = ['Ananya', 'Diya', 'Sanya', 'Priya', 'Aadhya', 'Kiara', 'Isha', 'Meera', 'Riya', 'Neha']
    last_names = ['Sharma', 'Verma', 'Gupta', 'Patel', 'Reddy', 'Kumar', 'Singh', 'Joshi', 'Mehta', 'Nair']
    
    records = []
    
    for i in range(1, num_records + 1):
        gender = random.choice(genders)
        first_name = random.choice(first_names_m) if gender == 'Male' else random.choice(first_names_f)
        last_name = random.choice(last_names)
        name = f"{first_name} {last_name}"
        
        student_id = f"STU{1000 + i}"
        age = random.randint(18, 24)
        dept = random.choice(departments)
        
        # Academic details
        year = random.randint(1, 4)
        semester = (year * 2) - random.choice([0, 1])
        
        # Core academic predictors (correlated)
        # Higher current CGPA correlates with higher prev CGPA, fewer backlogs, higher internal marks, and attendance
        base_grade = np.random.beta(5, 2)  # Skewed towards higher grades (mean ~0.71)
        current_cgpa = round(4.0 + base_grade * 6.0, 2)  # Scale to 4.0 - 10.0
        
        # Prev CGPA is close to current CGPA with some fluctuation
        prev_cgpa = round(min(10.0, max(4.0, current_cgpa + np.random.normal(0, 0.4))), 2)
        
        # Backlogs: lower CGPA means higher probability of backlogs
        if current_cgpa < 5.5:
            backlogs = random.randint(1, 5)
        elif current_cgpa < 6.5:
            backlogs = random.choice([0, 1, 2])
        else:
            backlogs = 0
            
        # Attendance: correlated with CGPA but with some independence
        attendance_base = base_grade * 0.6 + np.random.beta(5, 2) * 0.4
        attendance_pct = round(45.0 + attendance_base * 55.0, 1)  # Scale to 45% - 100%
        attendance_pct = min(100.0, max(0.0, attendance_pct))
        
        # Absent days derived from attendance
        total_working_days = 90
        absent_days = int(round(total_working_days * (1 - (attendance_pct / 100.0))))
        
        # Consecutive absent days
        if absent_days > 15:
            consecutive_absent_days = random.randint(3, min(12, absent_days))
        elif absent_days > 5:
            consecutive_absent_days = random.randint(1, min(5, absent_days))
        else:
            consecutive_absent_days = random.randint(0, absent_days)
            
        # Internal marks and exam performance
        internal_marks = round(min(100.0, max(30.0, current_cgpa * 10 + np.random.normal(0, 5))), 1)
        exam_performance = round(min(100.0, max(30.0, current_cgpa * 9.5 + np.random.normal(0, 6))), 1)
        
        # Assignment completion percentage
        assignment_completion = round(min(100.0, max(20.0, attendance_pct * 0.9 + np.random.normal(0, 8))), 1)
        
        # Engagement metrics
        lms_login_freq = int(max(0, min(35, attendance_pct * 0.25 + np.random.normal(0, 4))))
        assignment_submission_rate = round(min(100.0, max(20.0, assignment_completion + np.random.normal(0, 5))), 1)
        class_participation = int(max(1, min(10, current_cgpa * 0.9 + np.random.normal(0, 1))))
        library_usage = int(max(0, min(25, (10 - current_cgpa) * 2 + random.randint(0, 8)))) # High library usage for medium/low students sometimes
        
        extracurricular_participation = random.choice(yes_no)
        
        # Financial markers
        financial_difficulty = random.choices(['Yes', 'No'], weights=[0.25, 0.75])[0]
        
        if financial_difficulty == 'Yes':
            scholarship_status = random.choices(['Yes', 'No'], weights=[0.3, 0.7])[0]
            fee_payment_status = random.choices(['Paid', 'Unpaid', 'Partial'], weights=[0.2, 0.5, 0.3])[0]
        else:
            scholarship_status = random.choices(['Yes', 'No'], weights=[0.05, 0.95])[0]
            fee_payment_status = random.choices(['Paid', 'Unpaid', 'Partial'], weights=[0.9, 0.05, 0.05])[0]
            
        # Support/behavioral
        family_support = random.choices(family_supports, weights=[0.5, 0.35, 0.15])[0]
        
        if current_cgpa < 6.0:
            academic_difficulty = 'Yes'
            prev_warnings = random.choices([0, 1, 2], weights=[0.4, 0.4, 0.2])[0]
        else:
            academic_difficulty = random.choices(['Yes', 'No'], weights=[0.1, 0.9])[0]
            prev_warnings = random.choices([0, 1], weights=[0.95, 0.05])[0]
            
        disciplinary_issues = random.choices(['Yes', 'No'], weights=[0.05, 0.95])[0]
        counseling_history = random.choices(['Yes', 'No'], weights=[0.15, 0.85])[0]
        
        # Calculate Dropout Risk Score / Probability
        risk_score = 0.05  # Base risk
        
        if attendance_pct < 75.0:
            risk_score += 0.35
        elif attendance_pct < 85.0:
            risk_score += 0.15
            
        if current_cgpa < 5.5:
            risk_score += 0.25
        elif current_cgpa < 6.5:
            risk_score += 0.12
            
        if backlogs > 0:
            risk_score += min(0.30, backlogs * 0.10)
            
        if assignment_completion < 70.0:
            risk_score += 0.15
            
        if financial_difficulty == 'Yes':
            if fee_payment_status == 'Unpaid':
                risk_score += 0.20
            elif fee_payment_status == 'Partial':
                risk_score += 0.10
                
        if prev_warnings > 0:
            risk_score += prev_warnings * 0.15
            
        if academic_difficulty == 'Yes':
            risk_score += 0.10
            
        if lms_login_freq < 6:
            risk_score += 0.12
            
        if family_support == 'Low':
            risk_score += 0.10
            
        if disciplinary_issues == 'Yes':
            risk_score += 0.15
            
        # Mitigating factors
        if current_cgpa >= 8.5:
            risk_score -= 0.05
        if attendance_pct >= 92.0:
            risk_score -= 0.05
            
        # Ensure between 0.01 and 0.99
        risk_prob = min(0.99, max(0.01, risk_score))
        
        # Dropout label
        dropout = 1 if random.random() < risk_prob else 0
        
        records.append({
            'student_id': student_id,
            'name': name,
            'age': age,
            'gender': gender,
            'department': dept,
            'year': year,
            'semester': semester,
            'current_cgpa': current_cgpa,
            'prev_cgpa': prev_cgpa,
            'backlogs': backlogs,
            'internal_marks': internal_marks,
            'assignment_completion': assignment_completion,
            'exam_performance': exam_performance,
            'attendance_pct': attendance_pct,
            'absent_days': absent_days,
            'consecutive_absent_days': consecutive_absent_days,
            'scholarship_status': scholarship_status,
            'fee_payment_status': fee_payment_status,
            'financial_difficulty': financial_difficulty,
            'lms_login_freq': lms_login_freq,
            'assignment_submission_rate': assignment_submission_rate,
            'extracurricular_participation': extracurricular_participation,
            'class_participation': class_participation,
            'library_usage': library_usage,
            'prev_warnings': prev_warnings,
            'disciplinary_issues': disciplinary_issues,
            'counseling_history': counseling_history,
            'family_support': family_support,
            'academic_difficulty': academic_difficulty,
            'dropout': dropout
        })
        
    df = pd.DataFrame(records)
    
    # Ensure folder data/ exists
    os.makedirs('data', exist_ok=True)
    
    csv_path = os.path.join('data', 'student_dropout_data.csv')
    df.to_csv(csv_path, index=False)
    print(f"Generated synthetic dataset containing {num_records} records at: {csv_path}")
    print(f"Dropout class distribution:\n{df['dropout'].value_counts(normalize=True)}")

if __name__ == '__main__':
    generate_synthetic_data(1200) # Generating 1200 records to be safe
