import os
from flask import Flask, render_template, jsonify, request
from app.extensions import db, migrate, login_manager, csrf
from config import config_by_name
from app.utils.currency import format_inr
from app.utils.dates import format_indian_date, get_kolkata_now, get_kolkata_today


def create_app(config_name=None):
    """Application factory for Smart Expense Tracker."""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__)
    config_obj = config_by_name.get(config_name, config_by_name['default'])
    app.config.from_object(config_obj)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Register context processors & template filters
    @app.context_processor
    def inject_global_template_vars():
        return {
            'app_name': 'Smart Expense Tracker',
            'current_year': get_kolkata_today().year,
            'current_month': get_kolkata_today().month,
            'kolkata_today': get_kolkata_today(),
            'currency_symbol': '₹',
            'format_inr': format_inr,
            'format_indian_date': format_indian_date
        }

    @app.template_filter('inr')
    def inr_filter(value):
        return format_inr(value)

    @app.template_filter('indian_date')
    def date_filter(value):
        return format_indian_date(value)

    # Register Blueprints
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
    from app.routes.recurring import recurring_bp
    from app.routes.mobile_api import mobile_api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(dashboard_bp, url_prefix='/dashboard')
    app.register_blueprint(transactions_bp, url_prefix='/transactions')
    app.register_blueprint(budgets_bp, url_prefix='/budgets')
    app.register_blueprint(alerts_bp, url_prefix='/alerts')
    app.register_blueprint(analytics_bp, url_prefix='/analytics')
    app.register_blueprint(goals_bp, url_prefix='/goals')
    app.register_blueprint(reports_bp, url_prefix='/reports')
    app.register_blueprint(settings_bp, url_prefix='/settings')
    app.register_blueprint(recurring_bp, url_prefix='/recurring')
    app.register_blueprint(mobile_api_bp, url_prefix='/api/v1')
    csrf.exempt(mobile_api_bp)

    # Error Handlers
    @app.errorhandler(400)
    def bad_request(e):
        if request.is_json or request.path.startswith('/api/'):
            return jsonify({'success': False, 'error': 'Bad Request: invalid data submitted.'}), 400
        return render_template('404.html', error_title='Bad Request (400)', error_message='The server could not understand your request.'), 400

    @app.errorhandler(403)
    def forbidden(e):
        if request.is_json or request.path.startswith('/api/'):
            return jsonify({'success': False, 'error': 'Forbidden: access denied.'}), 403
        return render_template('404.html', error_title='Access Denied (403)', error_message='You do not have permission to access this resource.'), 403

    @app.errorhandler(404)
    def not_found(e):
        if request.is_json or request.path.startswith('/api/'):
            return jsonify({'success': False, 'error': 'Resource not found.'}), 404
        return render_template('404.html', error_title='Page Not Found (404)', error_message='The page or resource you are looking for does not exist.'), 404

    @app.errorhandler(500)
    def server_error(e):
        if request.is_json or request.path.startswith('/api/'):
            return jsonify({'success': False, 'error': 'An internal server error occurred.'}), 500
        return render_template('500.html'), 500

    from flask_wtf.csrf import CSRFError

    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        if request.is_json or request.path.startswith('/api/'):
            return jsonify({'success': False, 'error': 'CSRF token is missing or invalid. Please refresh the page.'}), 400
        return render_template('404.html', error_title='Security Validation Failed (CSRF)', error_message='Your session token expired or is invalid. Please refresh and try again.'), 400

    # Auto-create tables and seed demonstration dataset when database is empty
    if not app.config.get('TESTING'):
        with app.app_context():
            try:
                db.create_all()
                from app.models.user import User
                if User.query.first() is None:
                    from app.utils.seeder import seed_demo_user_data
                    seed_demo_user_data()
                    app.logger.info("Auto-seeded demonstration dataset for demo@example.com")
            except Exception as ex:
                app.logger.warning(f"Database auto-creation check: {ex}")

    return app
