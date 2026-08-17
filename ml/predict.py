import os
import joblib
import pandas as pd
import numpy as np

# Cache for loaded model and preprocessor
_MODEL = None
_PREPROCESSOR = None
_FEATURE_NAMES = None

def load_ml_assets():
    """Load model, preprocessor and feature names, using simple caching."""
    global _MODEL, _PREPROCESSOR, _FEATURE_NAMES
    
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    model_path = os.path.join(base_dir, 'models', 'dropout_model.pkl')
    preprocessor_path = os.path.join(base_dir, 'models', 'preprocessor.pkl')
    feature_names_path = os.path.join(base_dir, 'models', 'feature_names.pkl')
    
    if _MODEL is None:
        if os.path.exists(model_path):
            _MODEL = joblib.load(model_path)
        else:
            raise FileNotFoundError(f"ML Model file not found at {model_path}. Please train the model first.")
            
    if _PREPROCESSOR is None:
        if os.path.exists(preprocessor_path):
            _PREPROCESSOR = joblib.load(preprocessor_path)
        else:
            raise FileNotFoundError(f"Preprocessor file not found at {preprocessor_path}. Please train the model first.")
            
    if _FEATURE_NAMES is None:
        if os.path.exists(feature_names_path):
            _FEATURE_NAMES = joblib.load(feature_names_path)
        else:
            _FEATURE_NAMES = []
            
    return _MODEL, _PREPROCESSOR, _FEATURE_NAMES


def predict_dropout(student_dict, low_threshold=40.0, high_threshold=70.0):
    """
    Predict dropout probability and risk level for a single student.
    
    Parameters:
    - student_dict: Dictionary containing student attributes.
    - low_threshold: Percentage (0-100) below which risk is Low.
    - high_threshold: Percentage (0-100) above which risk is High.
    
    Returns:
    - Dictionary with risk_probability, risk_level, and features_preprocessed (for explainability)
    """
    model, preprocessor, feature_names = load_ml_assets()
    
    # Convert to DataFrame
    df = pd.DataFrame([student_dict])
    
    # Remove irrelevant columns if they exist
    ignore_cols = ['student_id', 'name', 'dropout', 'id', 'user_id', 'counselor_id', 'created_at']
    for col in ignore_cols:
        if col in df.columns:
            df = df.drop(columns=[col])
            
    # Reorder columns to match fit training order (important for sklearn)
    # Check features expected by preprocessor
    expected_features = []
    
    # Extract numerical and categorical features from ColumnTransformer
    for name, trans, cols in preprocessor.transformers_:
        if name != 'remainder':
            expected_features.extend(cols)
            
    # Select and order columns
    df = df[expected_features]
    
    # Preprocess
    df_preprocessed = preprocessor.transform(df)
    
    # Predict
    prob = model.predict_proba(df_preprocessed)[0, 1]
    prob_pct = prob * 100.0
    
    # Classify Risk Level
    if prob_pct < low_threshold:
        risk_level = "Low"
    elif prob_pct < high_threshold:
        risk_level = "Medium"
    else:
        risk_level = "High"
        
    return {
        'risk_probability': prob,  # float 0-1
        'risk_probability_pct': round(prob_pct, 1),
        'risk_level': risk_level,
        'features_df': df,
        'preprocessed_features': df_preprocessed[0]
    }
