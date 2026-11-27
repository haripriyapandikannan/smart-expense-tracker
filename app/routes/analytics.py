from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from app.services.analytics_service import AnalyticsService
from app.services.forecast_service import ForecastService
from app.services.budget_service import BudgetService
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

    return render_template(
        'analytics/index.html',
        selected_month=selected_month,
        selected_year=selected_year,
        analytics=analytics,
        budget_data=budget_data,
        forecast=forecast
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

    return jsonify({
        'success': True,
        'month': month,
        'year': year,
        'analytics': analytics,
        'budget_data': budget_data,
        'forecast': forecast
    })
