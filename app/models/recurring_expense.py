from datetime import datetime, date
from dateutil.relativedelta import relativedelta
from app.extensions import db
from app.utils.dates import get_kolkata_today


class RecurringTransaction(db.Model):
    __tablename__ = 'recurring_transactions'

    FREQ_WEEKLY = 'WEEKLY'
    FREQ_MONTHLY = 'MONTHLY'
    FREQ_YEARLY = 'YEARLY'
    FREQUENCIES = [FREQ_WEEKLY, FREQ_MONTHLY, FREQ_YEARLY]

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False)
    transaction_type = db.Column(db.String(10), default='EXPENSE', nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    payment_method = db.Column(db.String(30), default='Bank Transfer', nullable=False)
    frequency = db.Column(db.String(15), default=FREQ_MONTHLY, nullable=False)
    next_due_date = db.Column(db.Date, nullable=False, index=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    auto_remind = db.Column(db.Boolean, default=True, nullable=False)
    last_logged_date = db.Column(db.Date, nullable=True)
    notes = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        db.CheckConstraint("amount > 0", name="chk_rec_positive_amount"),
        db.CheckConstraint("transaction_type IN ('INCOME', 'EXPENSE')", name="chk_rec_transaction_type"),
    )

    def advance_due_date(self) -> date:
        """Advance next_due_date according to configured frequency."""
        if self.frequency == self.FREQ_WEEKLY:
            self.next_due_date = self.next_due_date + relativedelta(weeks=1)
        elif self.frequency == self.FREQ_YEARLY:
            self.next_due_date = self.next_due_date + relativedelta(years=1)
        else:
            self.next_due_date = self.next_due_date + relativedelta(months=1)
        return self.next_due_date

    def to_dict(self, reference_date: date = None) -> dict:
        today = reference_date or get_kolkata_today()
        days_until_due = (self.next_due_date - today).days if self.next_due_date else 0
        return {
            'id': self.id,
            'user_id': self.user_id,
            'title': self.title,
            'transaction_type': self.transaction_type,
            'amount': float(self.amount) if self.amount is not None else 0.0,
            'category': self.category,
            'payment_method': self.payment_method,
            'frequency': self.frequency,
            'next_due_date': self.next_due_date.isoformat() if self.next_due_date else None,
            'is_active': bool(self.is_active),
            'auto_remind': bool(self.auto_remind),
            'last_logged_date': self.last_logged_date.isoformat() if self.last_logged_date else None,
            'notes': self.notes or '',
            'days_until_due': days_until_due,
            'is_overdue': bool(self.is_active and days_until_due < 0),
            'is_due_soon': bool(self.is_active and 0 <= days_until_due <= 7),
        }

    def __repr__(self) -> str:
        return f"<RecurringTransaction #{self.id} {self.title} ₹{self.amount} ({self.frequency})>"
