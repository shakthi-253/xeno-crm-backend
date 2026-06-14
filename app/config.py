import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///xeno_crm.db')
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
    CHANNEL_SERVICE_URL = os.getenv(
        'CHANNEL_SERVICE_URL', 'http://localhost:5001'
    )
    CRM_BASE_URL = os.getenv(
        'CRM_BASE_URL', 'http://localhost:5000'
    )
    DEBUG = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'