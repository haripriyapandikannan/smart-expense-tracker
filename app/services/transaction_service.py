from decimal import Decimal
from datetime import datetime, date
from app.extensions import db
from app.models.transaction import Transaction
from app.services.alert_service import AlertService
from app.utils.validators import validate_amount, validate_category, validate_payment_method
from app.utils.dates import parse_date_str


class TransactionService:
    @staticmethod
    def create_transaction(user_id: int, data: dict) -> Transaction:
        """Create a new income or expense transaction and trigger budget alert evaluations."""
        t_type = (data.get('transaction_type') or '').upper().strip()
        if t_type not in Transaction.TRANSACTION_TYPES:
            raise ValueError(f"Invalid transaction type '{t_type}'. Must be INCOME or EXPENSE.")

        is_income = (t_type == Transaction.TYPE_INCOME)
        amount = validate_amount(data.get('amount'))
        category = validate_category(data.get('category'), is_income=is_income)
        payment_method = validate_payment_method(data.get('payment_method'))

        t_date = data.get('transaction_date')
        if isinstance(t_date, str):
            t_date = parse_date_str(t_date)
        elif not isinstance(t_date, (date, datetime)):
            t_date = date.today()

        description = (data.get('description') or '').strip()
        if len(description) > 255:
            description = description[:255]

        transaction = Transaction(
            user_id=user_id,
            transaction_type=t_type,
            amount=amount,
            category=category,
            transaction_date=t_date,
            payment_method=payment_method,
            description=description
        )

        db.session.add(transaction)
        db.session.commit()

        # If it's an expense, evaluate alert thresholds for this category in that month/year
        if t_type == Transaction.TYPE_EXPENSE:
            AlertService.evaluate_and_sync_budget_alerts(
                user_id=user_id,
                category=category,
                month=t_date.month,
                year=t_date.year
            )

        return transaction

    @staticmethod
    def get_transaction_by_id(transaction_id: int, user_id: int) -> Transaction:
        """Retrieve transaction ensuring user ownership."""
        return Transaction.query.filter_by(id=transaction_id, user_id=user_id).first()

    @staticmethod
    def update_transaction(transaction_id: int, user_id: int, data: dict) -> Transaction:
        """Update existing transaction and re-evaluate budget alerts."""
        transaction = TransactionService.get_transaction_by_id(transaction_id, user_id)
        if not transaction:
            raise ValueError("Transaction not found or access denied.")

        old_category = transaction.category
        old_month = transaction.transaction_date.month
        old_year = transaction.transaction_date.year
        old_type = transaction.transaction_type

        if 'transaction_type' in data:
            t_type = data['transaction_type'].upper().strip()
            if t_type not in Transaction.TRANSACTION_TYPES:
                raise ValueError("Invalid transaction type.")
            transaction.transaction_type = t_type

        is_income = (transaction.transaction_type == Transaction.TYPE_INCOME)

        if 'amount' in data:
            transaction.amount = validate_amount(data['amount'])

        if 'category' in data:
            transaction.category = validate_category(data['category'], is_income=is_income)

        if 'payment_method' in data:
            transaction.payment_method = validate_payment_method(data['payment_method'])

        if 'transaction_date' in data:
            t_date = data['transaction_date']
            if isinstance(t_date, str):
                t_date = parse_date_str(t_date)
            transaction.transaction_date = t_date

        if 'description' in data:
            desc = (data['description'] or '').strip()
            transaction.description = desc[:255] if len(desc) > 255 else desc

        transaction.updated_at = datetime.utcnow()
        db.session.commit()

        # Re-evaluate previous budget category/month if it changed
        if old_type == Transaction.TYPE_EXPENSE:
            AlertService.evaluate_and_sync_budget_alerts(
                user_id=user_id,
                category=old_category,
                month=old_month,
                year=old_year
            )

        # Evaluate new budget category/month
        if transaction.transaction_type == Transaction.TYPE_EXPENSE:
            AlertService.evaluate_and_sync_budget_alerts(
                user_id=user_id,
                category=transaction.category,
                month=transaction.transaction_date.month,
                year=transaction.transaction_date.year
            )

        return transaction

    @staticmethod
    def delete_transaction(transaction_id: int, user_id: int) -> bool:
        """Delete transaction and reconcile budget alerts."""
        transaction = TransactionService.get_transaction_by_id(transaction_id, user_id)
        if not transaction:
            return False

        category = transaction.category
        month = transaction.transaction_date.month
        year = transaction.transaction_date.year
        t_type = transaction.transaction_type

        db.session.delete(transaction)
        db.session.commit()

        # Reconcile alerts if expense was deleted
        if t_type == Transaction.TYPE_EXPENSE:
            AlertService.evaluate_and_sync_budget_alerts(
                user_id=user_id,
                category=category,
                month=month,
                year=year
            )

        return True

    @staticmethod
    def get_filtered_transactions(
        user_id: int,
        transaction_type: str = None,
        category: str = None,
        search_query: str = None,
        start_date: date = None,
        end_date: date = None,
        month: int = None,
        year: int = None,
        sort_by: str = 'date',
        sort_order: str = 'desc',
        page: int = 1,
        per_page: int = 15
    ):
        """Query transactions with complete filtering, sorting, and pagination."""
        query = Transaction.query.filter_by(user_id=user_id)

        if transaction_type and transaction_type.upper() in Transaction.TRANSACTION_TYPES:
            query = query.filter(Transaction.transaction_type == transaction_type.upper())

        if category and category.strip():
            query = query.filter(Transaction.category == category.strip())

        if search_query and search_query.strip():
            sq = f"%{search_query.strip()}%"
            query = query.filter(Transaction.description.ilike(sq) | Transaction.category.ilike(sq))

        if start_date:
            query = query.filter(Transaction.transaction_date >= start_date)

        if end_date:
            query = query.filter(Transaction.transaction_date <= end_date)

        if month and year:
            from app.utils.dates import get_month_date_range
            m_start, m_end = get_month_date_range(year, month)
            query = query.filter(Transaction.transaction_date >= m_start, Transaction.transaction_date <= m_end)

        # Sorting
        if sort_by == 'amount':
            col = Transaction.amount
        elif sort_by == 'category':
            col = Transaction.category
        else:
            col = Transaction.transaction_date

        if sort_order.lower() == 'asc':
            query = query.order_by(col.asc(), Transaction.id.asc())
        else:
            query = query.order_by(col.desc(), Transaction.id.desc())

        if per_page is None:
            return query.all()

        return query.paginate(page=page, per_page=per_page, error_out=False)
