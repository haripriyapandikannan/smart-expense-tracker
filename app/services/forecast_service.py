from decimal import Decimal
from datetime import date
from app.extensions import db
from app.models.transaction import Transaction
from app.models.budget import Budget
from app.utils.dates import (
    get_kolkata_today,
    get_days_in_month,
    get_elapsed_days_in_month,
    get_month_date_range
)


class ForecastService:
    @staticmethod
    def calculate_month_forecast(user_id: int, month: int, year: int) -> dict:
        """
        Calculate month-end projected expenses using explainable formula:
        Projected Monthly Expenses = (Current Month Expenses / Elapsed Days) * Days in Month
        """
        today = get_kolkata_today()
        days_in_month = get_days_in_month(year, month)
        elapsed_days = get_elapsed_days_in_month(year, month, today)
        start_date, end_date = get_month_date_range(year, month)

        # Actual expenses recorded in this month
        actual_expenses = db.session.query(
            db.func.sum(Transaction.amount)
        ).filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == Transaction.TYPE_EXPENSE,
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date
        ).scalar() or Decimal('0.00')

        # Total budget for this month
        total_budget = db.session.query(
            db.func.sum(Budget.amount_limit)
        ).filter(
            Budget.user_id == user_id,
            Budget.budget_month == month,
            Budget.budget_year == year
        ).scalar() or Decimal('0.00')

        # Check transaction count
        trans_count = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == Transaction.TYPE_EXPENSE,
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date
        ).count()

        is_current_month = (year == today.year and month == today.month)
        is_past_month = (year < today.year or (year == today.year and month < today.month))
        is_future_month = (year > today.year or (year == today.year and month > today.month))

        if is_past_month:
            # Past month is complete, projected equals actual
            projected_expenses = actual_expenses
            has_sufficient_data = trans_count > 0
            daily_run_rate = (actual_expenses / Decimal(str(days_in_month))) if days_in_month > 0 else Decimal('0.00')
            confidence_note = "This month has already concluded. The projected figure reflects the finalized actual total."
        elif is_future_month:
            projected_expenses = Decimal('0.00')
            has_sufficient_data = False
            daily_run_rate = Decimal('0.00')
            confidence_note = "This month has not started yet. Projections will become available once expenses are recorded."
        else:
            # Current month: calculate projected expenses
            if trans_count == 0 or actual_expenses == Decimal('0.00'):
                has_sufficient_data = False
                projected_expenses = Decimal('0.00')
                daily_run_rate = Decimal('0.00')
                confidence_note = "No expense transactions recorded yet this month to compute a projection."
            else:
                has_sufficient_data = True
                safe_elapsed = max(1, elapsed_days)
                daily_run_rate = actual_expenses / Decimal(str(safe_elapsed))
                projected_expenses = daily_run_rate * Decimal(str(days_in_month))
                
                if elapsed_days < 5:
                    confidence_note = (
                        f"Early-Month Estimate: Only {elapsed_days} of {days_in_month} days have elapsed. "
                        "Early-month projections may be volatile and will stabilize as more transactions are recorded."
                    )
                else:
                    confidence_note = (
                        f"Based on your spending rate over {elapsed_days} elapsed days "
                        f"({daily_run_rate.quantize(Decimal('0.01'))}/day) out of {days_in_month} days."
                    )

        # Rounding
        projected_expenses = projected_expenses.quantize(Decimal('0.01'))
        daily_run_rate = daily_run_rate.quantize(Decimal('0.01'))

        # Budget comparison
        is_over_budget = False
        projected_variance = Decimal('0.00')
        if total_budget > Decimal('0.00'):
            projected_variance = projected_expenses - total_budget
            if projected_expenses > total_budget:
                is_over_budget = True

        return {
            'month': month,
            'year': year,
            'days_in_month': days_in_month,
            'elapsed_days': elapsed_days,
            'actual_expenses': float(actual_expenses),
            'actual_expenses_decimal': actual_expenses,
            'projected_expenses': float(projected_expenses),
            'projected_expenses_decimal': projected_expenses,
            'daily_run_rate': float(daily_run_rate),
            'total_budget': float(total_budget),
            'total_budget_decimal': total_budget,
            'projected_variance': float(projected_variance),
            'is_over_budget': is_over_budget,
            'has_sufficient_data': has_sufficient_data,
            'confidence_note': confidence_note,
            'disclaimer': "This is an explainable linear projection based on elapsed daily spending rate, not a guaranteed financial prediction."
        }
