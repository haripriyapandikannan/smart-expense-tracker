from datetime import datetime
from app.extensions import db


class UserPreference(db.Model):
    __tablename__ = 'user_preferences'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), unique=True, nullable=False, index=True)
    email_alerts_enabled = db.Column(db.Boolean, default=True, nullable=False)
    anomaly_alerts_enabled = db.Column(db.Boolean, default=True, nullable=False)
    recurring_reminders_enabled = db.Column(db.Boolean, default=True, nullable=False)
    notification_email = db.Column(db.String(120), nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'user_id': self.user_id,
            'email_alerts_enabled': bool(self.email_alerts_enabled),
            'anomaly_alerts_enabled': bool(self.anomaly_alerts_enabled),
            'recurring_reminders_enabled': bool(self.recurring_reminders_enabled),
            'notification_email': self.notification_email or '',
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class EmailNotificationLog(db.Model):
    __tablename__ = 'email_notification_logs'

    STATUS_SENT = 'SENT'
    STATUS_SIMULATED = 'SIMULATED'
    STATUS_FAILED = 'FAILED'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    recipient_email = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    body_preview = db.Column(db.Text, nullable=False)
    event_type = db.Column(db.String(40), nullable=False)
    delivery_status = db.Column(db.String(20), nullable=False, default=STATUS_SIMULATED)
    error_message = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'recipient_email': self.recipient_email,
            'subject': self.subject,
            'body_preview': self.body_preview,
            'event_type': self.event_type,
            'delivery_status': self.delivery_status,
            'error_message': self.error_message,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
