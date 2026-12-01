from decimal import Decimal
from datetime import date
from app.extensions import db
from app.models.transaction import Transaction
from app.services.ml_service import MLService
from app.services.sms_parser_service import SmartParserService


def test_ml_predicts_indian_expense_categories(app, test_user):
    with app.app_context():
        res_food = MLService.predict_category("Swiggy chicken biryani dinner", "EXPENSE", user_id=test_user.id)
        assert res_food["predicted_category"] == "Food"
        assert res_food["confidence"] > 15.0

        res_trans = MLService.predict_category("Uber cab airport ride", "EXPENSE", user_id=test_user.id)
        assert res_trans["predicted_category"] == "Transportation"

        res_bill = MLService.predict_category("TNEB electricity and Airtel broadband", "EXPENSE", user_id=test_user.id)
        assert res_bill["predicted_category"] == "Bills and Utilities"

        res_inc = MLService.predict_category("Monthly tech corp salary credit", "INCOME", user_id=test_user.id)
        assert res_inc["predicted_category"] == "Salary"


def test_ml_adaptive_user_learning(app, test_user):
    with app.app_context():
        # Teach custom keyword for Education
        for _ in range(3):
            db.session.add(Transaction(
                user_id=test_user.id,
                transaction_type=Transaction.TYPE_EXPENSE,
                amount=Decimal("500.00"),
                category="Education",
                transaction_date=date.today(),
                payment_method="UPI",
                description="Zorba Research Lab Fee"
            ))
        db.session.commit()

        pred = MLService.predict_category("Zorba Research Lab Fee", "EXPENSE", user_id=test_user.id)
        assert pred["predicted_category"] == "Education"
        assert pred["personalized_samples"] >= 3


def test_ml_model_metrics_valid():
    metrics = MLService.get_model_metrics()
    assert metrics["cv_folds"] == 5
    assert metrics["accuracy_pct"] > 50.0
    assert metrics["vocabulary_size"] > 20


def test_sms_parser_debit_and_credit(app, test_user):
    with app.app_context():
        parsed_upi = SmartParserService.parse_sms_text(
            "Rs.480.00 debited from A/c **4521 via UPI to SWIGGY on 01-12-2026.",
            user_id=test_user.id
        )
        assert parsed_upi["transaction_type"] == "EXPENSE"
        assert parsed_upi["amount"] == 480.0
        assert parsed_upi["payment_method"] == "UPI"
        assert parsed_upi["transaction_date"] == "2026-12-01"
        assert parsed_upi["category"] == "Food"

        parsed_salary = SmartParserService.parse_sms_text(
            "Your A/c XX5678 is credited with Rs 45,000.00 on 01-12-2026 for Monthly Salary.",
            user_id=test_user.id
        )
        assert parsed_salary["transaction_type"] == "INCOME"
        assert parsed_salary["amount"] == 45000.0
        assert parsed_salary["category"] == "Salary"


def test_receipt_ocr_parser(app, test_user):
    with app.app_context():
        receipt_txt = """
        HOTEL SARAVANA BHAVAN
        Date: 01/12/2026
        2x Mini Tiffin 240.00
        Filter Coffee 60.00
        GST 15.00
        Grand Total: Rs. 315.00
        Paid via UPI
        """
        parsed = SmartParserService.parse_receipt_text(receipt_txt, user_id=test_user.id)
        assert parsed["source"] == "RECEIPT_OCR"
        assert parsed["amount"] == 315.0
        assert parsed["transaction_date"] == "2026-12-01"
        assert parsed["payment_method"] == "UPI"
        assert parsed["category"] == "Food"


def test_parser_routes(auth_client):
    r1 = auth_client.post('/transactions/api/predict-category', json={
        'description': 'Zomato pizza lunch',
        'transaction_type': 'EXPENSE'
    })
    assert r1.status_code == 200
    assert r1.get_json()['predicted_category'] == 'Food'

    r2 = auth_client.post('/transactions/api/parse-sms', json={
        'sms_text': 'INR 1,299.00 spent on HDFC Debit Card at AMAZON INDIA on 28-11-2026'
    })
    assert r2.status_code == 200
    data2 = r2.get_json()['parsed']
    assert data2['amount'] == 1299.0
    assert data2['payment_method'] == 'Debit Card'

    r3 = auth_client.post('/transactions/api/parse-receipt', json={
        'ocr_text': 'APOLLO PHARMACY\n01-12-2026\nMedicines\nGrand Total: Rs. 640.50'
    })
    assert r3.status_code == 200
    data3 = r3.get_json()['parsed']
    assert data3['amount'] == 640.5
    assert data3['category'] == 'Healthcare'
