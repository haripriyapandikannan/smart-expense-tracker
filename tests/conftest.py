import pytest
from decimal import Decimal
from app import create_app
from app.extensions import db
from app.models.user import User


@pytest.fixture
def app():
    """Create test application configured with in-memory SQLite database."""
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Test client for HTTP requests."""
    return app.test_client()


@pytest.fixture
def test_user(app):
    """Primary test user fixture."""
    user = User(
        name="Test User",
        email="test@example.com",
        currency="INR"
    )
    user.set_password("Password123")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def other_user(app):
    """Secondary user fixture for tenancy & data isolation checks."""
    user = User(
        name="Other User",
        email="other@example.com",
        currency="INR"
    )
    user.set_password("Password123")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def auth_client(client, test_user):
    """Pre-authenticated test client."""
    with client.session_transaction() as sess:
        sess['_user_id'] = str(test_user.id)
        sess['_fresh'] = True
    return client
