import os
import joblib
import pandas as pd
import numpy as np

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score

def train_and_evaluate():
    # Make sure output directories exist
    os.makedirs('models', exist_ok=True)
    
    csv_path = os.path.join('data', 'student_dropout_data.csv')
    if not os.path.exists(csv_path):
        print(f"Error: Dataset {csv_path} not found! Please run generate_dataset.py first.")
        return

    # Load data
    df = pd.read_csv(csv_path)
    
    # Target and identifier variables
    target_col = 'dropout'
    ignore_cols = ['student_id', 'name', 'dropout']
    
    # Feature columns
    feature_cols = [col for col in df.columns if col not in ignore_cols]
    
    X = df[feature_cols]
    y = df[target_col]
    
    # Identify numerical and categorical features
    num_features = X.select_dtypes(include=[np.number]).columns.tolist()
    cat_features = X.select_dtypes(exclude=[np.number]).columns.tolist()
    
    print(f"Loaded dataset with {len(df)} records.")
    print(f"Numerical features ({len(num_features)}): {num_features}")
    print(f"Categorical features ({len(cat_features)}): {cat_features}")
    
    # Train-test split (80-20 stratified)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Define preprocessor
    num_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='median')),
        ('scaler', StandardScaler())
    ])
    
    cat_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='most_frequent')),
        ('onehot', OneHotEncoder(handle_unknown='ignore', sparse_output=False))
    ])
    
    preprocessor = ColumnTransformer(transformers=[
        ('num', num_transformer, num_features),
        ('cat', cat_transformer, cat_features)
    ])
    
    # Fit the preprocessor on the training data
    print("Fitting preprocessor...")
    X_train_preprocessed = preprocessor.fit_transform(X_train)
    X_test_preprocessed = preprocessor.transform(X_test)
    
    # Save the preprocessor
    preprocessor_path = os.path.join('models', 'preprocessor.pkl')
    joblib.dump(preprocessor, preprocessor_path)
    print(f"Saved fitted preprocessor to: {preprocessor_path}")
    
    # Models to compare
    models = {
        'Logistic Regression': LogisticRegression(max_iter=1000, random_state=42),
        'Decision Tree': DecisionTreeClassifier(random_state=42, max_depth=6),
        'Random Forest': RandomForestClassifier(n_estimators=100, random_state=42, max_depth=8)
    }
    
    model_results = []
    best_recall = -1
    best_model_name = None
    best_model_clf = None
    
    print("\nEvaluating and comparing models...")
    print("-" * 80)
    print(f"{'Model':<25} | {'Accuracy':<10} | {'Precision':<10} | {'Recall':<10} | {'F1-Score':<10} | {'ROC-AUC':<10}")
    print("-" * 80)
    
    for name, clf in models.items():
        # Train model
        clf.fit(X_train_preprocessed, y_train)
        
        # Predict
        y_pred = clf.predict(X_test_preprocessed)
        y_prob = clf.predict_proba(X_test_preprocessed)[:, 1]
        
        # Calculate metrics
        acc = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred, zero_division=0)
        rec = recall_score(y_test, y_pred, zero_division=0)
        f1 = f1_score(y_test, y_pred, zero_division=0)
        auc = roc_auc_score(y_test, y_prob)
        
        print(f"{name:<25} | {acc:<10.4f} | {prec:<10.4f} | {rec:<10.4f} | {f1:<10.4f} | {auc:<10.4f}")
        
        model_results.append({
            'model': name,
            'accuracy': acc,
            'precision': prec,
            'recall': rec,
            'f1': f1,
            'auc': auc
        })
        
    # We prioritize Random Forest for explainability and overall accuracy/generalization
    best_model_name = 'Random Forest'
    best_model_clf = models['Random Forest']
    best_recall = recall_score(y_test, best_model_clf.predict(X_test_preprocessed), zero_division=0)
            
    print("-" * 80)
    print(f"Selected Best Model: {best_model_name} (Recall for high-risk class: {best_recall:.2%})")
    
    # Save the best model
    model_path = os.path.join('models', 'dropout_model.pkl')
    joblib.dump(best_model_clf, model_path)
    print(f"Saved best model to: {model_path}")
    
    # Get feature names from preprocessor for feature importance
    cat_encoder = preprocessor.named_transformers_['cat'].named_steps['onehot']
    encoded_cat_features = cat_encoder.get_feature_names_out(cat_features).tolist()
    feature_names = num_features + encoded_cat_features
    
    # Save feature names inside the models folder as metadata for explainability
    joblib.dump(feature_names, os.path.join('models', 'feature_names.pkl'))
    
    # Print Random Forest Feature Importances if selected
    if best_model_name == 'Random Forest':
        importances = best_model_clf.feature_importances_
        feature_importance_df = pd.DataFrame({
            'Feature': feature_names,
            'Importance': importances
        }).sort_values(by='Importance', ascending=False)
        
        print("\nTop 10 Global Features (Random Forest Importance):")
        print(feature_importance_df.head(10).to_string(index=False))

if __name__ == '__main__':
    train_and_evaluate()
