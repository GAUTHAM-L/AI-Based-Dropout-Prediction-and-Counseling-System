import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'default_secret_key_please_change')
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    
    # SQLite Database Configuration
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', f'sqlite:///{os.path.join(BASE_DIR, "database", "database.db")}')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Model configuration
    MODEL_PATH = os.path.join(BASE_DIR, 'models', 'dropout_model.pkl')
    PREPROCESSOR_PATH = os.path.join(BASE_DIR, 'models', 'preprocessor.pkl')
    
    # Prediction risk thresholds
    RISK_THRESHOLD_LOW = 40.0   # Predictions below this are low risk
    RISK_THRESHOLD_HIGH = 70.0  # Predictions above this are high risk
