from app.models.user import User


def test_password_hashing(test_user):
    """Verify password is encrypted using Werkzeug and not stored in plain text."""
    assert test_user.password_hash != "Password123"
    assert test_user.check_password("Password123") is True
    assert test_user.check_password("WrongPassword") is False


def test_registration_success(client):
    """Verify user can register successfully with valid inputs."""
    res = client.post('/auth/register', data={
        'name': 'Pooja Verma',
        'email': 'pooja@example.com',
        'password': 'SecurePassword123',
        'confirm_password': 'SecurePassword123'
    }, follow_redirects=True)
    assert res.status_code == 200
    user = User.query.filter_by(email='pooja@example.com').first()
    assert user is not None
    assert user.name == 'Pooja Verma'


def test_registration_duplicate_email(client, test_user):
    """Verify system blocks registration with duplicate email."""
    res = client.post('/auth/register', data={
        'name': 'Duplicate User',
        'email': test_user.email,
        'password': 'Password123',
        'confirm_password': 'Password123'
    }, follow_redirects=True)
    assert res.status_code == 400
    assert b"already exists" in res.data


def test_login_success(client, test_user):
    """Verify successful login redirects to dashboard."""
    res = client.post('/auth/login', data={
        'email': test_user.email,
        'password': 'Password123'
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Financial Dashboard" in res.data or b"Dashboard" in res.data


def test_login_invalid_credentials(client, test_user):
    """Verify generic error on invalid password."""
    res = client.post('/auth/login', data={
        'email': test_user.email,
        'password': 'WrongPassword123'
    }, follow_redirects=True)
    assert res.status_code == 401
    assert b"Invalid email or password" in res.data


def test_logout(auth_client):
    """Verify logout redirects to login page."""
    res = auth_client.get('/auth/logout', follow_redirects=True)
    assert res.status_code == 200
    assert b"Sign In" in res.data or b"login" in res.data.lower()


def test_unauthorized_route_protection(client):
    """Verify unauthenticated user cannot access protected pages and is redirected."""
    res = client.get('/dashboard/', follow_redirects=False)
    assert res.status_code == 302
    assert '/auth/login' in res.headers['Location']
