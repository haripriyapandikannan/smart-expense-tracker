from datetime import datetime
from app.extensions import db


class Alert(db.Model):
    __tablename__ = 'alerts'

    TYPE_WARNING_80 = 'WARNING_80'
    TYPE_LIMIT_REACHED_100 = 'LIMIT_REACHED_100'
    TYPE_CRITICAL_120 = 'CRITICAL_120'
    TYPE_PROJECTED_OVERRUN = 'PROJECTED_OVERRUN'

    STATUS_UNREAD = 'unread'
    STATUS_READ = 'read'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    budget_id = db.Column(db.Integer, db.ForeignKey('budgets.id', ondelete='CASCADE'), nullable=True, index=True)
    category = db.Column(db.String(50), nullable=False, index=True)
    budget_month = db.Column(db.Integer, nullable=False)
    budget_year = db.Column(db.Integer, nullable=False)
    alert_type = db.Column(db.String(30), nullable=False)
    message = db.Column(db.Text, nullable=False)
    threshold_percentage = db.Column(db.Numeric(5, 2), nullable=False)
    status = db.Column(db.String(10), default=STATUS_UNREAD, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    read_at = db.Column(db.DateTime, nullable=True)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'category', 'budget_month', 'budget_year', 'alert_type', name='uq_user_cat_month_year_alert'),
    )

    def mark_as_read(self) -> None:
        """Mark alert as read with timestamp."""
        self.status = self.STATUS_READ
        self.read_at = datetime.utcnow()

    def to_dict(self) -> dict:
        """Serialize alert to dictionary."""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'budget_id': self.budget_id,
            'category': self.category,
            'budget_month': self.budget_month,
            'budget_year': self.budget_year,
            'alert_type': self.alert_type,
            'message': self.message,
            'threshold_percentage': float(self.threshold_percentage) if self.threshold_percentage is not None else 0.0,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'read_at': self.read_at.isoformat() if self.read_at else None
        }

    def __repr__(self) -> str:
        return f"<Alert #{self.id} {self.category} {self.alert_type} ({self.status})>"
