from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models.savings_goal import SavingsGoal
from app.services.goal_service import GoalService
from app.utils.dates import get_kolkata_today

goals_bp = Blueprint('goals', __name__)


@goals_bp.route('/')
@login_required
def index():
    """Savings goals page."""
    goals = GoalService.get_user_goals(current_user.id)
    today = get_kolkata_today()

    return render_template(
        'goals/index.html',
        goals=goals,
        today=today
    )


@goals_bp.route('/api', methods=['GET', 'POST'])
@login_required
def api_goals():
    """API endpoint to list or create savings goals."""
    if request.method == 'POST':
        data = request.get_json(silent=True) or request.form.to_dict()
        try:
            goal = GoalService.create_goal(current_user.id, data)
            return jsonify({
                'success': True,
                'message': f"Savings goal '{goal.goal_name}' created successfully.",
                'goal': goal.to_dict()
            }), 201
        except ValueError as e:
            return jsonify({'success': False, 'error': str(e)}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': 'Failed to create savings goal.'}), 500

    goals = GoalService.get_user_goals(current_user.id)
    return jsonify({
        'success': True,
        'goals': [g.to_dict() for g in goals]
    })


@goals_bp.route('/api/<int:goal_id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
def api_goal_detail(goal_id: int):
    """API endpoint to get, update, or delete a savings goal."""
    goal = GoalService.get_goal_by_id(goal_id, current_user.id)
    if not goal:
        return jsonify({'success': False, 'error': 'Goal not found or access denied.'}), 404

    if request.method == 'GET':
        return jsonify({'success': True, 'goal': goal.to_dict()})

    elif request.method == 'PUT':
        data = request.get_json(silent=True) or request.form.to_dict()
        try:
            updated = GoalService.update_goal(goal_id, current_user.id, data)
            return jsonify({
                'success': True,
                'message': f"Savings goal '{updated.goal_name}' updated successfully.",
                'goal': updated.to_dict()
            })
        except ValueError as e:
            return jsonify({'success': False, 'error': str(e)}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': 'Failed to update goal.'}), 500

    elif request.method == 'DELETE':
        success = GoalService.delete_goal(goal_id, current_user.id)
        if success:
            return jsonify({'success': True, 'message': 'Savings goal deleted successfully.'})
        return jsonify({'success': False, 'error': 'Failed to delete goal.'}), 400
