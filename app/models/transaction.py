from datetime import datetime, date
from decimal import Decimal
from app.extensions import db


class Transaction(db.Model):
    __tablename__ = 'transactions'

    # Supported constants
    TYPE_INCOME = 'INCOME'
    TYPE_EXPENSE = 'EXPENSE'
    TRANSACTION_TYPES = [TYPE_INCOME, TYPE_EXPENSE]

    EXPENSE_CATEGORIES = [
        'Food',
        'Transportation',
        'Shopping',
        'Education',
        'Bills and Utilities',
        'Healthcare',
        'Entertainment',
        'Housing',
        'Personal Care',
        'Other'
    ]

    INCOME_CATEGORIES = [
        'Salary',
        'Allowance',
        'Freelance',
        'Scholarship',
        'Other Income'
    ]

    PAYMENT_METHODS = [
        'Cash',
        'UPI',
        'Debit Card',
        'Credit Card',
        'Bank Transfer',
        'Other'
    ]

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    transaction_type = db.Column(db.String(10), nullable=False)  # 'INCOME' or 'EXPENSE'
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    category = db.Column(db.String(50), nullable=False, index=True)
    transaction_date = db.Column(db.Date, nullable=False, default=date.today, index=True)
    payment_method = db.Column(db.String(30), nullable=False)
    description = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        db.CheckConstraint("amount > 0", name="chk_positive_amount"),
        db.CheckConstraint("transaction_type IN ('INCOME', 'EXPENSE')", name="chk_transaction_type"),
    )

    def to_dict(self) -> dict:
        """Serialize transaction to dictionary."""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'transaction_type': self.transaction_type,
            'amount': float(self.amount) if self.amount is not None else 0.0,
            'amount_decimal': str(self.amount),
            'category': self.category,
            'transaction_date': self.transaction_date.isoformat() if self.transaction_date else None,
            'payment_method': self.payment_method,
            'description': self.description or '',
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self) -> str:
        return f"<Transaction #{self.id} {self.transaction_type} ₹{self.amount} ({self.category})>"
