from app import create_app
from app.utils.security import is_login_throttled, record_failed_login, clear_failed_login, MAX_LOGIN_ATTEMPTS


def test_login_rate_throttling(client):
    """Verify login throttling blocks brute-force login attempts after repeated failures."""
    test_email = "bruteforce_target@example.com"

    # Simulate failures up to max limit
    with client.session_transaction() as sess:
        pass  # Initialize session

    for i in range(MAX_LOGIN_ATTEMPTS):
        res = client.post('/auth/login', data={'email': test_email, 'password': 'WrongPassword'})
        assert res.status_code == 401

    # Next attempt should be throttled (HTTP 429)
    res_throttled = client.post('/auth/login', data={'email': test_email, 'password': 'WrongPassword'})
    assert res_throttled.status_code == 429
    assert b"Too many failed login attempts" in res_throttled.data


def test_csrf_protection_active_in_development_app():
    """Verify CSRF protection is properly configured in application factory."""
    dev_app = create_app('development')
    assert dev_app.config['WTF_CSRF_ENABLED'] is True
