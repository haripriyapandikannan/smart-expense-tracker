from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.models.user import User
from app.services.email_service import EmailService
from app.utils.validators import validate_email_format

settings_bp = Blueprint('settings', __name__)


@settings_bp.route('/', methods=['GET', 'POST'])
@login_required
def index():
    """User profile and account settings page."""
    pref = EmailService.get_or_create_preferences(current_user.id)

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'update_profile':
            name = (request.form.get('name') or '').strip()
            email_raw = request.form.get('email')

            if not name or len(name) < 2:
                flash("Name must be at least 2 characters long.", "danger")
                return redirect(url_for('settings.index'))

            try:
                email = validate_email_format(email_raw)
            except ValueError as e:
                flash(str(e), "danger")
                return redirect(url_for('settings.index'))

            # Check if email is already taken by another user
            if email != current_user.email:
                existing = User.query.filter_by(email=email).first()
                if existing:
                    flash("This email address is already in use by another account.", "danger")
                    return redirect(url_for('settings.index'))
                current_user.email = email

            current_user.name = name
            db.session.commit()
            flash("Profile updated successfully.", "success")
            return redirect(url_for('settings.index'))

        elif action == 'change_password':
            current_pw = request.form.get('current_password') or ''
            new_pw = request.form.get('new_password') or ''
            confirm_pw = request.form.get('confirm_password') or ''

            if not current_user.check_password(current_pw):
                flash("Current password is incorrect.", "danger")
                return redirect(url_for('settings.index'))

            if len(new_pw) < 6:
                flash("New password must be at least 6 characters long.", "danger")
                return redirect(url_for('settings.index'))

            if new_pw != confirm_pw:
                flash("New passwords do not match.", "danger")
                return redirect(url_for('settings.index'))

            current_user.set_password(new_pw)
            db.session.commit()
            flash("Password updated successfully.", "success")
            return redirect(url_for('settings.index'))

        elif action == 'update_notifications':
            pref.email_alerts_enabled = request.form.get('email_alerts_enabled') == 'on'
            pref.anomaly_alerts_enabled = request.form.get('anomaly_alerts_enabled') == 'on'
            pref.recurring_reminders_enabled = request.form.get('recurring_reminders_enabled') == 'on'

            notif_email_raw = (request.form.get('notification_email') or '').strip()
            if notif_email_raw:
                try:
                    pref.notification_email = validate_email_format(notif_email_raw)
                except ValueError as e:
                    flash(str(e), "danger")
                    return redirect(url_for('settings.index'))
            else:
                pref.notification_email = None

            db.session.commit()
            flash("Smart alert & email notification preferences saved.", "success")
            return redirect(url_for('settings.index'))

        elif action == 'send_test_email':
            log = EmailService.send_budget_alert_email(
                user_id=current_user.id,
                subject="[SmartSpend Test] Automated Budget & Anomaly Alert Check",
                body_text=(
                    f"Hello {current_user.name},\n\n"
                    "This is a verification alert from SmartSpend Personal Finance & AI Analytics.\n"
                    "Your automated budget threshold and anomaly notification pipeline is active.\n"
                ),
                event_type='TEST_ALERT',
                force_send=True
            )
            if log and log.delivery_status == 'SENT':
                flash(f"Real test alert email sent to {log.recipient_email}!", "success")
            elif log and log.delivery_status == 'FAILED':
                flash(f"SMTP error ({log.error_message}). Alert logged in audit history.", "warning")
            else:
                flash("Test email alert generated and recorded in Email Audit Log (configure MAIL_USERNAME/MAIL_PASSWORD for live SMTP delivery).", "info")
            return redirect(url_for('settings.index'))

    email_logs = EmailService.get_recent_email_logs(current_user.id, limit=5)
    return render_template(
        'settings/index.html',
        preference=pref,
        smtp_configured=EmailService.is_smtp_configured(),
        email_logs=email_logs
    )
