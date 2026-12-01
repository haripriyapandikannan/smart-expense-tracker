import math
from decimal import Decimal
from datetime import date
from dateutil.relativedelta import relativedelta
import numpy as np
from sklearn.linear_model import LinearRegression

from app.extensions import db
from app.models.transaction import Transaction
from app.models.savings_goal import SavingsGoal
from app.services.analytics_service import AnalyticsService
from app.services.budget_service import BudgetService
from app.utils.currency import format_inr
from app.utils.dates import get_month_date_range


class IntelligenceService:
    """
    AI & Statistical Intelligence Engine providing:
    1. Z-Score & Ratio-based Spending Anomaly Detection
    2. Multi-Factor AI Financial Health Score (0-100)
    3. Behavioral Spending Patterns (Weekday vs Weekend, Payment Mix)
    4. Scikit-Learn Linear Regression Multi-Month Trend Prediction
    """

    @staticmethod
    def detect_spending_anomalies(user_id: int, month: int, year: int) -> list[dict]:
        """
        Detect statistically anomalous expense transactions in the selected month
        using category-level and global Z-Score baselines over the preceding 6 months.
        """
        m_start, m_end = get_month_date_range(year, month)
        history_start = (date(year, month, 1) - relativedelta(months=6))

        month_txns = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == Transaction.TYPE_EXPENSE,
            Transaction.transaction_date >= m_start,
            Transaction.transaction_date <= m_end
        ).order_by(Transaction.amount.desc()).all()

        if not month_txns:
            return []

        hist_txns = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == Transaction.TYPE_EXPENSE,
            Transaction.transaction_date >= history_start,
            Transaction.transaction_date <= m_end
        ).all()

        # Group amounts by category and global list
        cat_amounts = {}
        all_amounts = []
        for t in hist_txns:
            amt = float(t.amount)
            all_amounts.append(amt)
            cat_amounts.setdefault(t.category, []).append(amt)

        anomalies = []
        for t in month_txns:
            amt = float(t.amount)
            if amt < 500.0:
                continue

            # Exclude current transaction from baseline if enough peers exist
            peers = [x for x in cat_amounts.get(t.category, [])]
            if len(peers) >= 3:
                peers_excl = peers.copy()
                peers_excl.remove(amt)
                baseline = peers_excl if len(peers_excl) >= 2 else peers
                scope_label = f"{t.category} average"
            elif len(all_amounts) >= 5:
                peers_excl = all_amounts.copy()
                peers_excl.remove(amt)
                baseline = peers_excl
                scope_label = "overall spending average"
            else:
                continue

            mean_val = sum(baseline) / len(baseline)
            if mean_val <= 0:
                continue

            variance = sum((x - mean_val) ** 2 for x in baseline) / len(baseline)
            std_val = math.sqrt(variance)

            ratio = amt / mean_val
            z_score = ((amt - mean_val) / std_val) if std_val > 1.0 else (ratio - 1.0) * 2.0

            if (z_score >= 1.4 and ratio >= 1.6) or ratio >= 2.2:
                severity = 'HIGH' if (z_score >= 2.2 or ratio >= 2.5) else 'MEDIUM'
                anomalies.append({
                    'transaction_id': t.id,
                    'date': t.transaction_date.isoformat(),
                    'category': t.category,
                    'description': t.description or t.category,
                    'amount': amt,
                    'baseline_avg': round(mean_val, 2),
                    'multiplier': round(ratio, 1),
                    'z_score': round(z_score, 2),
                    'severity': severity,
                    'message': (
                        f"{format_inr(amt)} on {t.category} ({t.description or 'Expense'}) is "
                        f"{ratio:.1f}x higher than your {scope_label} ({format_inr(mean_val)})."
                    )
                })

        return anomalies[:6]

    @staticmethod
    def calculate_financial_health_score(user_id: int, month: int, year: int) -> dict:
        """
        Compute a 0-100 AI Financial Health Score with 4 explainable factors
        and personalized recommendations.
        """
        summary = AnalyticsService.get_dashboard_summary(user_id, month, year)
        budget_data = BudgetService.get_monthly_budgets_with_spending(user_id, month, year)
        anomalies = IntelligenceService.detect_spending_anomalies(user_id, month, year)
        goals = SavingsGoal.query.filter_by(user_id=user_id).all()

        # 1. Savings Rate Score (Max 30)
        savings_rate = summary['savings_rate']
        total_income = summary['total_income']
        if total_income <= 0 and summary['total_expenses'] <= 0:
            savings_pts = 15
        elif total_income <= 0:
            savings_pts = 4
        elif savings_rate >= 30:
            savings_pts = 30
        elif savings_rate >= 20:
            savings_pts = 25
        elif savings_rate >= 10:
            savings_pts = 18
        elif savings_rate >= 0:
            savings_pts = 10
        else:
            savings_pts = max(0, int(10 + savings_rate / 5))

        # 2. Budget Adherence Score (Max 30)
        budgets = budget_data['budgets']
        if not budgets:
            budget_pts = 15
        else:
            per_budget_scores = []
            for b in budgets:
                pct = b['percentage']
                if pct <= 80:
                    per_budget_scores.append(30)
                elif pct <= 100:
                    per_budget_scores.append(22)
                elif pct <= 120:
                    per_budget_scores.append(10)
                else:
                    per_budget_scores.append(2)
            budget_pts = round(sum(per_budget_scores) / len(per_budget_scores))

        # 3. Savings Goal Progress Score (Max 20)
        if not goals:
            goal_pts = 8
        else:
            total_progress = 0.0
            for g in goals:
                target = float(g.target_amount) if g.target_amount else 1.0
                curr = float(g.current_amount) if g.current_amount else 0.0
                total_progress += min(100.0, (curr / target) * 100.0)
            avg_goal_pct = total_progress / len(goals)
            goal_pts = min(20, max(8, round(8 + (avg_goal_pct / 100.0) * 12)))

        # 4. Spending Stability / Anomaly Control (Max 20)
        high_anomalies = sum(1 for a in anomalies if a['severity'] == 'HIGH')
        med_anomalies = sum(1 for a in anomalies if a['severity'] == 'MEDIUM')
        stability_pts = max(4, 20 - (high_anomalies * 5) - (med_anomalies * 2))

        total_score = max(0, min(100, int(savings_pts + budget_pts + goal_pts + stability_pts)))

        if total_score >= 80:
            grade = 'Excellent'
            badge_class = 'success'
        elif total_score >= 65:
            grade = 'Good'
            badge_class = 'primary'
        elif total_score >= 45:
            grade = 'Fair'
            badge_class = 'warning'
        else:
            grade = 'Needs Attention'
            badge_class = 'danger'

        # Actionable Recommendations
        recommendations = []
        if total_income > 0 and savings_rate < 20:
            recommendations.append("Aim for at least a 20% monthly savings rate by trimming top discretionary categories.")
        if not budgets:
            recommendations.append("Configure monthly category budgets to unlock full budget discipline monitoring.")
        else:
            over_cats = [b['category'] for b in budgets if b['percentage'] >= 100]
            if over_cats:
                recommendations.append(f"Review overspending in {', '.join(over_cats[:2])} where limits exceeded 100%.")
        if anomalies:
            recommendations.append(f"Investigate {len(anomalies)} unusual high-value expense spike(s) detected this month.")
        if not goals:
            recommendations.append("Create a Savings Goal (e.g., Emergency Fund) to strengthen long-term financial resilience.")
        if not recommendations:
            recommendations.append("Great financial discipline! Consider allocating surplus balance into your active Savings Goals.")

        return {
            'score': total_score,
            'grade': grade,
            'badge_class': badge_class,
            'dimensions': [
                {'label': 'Savings Ratio', 'score': savings_pts, 'max': 30, 'pct': round((savings_pts / 30) * 100)},
                {'label': 'Budget Discipline', 'score': budget_pts, 'max': 30, 'pct': round((budget_pts / 30) * 100)},
                {'label': 'Goal Momentum', 'score': goal_pts, 'max': 20, 'pct': round((goal_pts / 20) * 100)},
                {'label': 'Spend Stability', 'score': stability_pts, 'max': 20, 'pct': round((stability_pts / 20) * 100)},
            ],
            'anomaly_count': len(anomalies),
            'recommendations': recommendations[:3]
        }

    @staticmethod
    def get_behavior_patterns(user_id: int, month: int, year: int) -> dict:
        """
        Analyze Weekday vs Weekend spending and Payment Method shares for selected month.
        """
        start_date, end_date = get_month_date_range(year, month)
        txns = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == Transaction.TYPE_EXPENSE,
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date
        ).all()

        weekday_total = Decimal('0.00')
        weekend_total = Decimal('0.00')
        weekday_count = 0
        weekend_count = 0
        method_totals = {}

        for t in txns:
            amt = t.amount or Decimal('0.00')
            if t.transaction_date.weekday() >= 5:
                weekend_total += amt
                weekend_count += 1
            else:
                weekday_total += amt
                weekday_count += 1

            method_totals[t.payment_method] = method_totals.get(t.payment_method, Decimal('0.00')) + amt

        sorted_methods = sorted(method_totals.items(), key=lambda x: x[1], reverse=True)
        return {
            'weekday_total': float(weekday_total),
            'weekend_total': float(weekend_total),
            'weekday_count': weekday_count,
            'weekend_count': weekend_count,
            'payment_labels': [m for m, _ in sorted_methods],
            'payment_values': [float(v) for _, v in sorted_methods],
            'has_data': len(txns) > 0
        }

    @staticmethod
    def predict_next_month_ml(user_id: int, month: int, year: int) -> dict:
        """
        Use Scikit-Learn Linear Regression on the 6-month spending series to forecast
        upcoming monthly expense trend alongside Weighted Moving Average.
        """
        trend = AnalyticsService.get_six_month_trend(user_id, month, year)
        expenses = trend['expenses']
        non_zero = [(idx, val) for idx, val in enumerate(expenses) if val > 0]

        if len(non_zero) < 2:
            last_val = expenses[-1] if expenses else 0.0
            return {
                'has_ml_data': False,
                'predicted_next_month': round(last_val, 2),
                'weighted_moving_avg': round(last_val, 2),
                'trend_direction': 'stable',
                'monthly_slope': 0.0,
                'note': 'Record expenses across at least 2 months to train Linear Regression trend forecasting.'
            }

        X = np.array([[idx] for idx, _ in non_zero], dtype=float)
        y = np.array([val for _, val in non_zero], dtype=float)

        reg = LinearRegression()
        reg.fit(X, y)

        next_idx = np.array([[6.0]])
        ml_pred = max(0.0, float(reg.predict(next_idx)[0]))
        slope = float(reg.coef_[0])

        # Weighted moving average giving higher weight to recent months
        recent_vals = [val for _, val in non_zero[-3:]]
        weights = list(range(1, len(recent_vals) + 1))
        wma = sum(v * w for v, w in zip(recent_vals, weights)) / sum(weights)

        if slope > 250:
            direction = 'increasing'
        elif slope < -250:
            direction = 'decreasing'
        else:
            direction = 'stable'

        return {
            'has_ml_data': True,
            'predicted_next_month': round(ml_pred, 2),
            'weighted_moving_avg': round(wma, 2),
            'trend_direction': direction,
            'monthly_slope': round(slope, 2),
            'months_used': len(non_zero),
            'note': (
                f"Linear Regression fitted across {len(non_zero)} active months "
                f"(slope: {'+' if slope >= 0 else ''}{format_inr(slope)}/month)."
            )
        }
