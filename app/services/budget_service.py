from decimal import Decimal
from datetime import datetime
from app.extensions import db
from app.models.budget import Budget
from app.models.transaction import Transaction
from app.services.alert_service import AlertService
from app.utils.validators import validate_amount, validate_category, validate_month_year
from app.utils.dates import get_month_date_range


class BudgetService:
    @staticmethod
    def create_budget(user_id: int, category: str, amount_limit, month: int, year: int) -> Budget:
        """Create a monthly category budget and check alert thresholds."""
        m, y = validate_month_year(month, year)
        cat = validate_category(category, is_income=False)
        limit = validate_amount(amount_limit, field_name="Budget Limit")

        # Prevent duplicate budget for user, category, month, year
        existing = Budget.query.filter_by(
            user_id=user_id,
            category=cat,
            budget_month=m,
            budget_year=y
        ).first()

        if existing:
            raise ValueError(f"A budget for '{cat}' already exists in {m:02d}/{y}. Please edit the existing budget instead.")

        budget = Budget(
            user_id=user_id,
            category=cat,
            amount_limit=limit,
            budget_month=m,
            budget_year=y
        )
        db.session.add(budget)
        db.session.commit()

        # Check alert thresholds immediately against current expenses
        AlertService.evaluate_and_sync_budget_alerts(user_id, cat, m, y)

        return budget

    @staticmethod
    def update_budget(budget_id: int, user_id: int, amount_limit) -> Budget:
        """Update existing budget limit and re-evaluate alerts."""
        budget = Budget.query.filter_by(id=budget_id, user_id=user_id).first()
        if not budget:
            raise ValueError("Budget not found or access denied.")

        limit = validate_amount(amount_limit, field_name="Budget Limit")
        budget.amount_limit = limit
        budget.updated_at = datetime.utcnow()
        db.session.commit()

        # Re-evaluate alerts with new limit
        AlertService.evaluate_and_sync_budget_alerts(
            user_id=user_id,
            category=budget.category,
            month=budget.budget_month,
            year=budget.budget_year
        )

        return budget

    @staticmethod
    def delete_budget(budget_id: int, user_id: int) -> bool:
        """Delete budget and its associated alerts."""
        budget = Budget.query.filter_by(id=budget_id, user_id=user_id).first()
        if not budget:
            return False

        db.session.delete(budget)
        db.session.commit()
        return True

    @staticmethod
    def get_monthly_budgets_with_spending(user_id: int, month: int, year: int) -> dict:
        """
        Calculate category-wise budget progress and summary for a given month/year.
        Returns detailed list of budgets with spent, remaining, percentage, and summary totals.
        """
        m, y = validate_month_year(month, year)
        start_date, end_date = get_month_date_range(y, m)

        # Get all budgets for this month
        budgets = Budget.query.filter_by(
            user_id=user_id,
            budget_month=m,
            budget_year=y
        ).order_by(Budget.category.asc()).all()

        # Get spending per category in this month (EXPENSE only)
        spending_records = db.session.query(
            Transaction.category,
            db.func.sum(Transaction.amount).label('total_spent')
        ).filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == Transaction.TYPE_EXPENSE,
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date
        ).group_by(Transaction.category).all()

        spending_map = {rec.category: (rec.total_spent or Decimal('0.00')) for rec in spending_records}

        budget_items = []
        total_budget = Decimal('0.00')
        total_spent_on_budgeted = Decimal('0.00')

        for b in budgets:
            limit = b.amount_limit
            spent = spending_map.get(b.category, Decimal('0.00'))
            remaining = limit - spent
            pct = (spent / limit * Decimal('100.0')) if limit > 0 else Decimal('0.00')
            pct_float = float(round(pct, 1))

            status = 'normal'
            if pct_float >= 120.0:
                status = 'critical'
            elif pct_float >= 100.0:
                status = 'exceeded'
            elif pct_float >= 80.0:
                status = 'warning'

            budget_items.append({
                'id': b.id,
                'category': b.category,
                'limit': float(limit),
                'limit_decimal': limit,
                'spent': float(spent),
                'spent_decimal': spent,
                'remaining': float(remaining),
                'remaining_decimal': remaining,
                'percentage': pct_float,
                'status': status,
                'created_at': b.created_at.isoformat() if b.created_at else None
            })

            total_budget += limit
            total_spent_on_budgeted += spent

        total_remaining = total_budget - total_spent_on_budgeted
        total_pct = (total_spent_on_budgeted / total_budget * Decimal('100.0')) if total_budget > 0 else Decimal('0.00')

        return {
            'month': m,
            'year': y,
            'budgets': budget_items,
            'total_budget': float(total_budget),
            'total_budget_decimal': total_budget,
            'total_spent': float(total_spent_on_budgeted),
            'total_spent_decimal': total_spent_on_budgeted,
            'total_remaining': float(total_remaining),
            'total_remaining_decimal': total_remaining,
            'total_percentage': float(round(total_pct, 1)),
            'count': len(budget_items)
        }
