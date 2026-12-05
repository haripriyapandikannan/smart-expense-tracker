from functools import wraps
from decimal import Decimal
from flask import Blueprint, request, jsonify, current_app, g
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from app.extensions import db
from app.models.user import User
from app.models.transaction import Transaction
from app.models.budget import Budget
from app.models.savings_goal import SavingsGoal
from app.services.transaction_service import TransactionService
from app.services.budget_service import BudgetService
from app.services.alert_service import AlertService
from app.services.analytics_service import AnalyticsService
from app.services.forecast_service import ForecastService
from app.services.intelligence_service import IntelligenceService
from app.services.ml_service import MLService
from app.services.sms_parser_service import SmartParserService
from app.services.recurring_service import RecurringService
from app.services.goal_service import GoalService
from app.services.chatbot_service import ChatbotService
from app.utils.dates import get_kolkata_today
from app.utils.validators import validate_email_format

mobile_api_bp = Blueprint('mobile_api', __name__)

TOKEN_SALT = 'smartspend-mobile-auth-v1'
TOKEN_MAX_AGE_SECONDS = 60 * 60 * 24 * 30  # 30 days


def _get_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt=TOKEN_SALT)


def generate_mobile_token(user_id: int) -> str:
    return _get_serializer().dumps({'user_id': user_id})


def verify_mobile_token(token: str) -> User | None:
    if not token:
        return None
    try:
        data = _get_serializer().loads(token, max_age=TOKEN_MAX_AGE_SECONDS)
        user_id = data.get('user_id')
        if not user_id:
            return None
        return User.query.get(int(user_id))
    except (BadSignature, SignatureExpired, ValueError, TypeError):
        return None


def token_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        token = ''
        if auth_header.startswith('Bearer '):
            token = auth_header[7:].strip()
        user = verify_mobile_token(token)
        if not user:
            return jsonify({'success': False, 'error': 'Invalid or expired authentication token.'}), 401
        g.api_user = user
        return fn(*args, **kwargs)
    return wrapper


@mobile_api_bp.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'success': True,
        'service': 'SmartSpend Mobile API',
        'version': '1.0.0',
        'timezone': 'Asia/Kolkata',
        'currency': 'INR'
    })


@mobile_api_bp.route('/auth/login', methods=['POST'])
def mobile_login():
    data = request.get_json(silent=True) or {}
    email_raw = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''

    if not email_raw or not password:
        return jsonify({'success': False, 'error': 'Email and password are required.'}), 400

    user = User.query.filter_by(email=email_raw).first()
    if not user or not user.check_password(password):
        return jsonify({'success': False, 'error': 'Invalid email or password.'}), 401

    token = generate_mobile_token(user.id)
    return jsonify({
        'success': True,
        'token': token,
        'user': user.to_dict()
    })


@mobile_api_bp.route('/auth/register', methods=['POST'])
def mobile_register():
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    email_raw = data.get('email') or ''
    password = data.get('password') or ''

    if len(name) < 2:
        return jsonify({'success': False, 'error': 'Name must be at least 2 characters.'}), 400
    try:
        email = validate_email_format(email_raw)
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
    if len(password) < 6:
        return jsonify({'success': False, 'error': 'Password must be at least 6 characters.'}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({'success': False, 'error': 'An account with this email already exists.'}), 409

    user = User(name=name, email=email, currency='INR')
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    token = generate_mobile_token(user.id)
    return jsonify({
        'success': True,
        'token': token,
        'user': user.to_dict()
    }), 201


@mobile_api_bp.route('/dashboard', methods=['GET'])
@token_required
def mobile_dashboard():
    today = get_kolkata_today()
    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)
    if not (1 <= month <= 12):
        month = today.month
    if not (2000 <= year <= 2100):
        year = today.year

    uid = g.api_user.id
    summary = AnalyticsService.get_dashboard_summary(uid, month, year)
    # Remove Decimal objects for clean JSON serialization
    clean_summary = {k: v for k, v in summary.items() if not isinstance(v, Decimal)}
    budget_data = BudgetService.get_monthly_budgets_with_spending(uid, month, year)
    forecast = ForecastService.calculate_month_forecast(uid, month, year)
    clean_forecast = {k: v for k, v in forecast.items() if not isinstance(v, Decimal)}
    health_score = IntelligenceService.calculate_financial_health_score(uid, month, year)
    anomalies = IntelligenceService.detect_spending_anomalies(uid, month, year)
    upcoming_bills = RecurringService.get_upcoming_bills(uid, days_ahead=7)
    unread_alerts = [a.to_dict() for a in AlertService.get_user_alerts(uid, status='unread', limit=5)]
    recent_txns = [
        t.to_dict() for t in TransactionService.get_filtered_transactions(
            user_id=uid, month=month, year=year, page=1, per_page=6
        ).items
    ]

    return jsonify({
        'success': True,
        'month': month,
        'year': year,
        'user': g.api_user.to_dict(),
        'summary': clean_summary,
        'budget_data': budget_data,
        'forecast': clean_forecast,
        'health_score': health_score,
        'anomalies': anomalies,
        'upcoming_bills': upcoming_bills,
        'unread_alerts': unread_alerts,
        'unread_count': AlertService.get_unread_count(uid),
        'recent_transactions': recent_txns
    })


