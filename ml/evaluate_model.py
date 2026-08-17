import os
import joblib
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, accuracy_score, precision_score, recall_score, f1_score

def evaluate_saved_model():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    csv_path = os.path.join(base_dir, 'data', 'student_dropout_data.csv')
    model_path = os.path.join(base_dir, 'models', 'dropout_model.pkl')
    preprocessor_path = os.path.join(base_dir, 'models', 'preprocessor.pkl')
    
    if not os.path.exists(csv_path):
        print(f"Error: Dataset not found at {csv_path}. Run generate_dataset.py first.")
        return
        
    if not os.path.exists(model_path) or not os.path.exists(preprocessor_path):
        print(f"Error: ML model assets not found in models/ directory. Run train_model.py first.")
        return
        
    # Load assets
    df = pd.read_csv(csv_path)
    model = joblib.load(model_path)
    preprocessor = joblib.load(preprocessor_path)
    
    # Target and features
    target_col = 'dropout'
    ignore_cols = ['student_id', 'name', 'dropout']
    feature_cols = [col for col in df.columns if col not in ignore_cols]
    
    X = df[feature_cols]
    y = df[target_col]
    
    # Replicate train-test split to evaluate on the exact test set format
    _, X_test, _, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Preprocess test set
    X_test_preprocessed = preprocessor.transform(X_test)
    
    # Predict
    y_pred = model.predict(X_test_preprocessed)
    y_prob = model.predict_proba(X_test_preprocessed)[:, 1]
    
    print("\n" + "=" * 50)
    print("AI DROPOUT PREDICTOR - MODEL EVALUATION REPORT")
    print("=" * 50)
    print(f"Evaluated Model: Random Forest Classifier")
    print(f"Dataset File: {csv_path}")
    print(f"Test Set Size: {len(y_test)} records")
    print("-" * 50)
    
    # Performance metrics
    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred, zero_division=0)
    rec = recall_score(y_test, y_pred, zero_division=0)
    f1 = f1_score(y_test, y_pred, zero_division=0)
    auc = roc_auc_score(y_test, y_prob)
    
    print(f"Accuracy:  {acc:.4f}")
    print(f"Precision: {prec:.4f} (Ability to avoid false positives)")
    print(f"Recall:    {rec:.4f} (Ability to detect students at risk of dropout)")
    print(f"F1-Score:  {f1:.4f}")
    print(f"ROC-AUC:   {auc:.4f}")
    print("-" * 50)
    
    print("\nConfusion Matrix:")
    cm = confusion_matrix(y_test, y_pred)
    print(f"  True Negative (Non-Dropout):  {cm[0][0]}")
    print(f"  False Positive (False Alarm): {cm[0][1]}")
    print(f"  False Negative (Missed Risk): {cm[1][0]}")
    print(f"  True Positive (Correct Risk): {cm[1][1]}")
    
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=['Retained', 'Dropout']))
    print("=" * 50)

if __name__ == '__main__':
    evaluate_saved_model()
