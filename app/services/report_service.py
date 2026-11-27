import csv
import io
from decimal import Decimal
from datetime import date
from app.extensions import db
from app.models.transaction import Transaction
from app.models.budget import Budget
from app.services.budget_service import BudgetService
from app.utils.currency import format_inr
from app.utils.dates import get_month_date_range, format_indian_date
from app.utils.security import sanitize_csv_cell


class ReportService:
    @staticmethod
    def generate_transactions_csv(transactions: list) -> str:
        """
        Export filtered transactions to CSV with formula injection protection.
        """
        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)

        # Header row
        writer.writerow([
            'Transaction ID',
            'Date',
            'Type',
            'Category',
            'Amount (INR)',
            'Payment Method',
            'Description'
        ])

        for t in transactions:
            writer.writerow([
                sanitize_csv_cell(t.id),
                sanitize_csv_cell(format_indian_date(t.transaction_date)),
                sanitize_csv_cell(t.transaction_type),
                sanitize_csv_cell(t.category),
                sanitize_csv_cell(f"{t.amount:.2f}"),
                sanitize_csv_cell(t.payment_method),
                sanitize_csv_cell(t.description or '')
            ])

        return output.getvalue()

    @staticmethod
    def generate_monthly_summary_csv(user_id: int, month: int, year: int) -> str:
        """
        Export complete monthly financial summary with budgets and totals.
        """
        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)

        start_date, end_date = get_month_date_range(year, month)

        total_income = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == Transaction.TYPE_INCOME,
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date
        ).scalar() or Decimal('0.00')

        total_expenses = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == Transaction.TYPE_EXPENSE,
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date
        ).scalar() or Decimal('0.00')

        balance = total_income - total_expenses
        savings_rate = ((balance / total_income) * Decimal('100.0')) if total_income > 0 else Decimal('0.00')

        writer.writerow([sanitize_csv_cell('MONTHLY FINANCIAL SUMMARY REPORT')])
        writer.writerow([sanitize_csv_cell(f'Period: {month:02d}/{year}')])
        writer.writerow([])
        writer.writerow([sanitize_csv_cell('Metric'), sanitize_csv_cell('Amount (INR)')])
        writer.writerow([sanitize_csv_cell('Total Income'), sanitize_csv_cell(f"{total_income:.2f}")])
        writer.writerow([sanitize_csv_cell('Total Expenses'), sanitize_csv_cell(f"{total_expenses:.2f}")])
        writer.writerow([sanitize_csv_cell('Net Savings / Balance'), sanitize_csv_cell(f"{balance:.2f}")])
        writer.writerow([sanitize_csv_cell('Savings Rate (%)'), sanitize_csv_cell(f"{savings_rate:.1f}%")])
        writer.writerow([])

        # Category budgets & utilization
        budget_data = BudgetService.get_monthly_budgets_with_spending(user_id, month, year)
        writer.writerow([sanitize_csv_cell('CATEGORY BUDGET UTILIZATION')])
        writer.writerow([
            sanitize_csv_cell('Category'),
            sanitize_csv_cell('Budget Limit (INR)'),
            sanitize_csv_cell('Actual Spent (INR)'),
            sanitize_csv_cell('Remaining (INR)'),
            sanitize_csv_cell('Utilization (%)'),
            sanitize_csv_cell('Status')
        ])

        for b in budget_data['budgets']:
            writer.writerow([
                sanitize_csv_cell(b['category']),
                sanitize_csv_cell(f"{b['limit']:.2f}"),
                sanitize_csv_cell(f"{b['spent']:.2f}"),
                sanitize_csv_cell(f"{b['remaining']:.2f}"),
                sanitize_csv_cell(f"{b['percentage']:.1f}%"),
                sanitize_csv_cell(b['status'].upper())
            ])

        writer.writerow([])
        writer.writerow([
            sanitize_csv_cell('TOTAL'),
            sanitize_csv_cell(f"{budget_data['total_budget']:.2f}"),
            sanitize_csv_cell(f"{budget_data['total_spent']:.2f}"),
            sanitize_csv_cell(f"{budget_data['total_remaining']:.2f}"),
            sanitize_csv_cell(f"{budget_data['total_percentage']:.1f}%"),
            sanitize_csv_cell('')
        ])

        return output.getvalue()
