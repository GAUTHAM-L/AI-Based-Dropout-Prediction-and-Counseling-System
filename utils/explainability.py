import os
import numpy as np
import pandas as pd
import joblib

def explain_prediction(prediction_result):
    """
    Generate local explainability indicators by combining the preprocessed student features 
    with the Random Forest model's global feature importances.
    
    Parameters:
    - prediction_result: The output dict from predict_dropout()
    
    Returns:
    - list of dicts: [{'feature': name, 'value': raw_val, 'impact': 'High'/'Medium'/'Low'/'Mitigating', 'score': float}]
    """
    from ml.predict import load_ml_assets
    
    model, preprocessor, feature_names = load_ml_assets()
    
    # Check if the model is Random Forest and has feature_importances_
    if not hasattr(model, 'feature_importances_'):
        return []
        
    global_importances = model.feature_importances_
    
    # Retrieve raw input dictionary and preprocessed array
    raw_df = prediction_result['features_df']
    preprocessed_features = prediction_result['preprocessed_features']
    
    # Map preprocessed features to importances
    local_impacts = []
    
    # We want to map each feature name to its preprocessed index
    # Standardizer info allows us to know if deviation is positive/negative
    # Feature groups
    num_features = preprocessor.transformers_[0][2]
    cat_features = preprocessor.transformers_[1][2]
    
    # Let's map indices of preprocessed features
    # First portion is numerical features (in order)
    # Second portion is one-hot encoded categorical features
    num_len = len(num_features)
    
    # Handle numerical features
    for idx, feature in enumerate(num_features):
        raw_val = raw_df[feature].iloc[0]
        std_val = preprocessed_features[idx] # standard deviation from mean
        importance = global_importances[idx]
        
        # Calculate impact direction
        # Features where higher value means HIGHER risk:
        risk_increasing_features = [
            'backlogs', 'absent_days', 'consecutive_absent_days', 
            'prev_warnings', 'age'
        ]
        # Features where higher value means LOWER risk (mitigating):
        risk_decreasing_features = [
            'current_cgpa', 'prev_cgpa', 'internal_marks', 
            'assignment_completion', 'exam_performance', 'attendance_pct', 
            'lms_login_freq', 'assignment_submission_rate', 
            'class_participation', 'library_usage'
        ]
        
        impact_score = 0
        if feature in risk_increasing_features:
            impact_score = std_val * importance
        elif feature in risk_decreasing_features:
            impact_score = -std_val * importance
            
        local_impacts.append({
            'feature': feature,
            'raw_value': float(raw_val),
            'formatted_value': f"{raw_val}",
            'impact_score': float(impact_score),
            'type': 'numerical'
        })
        
    # Handle categorical features
    cat_encoder = preprocessor.named_transformers_['cat'].named_steps['onehot']
    encoded_cat_names = cat_encoder.get_feature_names_out(cat_features).tolist()
    
    for idx, enc_feat in enumerate(encoded_cat_names):
        preprocessed_idx = num_len + idx
        preprocessed_val = preprocessed_features[preprocessed_idx]
        importance = global_importances[preprocessed_idx]
        
        # Parse feature and category name
        # Format is typically "featureName_categoryValue"
        parent_feature = None
        category_value = None
        for cat in cat_features:
            if enc_feat.startswith(cat + "_"):
                parent_feature = cat
                category_value = enc_feat[len(cat)+1:]
                break
                
        if not parent_feature:
            parent_feature = enc_feat
            category_value = "Yes"
            
        # Standard deviation deviation logic for one-hot
        # If active (preprocessed_val == 1), calculate if it increases risk
        risk_promoting_categories = [
            'financial_difficulty_Yes', 'fee_payment_status_Unpaid', 'fee_payment_status_Partial',
            'disciplinary_issues_Yes', 'academic_difficulty_Yes'
        ]
        mitigating_categories = [
            'scholarship_status_Yes', 'family_support_High', 'family_support_Medium',
            'extracurricular_participation_Yes'
        ]
        
        impact_score = 0
        if preprocessed_val > 0.5: # category is active for this student
            if enc_feat in risk_promoting_categories:
                impact_score = importance * 1.5
            elif enc_feat in mitigating_categories:
                impact_score = -importance * 1.5
            else:
                # Neutral default
                impact_score = importance * 0.2
                
            local_impacts.append({
                'feature': parent_feature,
                'raw_value': category_value,
                'formatted_value': category_value,
                'impact_score': float(impact_score),
                'type': 'categorical'
            })
            
    # Combine or group features by parent feature name to keep it simple for counselors
    # Sum up impact scores for the same feature if there are multiples (e.g. from categoricals)
    grouped_impacts = {}
    for imp in local_impacts:
        feat = imp['feature']
        if feat not in grouped_impacts:
            grouped_impacts[feat] = {
                'feature': feat,
                'raw_value': imp['raw_value'],
                'formatted_value': imp['formatted_value'],
                'impact_score': imp['impact_score']
            }
        else:
            grouped_impacts[feat]['impact_score'] += imp['impact_score']
            
    # Format labels and categorize impact
    explanations = []
    
    # Standard labels for clean UI display
    feature_labels = {
        'attendance_pct': 'Attendance Rate',
        'current_cgpa': 'Current CGPA',
        'backlogs': 'Number of Backlogs',
        'assignment_completion': 'Assignment Completion %',
        'financial_difficulty': 'Financial Difficulty Status',
        'fee_payment_status': 'Fee Payment Status',
        'lms_login_freq': 'LMS Login Frequency',
        'prev_warnings': 'Academic Warnings',
        'academic_difficulty': 'Academic Difficulty Indicator',
        'disciplinary_issues': 'Disciplinary Issues',
        'family_support': 'Family Support level',
        'exam_performance': 'Exam Performance',
        'internal_marks': 'Internal Marks',
        'class_participation': 'Class Participation',
        'library_usage': 'Library Usage frequency',
        'prev_cgpa': 'Previous Semester CGPA',
        'scholarship_status': 'Scholarship Status',
        'extracurricular_participation': 'Extracurricular Participation',
        'counseling_history': 'Counseling History',
        'age': 'Student Age',
        'gender': 'Student Gender',
        'department': 'Department'
    }
    
    for feat, data in grouped_impacts.items():
        score = data['impact_score']
        
        # Categorize impact
        if score > 0.05:
            impact_level = "High"
        elif score > 0.02:
            impact_level = "Medium"
        elif score > 0.005:
            impact_level = "Low"
        elif score < -0.01:
            impact_level = "Mitigating"
        else:
            impact_level = "Neutral"
            
        explanations.append({
            'feature': feat,
            'label': feature_labels.get(feat, feat),
            'value': data['formatted_value'],
            'impact_score': score,
            'impact': impact_level
        })
        
    # Sort: risk-increasing factors first (highest impact_score first), then mitigating
    explanations.sort(key=lambda x: x['impact_score'], reverse=True)
    
    return explanations
