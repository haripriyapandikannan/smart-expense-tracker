from decimal import Decimal
from datetime import date
from app.services.forecast_service import ForecastService
from app.services.budget_service import BudgetService
from app.services.transaction_service import TransactionService
from app.utils.dates import get_kolkata_today


def test_empty_month_projection(test_user):
    """Test forecast handles months with zero transactions cleanly."""
    forecast = ForecastService.calculate_month_forecast(test_user.id, 7, 2026)
    assert forecast['actual_expenses'] == 0.0
    assert forecast['projected_expenses'] == 0.0
    assert forecast['has_sufficient_data'] is False


def test_forecast_calculation_and_budget_variance(test_user):
    """
    Test linear month-end projection formula:
    Projected = (Expenses / Elapsed Days) * Total Days
    """
    today = get_kolkata_today()

    # Set budget of 20,000 for current month
    BudgetService.create_budget(test_user.id, 'Food', '20000.00', today.month, today.year)

    # Record expense of 10,000 on today's date
    TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '10000.00',
        'category': 'Food',
        'transaction_date': today,
        'payment_method': 'UPI'
    })

    forecast = ForecastService.calculate_month_forecast(test_user.id, today.month, today.year)
    assert forecast['has_sufficient_data'] is True
    assert forecast['actual_expenses'] == 10000.0

    # Verify linear formula
    elapsed = max(1, today.day)
    expected_daily = 10000.0 / elapsed
    expected_proj = round(expected_daily * forecast['days_in_month'], 2)
    assert abs(forecast['projected_expenses'] - expected_proj) < 0.05
    assert forecast['disclaimer'] != ""
