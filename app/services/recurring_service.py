from datetime import date, timedelta
from app.extensions import db
from app.models.recurring_expense import RecurringTransaction
from app.models.transaction import Transaction
from app.services.transaction_service import TransactionService
from app.utils.dates import get_kolkata_today, parse_date_str
from app.utils.validators import validate_amount, validate_category, validate_payment_method


class RecurringService:
    """Service layer for managing Recurring Bills, Subscriptions, EMIs & Auto-Logging."""

    @staticmethod
    def get_user_recurring(user_id: int, active_only: bool = False) -> list[RecurringTransaction]:
        query = RecurringTransaction.query.filter_by(user_id=user_id)
        if active_only:
            query = query.filter_by(is_active=True)
        return query.order_by(RecurringTransaction.is_active.desc(), RecurringTransaction.next_due_date.asc()).all()

    @staticmethod
    def get_upcoming_bills(user_id: int, days_ahead: int = 7) -> list[dict]:
        """Return active recurring expenses/incomes due within `days_ahead` days or overdue."""
        today = get_kolkata_today()
        cutoff = today + timedelta(days=days_ahead)
        items = RecurringTransaction.query.filter(
            RecurringTransaction.user_id == user_id,
            RecurringTransaction.is_active.is_(True),
            RecurringTransaction.next_due_date <= cutoff
        ).order_by(RecurringTransaction.next_due_date.asc()).all()
        return [item.to_dict(reference_date=today) for item in items]

    @staticmethod
    def create_recurring(user_id: int, data: dict) -> RecurringTransaction:
        title = (data.get('title') or '').strip()
        if not title or len(title) < 2:
            raise ValueError("Bill / EMI title must be at least 2 characters.")
        if len(title) > 100:
            title = title[:100]

        t_type = (data.get('transaction_type') or 'EXPENSE').upper().strip()
        if t_type not in Transaction.TRANSACTION_TYPES:
            raise ValueError("Transaction type must be INCOME or EXPENSE.")

        is_income = (t_type == Transaction.TYPE_INCOME)
        amount = validate_amount(data.get('amount'))
        category = validate_category(data.get('category'), is_income=is_income)
        payment_method = validate_payment_method(data.get('payment_method') or 'Bank Transfer')

        freq = (data.get('frequency') or RecurringTransaction.FREQ_MONTHLY).upper().strip()
        if freq not in RecurringTransaction.FREQUENCIES:
            raise ValueError(f"Frequency must be one of: {', '.join(RecurringTransaction.FREQUENCIES)}")

        due_raw = data.get('next_due_date')
        if isinstance(due_raw, str) and due_raw.strip():
            next_due = parse_date_str(due_raw)
        elif isinstance(due_raw, date):
            next_due = due_raw
        else:
            next_due = get_kolkata_today()

        notes = (data.get('notes') or '').strip()[:255]
        auto_remind = bool(data.get('auto_remind', True))

        rec = RecurringTransaction(
            user_id=user_id,
            title=title,
            transaction_type=t_type,
            amount=amount,
            category=category,
            payment_method=payment_method,
            frequency=freq,
            next_due_date=next_due,
            is_active=True,
            auto_remind=auto_remind,
            notes=notes
        )
        db.session.add(rec)
        db.session.commit()
        return rec

    @staticmethod
    def log_due_occurrence(recurring_id: int, user_id: int) -> tuple[RecurringTransaction, Transaction]:
        """
        Convert a due recurring bill/EMI into an actual Transaction record,
        automatically trigger budget alerts, and advance next_due_date.
        """
        rec = RecurringTransaction.query.filter_by(id=recurring_id, user_id=user_id).first()
        if not rec:
            raise ValueError("Recurring item not found or access denied.")

        today = get_kolkata_today()
        txn = TransactionService.create_transaction(user_id, {
            'transaction_type': rec.transaction_type,
            'amount': str(rec.amount),
            'category': rec.category,
            'transaction_date': today,
            'payment_method': rec.payment_method,
            'description': f"{rec.title} ({rec.frequency.title()} Recurring)"
        })

        rec.last_logged_date = today
        rec.advance_due_date()
        db.session.commit()
        return rec, txn

    @staticmethod
    def toggle_active(recurring_id: int, user_id: int) -> RecurringTransaction:
        rec = RecurringTransaction.query.filter_by(id=recurring_id, user_id=user_id).first()
        if not rec:
            raise ValueError("Recurring item not found or access denied.")
        rec.is_active = not rec.is_active
        db.session.commit()
        return rec

    @staticmethod
    def delete_recurring(recurring_id: int, user_id: int) -> bool:
        rec = RecurringTransaction.query.filter_by(id=recurring_id, user_id=user_id).first()
        if not rec:
            return False
        db.session.delete(rec)
        db.session.commit()
        return True
