from decimal import Decimal
from datetime import datetime
from app.extensions import db
from app.models.alert import Alert
from app.models.budget import Budget
from app.models.transaction import Transaction
from app.utils.currency import format_inr
from app.utils.dates import get_month_date_range


class AlertService:
    @staticmethod
    def evaluate_and_sync_budget_alerts(user_id: int, category: str, month: int, year: int):
        """
        Evaluate spending vs budget for a specific category in month/year.
        Creates appropriate alerts according to business rules:
        - >= 120%: Critical overspending alert
        - >= 100% and < 120%: Limit reached alert
        - >= 80% and < 100%: Warning alert
        - < 80%: Normal status (reconciles alerts if reduced)
        """
        budget = Budget.query.filter_by(
            user_id=user_id,
            category=category,
            budget_month=month,
            budget_year=year
        ).first()

        if not budget or budget.amount_limit <= Decimal('0.00'):
            return

        # Calculate actual spending from expense transactions only
        start_date, end_date = get_month_date_range(year, month)
        spent_total = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == Transaction.TYPE_EXPENSE,
            Transaction.category == category,
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date
        ).scalar() or Decimal('0.00')

        limit = budget.amount_limit
        percentage = (spent_total / limit) * Decimal('100.0')

        # Determine threshold category
        target_alert_type = None
        message = ""
        threshold_pct = Decimal('0.00')

        if percentage >= Decimal('120.0'):
            target_alert_type = Alert.TYPE_CRITICAL_120
            threshold_pct = Decimal('120.00')
            overspent = spent_total - limit
            message = f"Critical Alert: You have exceeded your {category} budget by {format_inr(overspent)} (used {percentage:.1f}% of {format_inr(limit)})."
        elif percentage >= Decimal('100.0'):
            target_alert_type = Alert.TYPE_LIMIT_REACHED_100
            threshold_pct = Decimal('100.00')
            message = f"Budget Alert: You have reached your {category} budget limit of {format_inr(limit)}."
        elif percentage >= Decimal('80.0'):
            target_alert_type = Alert.TYPE_WARNING_80
            threshold_pct = Decimal('80.00')
            message = f"Budget Warning: You have used {percentage:.1f}% of your {category} budget ({format_inr(spent_total)} of {format_inr(limit)})."

        # If spending dropped below 80% (e.g. after transaction deletion or amount reduction),
        # reconcile by removing active unread warning/critical alerts for this month & category
        if percentage < Decimal('80.0'):
            Alert.query.filter_by(
                user_id=user_id,
                category=category,
                budget_month=month,
                budget_year=year,
                status=Alert.STATUS_UNREAD
            ).delete()
            db.session.commit()
            return

        if target_alert_type:
            # Check if this alert type already exists for this event
            existing = Alert.query.filter_by(
                user_id=user_id,
                category=category,
                budget_month=month,
                budget_year=year,
                alert_type=target_alert_type
            ).first()

            if not existing:
                alert = Alert(
                    user_id=user_id,
                    budget_id=budget.id,
                    category=category,
                    budget_month=month,
                    budget_year=year,
                    alert_type=target_alert_type,
                    message=message,
                    threshold_percentage=threshold_pct,
                    status=Alert.STATUS_UNREAD
                )
                db.session.add(alert)
                db.session.commit()

                # Dispatch email notification (real SMTP or auditable log)
                try:
                    from app.services.email_service import EmailService
                    subject = f"[SmartSpend Alert] {category} Budget {int(threshold_pct)}% Threshold ({month:02d}/{year})"
                    body = (
                        f"Hello,\n\n{message}\n\n"
                        f"Category: {category}\n"
                        f"Period: {month:02d}/{year}\n"
                        f"Spent: {format_inr(spent_total)} / Limit: {format_inr(limit)}\n\n"
                        f"Review your dashboard budgets and adjust spending accordingly.\n"
                        f"-- SmartSpend Personal Finance & AI Analytics"
                    )
                    EmailService.send_budget_alert_email(
                        user_id=user_id,
                        subject=subject,
                        body_text=body,
                        event_type=target_alert_type
                    )
                except Exception:
                    pass

    @staticmethod
    def get_user_alerts(user_id: int, status: str = None, limit: int = None):
        """Retrieve alerts for user, optionally filtered by status."""
        query = Alert.query.filter_by(user_id=user_id).order_by(Alert.created_at.desc())
        if status:
            query = query.filter_by(status=status)
        if limit:
            query = query.limit(limit)
        return query.all()

    @staticmethod
    def get_unread_count(user_id: int) -> int:
        """Return count of unread alerts."""
        return Alert.query.filter_by(user_id=user_id, status=Alert.STATUS_UNREAD).count()

    @staticmethod
    def mark_alert_read(alert_id: int, user_id: int) -> bool:
        """Mark single alert as read if owned by user."""
        alert = Alert.query.filter_by(id=alert_id, user_id=user_id).first()
        if alert:
            alert.mark_as_read()
            db.session.commit()
            return True
        return False

    @staticmethod
    def mark_all_read(user_id: int) -> int:
        """Mark all unread alerts for user as read."""
        unread_alerts = Alert.query.filter_by(user_id=user_id, status=Alert.STATUS_UNREAD).all()
        now = datetime.utcnow()
        for a in unread_alerts:
            a.status = Alert.STATUS_READ
            a.read_at = now
        db.session.commit()
        return len(unread_alerts)
