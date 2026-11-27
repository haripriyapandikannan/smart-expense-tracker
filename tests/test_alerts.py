from decimal import Decimal
from datetime import date
from app.models.alert import Alert
from app.services.budget_service import BudgetService
from app.services.transaction_service import TransactionService
from app.services.alert_service import AlertService


def test_alert_thresholds_80_100_120(test_user):
    """
    Test real automatic threshold triggers:
    Food Budget = 1,500
    - When spending reaches 1,200 (80%) -> WARNING_80 alert
    - When spending reaches 1,500 (100%) -> LIMIT_REACHED_100 alert
    - When spending reaches 1,800 (120%) -> CRITICAL_120 alert
    """
    BudgetService.create_budget(test_user.id, 'Food', '1500.00', 4, 2026)

    # 1. Spend 1,200 (80%)
    t1 = TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '1200.00',
        'category': 'Food',
        'transaction_date': date(2026, 4, 5),
        'payment_method': 'UPI'
    })

    alerts = Alert.query.filter_by(user_id=test_user.id, category='Food').all()
    assert len(alerts) == 1
    assert alerts[0].alert_type == Alert.TYPE_WARNING_80
    assert alerts[0].status == Alert.STATUS_UNREAD
    assert "80.0%" in alerts[0].message

    # 2. Spend additional 300 -> Total 1,500 (100%)
    t2 = TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '300.00',
        'category': 'Food',
        'transaction_date': date(2026, 4, 10),
        'payment_method': 'Cash'
    })

    alerts = Alert.query.filter_by(user_id=test_user.id, category='Food').all()
    types = [a.alert_type for a in alerts]
    assert Alert.TYPE_LIMIT_REACHED_100 in types

    # 3. Spend additional 300 -> Total 1,800 (120%)
    t3 = TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '300.00',
        'category': 'Food',
        'transaction_date': date(2026, 4, 15),
        'payment_method': 'Debit Card'
    })

    alerts = Alert.query.filter_by(user_id=test_user.id, category='Food').all()
    types = [a.alert_type for a in alerts]
    assert Alert.TYPE_CRITICAL_120 in types


def test_alert_deduplication(test_user):
    """
    Test that recording multiple transactions within the same threshold tier
    does not create duplicate alerts.
    """
    BudgetService.create_budget(test_user.id, 'Transportation', '1000.00', 4, 2026)

    # First transaction at 850 (85% -> Warning)
    TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '850.00',
        'category': 'Transportation',
        'transaction_date': date(2026, 4, 5),
        'payment_method': 'UPI'
    })

    # Second transaction at 50 (Total 900 -> 90% -> still Warning)
    TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '50.00',
        'category': 'Transportation',
        'transaction_date': date(2026, 4, 6),
        'payment_method': 'UPI'
    })

    warning_alerts = Alert.query.filter_by(
        user_id=test_user.id,
        category='Transportation',
        alert_type=Alert.TYPE_WARNING_80
    ).all()
    assert len(warning_alerts) == 1, "Expected exactly 1 warning alert due to deduplication"


def test_alert_reconciliation_on_delete_or_edit(test_user):
    """
    Test alert reconciliation:
    If transaction is deleted or reduced so spending drops below 80%,
    active unread warning alerts are reconciled.
    """
    BudgetService.create_budget(test_user.id, 'Shopping', '2000.00', 4, 2026)

    # Spend 1,800 (90% -> triggers Warning)
    t = TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '1800.00',
        'category': 'Shopping',
        'transaction_date': date(2026, 4, 10),
        'payment_method': 'Credit Card'
    })

    assert Alert.query.filter_by(user_id=test_user.id, category='Shopping').count() == 1

    # Delete transaction -> spending drops to 0 (<80%)
    TransactionService.delete_transaction(t.id, test_user.id)

    # Unread warning alert should be reconciled
    active_alerts = Alert.query.filter_by(
        user_id=test_user.id,
        category='Shopping',
        status=Alert.STATUS_UNREAD
    ).all()
    assert len(active_alerts) == 0


def test_alert_mark_as_read(auth_client, test_user):
    """Test marking an alert as read via API."""
    BudgetService.create_budget(test_user.id, 'Food', '1000.00', 4, 2026)
    TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '850.00',
        'category': 'Food',
        'transaction_date': date(2026, 4, 2),
        'payment_method': 'UPI'
    })

    alert = Alert.query.filter_by(user_id=test_user.id, category='Food').first()
    assert alert.status == Alert.STATUS_UNREAD

    res = auth_client.post(f'/alerts/api/{alert.id}/read')
    assert res.status_code == 200
    updated_alert = Alert.query.get(alert.id)
    assert updated_alert.status == Alert.STATUS_READ
    assert updated_alert.read_at is not None
