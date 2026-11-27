from datetime import date
from app.services.transaction_service import TransactionService
from app.utils.security import sanitize_csv_cell


def test_csv_formula_injection_sanitization():
    """Verify cells starting with dangerous formula characters (=, +, -, @) are escaped."""
    assert sanitize_csv_cell("=1+1") == "'=1+1"
    assert sanitize_csv_cell("+cmd|' /C calc'!A0") == "'+cmd|' /C calc'!A0"
    assert sanitize_csv_cell("-5+2") == "'-5+2"
    assert sanitize_csv_cell("@SUM(A1:A10)") == "'@SUM(A1:A10)"
    assert sanitize_csv_cell("Normal Description") == "Normal Description"
    assert sanitize_csv_cell("1234.50") == "1234.50"


def test_csv_export_authorization(client):
    """Verify unauthorized users cannot access CSV export endpoints."""
    res = client.get('/reports/export/transactions.csv')
    assert res.status_code == 302
    assert '/auth/login' in res.headers['Location']


def test_csv_export_user_isolation(auth_client, test_user, other_user):
    """Verify exported CSV only includes the logged-in user's transactions and never another user's records."""
    # test_user transaction
    TransactionService.create_transaction(test_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '1234.00',
        'category': 'Food',
        'transaction_date': date(2026, 5, 10),
        'payment_method': 'UPI',
        'description': 'UniqueTestUserExpenseTag'
    })

    # other_user transaction
    TransactionService.create_transaction(other_user.id, {
        'transaction_type': 'EXPENSE',
        'amount': '9999.00',
        'category': 'Entertainment',
        'transaction_date': date(2026, 5, 10),
        'payment_method': 'Cash',
        'description': 'SecretOtherUserExpenseTag'
    })

    res = auth_client.get('/reports/export/transactions.csv?month=5&year=2026')
    assert res.status_code == 200
    assert res.headers['Content-Type'].startswith('text/csv')

    csv_content = res.data.decode('utf-8')
    assert 'UniqueTestUserExpenseTag' in csv_content
    assert 'SecretOtherUserExpenseTag' not in csv_content
    assert '9999.00' not in csv_content


def test_reports_page_render(auth_client):
    """Verify reports index page renders without URL build errors."""
    res = auth_client.get('/reports/')
    assert res.status_code == 200
    assert b"Financial Reports & Exports" in res.data
    assert b"Export Monthly Summary (CSV)" in res.data


def test_monthly_summary_csv_export(auth_client, test_user):
    """Verify monthly summary CSV can be downloaded successfully."""
    res = auth_client.get('/reports/export/summary.csv?month=5&year=2026')
    assert res.status_code == 200
    assert res.headers['Content-Type'].startswith('text/csv')
    assert b"MONTHLY FINANCIAL SUMMARY REPORT" in res.data

