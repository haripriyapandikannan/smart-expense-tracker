from datetime import datetime, date
from flask import Blueprint, render_template, request, Response, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models.transaction import Transaction
from app.services.transaction_service import TransactionService
from app.services.budget_service import BudgetService
from app.services.analytics_service import AnalyticsService
from app.services.report_service import ReportService
from app.services.pdf_service import PDFReportService
from app.utils.dates import get_kolkata_today, parse_date_str

reports_bp = Blueprint('reports', __name__)


@reports_bp.route('/')
@login_required
def index():
    """Reports overview and interactive report viewer."""
    today = get_kolkata_today()
    selected_month = request.args.get('month', today.month, type=int)
    selected_year = request.args.get('year', today.year, type=int)

    if not (1 <= selected_month <= 12):
        selected_month = today.month
    if not (2000 <= selected_year <= 2100):
        selected_year = today.year

    summary = AnalyticsService.get_dashboard_summary(current_user.id, selected_month, selected_year)
    budget_data = BudgetService.get_monthly_budgets_with_spending(current_user.id, selected_month, selected_year)
    category_dist = AnalyticsService.get_category_spending_distribution(current_user.id, selected_month, selected_year)

    # Filtered transactions preview
    transactions = TransactionService.get_filtered_transactions(
        user_id=current_user.id,
        month=selected_month,
        year=selected_year,
        per_page=50
    ).items

    return render_template(
        'reports/index.html',
        selected_month=selected_month,
        selected_year=selected_year,
        summary=summary,
        budget_data=budget_data,
        category_dist=category_dist,
        transactions=transactions
    )


@reports_bp.route('/export/transactions.csv')
@login_required
def export_transactions_csv():
    """Export filtered transactions to CSV with formula injection mitigation."""
    t_type = request.args.get('type')
    category = request.args.get('category')
    search_query = request.args.get('q')
    month = request.args.get('month', type=int)
    year = request.args.get('year', type=int)
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')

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

    # Fetch all matching transactions (per_page=None)
    transactions = TransactionService.get_filtered_transactions(
        user_id=current_user.id,
        transaction_type=t_type,
        category=category,
        search_query=search_query,
        start_date=start_date,
        end_date=end_date,
        month=month,
        year=year,
        per_page=None
    )

    csv_data = ReportService.generate_transactions_csv(transactions)
    filename = f"transactions_{current_user.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@reports_bp.route('/export/summary.csv', endpoint='export_summary_csv')
@reports_bp.route('/export/summary.csv', endpoint='export_monthly_summary_csv')
@login_required
def export_monthly_summary_csv():
    """Export monthly financial and budget summary to CSV."""
    today = get_kolkata_today()
    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)

    csv_data = ReportService.generate_monthly_summary_csv(current_user.id, month, year)
    filename = f"monthly_summary_{month:02d}_{year}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@reports_bp.route('/export/statement.pdf')
@login_required
def export_monthly_statement_pdf():
    """Export bank-style A4 monthly financial statement as PDF."""
    today = get_kolkata_today()
    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)

    if not (1 <= month <= 12):
        month = today.month
    if not (2000 <= year <= 2100):
        year = today.year

    pdf_bytes = PDFReportService.generate_monthly_statement_pdf(current_user.id, month, year)
    filename = f"smartspend_statement_{month:02d}_{year}.pdf"

    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
