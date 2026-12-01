from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from app.services.analytics_service import AnalyticsService
from app.services.budget_service import BudgetService
from app.services.alert_service import AlertService
from app.services.forecast_service import ForecastService
from app.services.transaction_service import TransactionService
from app.services.intelligence_service import IntelligenceService
from app.services.recurring_service import RecurringService
from app.utils.dates import get_kolkata_today

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
@login_required
def index():
    """Main dashboard view."""
    today = get_kolkata_today()
    selected_month = request.args.get('month', today.month, type=int)
    selected_year = request.args.get('year', today.year, type=int)

    # Validate month/year bounds
    if not (1 <= selected_month <= 12):
        selected_month = today.month
    if not (2000 <= selected_year <= 2100):
        selected_year = today.year

    # Load initial server-rendered data
    summary = AnalyticsService.get_dashboard_summary(current_user.id, selected_month, selected_year)
    budget_data = BudgetService.get_monthly_budgets_with_spending(current_user.id, selected_month, selected_year)
    recent_transactions = TransactionService.get_filtered_transactions(
        user_id=current_user.id,
        month=selected_month,
        year=selected_year,
        page=1,
        per_page=6
    ).items

    active_alerts = AlertService.get_user_alerts(current_user.id, status='unread', limit=5)
    forecast = ForecastService.calculate_month_forecast(current_user.id, selected_month, selected_year)
    health_score = IntelligenceService.calculate_financial_health_score(current_user.id, selected_month, selected_year)
    anomalies = IntelligenceService.detect_spending_anomalies(current_user.id, selected_month, selected_year)
    upcoming_bills = RecurringService.get_upcoming_bills(current_user.id, days_ahead=7)

    return render_template(
        'dashboard/index.html',
        selected_month=selected_month,
        selected_year=selected_year,
        summary=summary,
        budget_data=budget_data,
        recent_transactions=recent_transactions,
        active_alerts=active_alerts,
        forecast=forecast,
        health_score=health_score,
        anomalies=anomalies,
        upcoming_bills=upcoming_bills
    )


@dashboard_bp.route('/api/data')
@login_required
def get_dashboard_data():
    """JSON API endpoint for asynchronous dashboard updates and chart rendering."""
    today = get_kolkata_today()
    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)

    analytics = AnalyticsService.get_comprehensive_analytics(current_user.id, month, year)
    budget_data = BudgetService.get_monthly_budgets_with_spending(current_user.id, month, year)
    forecast = ForecastService.calculate_month_forecast(current_user.id, month, year)
    alerts = [a.to_dict() for a in AlertService.get_user_alerts(current_user.id, status='unread', limit=5)]

    return jsonify({
        'success': True,
        'month': month,
        'year': year,
        'summary': analytics['summary'],
        'category_distribution': analytics['category_distribution'],
        'six_month_trend': analytics['six_month_trend'],
        'budget_data': budget_data,
        'forecast': forecast,
        'insights': analytics['insights'],
        'alerts': alerts
    })