@mobile_api_bp.route('/transactions', methods=['GET', 'POST'])
@token_required
def mobile_transactions():
    uid = g.api_user.id
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        try:
            txn = TransactionService.create_transaction(uid, data)
            return jsonify({
                'success': True,
                'message': 'Transaction recorded successfully.',
                'transaction': txn.to_dict()
            }), 201
        except ValueError as e:
            return jsonify({'success': False, 'error': str(e)}), 400

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 30, type=int)
    t_type = request.args.get('type')
    category = request.args.get('category')
    search = request.args.get('q')

    pagination = TransactionService.get_filtered_transactions(
        user_id=uid,
        transaction_type=t_type,
        category=category,
        search_query=search,
        page=page,
        per_page=per_page
    )
    return jsonify({
        'success': True,
        'transactions': [t.to_dict() for t in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages,
        'expense_categories': Transaction.EXPENSE_CATEGORIES,
        'income_categories': Transaction.INCOME_CATEGORIES,
        'payment_methods': Transaction.PAYMENT_METHODS
    })


@mobile_api_bp.route('/transactions/<int:transaction_id>', methods=['DELETE'])
@token_required
def mobile_delete_transaction(transaction_id: int):
    if TransactionService.delete_transaction(transaction_id, g.api_user.id):
        return jsonify({'success': True, 'message': 'Transaction deleted successfully.'})
    return jsonify({'success': False, 'error': 'Transaction not found or access denied.'}), 404


@mobile_api_bp.route('/ml/predict-category', methods=['POST'])
@token_required
def mobile_predict_category():
    data = request.get_json(silent=True) or {}
    description = (data.get('description') or '').strip()
    t_type = (data.get('transaction_type') or 'EXPENSE').upper()
    result = MLService.predict_category(description=description, transaction_type=t_type, user_id=g.api_user.id)
    return jsonify({'success': True, **result})


@mobile_api_bp.route('/ml/parse-sms', methods=['POST'])
@token_required
def mobile_parse_sms():
    data = request.get_json(silent=True) or {}
    sms_text = data.get('sms_text') or ''
    try:
        parsed = SmartParserService.parse_sms_text(sms_text, user_id=g.api_user.id)
        return jsonify({'success': True, 'parsed': parsed})
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400


@mobile_api_bp.route('/ml/parse-voice', methods=['POST'])
@token_required
def mobile_parse_voice():
    data = request.get_json(silent=True) or {}
    voice_text = data.get('voice_text') or ''
    try:
        parsed = SmartParserService.parse_voice_text(voice_text, user_id=g.api_user.id)
        return jsonify({'success': True, 'parsed': parsed})
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400


@mobile_api_bp.route('/chat', methods=['POST'])
@token_required
def mobile_chat():
    data = request.get_json(silent=True) or {}
    message = data.get('message') or ''
    result = ChatbotService.answer_query(g.api_user.id, message)
    return jsonify({'success': True, **result})


@mobile_api_bp.route('/budgets', methods=['GET', 'POST'])
@token_required
def mobile_budgets():
    uid = g.api_user.id
    today = get_kolkata_today()
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        try:
            month = int(data.get('month', today.month))
            year = int(data.get('year', today.year))
            budget = BudgetService.set_budget(uid, data.get('category'), data.get('amount_limit'), month, year)
            return jsonify({'success': True, 'budget': budget.to_dict()}), 201
        except ValueError as e:
            return jsonify({'success': False, 'error': str(e)}), 400

    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)
    budget_data = BudgetService.get_monthly_budgets_with_spending(uid, month, year)
    return jsonify({
        'success': True,
        'month': month,
        'year': year,
        'budget_data': budget_data,
        'categories': Transaction.EXPENSE_CATEGORIES
    })


