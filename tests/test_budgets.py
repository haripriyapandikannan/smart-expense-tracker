from decimal import Decimal
from datetime import date
from app.models.budget import Budget
from app.services.budget_service import BudgetService
from app.services.transaction_service import TransactionService


def test_budget_creation(auth_client, test_user):
    """Test creating a category budget."""
    res = auth_client.post('/budgets/api', json={
        'category': 'Food',
        'amount_limit': '5000.00',
        'month': 5,
        'year': 2026
    })
    assert res.status_code == 201
    b = Budget.query.filter_by(user_id=test_user.id, category='Food', budget_month=5, budget_year=2026).first()
    assert b is not None
    assert b.amount_limit == Decimal('5000.00')


def test_budget_duplicate_prevention(auth_client, test_user):
    """Test system prevents duplicate budgets for same user, category, and month."""
    BudgetService.create_budget(test_user.id, 'Shopping', '3000.00', 5, 2026)

    res = auth_client.post('/budgets/api', json={
        'category': 'Shopping',
        'amount_limit': '4000.00',
        'month': 5,
        'year': 2026
    })
    assert res.status_code == 400
    assert b"already exists" in res.data


def test_budget_spending_calculation_expense_only(auth_client, test_user):
    """Test that budget calculations only sum EXPENSE transactions and do not include INCOME."""
    # Create budget of 5,000 for Food in May 2026
    BudgetService.create_budget(test_user.id, 'Food', '5000.00', 5, 2026)

    # Create expense transaction of 1,200
    TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '1200.00',
        'category': 'Food',
        'transaction_date': date(2026, 5, 10),
        'payment_method': 'UPI'
    })

    # Create income transaction (e.g. allowance/reimbursement) in Food category
    TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'INCOME',
        'amount': '500.00',
        'category': 'Salary',
        'transaction_date': date(2026, 5, 12),
        'payment_method': 'Bank Transfer'
    })

    budget_status = BudgetService.get_monthly_budgets_with_spending(test_user.id, 5, 2026)
    food_budget = next(b for b in budget_status['budgets'] if b['category'] == 'Food')

    assert food_budget['spent'] == 1200.00
    assert food_budget['remaining'] == 3800.00
    assert food_budget['percentage'] == 24.0


def test_budget_negative_or_zero_limit_rejected(auth_client):
    """Test invalid budget limits are rejected."""
    res = auth_client.post('/budgets/api', json={
        'category': 'Food',
        'amount_limit': '-100',
        'month': 6,
        'year': 2026
    })
    assert res.status_code == 400
