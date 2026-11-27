from datetime import datetime, date
from decimal import Decimal
from app.extensions import db


class SavingsGoal(db.Model):
    __tablename__ = 'savings_goals'

    STATUS_IN_PROGRESS = 'IN_PROGRESS'
    STATUS_COMPLETED = 'COMPLETED'
    STATUS_CANCELLED = 'CANCELLED'
    STATUS_CHOICES = [STATUS_IN_PROGRESS, STATUS_COMPLETED, STATUS_CANCELLED]

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    goal_name = db.Column(db.String(100), nullable=False)
    target_amount = db.Column(db.Numeric(12, 2), nullable=False)
    current_amount = db.Column(db.Numeric(12, 2), default=Decimal('0.00'), nullable=False)
    target_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default=STATUS_IN_PROGRESS, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        db.CheckConstraint("target_amount > 0", name="chk_positive_target_amount"),
        db.CheckConstraint("current_amount >= 0", name="chk_non_negative_current_amount"),
    )

    @property
    def progress_percentage(self) -> float:
        """Calculate completion percentage safely."""
        if not self.target_amount or self.target_amount <= Decimal('0.00'):
            return 0.0
        pct = (self.current_amount / self.target_amount) * Decimal('100.0')
        return float(min(Decimal('100.0'), round(pct, 1)))

    @property
    def remaining_amount(self) -> Decimal:
        """Calculate remaining balance needed to reach goal."""
        rem = self.target_amount - self.current_amount
        return max(Decimal('0.00'), rem)

    @property
    def monthly_savings_required(self) -> Decimal:
        """Estimate required monthly contribution based on months remaining."""
        if self.status == self.STATUS_COMPLETED or self.remaining_amount <= Decimal('0.00'):
            return Decimal('0.00')

        today = date.today()
        if self.target_date <= today:
            return self.remaining_amount

        # Calculate month difference
        months_diff = (self.target_date.year - today.year) * 12 + (self.target_date.month - today.month)
        if months_diff <= 0:
            months_diff = 1
        
        req = self.remaining_amount / Decimal(str(months_diff))
        return req.quantize(Decimal('0.01'))

    def to_dict(self) -> dict:
        """Serialize savings goal to dictionary."""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'goal_name': self.goal_name,
            'target_amount': float(self.target_amount) if self.target_amount is not None else 0.0,
            'current_amount': float(self.current_amount) if self.current_amount is not None else 0.0,
            'target_amount_decimal': str(self.target_amount),
            'current_amount_decimal': str(self.current_amount),
            'remaining_amount': float(self.remaining_amount),
            'monthly_savings_required': float(self.monthly_savings_required),
            'progress_percentage': self.progress_percentage,
            'target_date': self.target_date.isoformat() if self.target_date else None,
            'description': self.description or '',
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self) -> str:
        return f"<SavingsGoal #{self.id} '{self.goal_name}' ₹{self.current_amount}/₹{self.target_amount}>"
