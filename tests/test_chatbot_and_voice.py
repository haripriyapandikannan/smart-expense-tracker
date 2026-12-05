from decimal import Decimal
from app.extensions import db
from app.models.budget import Budget
from app.models.transaction import Transaction
from app.services.chatbot_service import ChatbotService
from app.services.sms_parser_service import SmartParserService
from app.utils.dates import get_kolkata_today


def test_voice_expense_parser(app, test_user):
    with app.app_context():
        parsed = SmartParserService.parse_voice_text(
            "Spent 250 rupees on Swiggy for dinner",
            user_id=test_user.id
        )
        assert parsed['source'] == 'VOICE_INPUT'
        assert parsed['transaction_type'] == 'EXPENSE'
        assert parsed['amount'] == 250.0
        assert parsed['category'] == 'Food'

        parsed_income = SmartParserService.parse_voice_text(
            "Received 15000 freelance consulting payment",
            user_id=test_user.id
        )
        assert parsed_income['transaction_type'] == 'INCOME'
        assert parsed_income['amount'] == 15000.0
        assert parsed_income['category'] == 'Freelance'


def test_chatbot_intents(app, test_user):
    today = get_kolkata_today()
    with app.app_context():
        db.session.add(Transaction(
            user_id=test_user.id,
            transaction_type=Transaction.TYPE_INCOME,
            amount=Decimal("50000.00"),
            category="Salary",
            transaction_date=today,
            payment_method="Bank Transfer",
            description="Salary"
        ))
        db.session.add(Transaction(
            user_id=test_user.id,
            transaction_type=Transaction.TYPE_EXPENSE,
            amount=Decimal("2000.00"),
            category="Shopping",
            transaction_date=today,
            payment_method="UPI",
            description="Amazon order"
        ))
        db.session.add(Budget(
            user_id=test_user.id,
            category="Shopping",
            amount_limit=Decimal("5000.00"),
            budget_month=today.month,
            budget_year=today.year
        ))
        db.session.commit()

        r_afford = ChatbotService.answer_query(test_user.id, "Can I spend ₹2,000 on Shopping?", today.month, today.year)
        assert r_afford['intent'] == 'AFFORDABILITY_CHECK'
        assert 'safely spend' in r_afford['reply'].lower()

        r_over = ChatbotService.answer_query(test_user.id, "Can I spend ₹4,000 on Shopping?", today.month, today.year)
        assert r_over['intent'] == 'AFFORDABILITY_CHECK'
        assert 'caution' in r_over['reply'].lower()

        r_health = ChatbotService.answer_query(test_user.id, "What is my Health Score?", today.month, today.year)
        assert r_health['intent'] == 'HEALTH_SCORE'
        assert '/100' in r_health['reply']

        r_summary = ChatbotService.answer_query(test_user.id, "Show my monthly summary", today.month, today.year)
        assert r_summary['intent'] == 'SUMMARY'


def test_web_and_mobile_chat_and_voice_routes(auth_client, client, test_user):
    # Web routes
    r_voice = auth_client.post('/transactions/api/parse-voice', json={
        'voice_text': 'Paid 180 for Uber cab via UPI'
    })
    assert r_voice.status_code == 200
    assert r_voice.get_json()['parsed']['category'] == 'Transportation'

    r_chat = auth_client.post('/analytics/api/chat', json={
        'message': 'What is my Health Score?'
    })
    assert r_chat.status_code == 200
    assert r_chat.get_json()['intent'] == 'HEALTH_SCORE'

    # Mobile API routes
    login = client.post('/api/v1/auth/login', json={'email': test_user.email, 'password': 'Password123'})
    headers = {'Authorization': f"Bearer {login.get_json()['token']}"}

    m_voice = client.post('/api/v1/ml/parse-voice', headers=headers, json={
        'voice_text': 'Spent 350 on Zomato lunch'
    })
    assert m_voice.status_code == 200
    assert m_voice.get_json()['parsed']['amount'] == 350.0

    m_chat = client.post('/api/v1/chat', headers=headers, json={
        'message': 'Show upcoming bills'
    })
    assert m_chat.status_code == 200
    assert m_chat.get_json()['intent'] == 'RECURRING_BILLS'
