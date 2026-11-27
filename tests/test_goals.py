from decimal import Decimal
from datetime import date, timedelta
from app.services.goal_service import GoalService
from app.models.savings_goal import SavingsGoal


def test_savings_goal_creation_and_progress(test_user):
    """Test savings goal creation and calculation of progress % and remaining amount."""
    today = date.today()
    future_date = today + timedelta(days=90)

    goal = GoalService.create_goal(test_user.id, {
        'goal_name': 'New Phone',
        'target_amount': '50000.00',
        'current_amount': '20000.00',
        'target_date': future_date.isoformat(),
        'description': 'Flagship smartphone'
    })

    assert goal.id is not None
    assert goal.target_amount == Decimal('50000.00')
    assert goal.current_amount == Decimal('20000.00')
    assert goal.remaining_amount == Decimal('30000.00')
    assert goal.progress_percentage == 40.0
    assert goal.status == SavingsGoal.STATUS_IN_PROGRESS


def test_goal_completion_status(test_user):
    """Test goal automatically marks COMPLETED when current >= target."""
    today = date.today()
    goal = GoalService.create_goal(test_user.id, {
        'goal_name': 'Camera Lens',
        'target_amount': '15000.00',
        'current_amount': '15000.00',
        'target_date': (today + timedelta(days=30)).isoformat()
    })
    assert goal.status == SavingsGoal.STATUS_COMPLETED
    assert goal.progress_percentage == 100.0
    assert goal.remaining_amount == Decimal('0.00')


def test_invalid_goal_target_amount(test_user):
    """Test target amount <= 0 is rejected."""
    import pytest
    with pytest.raises(ValueError):
        GoalService.create_goal(test_user.id, {
            'goal_name': 'Invalid Goal',
            'target_amount': '-500',
            'target_date': (date.today() + timedelta(days=30)).isoformat()
        })
