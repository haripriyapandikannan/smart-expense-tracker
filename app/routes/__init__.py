from app.routes.main import main_bp
from app.routes.auth import auth_bp
from app.routes.dashboard import dashboard_bp
from app.routes.transactions import transactions_bp
from app.routes.budgets import budgets_bp
from app.routes.alerts import alerts_bp
from app.routes.analytics import analytics_bp
from app.routes.goals import goals_bp
from app.routes.reports import reports_bp
from app.routes.settings import settings_bp

__all__ = [
    'main_bp',
    'auth_bp',
    'dashboard_bp',
    'transactions_bp',
    'budgets_bp',
    'alerts_bp',
    'analytics_bp',
    'goals_bp',
    'reports_bp',
    'settings_bp'
]
