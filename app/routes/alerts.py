from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from app.services.alert_service import AlertService
from app.services.email_service import EmailService
from app.services.intelligence_service import IntelligenceService
from app.utils.dates import get_kolkata_today

alerts_bp = Blueprint('alerts', __name__)


@alerts_bp.route('/')
@login_required
def index():
    """Dedicated notifications center page."""
    status_filter = request.args.get('status')
    today = get_kolkata_today()
    alerts = AlertService.get_user_alerts(current_user.id, status=status_filter)
    unread_count = AlertService.get_unread_count(current_user.id)
    email_logs = EmailService.get_recent_email_logs(current_user.id, limit=10)
    anomalies = IntelligenceService.detect_spending_anomalies(current_user.id, today.month, today.year)

    return render_template(
        'alerts/index.html',
        alerts=alerts,
        unread_count=unread_count,
        selected_status=status_filter,
        email_logs=email_logs,
        anomalies=anomalies
    )


@alerts_bp.route('/api')
@login_required
def api_alerts():
    """API endpoint to fetch alerts list and unread count."""
    status_filter = request.args.get('status')
    limit = request.args.get('limit', type=int)
    alerts = AlertService.get_user_alerts(current_user.id, status=status_filter, limit=limit)
    unread_count = AlertService.get_unread_count(current_user.id)

    return jsonify({
        'success': True,
        'unread_count': unread_count,
        'alerts': [a.to_dict() for a in alerts]
    })


@alerts_bp.route('/api/<int:alert_id>/read', methods=['POST'])
@login_required
def mark_as_read(alert_id: int):
    """Mark a single alert notification as read."""
    success = AlertService.mark_alert_read(alert_id, current_user.id)
    if success:
        return jsonify({
            'success': True,
            'message': 'Notification marked as read.',
            'unread_count': AlertService.get_unread_count(current_user.id)
        })
    return jsonify({'success': False, 'error': 'Notification not found or access denied.'}), 404


@alerts_bp.route('/api/mark-all-read', methods=['POST'])
@login_required
def mark_all_read():
    """Mark all unread alerts as read."""
    count = AlertService.mark_all_read(current_user.id)
    return jsonify({
        'success': True,
        'message': f'{count} notifications marked as read.',
        'unread_count': 0
    })
