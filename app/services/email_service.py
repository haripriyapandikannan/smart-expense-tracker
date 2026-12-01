import os
import smtplib
from email.message import EmailMessage
from typing import Optional

from app.extensions import db
from app.models.user import User
from app.models.user_preference import UserPreference, EmailNotificationLog


class EmailService:
    """
    Notification Email Dispatcher with SMTP support and transparent Simulation Log.
    When MAIL_USERNAME & MAIL_PASSWORD are configured in environment variables,
    dispatches real TLS emails via SMTP; otherwise records an auditable SIMULATED
    email entry in EmailNotificationLog so alerts are verifiable offline & in demos.
    """

    @staticmethod
    def get_or_create_preferences(user_id: int) -> UserPreference:
        pref = UserPreference.query.filter_by(user_id=user_id).first()
        if not pref:
            pref = UserPreference(
                user_id=user_id,
                email_alerts_enabled=True,
                anomaly_alerts_enabled=True,
                recurring_reminders_enabled=True
            )
            db.session.add(pref)
            db.session.commit()
        return pref

    @staticmethod
    def is_smtp_configured() -> bool:
        return bool(os.environ.get('MAIL_USERNAME') and os.environ.get('MAIL_PASSWORD'))

    @classmethod
    def send_budget_alert_email(
        cls,
        user_id: int,
        subject: str,
        body_text: str,
        event_type: str = 'BUDGET_ALERT',
        force_send: bool = False
    ) -> Optional[EmailNotificationLog]:
        user = User.query.get(user_id)
        if not user:
            return None

        pref = cls.get_or_create_preferences(user_id)
        if not force_send and not pref.email_alerts_enabled:
            return None

        recipient = (pref.notification_email or user.email).strip()
        mail_server = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
        mail_port = int(os.environ.get('MAIL_PORT', 587))
        mail_user = os.environ.get('MAIL_USERNAME')
        mail_pass = os.environ.get('MAIL_PASSWORD')
        mail_sender = os.environ.get('MAIL_DEFAULT_SENDER') or mail_user or 'noreply@smartspend.local'

        delivery_status = EmailNotificationLog.STATUS_SIMULATED
        error_msg = None

        if mail_user and mail_pass:
            try:
                msg = EmailMessage()
                msg['Subject'] = subject
                msg['From'] = mail_sender
                msg['To'] = recipient
                msg.set_content(body_text)

                with smtplib.SMTP(mail_server, mail_port, timeout=10) as server:
                    server.starttls()
                    server.login(mail_user, mail_pass)
                    server.send_message(msg)
                delivery_status = EmailNotificationLog.STATUS_SENT
            except Exception as ex:
                delivery_status = EmailNotificationLog.STATUS_FAILED
                error_msg = str(ex)[:250]

        log = EmailNotificationLog(
            user_id=user_id,
            recipient_email=recipient,
            subject=subject[:200],
            body_preview=body_text,
            event_type=event_type,
            delivery_status=delivery_status,
            error_message=error_msg
        )
        db.session.add(log)
        db.session.commit()
        return log

    @staticmethod
    def get_recent_email_logs(user_id: int, limit: int = 10) -> list[EmailNotificationLog]:
        return EmailNotificationLog.query.filter_by(user_id=user_id)\
            .order_by(EmailNotificationLog.created_at.desc())\
            .limit(limit).all()
