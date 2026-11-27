from decimal import Decimal
from datetime import date
from app.services.analytics_service import AnalyticsService
from app.services.transaction_service import TransactionService
from app.utils.dates import get_days_in_month, get_month_date_range


def test_analytics_with_empty_data(test_user):
    """Test analytics handles user with zero records without errors or NaN/division-by-zero."""
    analytics = AnalyticsService.get_comprehensive_analytics(test_user.id, 5, 2026)
    assert analytics['summary']['total_income'] == 0.0
    assert analytics['summary']['total_expenses'] == 0.0
    assert analytics['summary']['balance'] == 0.0
    assert analytics['summary']['savings_rate'] == 0.0
    assert analytics['average_daily_spending'] == 0.0
    assert analytics['percentage_change'] is None
    assert analytics['category_distribution']['has_data'] is False
    assert len(analytics['insights']) > 0


def test_zero_income_case_savings_rate(test_user):
    """Verify zero income correctly sets savings rate to 0.0% rather than raising ZeroDivisionError."""
    TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '2500.00',
        'category': 'Food',
        'transaction_date': date(2026, 5, 10),
        'payment_method': 'Cash'
    })

    summary = AnalyticsService.get_dashboard_summary(test_user.id, 5, 2026)
    assert summary['total_income'] == 0.0
    assert summary['total_expenses'] == 2500.0
    assert summary['balance'] == -2500.0
    assert summary['savings_rate'] == 0.0


def test_zero_previous_month_spending(test_user):
    """Verify previous month comparison safely handles zero past spending without ZeroDivisionError."""
    # Current month transaction
    TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '1500.00',
        'category': 'Food',
        'transaction_date': date(2026, 5, 10),
        'payment_method': 'UPI'
    })

    analytics = AnalyticsService.get_comprehensive_analytics(test_user.id, 5, 2026)
    # Previous month (April 2026) had 0 expenses
    assert analytics['previous_month_expenses'] == 0.0
    assert analytics['percentage_change'] is None


def test_month_boundaries_and_leap_years():
    """Verify calendar-aware calculations for leap years and month boundaries."""
    # Leap year 2024 February: 29 days
    assert get_days_in_month(2024, 2) == 29
    start_2024, end_2024 = get_month_date_range(2024, 2)
    assert start_2024 == date(2024, 2, 1)
    assert end_2024 == date(2024, 2, 29)

    # Non-leap year 2025 February: 28 days
    assert get_days_in_month(2025, 2) == 28
    start_2025, end_2025 = get_month_date_range(2025, 2)
    assert start_2025 == date(2025, 2, 1)
    assert end_2025 == date(2025, 2, 28)

    # 31-day and 30-day months
    assert get_days_in_month(2026, 4) == 30
    assert get_days_in_month(2026, 5) == 31
