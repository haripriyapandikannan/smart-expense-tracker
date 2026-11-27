from decimal import Decimal
from datetime import date
from dateutil.relativedelta import relativedelta
from app.extensions import db
from app.models.transaction import Transaction
from app.models.budget import Budget
from app.utils.currency import format_inr
from app.utils.dates import (
    get_kolkata_today,
    get_month_date_range,
    get_days_in_month,
    get_elapsed_days_in_month
)


class AnalyticsService:
    @staticmethod
    def get_dashboard_summary(user_id: int, month: int, year: int) -> dict:
        """
        Calculate the 6 core summary metrics for the selected month:
        1. Total Income
        2. Total Expenses
        3. Remaining Balance (Income - Expenses)
        4. Savings Rate safely
        5. Total Monthly Budget
        6. Budget Remaining
        """
        start_date, end_date = get_month_date_range(year, month)

        # Total Income
        total_income = db.session.query(
            db.func.sum(Transaction.amount)
        ).filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == Transaction.TYPE_INCOME,
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date
        ).scalar() or Decimal('0.00')

        # Total Expenses
        total_expenses = db.session.query(
            db.func.sum(Transaction.amount)
        ).filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == Transaction.TYPE_EXPENSE,
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date
        ).scalar() or Decimal('0.00')

        # Remaining Balance
        balance = total_income - total_expenses

        # Savings Rate: safely calculated when income > 0
        if total_income > Decimal('0.00'):
            # Savings rate can be negative if expenses exceed income
            savings_rate_dec = (balance / total_income) * Decimal('100.0')
            savings_rate = float(round(savings_rate_dec, 1))
        else:
            savings_rate = 0.0

        # Total Monthly Budget
        total_budget = db.session.query(
            db.func.sum(Budget.amount_limit)
        ).filter(
            Budget.user_id == user_id,
            Budget.budget_month == month,
            Budget.budget_year == year
        ).scalar() or Decimal('0.00')

        # Budget Remaining
        budget_remaining = total_budget - total_expenses

        return {
            'month': month,
            'year': year,
            'total_income': float(total_income),
            'total_income_decimal': total_income,
            'total_expenses': float(total_expenses),
            'total_expenses_decimal': total_expenses,
            'balance': float(balance),
            'balance_decimal': balance,
            'savings_rate': savings_rate,
            'total_budget': float(total_budget),
            'total_budget_decimal': total_budget,
            'budget_remaining': float(budget_remaining),
            'budget_remaining_decimal': budget_remaining
        }

    @staticmethod
    def get_category_spending_distribution(user_id: int, month: int, year: int) -> dict:
        """Doughnut chart data: category-wise expenses for selected month."""
        start_date, end_date = get_month_date_range(year, month)

        results = db.session.query(
            Transaction.category,
            db.func.sum(Transaction.amount).label('total')
        ).filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == Transaction.TYPE_EXPENSE,
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date
        ).group_by(Transaction.category).order_by(db.desc('total')).all()

        labels = [r.category for r in results]
        values = [float(r.total) for r in results]

        return {
            'labels': labels,
            'values': values,
            'has_data': len(labels) > 0
        }

    @staticmethod
    def get_six_month_trend(user_id: int, current_month: int, current_year: int) -> dict:
        """
        Calculate income vs expenses for previous 6 months leading up to and including (current_month, current_year).
        """
        ref_date = date(current_year, current_month, 1)
        months_list = []
        for i in range(5, -1, -1):
            d = ref_date - relativedelta(months=i)
            months_list.append((d.month, d.year, d.strftime('%b %Y')))

        labels = []
        income_data = []
        expense_data = []

        for m, y, label in months_list:
            s_date, e_date = get_month_date_range(y, m)
            inc = db.session.query(db.func.sum(Transaction.amount)).filter(
                Transaction.user_id == user_id,
                Transaction.transaction_type == Transaction.TYPE_INCOME,
                Transaction.transaction_date >= s_date,
                Transaction.transaction_date <= e_date
            ).scalar() or Decimal('0.00')

            exp = db.session.query(db.func.sum(Transaction.amount)).filter(
                Transaction.user_id == user_id,
                Transaction.transaction_type == Transaction.TYPE_EXPENSE,
                Transaction.transaction_date >= s_date,
                Transaction.transaction_date <= e_date
            ).scalar() or Decimal('0.00')

            labels.append(label)
            income_data.append(float(inc))
            expense_data.append(float(exp))

        return {
            'labels': labels,
            'income': income_data,
            'expenses': expense_data
        }

    @staticmethod
    def get_comprehensive_analytics(user_id: int, month: int, year: int) -> dict:
        """
        Generate complete analytical report including:
        - Highest-spending category
        - Average daily spending
        - Previous-month comparison
        - Top 5 expenses
        - Dynamic spending insights
        """
        summary = AnalyticsService.get_dashboard_summary(user_id, month, year)
        cat_dist = AnalyticsService.get_category_spending_distribution(user_id, month, year)
        six_month_trend = AnalyticsService.get_six_month_trend(user_id, month, year)

        start_date, end_date = get_month_date_range(year, month)
        today = get_kolkata_today()
        elapsed_days = get_elapsed_days_in_month(year, month, today)
        days_in_m = get_days_in_month(year, month)

        # Average daily spending
        total_exp = summary['total_expenses_decimal']
        if elapsed_days > 0 and total_exp > Decimal('0.00'):
            avg_daily = (total_exp / Decimal(str(elapsed_days))).quantize(Decimal('0.01'))
        else:
            avg_daily = Decimal('0.00')

        # Highest spending category
        highest_cat = None
        highest_cat_amount = Decimal('0.00')
        if cat_dist['labels']:
            highest_cat = cat_dist['labels'][0]
            highest_cat_amount = Decimal(str(cat_dist['values'][0]))

        # Previous month comparison
        prev_date = date(year, month, 1) - relativedelta(months=1)
        prev_start, prev_end = get_month_date_range(prev_date.year, prev_date.month)
        prev_month_expenses = db.session.query(
            db.func.sum(Transaction.amount)
        ).filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == Transaction.TYPE_EXPENSE,
            Transaction.transaction_date >= prev_start,
            Transaction.transaction_date <= prev_end
        ).scalar() or Decimal('0.00')

        pct_change = None
        change_direction = 'none'
        if prev_month_expenses > Decimal('0.00'):
            diff = total_exp - prev_month_expenses
            pct = (diff / prev_month_expenses) * Decimal('100.0')
            pct_change = float(round(pct, 1))
            if pct_change > 0:
                change_direction = 'increase'
            elif pct_change < 0:
                change_direction = 'decrease'
            else:
                change_direction = 'same'

        # Top 5 expenses in selected month
        top_five_records = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == Transaction.TYPE_EXPENSE,
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date
        ).order_by(Transaction.amount.desc()).limit(5).all()

        top_five = [t.to_dict() for t in top_five_records]

        # Dynamic Spending Insights
        insights = []
        if highest_cat and highest_cat_amount > Decimal('0.00'):
            insights.append({
                'type': 'primary',
                'icon': 'bi-trophy',
                'text': f"{highest_cat} is your highest-spending category this month ({format_inr(highest_cat_amount)})."
            })

        if pct_change is not None:
            if change_direction == 'increase':
                insights.append({
                    'type': 'warning',
                    'icon': 'bi-graph-up-arrow',
                    'text': f"Your expenses increased by {abs(pct_change):.1f}% compared with last month ({format_inr(prev_month_expenses)})."
                })
            elif change_direction == 'decrease':
                insights.append({
                    'type': 'success',
                    'icon': 'bi-graph-down-arrow',
                    'text': f"Great job! Your expenses decreased by {abs(pct_change):.1f}% compared with last month."
                })

        if summary['total_budget'] > 0:
            if summary['budget_remaining'] >= 0:
                insights.append({
                    'type': 'info',
                    'icon': 'bi-wallet2',
                    'text': f"You have {format_inr(summary['budget_remaining'])} remaining in your monthly budget."
                })
            else:
                insights.append({
                    'type': 'danger',
                    'icon': 'bi-exclamation-triangle-fill',
                    'text': f"You are currently over your total budget by {format_inr(abs(summary['budget_remaining']))}."
                })

        if avg_daily > Decimal('0.00'):
            insights.append({
                'type': 'secondary',
                'icon': 'bi-calendar-check',
                'text': f"Your average daily spending is {format_inr(avg_daily)} over {elapsed_days} elapsed days."
            })

        if summary['savings_rate'] > 0:
            insights.append({
                'type': 'success',
                'icon': 'bi-piggy-bank',
                'text': f"Your savings rate for this month is {summary['savings_rate']:.1f}%."
            })
        elif summary['total_income'] > 0 and summary['savings_rate'] < 0:
            insights.append({
                'type': 'danger',
                'icon': 'bi-arrow-down-circle',
                'text': f"Expenses exceed income this month by {format_inr(abs(summary['balance_decimal']))}."
            })

        if not insights:
            insights.append({
                'type': 'info',
                'icon': 'bi-info-circle',
                'text': "Add more income and expense transactions to generate personalized financial insights."
            })

        return {
            'summary': summary,
            'category_distribution': cat_dist,
            'six_month_trend': six_month_trend,
            'highest_category': highest_cat,
            'highest_category_amount': float(highest_cat_amount),
            'average_daily_spending': float(avg_daily),
            'elapsed_days': elapsed_days,
            'days_in_month': days_in_m,
            'previous_month_expenses': float(prev_month_expenses),
            'percentage_change': pct_change,
            'change_direction': change_direction,
            'top_five_expenses': top_five,
            'insights': insights
        }
