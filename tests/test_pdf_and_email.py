from decimal import Decimal
from app.extensions import db
from app.models.budget import Budget
from app.models.transaction import Transaction
from app.models.user_preference import EmailNotificationLog
from app.services.email_service import EmailService
from app.services.transaction_service import TransactionService
from app.utils.dates import get_kolkata_today


def test_pdf_statement_export_returns_valid_pdf(auth_client, app, test_user):
    today = get_kolkata_today()
    with app.app_context():
        db.session.add(Transaction(
            user_id=test_user.id,
            transaction_type=Transaction.TYPE_EXPENSE,
            amount=Decimal("1250.00"),
            category="Food",
            transaction_date=today,
            payment_method="UPI",
            description="PDF Verification Meal"
        ))
        db.session.commit()

    resp = auth_client.get(f'/reports/export/statement.pdf?month={today.month}&year={today.year}')
    assert resp.status_code == 200
    assert resp.mimetype == 'application/pdf'
    assert resp.data.startswith(b'%PDF-1.')
    assert len(resp.data) > 1000


def test_budget_alert_triggers_email_audit_log(app, test_user):
    today = get_kolkata_today()
    with app.app_context():
        db.session.add(Budget(
            user_id=test_user.id,
            category='Food',
            amount_limit=Decimal('1000.00'),
            budget_month=today.month,
            budget_year=today.year
        ))
        db.session.commit()

        # Spend 850 -> 85% -> creates WARNING_80 alert and dispatches EmailNotificationLog
        TransactionService.create_transaction(test_user.id, {
            'transaction_type': 'EXPENSE',
            'amount': '850.00',
            'category': 'Food',
            'transaction_date': today,
            'payment_method': 'UPI',
            'description': 'Dinner party'
        })

        logs = EmailNotificationLog.query.filter_by(user_id=test_user.id).all()
        assert len(logs) == 1
        assert logs[0].event_type == 'WARNING_80'
        assert logs[0].delivery_status == EmailNotificationLog.STATUS_SIMULATED

        # Disable email alerts and verify subsequent 100% threshold does not create email log
        pref = EmailService.get_or_create_preferences(test_user.id)
        pref.email_alerts_enabled = False
        db.session.commit()

        TransactionService.create_transaction(test_user.id, {
            'transaction_type': 'EXPENSE',
            'amount': '200.00',
            'category': 'Food',
            'transaction_date': today,
            'payment_method': 'UPI',
            'description': 'Snacks'
        })
        assert EmailNotificationLog.query.filter_by(user_id=test_user.id).count() == 1


def test_settings_notification_preferences_and_test_email(auth_client, app, test_user):
    resp = auth_client.post('/settings/', data={
        'action': 'update_notifications',
        'notification_email': 'alerts@example.com',
        'email_alerts_enabled': 'on'
    }, follow_redirects=True)
    assert resp.status_code == 200

    resp_test = auth_client.post('/settings/', data={
        'action': 'send_test_email'
    }, follow_redirects=True)
    assert resp_test.status_code == 200

    with app.app_context():
        logs = EmailNotificationLog.query.filter_by(user_id=test_user.id, event_type='TEST_ALERT').all()
        assert len(logs) == 1
        assert logs[0].recipient_email == 'alerts@example.com'
