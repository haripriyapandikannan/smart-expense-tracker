from decimal import Decimal
from datetime import datetime, date
from app.extensions import db
from app.models.savings_goal import SavingsGoal
from app.utils.validators import validate_amount
from app.utils.dates import parse_date_str


class GoalService:
    @staticmethod
    def get_user_goals(user_id: int):
        """Retrieve all goals for a user."""
        return SavingsGoal.query.filter_by(user_id=user_id).order_by(SavingsGoal.created_at.desc()).all()

    @staticmethod
    def get_goal_by_id(goal_id: int, user_id: int) -> SavingsGoal:
        """Retrieve goal ensuring user ownership."""
        return SavingsGoal.query.filter_by(id=goal_id, user_id=user_id).first()

    @staticmethod
    def create_goal(user_id: int, data: dict) -> SavingsGoal:
        """Create a new savings goal with validation."""
        goal_name = (data.get('goal_name') or '').strip()
        if not goal_name:
            raise ValueError("Goal name is required.")

        target_amount = validate_amount(data.get('target_amount'), field_name="Target Amount")
        current_amount = validate_amount(data.get('current_amount', 0), field_name="Current Amount", min_val=Decimal('0.00'))

        t_date = data.get('target_date')
        if isinstance(t_date, str):
            t_date = parse_date_str(t_date)
        elif not isinstance(t_date, (date, datetime)):
            raise ValueError("Target date is required.")

        desc = (data.get('description') or '').strip()

        status = SavingsGoal.STATUS_IN_PROGRESS
        if current_amount >= target_amount:
            status = SavingsGoal.STATUS_COMPLETED

        goal = SavingsGoal(
            user_id=user_id,
            goal_name=goal_name,
            target_amount=target_amount,
            current_amount=current_amount,
            target_date=t_date,
            description=desc,
            status=status
        )
        db.session.add(goal)
        db.session.commit()
        return goal

    @staticmethod
    def update_goal(goal_id: int, user_id: int, data: dict) -> SavingsGoal:
        """Update existing savings goal."""
        goal = GoalService.get_goal_by_id(goal_id, user_id)
        if not goal:
            raise ValueError("Savings goal not found or access denied.")

        if 'goal_name' in data:
            name = (data['goal_name'] or '').strip()
            if not name:
                raise ValueError("Goal name cannot be empty.")
            goal.goal_name = name

        if 'target_amount' in data:
            goal.target_amount = validate_amount(data['target_amount'], field_name="Target Amount")

        if 'current_amount' in data:
            goal.current_amount = validate_amount(data['current_amount'], field_name="Current Amount", min_val=Decimal('0.00'))

        if 'target_date' in data:
            t_date = data['target_date']
            if isinstance(t_date, str):
                t_date = parse_date_str(t_date)
            goal.target_date = t_date

        if 'description' in data:
            goal.description = (data['description'] or '').strip()

        if 'status' in data:
            st = data['status'].upper()
            if st in SavingsGoal.STATUS_CHOICES:
                goal.status = st

        # Auto-update status to COMPLETED if current >= target and not cancelled
        if goal.status != SavingsGoal.STATUS_CANCELLED:
            if goal.current_amount >= goal.target_amount:
                goal.status = SavingsGoal.STATUS_COMPLETED
            else:
                goal.status = SavingsGoal.STATUS_IN_PROGRESS

        goal.updated_at = datetime.utcnow()
        db.session.commit()
        return goal

    @staticmethod
    def delete_goal(goal_id: int, user_id: int) -> bool:
        """Delete savings goal."""
        goal = GoalService.get_goal_by_id(goal_id, user_id)
        if not goal:
            return False
        db.session.delete(goal)
        db.session.commit()
        return True
