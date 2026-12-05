from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from app.services.analytics_service import AnalyticsService
from app.services.forecast_service import ForecastService
from app.services.budget_service import BudgetService
from app.services.intelligence_service import IntelligenceService
from app.services.ml_service import MLService
from app.services.chatbot_service import ChatbotService
from app.utils.dates import get_kolkata_today

analytics_bp = Blueprint('analytics', __name__)


@analytics_bp.route('/')
@login_required
def index():
    """Spending analytics and month-end forecast page."""
    today = get_kolkata_today()
    selected_month = request.args.get('month', today.month, type=int)
    selected_year = request.args.get('year', today.year, type=int)

    if not (1 <= selected_month <= 12):
        selected_month = today.month
    if not (2000 <= selected_year <= 2100):
        selected_year = today.year

    analytics = AnalyticsService.get_comprehensive_analytics(current_user.id, selected_month, selected_year)
    budget_data = BudgetService.get_monthly_budgets_with_spending(current_user.id, selected_month, selected_year)
    forecast = ForecastService.calculate_month_forecast(current_user.id, selected_month, selected_year)
    health_score = IntelligenceService.calculate_financial_health_score(current_user.id, selected_month, selected_year)
    anomalies = IntelligenceService.detect_spending_anomalies(current_user.id, selected_month, selected_year)
    behavior = IntelligenceService.get_behavior_patterns(current_user.id, selected_month, selected_year)
    ml_forecast = IntelligenceService.predict_next_month_ml(current_user.id, selected_month, selected_year)
    ml_metrics = MLService.get_model_metrics()

    return render_template(
        'analytics/index.html',
        selected_month=selected_month,
        selected_year=selected_year,
        analytics=analytics,
        budget_data=budget_data,
        forecast=forecast,
        health_score=health_score,
        anomalies=anomalies,
        behavior=behavior,
        ml_forecast=ml_forecast,
        ml_metrics=ml_metrics
    )


@analytics_bp.route('/api/data')
@login_required
def api_analytics_data():
    """Asynchronous JSON feed for dynamic Chart.js rendering and period changes."""
    today = get_kolkata_today()
    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)

    analytics = AnalyticsService.get_comprehensive_analytics(current_user.id, month, year)
    budget_data = BudgetService.get_monthly_budgets_with_spending(current_user.id, month, year)
    forecast = ForecastService.calculate_month_forecast(current_user.id, month, year)
    health_score = IntelligenceService.calculate_financial_health_score(current_user.id, month, year)
    anomalies = IntelligenceService.detect_spending_anomalies(current_user.id, month, year)
    behavior = IntelligenceService.get_behavior_patterns(current_user.id, month, year)
    ml_forecast = IntelligenceService.predict_next_month_ml(current_user.id, month, year)

    return jsonify({
        'success': True,
        'month': month,
        'year': year,
        'analytics': analytics,
        'budget_data': budget_data,
        'forecast': forecast,
        'health_score': health_score,
        'anomalies': anomalies,
        'behavior': behavior,
        'ml_forecast': ml_forecast
    })


@analytics_bp.route('/api/chat', methods=['POST'])
@login_required
def api_chat():
    """Conversational AI Financial Assistant endpoint."""
    data = request.get_json(silent=True) or {}
    message = data.get('message') or ''
    month = data.get('month')
    year = data.get('year')
    result = ChatbotService.answer_query(
        current_user.id,
        message,
        month=int(month) if month else None,
        year=int(year) if year else None
    )
    return jsonify({'success': True, **result})