@mobile_api_bp.route('/budgets/<int:budget_id>', methods=['DELETE'])
@token_required
def mobile_delete_budget(budget_id: int):
    if BudgetService.delete_budget(budget_id, g.api_user.id):
        return jsonify({'success': True, 'message': 'Budget deleted.'})
    return jsonify({'success': False, 'error': 'Budget not found.'}), 404


@mobile_api_bp.route('/alerts', methods=['GET'])
@token_required
def mobile_alerts():
    uid = g.api_user.id
    status = request.args.get('status')
    alerts = AlertService.get_user_alerts(uid, status=status)
    return jsonify({
        'success': True,
        'unread_count': AlertService.get_unread_count(uid),
        'alerts': [a.to_dict() for a in alerts]
    })


@mobile_api_bp.route('/alerts/<int:alert_id>/read', methods=['POST'])
@token_required
def mobile_mark_alert_read(alert_id: int):
    if AlertService.mark_alert_read(alert_id, g.api_user.id):
        return jsonify({'success': True, 'unread_count': AlertService.get_unread_count(g.api_user.id)})
    return jsonify({'success': False, 'error': 'Alert not found.'}), 404


@mobile_api_bp.route('/alerts/mark-all-read', methods=['POST'])
@token_required
def mobile_mark_all_alerts_read():
    count = AlertService.mark_all_read(g.api_user.id)
    return jsonify({'success': True, 'marked': count, 'unread_count': 0})


@mobile_api_bp.route('/recurring', methods=['GET', 'POST'])
@token_required
def mobile_recurring():
    uid = g.api_user.id
    today = get_kolkata_today()
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        try:
            rec = RecurringService.create_recurring(uid, data)
            return jsonify({'success': True, 'recurring': rec.to_dict(reference_date=today)}), 201
        except ValueError as e:
            return jsonify({'success': False, 'error': str(e)}), 400

    items = RecurringService.get_user_recurring(uid)
    return jsonify({
        'success': True,
        'recurring_items': [i.to_dict(reference_date=today) for i in items]
    })


@mobile_api_bp.route('/recurring/<int:rec_id>/log', methods=['POST'])
@token_required
def mobile_log_recurring(rec_id: int):
    try:
        rec, txn = RecurringService.log_due_occurrence(rec_id, g.api_user.id)
        return jsonify({'success': True, 'recurring': rec.to_dict(), 'transaction': txn.to_dict()})
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 404


@mobile_api_bp.route('/recurring/<int:rec_id>', methods=['DELETE'])
@token_required
def mobile_delete_recurring(rec_id: int):
    if RecurringService.delete_recurring(rec_id, g.api_user.id):
        return jsonify({'success': True, 'message': 'Recurring schedule deleted.'})
    return jsonify({'success': False, 'error': 'Recurring schedule not found.'}), 404


@mobile_api_bp.route('/analytics', methods=['GET'])
@token_required
def mobile_analytics():
    today = get_kolkata_today()
    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)
    uid = g.api_user.id

    analytics = AnalyticsService.get_comprehensive_analytics(uid, month, year)
    # Strip Decimal objects inside analytics['summary']
    analytics['summary'] = {k: v for k, v in analytics['summary'].items() if not isinstance(v, Decimal)}

    return jsonify({
        'success': True,
        'month': month,
        'year': year,
        'analytics': analytics,
        'health_score': IntelligenceService.calculate_financial_health_score(uid, month, year),
        'anomalies': IntelligenceService.detect_spending_anomalies(uid, month, year),
        'behavior': IntelligenceService.get_behavior_patterns(uid, month, year),
        'ml_forecast': IntelligenceService.predict_next_month_ml(uid, month, year),
        'ml_metrics': MLService.get_model_metrics()
    })


@mobile_api_bp.route('/goals', methods=['GET', 'POST'])
@token_required
def mobile_goals():
    uid = g.api_user.id
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        try:
            goal = GoalService.create_goal(uid, data)
            return jsonify({'success': True, 'goal': goal.to_dict()}), 201
        except ValueError as e:
            return jsonify({'success': False, 'error': str(e)}), 400

    goals = GoalService.get_user_goals(uid)
    return jsonify({'success': True, 'goals': [g_item.to_dict() for g_item in goals]})
