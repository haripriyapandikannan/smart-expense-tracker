from datetime import datetime
from app.extensions import db


class Budget(db.Model):
    __tablename__ = 'budgets'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    category = db.Column(db.String(50), nullable=False)
    amount_limit = db.Column(db.Numeric(12, 2), nullable=False)
    budget_month = db.Column(db.Integer, nullable=False)  # 1 to 12
    budget_year = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    alerts = db.relationship('Alert', backref='budget', lazy='dynamic', cascade='all, delete-orphan')

    __table_args__ = (
        db.UniqueConstraint('user_id', 'category', 'budget_month', 'budget_year', name='uq_user_cat_month_year'),
        db.CheckConstraint("amount_limit > 0", name="chk_positive_budget_limit"),
        db.CheckConstraint("budget_month BETWEEN 1 AND 12", name="chk_valid_budget_month"),
    )

    def to_dict(self) -> dict:
        """Serialize budget to dictionary."""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'category': self.category,
            'amount_limit': float(self.amount_limit) if self.amount_limit is not None else 0.0,
            'amount_limit_decimal': str(self.amount_limit),
            'budget_month': self.budget_month,
            'budget_year': self.budget_year,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self) -> str:
        return f"<Budget #{self.id} {self.category} ₹{self.amount_limit} ({self.budget_month}/{self.budget_year})>"
