import io
from datetime import date
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from app.models.user import User
from app.services.analytics_service import AnalyticsService
from app.services.budget_service import BudgetService
from app.services.intelligence_service import IntelligenceService
from app.services.transaction_service import TransactionService
from app.utils.dates import get_kolkata_now, format_indian_date


def _pdf_inr(amount) -> str:
    """Format INR using ASCII 'Rs.' so ReportLab built-in Helvetica renders crisply."""
    try:
        num = float(amount or 0)
    except (TypeError, ValueError):
        num = 0.0
    negative = num < 0
    num = abs(num)
    s = f"{num:.2f}"
    int_part, dec_part = s.split(".")
    if len(int_part) > 3:
        last_three = int_part[-3:]
        rest = int_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        int_part = ",".join(groups) + "," + last_three
    return f"{'-' if negative else ''}Rs. {int_part}.{dec_part}"


class PDFReportService:
    """Generate clean A4 Bank-Style Monthly Financial Statements using ReportLab."""

    @staticmethod
    def generate_monthly_statement_pdf(user_id: int, month: int, year: int) -> bytes:
        user = User.query.get(user_id)
        summary = AnalyticsService.get_dashboard_summary(user_id, month, year)
        budget_data = BudgetService.get_monthly_budgets_with_spending(user_id, month, year)
        health = IntelligenceService.calculate_financial_health_score(user_id, month, year)
        anomalies = IntelligenceService.detect_spending_anomalies(user_id, month, year)
        transactions = TransactionService.get_filtered_transactions(
            user_id=user_id,
            month=month,
            year=year,
            per_page=None
        )

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=16 * mm,
            rightMargin=16 * mm,
            topMargin=16 * mm,
            bottomMargin=16 * mm,
            title=f"SmartSpend Financial Statement - {month:02d}/{year}"
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'StatementTitle',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#0f172a'),
            spaceAfter=4
        )
        section_style = ParagraphStyle(
            'SectionHeader',
            parent=styles['Heading2'],
            fontSize=11,
            textColor=colors.HexColor('#1e3a8a'),
            spaceBefore=12,
            spaceAfter=6
        )
        muted_style = ParagraphStyle(
            'MutedText',
            parent=styles['Normal'],
            fontSize=8.5,
            textColor=colors.HexColor('#475569')
        )

        month_label = date(year, month, 1).strftime('%B %Y')
        generated_at = get_kolkata_now().strftime('%d/%m/%Y %I:%M %p IST')

        elements = []
        elements.append(Paragraph("SmartSpend - Monthly Financial Statement", title_style))
        elements.append(Paragraph(
            f"Account Holder: <b>{user.name if user else 'User'}</b> ({user.email if user else ''}) &nbsp;|&nbsp; "
            f"Statement Period: <b>{month_label}</b> &nbsp;|&nbsp; Generated: {generated_at}",
            muted_style
        ))
        elements.append(Spacer(1, 10))

        # 1. Executive Summary + AI Health Score
        elements.append(Paragraph("1. Executive Financial Summary & AI Health Score", section_style))
        exec_rows = [
            ["Metric", "Value", "Metric", "Value"],
            ["Total Earned Income", _pdf_inr(summary['total_income']), "Total Monthly Budget", _pdf_inr(summary['total_budget'])],
            ["Total Recorded Expenses", _pdf_inr(summary['total_expenses']), "Remaining Budget", _pdf_inr(summary['budget_remaining'])],
            ["Net Operating Balance", _pdf_inr(summary['balance']), "Net Savings Ratio", f"{summary['savings_rate']:.1f}%"],
            ["AI Financial Health Score", f"{health['score']} / 100 ({health['grade']})", "Anomalies Flagged", str(len(anomalies))]
        ]
        exec_table = Table(exec_rows, colWidths=[45 * mm, 44 * mm, 45 * mm, 44 * mm])
        exec_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8.5),
            ('BACKGROUND', (0, 1), (0, -1), colors.HexColor('#f8fafc')),
            ('BACKGROUND', (2, 1), (2, -1), colors.HexColor('#f8fafc')),
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (2, 1), (2, -1), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        elements.append(exec_table)

        # 2. Category Budget Utilization
        elements.append(Paragraph("2. Category Budget Utilization", section_style))
        if budget_data['budgets']:
            b_rows = [["Category", "Budget Limit", "Actual Spent", "Remaining", "Used %", "Status"]]
            for b in budget_data['budgets']:
                b_rows.append([
                    b['category'],
                    _pdf_inr(b['limit']),
                    _pdf_inr(b['spent']),
                    _pdf_inr(b['remaining']),
                    f"{b['percentage']:.1f}%",
                    b['status'].upper()
                ])
            b_table = Table(b_rows, colWidths=[44 * mm, 30 * mm, 30 * mm, 30 * mm, 20 * mm, 24 * mm])
            b_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a8a')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('ALIGN', (1, 1), (4, -1), 'RIGHT'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
                ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#cbd5e1')),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            elements.append(b_table)
        else:
            elements.append(Paragraph("No category budgets configured for this period.", muted_style))

        # 3. Spending Anomalies
        if anomalies:
            elements.append(Paragraph("3. Statistical Anomaly Alerts (Z-Score Detector)", section_style))
            for a in anomalies[:5]:
                elements.append(Paragraph(
                    f"&bull; <b>[{a['severity']}]</b> {a['date']} &mdash; {a['category']}: "
                    f"{_pdf_inr(a['amount'])} ({a['multiplier']}x avg, Z={a['z_score']})",
                    muted_style
                ))

        # 4. Transaction Ledger
        sec_num = "4" if anomalies else "3"
        elements.append(Paragraph(f"{sec_num}. Transaction Ledger ({len(transactions)} records)", section_style))
        if transactions:
            t_rows = [["Date", "Type", "Category", "Description", "Method", "Amount"]]
            for t in transactions[:60]:
                desc = (t.description or '-')[:32]
                t_rows.append([
                    format_indian_date(t.transaction_date),
                    t.transaction_type,
                    t.category,
                    desc,
                    t.payment_method,
                    _pdf_inr(t.amount)
                ])
            t_table = Table(t_rows, colWidths=[23 * mm, 19 * mm, 32 * mm, 50 * mm, 26 * mm, 28 * mm], repeatRows=1)
            t_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 7.8),
                ('ALIGN', (5, 1), (5, -1), 'RIGHT'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
                ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#cbd5e1')),
                ('TOPPADDING', (0, 0), (-1, -1), 3.5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
            ]))
            elements.append(t_table)
        else:
            elements.append(Paragraph("No transactions recorded in this period.", muted_style))

        elements.append(Spacer(1, 12))
        elements.append(Paragraph(
            "Disclaimer: Generated by SmartSpend Personal Finance & AI Analytics Engine (Timezone: Asia/Kolkata, Currency: INR).",
            muted_style
        ))

        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()
