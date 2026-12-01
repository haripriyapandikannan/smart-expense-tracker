from decimal import Decimal
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from app.models.transaction import Transaction
from app.models.recurring_expense import RecurringTransaction
from app.services.recurring_service import RecurringService
from app.utils.dates import get_kolkata_today

recurring_bp = Blueprint('recurring', __name__)


@recurring_bp.route('/')
@login_required
def index():
    """Recurring bills, EMIs, and subscriptions management page."""
    today = get_kolkata_today()
    items = RecurringService.get_user_recurring(current_user.id)
    serialized = [item.to_dict(reference_date=today) for item in items]
    upcoming = [i for i in serialized if i['is_active'] and i['days_until_due'] <= 7]

    monthly_commitment = sum(
        Decimal(str(item.amount))
        for item in items
        if item.is_active and item.transaction_type == Transaction.TYPE_EXPENSE and item.frequency == RecurringTransaction.FREQ_MONTHLY
    )

    return render_template(
        'recurring/index.html',
        recurring_items=serialized,
        upcoming_items=upcoming,
        monthly_commitment=float(monthly_commitment),
        expense_categories=Transaction.EXPENSE_CATEGORIES,
        income_categories=Transaction.INCOME_CATEGORIES,
        payment_methods=Transaction.PAYMENT_METHODS,
        frequencies=RecurringTransaction.FREQUENCIES,
        today=today
    )


@recurring_bp.route('/api', methods=['GET', 'POST'])
@login_required
def api_recurring():
    """List or create recurring transactions."""
    if request.method == 'POST':
        data = request.get_json(silent=True) or request.form.to_dict()
        try:
            rec = RecurringService.create_recurring(current_user.id, data)
            return jsonify({
                'success': True,
                'message': f"Recurring schedule '{rec.title}' created.",
                'recurring': rec.to_dict()
            }), 201
        except ValueError as e:
            return jsonify({'success': False, 'error': str(e)}), 400
        except Exception:
            return jsonify({'success': False, 'error': 'Failed to create recurring item.'}), 500

    today = get_kolkata_today()
    items = RecurringService.get_user_recurring(current_user.id)
    return jsonify({
        'success': True,
        'recurring_items': [item.to_dict(reference_date=today) for item in items]
    })


@recurring_bp.route('/api/<int:rec_id>/log', methods=['POST'])
@login_required
def log_recurring_now(rec_id: int):
    """Log due recurring bill as an actual transaction and advance due date."""
    try:
        rec, txn = RecurringService.log_due_occurrence(rec_id, current_user.id)
        return jsonify({
            'success': True,
            'message': f"Logged '{rec.title}' as transaction and advanced next due date to {rec.next_due_date.strftime('%d/%m/%Y')}.",
            'recurring': rec.to_dict(),
            'transaction': txn.to_dict()
        })
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 404
    except Exception:
        return jsonify({'success': False, 'error': 'Failed to log recurring payment.'}), 500


@recurring_bp.route('/api/<int:rec_id>/toggle', methods=['POST'])
@login_required
def toggle_recurring(rec_id: int):
    """Pause or resume a recurring bill."""
    try:
        rec = RecurringService.toggle_active(rec_id, current_user.id)
        state = 'resumed' if rec.is_active else 'paused'
        return jsonify({
            'success': True,
            'message': f"Recurring schedule '{rec.title}' {state}.",
            'recurring': rec.to_dict()
        })
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 404


@recurring_bp.route('/api/<int:rec_id>', methods=['DELETE'])
@login_required
def delete_recurring(rec_id: int):
    """Delete a recurring bill owned by current user."""
    if RecurringService.delete_recurring(rec_id, current_user.id):
        return jsonify({'success': True, 'message': 'Recurring schedule deleted.'})
    return jsonify({'success': False, 'error': 'Recurring schedule not found or access denied.'}), 404
