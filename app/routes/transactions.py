from datetime import datetime, date
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models.transaction import Transaction
from app.services.transaction_service import TransactionService
from app.services.ml_service import MLService
from app.services.sms_parser_service import SmartParserService
from app.utils.dates import parse_date_str, get_kolkata_today

transactions_bp = Blueprint('transactions', __name__)


@transactions_bp.route('/')
@login_required
def index():
    """Transaction management page with filter, search, sort, and pagination."""
    today = get_kolkata_today()

    # Query params
    t_type = request.args.get('type')
    category = request.args.get('category')
    search_query = request.args.get('q')
    month = request.args.get('month', type=int)
    year = request.args.get('year', type=int)
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    sort_by = request.args.get('sort_by', 'date')
    sort_order = request.args.get('order', 'desc')
    page = request.args.get('page', 1, type=int)

    start_date = None
    end_date = None
    if start_date_str:
        try:
            start_date = parse_date_str(start_date_str)
        except ValueError:
            pass
    if end_date_str:
        try:
            end_date = parse_date_str(end_date_str)
        except ValueError:
            pass

    pagination = TransactionService.get_filtered_transactions(
        user_id=current_user.id,
        transaction_type=t_type,
        category=category,
        search_query=search_query,
        start_date=start_date,
        end_date=end_date,
        month=month,
        year=year,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        per_page=12
    )

    return render_template(
        'transactions/index.html',
        pagination=pagination,
        transactions=pagination.items,
        expense_categories=Transaction.EXPENSE_CATEGORIES,
        income_categories=Transaction.INCOME_CATEGORIES,
        payment_methods=Transaction.PAYMENT_METHODS,
        selected_type=t_type,
        selected_category=category,
        search_query=search_query,
        selected_month=month,
        selected_year=year,
        start_date=start_date_str,
        end_date=end_date_str,
        sort_by=sort_by,
        sort_order=sort_order,
        today=today
    )


@transactions_bp.route('/api', methods=['GET', 'POST'])
@login_required
def api_transactions():
    """API endpoint for listing or adding transactions."""
    if request.method == 'POST':
        data = request.get_json(silent=True) or request.form.to_dict()
        try:
            transaction = TransactionService.create_transaction(current_user.id, data)
            return jsonify({
                'success': True,
                'message': 'Transaction recorded successfully.',
                'transaction': transaction.to_dict()
            }), 201
        except ValueError as e:
            return jsonify({'success': False, 'error': str(e)}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': 'Failed to save transaction.'}), 500

    # GET request
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 15, type=int)
    t_type = request.args.get('type')
    category = request.args.get('category')
    search = request.args.get('q')

    pagination = TransactionService.get_filtered_transactions(
        user_id=current_user.id,
        transaction_type=t_type,
        category=category,
        search_query=search,
        page=page,
        per_page=per_page
    )

    return jsonify({
        'success': True,
        'transactions': [t.to_dict() for t in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages
    })


@transactions_bp.route('/api/<int:transaction_id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
def api_transaction_detail(transaction_id: int):
    """API endpoint to get, update, or delete a transaction ensuring user ownership."""
    transaction = TransactionService.get_transaction_by_id(transaction_id, current_user.id)
    if not transaction:
        return jsonify({'success': False, 'error': 'Transaction not found or access denied.'}), 404

    if request.method == 'GET':
        return jsonify({'success': True, 'transaction': transaction.to_dict()})

    elif request.method == 'PUT':
        data = request.get_json(silent=True) or request.form.to_dict()
        try:
            updated = TransactionService.update_transaction(transaction_id, current_user.id, data)
            return jsonify({
                'success': True,
                'message': 'Transaction updated successfully.',
                'transaction': updated.to_dict()
            })
        except ValueError as e:
            return jsonify({'success': False, 'error': str(e)}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': 'Failed to update transaction.'}), 500

    elif request.method == 'DELETE':
        success = TransactionService.delete_transaction(transaction_id, current_user.id)
        if success:
            return jsonify({'success': True, 'message': 'Transaction deleted successfully.'})
        return jsonify({'success': False, 'error': 'Failed to delete transaction.'}), 400


@transactions_bp.route('/api/predict-category', methods=['POST'])
@login_required
def predict_category():
    """ML auto-categorization endpoint using TF-IDF + MultinomialNB."""
    data = request.get_json(silent=True) or {}
    description = (data.get('description') or '').strip()
    t_type = (data.get('transaction_type') or 'EXPENSE').upper()
    result = MLService.predict_category(
        description=description,
        transaction_type=t_type,
        user_id=current_user.id
    )
    return jsonify({'success': True, **result})


@transactions_bp.route('/api/parse-sms', methods=['POST'])
@login_required
def parse_sms():
    """Parse UPI/Bank SMS notification text into structured transaction data."""
    data = request.get_json(silent=True) or {}
    sms_text = data.get('sms_text') or ''
    try:
        parsed = SmartParserService.parse_sms_text(sms_text, user_id=current_user.id)
        return jsonify({'success': True, 'parsed': parsed})
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400


@transactions_bp.route('/api/parse-receipt', methods=['POST'])
@login_required
def parse_receipt():
    """Parse OCR-extracted bill/receipt text into structured transaction data."""
    data = request.get_json(silent=True) or {}
    ocr_text = data.get('ocr_text') or ''
    try:
        parsed = SmartParserService.parse_receipt_text(ocr_text, user_id=current_user.id)
        return jsonify({'success': True, 'parsed': parsed})
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400


@transactions_bp.route('/api/parse-voice', methods=['POST'])
@login_required
def parse_voice():
    """Parse natural spoken expense/income transcript into structured transaction data."""
    data = request.get_json(silent=True) or {}
    voice_text = data.get('voice_text') or ''
    try:
        parsed = SmartParserService.parse_voice_text(voice_text, user_id=current_user.id)
        return jsonify({'success': True, 'parsed': parsed})
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
