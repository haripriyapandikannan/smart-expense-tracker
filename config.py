import os
from datetime import timedelta
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))


class Config:
    """Base configuration."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'smart-expense-tracker-dev-key-change-in-prod')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Session & Security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.environ.get('SESSION_COOKIE_SECURE', 'False').lower() in ('true', '1')
    PERMANENT_SESSION_LIFETIME = timedelta(
        days=int(os.environ.get('REMEMBER_COOKIE_DURATION_DAYS', 14))
    )
    
    # CSRF Protection
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 7200  # 2 hours
    
    # Localization
    APP_TIMEZONE = os.environ.get('APP_TIMEZONE', 'Asia/Kolkata')
    DEFAULT_CURRENCY = os.environ.get('DEFAULT_CURRENCY', 'INR')
    DEFAULT_CURRENCY_SYMBOL = '₹'
    
    @staticmethod
    def get_database_uri():
        """Construct database URI from environment variables with intelligent fallback."""
        db_url = os.environ.get('DATABASE_URL')
        if db_url:
            if db_url.startswith('postgres://'):
                db_url = db_url.replace('postgres://', 'postgresql://', 1)
            return db_url
        
        user = os.environ.get('DB_USER')
        password = os.environ.get('DB_PASSWORD', '')
        host = os.environ.get('DB_HOST', '127.0.0.1')
        port = os.environ.get('DB_PORT', '3306')
        name = os.environ.get('DB_NAME', 'smart_expense_tracker')
        
        if user and name:
            if password:
                return f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}?charset=utf8mb4"
            return f"mysql+pymysql://{user}@{host}:{port}/{name}?charset=utf8mb4"
        
        sqlite_path = os.path.join(basedir, 'smart_expense_tracker.db')
        return f"sqlite:///{sqlite_path}"

    @property
    def SQLALCHEMY_DATABASE_URI(self):
        return self.get_database_uri()


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = Config.get_database_uri()


class TestingConfig(Config):
    """Testing configuration with in-memory database."""
    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    SESSION_COOKIE_SECURE = False


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True
    SQLALCHEMY_DATABASE_URI = Config.get_database_uri()


config_by_name = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
