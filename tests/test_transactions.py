from decimal import Decimal
from datetime import date
from app.models.transaction import Transaction
from app.services.transaction_service import TransactionService


def test_create_transaction_success(auth_client, test_user):
    """Test creating an expense transaction via API."""
    res = auth_client.post('/transactions/api', json={
        'transaction_type': 'EXPENSE',
        'amount': '1500.50',
        'category': 'Food',
        'transaction_date': date.today().isoformat(),
        'payment_method': 'UPI',
        'description': 'Weekly Groceries'
    })
    assert res.status_code == 201
    data = res.get_json()
    assert data['success'] is True
    assert data['transaction']['amount'] == 1500.50

    t = Transaction.query.filter_by(user_id=test_user.id).first()
    assert t is not None
    assert t.amount == Decimal('1500.50')
    assert t.category == 'Food'


def test_invalid_transaction_amount(auth_client):
    """Test validation blocks negative, zero, or non-numeric amounts."""
    res1 = auth_client.post('/transactions/api', json={
        'transaction_type': 'EXPENSE',
        'amount': '-500',
        'category': 'Food',
        'payment_method': 'Cash'
    })
    assert res1.status_code == 400

    res2 = auth_client.post('/transactions/api', json={
        'transaction_type': 'EXPENSE',
        'amount': '0',
        'category': 'Food',
        'payment_method': 'Cash'
    })
    assert res2.status_code == 400

    res3 = auth_client.post('/transactions/api', json={
        'transaction_type': 'EXPENSE',
        'amount': 'invalid_num',
        'category': 'Food',
        'payment_method': 'Cash'
    })
    assert res3.status_code == 400


def test_update_transaction(auth_client, test_user):
    """Test editing an existing transaction."""
    t = TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '800.00',
        'category': 'Shopping',
        'payment_method': 'Debit Card',
        'description': 'Books'
    })

    res = auth_client.put(f'/transactions/api/{t.id}', json={
        'amount': '950.00',
        'description': 'Books and stationery'
    })
    assert res.status_code == 200
    updated_t = Transaction.query.get(t.id)
    assert updated_t.amount == Decimal('950.00')
    assert updated_t.description == 'Books and stationery'


def test_delete_transaction(auth_client, test_user):
    """Test deleting a transaction."""
    t = TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'INCOME',
        'amount': '5000.00',
        'category': 'Freelance',
        'payment_method': 'Bank Transfer'
    })

    res = auth_client.delete(f'/transactions/api/{t.id}')
    assert res.status_code == 200
    assert Transaction.query.get(t.id) is None


def test_user_transaction_isolation(auth_client, other_user):
    """Verify a user cannot read, update, or delete another user's transactions."""
    other_t = TransactionService.create_transaction(other_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '3000.00',
        'category': 'Entertainment',
        'payment_method': 'Credit Card'
    })

    # Read attempt by test_user
    res_get = auth_client.get(f'/transactions/api/{other_t.id}')
    assert res_get.status_code == 404

    # Update attempt by test_user
    res_put = auth_client.put(f'/transactions/api/{other_t.id}', json={'amount': '1.00'})
    assert res_put.status_code == 404

    # Delete attempt by test_user
    res_del = auth_client.delete(f'/transactions/api/{other_t.id}')
    assert res_del.status_code == 404

    # Record must remain untouched
    assert Transaction.query.get(other_t.id).amount == Decimal('3000.00')
