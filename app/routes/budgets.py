from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models.transaction import Transaction
from app.services.budget_service import BudgetService
from app.utils.dates import get_kolkata_today

budgets_bp = Blueprint('budgets', __name__)


@budgets_bp.route('/')
@login_required
def index():
    """Monthly budget management page."""
    today = get_kolkata_today()
    selected_month = request.args.get('month', today.month, type=int)
    selected_year = request.args.get('year', today.year, type=int)

    if not (1 <= selected_month <= 12):
        selected_month = today.month
    if not (2000 <= selected_year <= 2100):
        selected_year = today.year

    budget_data = BudgetService.get_monthly_budgets_with_spending(current_user.id, selected_month, selected_year)

    return render_template(
        'budgets/index.html',
        selected_month=selected_month,
        selected_year=selected_year,
        budget_data=budget_data,
        expense_categories=Transaction.EXPENSE_CATEGORIES
    )


@budgets_bp.route('/api', methods=['GET', 'POST'])
@login_required
def api_budgets():
    """API endpoint to get or create budgets for selected month/year."""
    today = get_kolkata_today()

    if request.method == 'POST':
        data = request.get_json(silent=True) or request.form.to_dict()
        category = data.get('category')
        amount_limit = data.get('amount_limit')
        month = int(data.get('month', today.month))
        year = int(data.get('year', today.year))

        try:
            budget = BudgetService.create_budget(current_user.id, category, amount_limit, month, year)
            return jsonify({
                'success': True,
                'message': f"Budget for {budget.category} set to ₹{budget.amount_limit:.2f}.",
                'budget': budget.to_dict()
            }), 201
        except ValueError as e:
            return jsonify({'success': False, 'error': str(e)}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': 'Failed to save budget.'}), 500

    # GET request
    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)
    data = BudgetService.get_monthly_budgets_with_spending(current_user.id, month, year)
    return jsonify({'success': True, 'data': data})


@budgets_bp.route('/api/<int:budget_id>', methods=['PUT', 'DELETE'])
@login_required
def api_budget_detail(budget_id: int):
    """API endpoint to update or delete a budget."""
    if request.method == 'PUT':
        data = request.get_json(silent=True) or request.form.to_dict()
        amount_limit = data.get('amount_limit')
        try:
            updated = BudgetService.update_budget(budget_id, current_user.id, amount_limit)
            return jsonify({
                'success': True,
                'message': f"Budget for {updated.category} updated successfully.",
                'budget': updated.to_dict()
            })
        except ValueError as e:
            return jsonify({'success': False, 'error': str(e)}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': 'Failed to update budget.'}), 500

    elif request.method == 'DELETE':
        success = BudgetService.delete_budget(budget_id, current_user.id)
        if success:
            return jsonify({'success': True, 'message': 'Budget deleted successfully.'})
        return jsonify({'success': False, 'error': 'Budget not found or access denied.'}), 404
