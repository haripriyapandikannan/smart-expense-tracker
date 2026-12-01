from datetime import date, timedelta
from decimal import Decimal
from app.extensions import db
from app.models.transaction import Transaction
from app.models.budget import Budget
from app.models.alert import Alert
from app.services.intelligence_service import IntelligenceService
from app.services.recurring_service import RecurringService
from app.utils.dates import get_kolkata_today


def test_anomaly_detection_and_health_score(app, test_user):
    today = get_kolkata_today()
    with app.app_context():
        db.session.add(Transaction(
            user_id=test_user.id,
            transaction_type=Transaction.TYPE_INCOME,
            amount=Decimal("50000.00"),
            category="Salary",
            transaction_date=today.replace(day=1),
            payment_method="Bank Transfer",
            description="Salary"
        ))
        # Normal Food expenses around 800-1000
        for d, amt in [(2, "800.00"), (3, "900.00"), (4, "950.00"), (5, "850.00")]:
            db.session.add(Transaction(
                user_id=test_user.id,
                transaction_type=Transaction.TYPE_EXPENSE,
                amount=Decimal(amt),
                category="Food",
                transaction_date=today.replace(day=min(d, today.day)),
                payment_method="UPI",
                description="Daily meal"
            ))
        # Huge anomalous Food spike
        db.session.add(Transaction(
            user_id=test_user.id,
            transaction_type=Transaction.TYPE_EXPENSE,
            amount=Decimal("8500.00"),
            category="Food",
            transaction_date=today,
            payment_method="Credit Card",
            description="Luxury banquet catering"
        ))
        db.session.commit()

        anomalies = IntelligenceService.detect_spending_anomalies(test_user.id, today.month, today.year)
        assert len(anomalies) >= 1
        assert anomalies[0]['amount'] == 8500.0
        assert anomalies[0]['severity'] == 'HIGH'

        health = IntelligenceService.calculate_financial_health_score(test_user.id, today.month, today.year)
        assert 0 <= health['score'] <= 100
        assert len(health['dimensions']) == 4
        assert len(health['recommendations']) >= 1


def test_ml_regression_prediction(app, test_user):
    today = get_kolkata_today().replace(day=1)
    with app.app_context():
        for months_back, amt in [(2, "10000.00"), (1, "12000.00"), (0, "14000.00")]:
            dt = today - timedelta(days=30 * months_back)
            db.session.add(Transaction(
                user_id=test_user.id,
                transaction_type=Transaction.TYPE_EXPENSE,
                amount=Decimal(amt),
                category="Shopping",
                transaction_date=dt,
                payment_method="UPI",
                description="Monthly spend"
            ))
        db.session.commit()

        ml_pred = IntelligenceService.predict_next_month_ml(test_user.id, today.month, today.year)
        assert ml_pred['has_ml_data'] is True
        assert ml_pred['predicted_next_month'] > 12000.0
        assert ml_pred['trend_direction'] == 'increasing'


def test_recurring_bills_workflow_and_isolation(app, client, test_user, other_user):
    today = get_kolkata_today()
    with app.app_context():
        rec = RecurringService.create_recurring(test_user.id, {
            'title': 'Hostel Wi-Fi',
            'transaction_type': 'EXPENSE',
            'amount': '1000.00',
            'category': 'Bills and Utilities',
            'frequency': 'MONTHLY',
            'payment_method': 'UPI',
            'next_due_date': today
        })
        db.session.add(Budget(
            user_id=test_user.id,
            category='Bills and Utilities',
            amount_limit=Decimal('1000.00'),
            budget_month=today.month,
            budget_year=today.year
        ))
        db.session.commit()
        rec_id = rec.id

        # Log occurrence creates Transaction + advances due date + triggers budget alert
        updated_rec, txn = RecurringService.log_due_occurrence(rec_id, test_user.id)
        assert txn.amount == Decimal('1000.00')
        assert updated_rec.next_due_date > today
        assert Alert.query.filter_by(user_id=test_user.id, category='Bills and Utilities').count() >= 1

    # Verify other_user cannot access or delete test_user's recurring item
    with client.session_transaction() as sess:
        sess['_user_id'] = str(other_user.id)
        sess['_fresh'] = True

    res_del = client.delete(f'/recurring/api/{rec_id}')
    assert res_del.status_code == 404


def test_analytics_and_recurring_pages_render(auth_client):
    assert auth_client.get('/analytics/').status_code == 200
    assert auth_client.get('/recurring/').status_code == 200
    assert auth_client.get('/dashboard/').status_code == 200
