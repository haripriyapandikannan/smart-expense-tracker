import re
from decimal import Decimal
from app.models.transaction import Transaction
from app.services.analytics_service import AnalyticsService
from app.services.budget_service import BudgetService
from app.services.forecast_service import ForecastService
from app.services.goal_service import GoalService
from app.services.intelligence_service import IntelligenceService
from app.services.recurring_service import RecurringService
from app.utils.currency import format_inr
from app.utils.dates import get_kolkata_today


class ChatbotService:
    """
    Conversational Personal Finance Assistant ("Ask SmartSpend AI").
    Answers natural-language queries using live user SQL records,
    budget utilization, Z-score anomalies, ML forecasts, and Health Score.
    """

    DEFAULT_SUGGESTIONS = [
        "Show my monthly summary",
        "What is my Health Score?",
        "Can I spend ₹3,000 on Shopping?",
        "Any unusual spending anomalies?",
        "Show upcoming bills",
    ]

    @staticmethod
    def _detect_category(text: str) -> str | None:
        lower = text.lower()
        mapping = {
            'Food': ('food', 'swiggy', 'zomato', 'dining', 'dinner', 'lunch', 'groceries', 'eat'),
            'Transportation': ('transport', 'transportation', 'travel', 'uber', 'ola', 'metro', 'fuel', 'petrol', 'cab'),
            'Shopping': ('shopping', 'amazon', 'flipkart', 'clothes', 'shoes', 'dress', 'buy'),
            'Bills and Utilities': ('bills', 'utilities', 'electricity', 'wifi', 'broadband', 'recharge', 'gas'),
            'Entertainment': ('entertainment', 'movie', 'netflix', 'spotify', 'cinema', 'game'),
            'Healthcare': ('health', 'healthcare', 'medical', 'medicine', 'doctor', 'hospital', 'pharmacy'),
            'Education': ('education', 'course', 'books', 'college', 'tuition', 'exam'),
            'Housing': ('housing', 'rent', 'hostel', 'pg', 'maintenance'),
            'Personal Care': ('personal care', 'salon', 'gym', 'fitness', 'laundry'),
        }
        for cat, keywords in mapping.items():
            if any(kw in lower for kw in keywords):
                return cat
        return None

    @staticmethod
    def _extract_amount(text: str) -> float | None:
        match = re.search(
            r"(?:rs\.?|inr|₹)?\s*([0-9]{1,3}(?:,[0-9]{2,3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)",
            text,
            flags=re.IGNORECASE
        )
        if not match:
            return None
        try:
            val = float(match.group(1).replace(',', ''))
            return val if val > 0 else None
        except ValueError:
            return None

    @classmethod
    def answer_query(cls, user_id: int, message: str, month: int = None, year: int = None) -> dict:
        raw = (message or '').strip()
        if not raw:
            return {
                'intent': 'EMPTY',
                'reply': "Ask me anything about your income, expenses, budgets, Health Score, anomalies, or whether you can afford a purchase!",
                'suggestions': cls.DEFAULT_SUGGESTIONS
            }

        today = get_kolkata_today()
        m = month or today.month
        y = year or today.year
        lower = raw.lower()

        # 1. Affordability / "What-If" Check: "Can I spend/buy 3000 on Shopping?"
        if any(p in lower for p in ('can i spend', 'can i buy', 'afford', 'panlama', 'vaangalama', 'should i spend')):
            amt = cls._extract_amount(raw)
            cat = cls._detect_category(raw)
            summary = AnalyticsService.get_dashboard_summary(user_id, m, y)
            budget_data = BudgetService.get_monthly_budgets_with_spending(user_id, m, y)

            if not amt:
                return {
                    'intent': 'AFFORDABILITY_NEED_AMOUNT',
                    'reply': "Please include an amount (for example: 'Can I spend ₹2,500 on Shopping?') so I can check your budget and balance.",
                    'suggestions': ["Can I spend ₹2,500 on Shopping?", "Show my monthly summary"]
                }

            balance = summary['balance']
            cat_budget = next((b for b in budget_data['budgets'] if b['category'] == cat), None) if cat else None

            if cat_budget:
                new_spent = cat_budget['spent'] + amt
                new_pct = (new_spent / cat_budget['limit']) * 100 if cat_budget['limit'] > 0 else 0
                if new_spent <= cat_budget['limit'] and amt <= balance:
                    reply = (
                        f"Yes, you can safely spend {format_inr(amt)} on {cat}. "
                        f"Your {cat} budget usage will go from {cat_budget['percentage']:.1f}% to {new_pct:.1f}% "
                        f"(leaving {format_inr(cat_budget['limit'] - new_spent)} in {cat} and {format_inr(balance - amt)} net balance)."
                    )
                else:
                    over = max(0.0, new_spent - cat_budget['limit'])
                    reply = (
                        f"Caution: Spending {format_inr(amt)} on {cat} will push your {cat} usage to {new_pct:.1f}% "
                        f"(exceeding your {format_inr(cat_budget['limit'])} limit by {format_inr(over)}). "
                        f"Consider deferring or trimming discretionary items."
                    )
            else:
                if amt <= balance:
                    reply = (
                        f"Your current net balance is {format_inr(balance)}, so {format_inr(amt)} fits within your available balance "
                        f"(remaining after purchase: {format_inr(balance - amt)})."
                    )
                else:
                    reply = (
                        f"Warning: {format_inr(amt)} exceeds your current net balance of {format_inr(balance)} "
                        f"by {format_inr(amt - balance)}."
                    )

            return {
                'intent': 'AFFORDABILITY_CHECK',
                'reply': reply,
                'suggestions': ["Show my monthly summary", "What is my Health Score?"]
            }

        # 2. Health Score Query
        if any(p in lower for p in ('health', 'score', 'rating', 'improve', 'advice', 'tip')):
            health = IntelligenceService.calculate_financial_health_score(user_id, m, y)
            recs = " ".join(health['recommendations'])
            return {
                'intent': 'HEALTH_SCORE',
                'reply': f"Your AI Financial Health Score is {health['score']}/100 ({health['grade']}). Tip: {recs}",
                'suggestions': ["Any unusual spending anomalies?", "Predict my month-end expenses"]
            }

        # 3. Anomaly Detection Query
        if any(p in lower for p in ('anomal', 'unusual', 'spike', 'weird', 'extra', 'high spend')):
            anomalies = IntelligenceService.detect_spending_anomalies(user_id, m, y)
            if not anomalies:
                reply = "Good news! No statistically unusual spending spikes (Z-Score anomalies) were detected this month."
            else:
                top = anomalies[0]
                reply = (
                    f"I detected {len(anomalies)} unusual spending spike(s) this month. "
                    f"Top alert [{top['severity']}]: {top['message']} (Z-score: {top['z_score']})."
                )
            return {
                'intent': 'ANOMALIES',
                'reply': reply,
                'suggestions': ["Show my monthly summary", "What is my Health Score?"]
            }

        # 4. Upcoming Bills / Recurring Query
        if any(p in lower for p in ('bill', 'emi', 'recurring', 'due', 'subscription', 'rent')):
            bills = RecurringService.get_upcoming_bills(user_id, days_ahead=14)
            if not bills:
                reply = "You have no recurring bills or EMIs due in the next 14 days."
            else:
                lines = [f"{b['title']} ({format_inr(b['amount'])}, due {b['next_due_date']})" for b in bills[:3]]
                reply = f"You have {len(bills)} upcoming/due bill(s): " + "; ".join(lines) + "."
            return {
                'intent': 'RECURRING_BILLS',
                'reply': reply,
                'suggestions': ["Show my monthly summary", "Can I spend ₹2,000 on Food?"]
            }

        # 5. Forecast / Prediction Query
        if any(p in lower for p in ('forecast', 'predict', 'projection', 'month end', 'next month', 'future')):
            forecast = ForecastService.calculate_month_forecast(user_id, m, y)
            ml_pred = IntelligenceService.predict_next_month_ml(user_id, m, y)
            reply = (
                f"Month-end linear projection is {format_inr(forecast['projected_expenses'])} "
                f"(daily run rate: {format_inr(forecast['daily_run_rate'])}/day). "
                f"Next-month ML Regression forecast is {format_inr(ml_pred['predicted_next_month'])} "
                f"(trend: {ml_pred['trend_direction']})."
            )
            return {
                'intent': 'FORECAST',
                'reply': reply,
                'suggestions': ["What is my Health Score?", "Any unusual spending anomalies?"]
            }

        # 6. Savings Goals Query
        if any(p in lower for p in ('goal', 'saving', 'target')):
            goals = GoalService.get_user_goals(user_id)
            if not goals:
                reply = "You haven't created any Savings Goals yet. Add one in the Savings Goals page to track milestones!"
            else:
                active = [g for g in goals if g.status != 'COMPLETED']
                done_cnt = len(goals) - len(active)
                summary_parts = [f"{g.goal_name} ({g.progress_percentage:.0f}%)" for g in goals[:3]]
                reply = f"You have {len(goals)} savings goal(s) ({done_cnt} completed): " + ", ".join(summary_parts) + "."
            return {
                'intent': 'GOALS',
                'reply': reply,
                'suggestions': ["What is my Health Score?", "Show my monthly summary"]
            }

        # 7. Category-specific Spending / Budget Query
        cat = cls._detect_category(raw)
        if cat:
            budget_data = BudgetService.get_monthly_budgets_with_spending(user_id, m, y)
            cat_b = next((b for b in budget_data['budgets'] if b['category'] == cat), None)
            dist = AnalyticsService.get_category_spending_distribution(user_id, m, y)
            spent = 0.0
            if cat in dist['labels']:
                spent = dist['values'][dist['labels'].index(cat)]
            if cat_b:
                reply = (
                    f"In {cat}, you have spent {format_inr(cat_b['spent'])} out of your "
                    f"{format_inr(cat_b['limit'])} budget ({cat_b['percentage']:.1f}% used, status: {cat_b['status'].upper()})."
                )
            else:
                reply = f"You have spent {format_inr(spent)} on {cat} this month (no monthly budget limit is set for {cat})."
            return {
                'intent': 'CATEGORY_CHECK',
                'reply': reply,
                'suggestions': [f"Can I spend ₹1,000 on {cat}?", "Show my monthly summary"]
            }

        # 8. Default / Summary Query
        summary = AnalyticsService.get_dashboard_summary(user_id, m, y)
        analytics = AnalyticsService.get_comprehensive_analytics(user_id, m, y)
        top_cat = analytics['highest_category'] or 'None'
        reply = (
            f"Monthly Summary ({m:02d}/{y}): Income {format_inr(summary['total_income'])}, "
            f"Expenses {format_inr(summary['total_expenses'])}, Net Balance {format_inr(summary['balance'])} "
            f"(Savings Rate: {summary['savings_rate']:.1f}%). Top spending category: {top_cat}."
        )
        return {
            'intent': 'SUMMARY',
            'reply': reply,
            'suggestions': cls.DEFAULT_SUGGESTIONS
        }
