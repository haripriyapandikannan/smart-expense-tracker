from app.utils.dates import get_kolkata_today


def test_mobile_health_and_auth_flow(client, test_user):
    h = client.get('/api/v1/health')
    assert h.status_code == 200
    assert h.get_json()['success'] is True

    # Unauthorized without token
    unauth = client.get('/api/v1/dashboard')
    assert unauth.status_code == 401

    # Login with test_user
    login_resp = client.post('/api/v1/auth/login', json={
        'email': test_user.email,
        'password': 'Password123'
    })
    assert login_resp.status_code == 200
    token = login_resp.get_json()['token']
    assert token

    headers = {'Authorization': f'Bearer {token}'}
    dash = client.get('/api/v1/dashboard', headers=headers)
    assert dash.status_code == 200
    assert dash.get_json()['user']['email'] == test_user.email


def test_mobile_register_and_crud_isolation(client, test_user, other_user):
    reg = client.post('/api/v1/auth/register', json={
        'name': 'Mobile User',
        'email': 'mobileuser@example.com',
        'password': 'Password123'
    })
    assert reg.status_code == 201
    token = reg.get_json()['token']
    headers = {'Authorization': f'Bearer {token}'}

    today = get_kolkata_today()
    # ML predict + SMS parse
    ml_resp = client.post('/api/v1/ml/predict-category', headers=headers, json={
        'description': 'Swiggy dinner order',
        'transaction_type': 'EXPENSE'
    })
    assert ml_resp.status_code == 200
    assert ml_resp.get_json()['predicted_category'] == 'Food'

    sms_resp = client.post('/api/v1/ml/parse-sms', headers=headers, json={
        'sms_text': 'Rs.550 debited via UPI to ZOMATO on 05-12-2026'
    })
    assert sms_resp.status_code == 200
    assert sms_resp.get_json()['parsed']['amount'] == 550.0

    # Create transaction & budget
    tx_resp = client.post('/api/v1/transactions', headers=headers, json={
        'transaction_type': 'EXPENSE',
        'amount': '900.00',
        'category': 'Food',
        'transaction_date': today.isoformat(),
        'payment_method': 'UPI',
        'description': 'Dinner'
    })
    assert tx_resp.status_code == 201
    tx_id = tx_resp.get_json()['transaction']['id']

    # Analytics endpoint
    ana_resp = client.get('/api/v1/analytics', headers=headers)
    assert ana_resp.status_code == 200
    assert 'health_score' in ana_resp.get_json()

    # Other user cannot delete Mobile User's transaction
    other_login = client.post('/api/v1/auth/login', json={
        'email': other_user.email,
        'password': 'Password123'
    })
    other_headers = {'Authorization': f"Bearer {other_login.get_json()['token']}"}
    del_forbidden = client.delete(f'/api/v1/transactions/{tx_id}', headers=other_headers)
    assert del_forbidden.status_code == 404
