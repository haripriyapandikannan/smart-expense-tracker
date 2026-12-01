from datetime import timedelta
from decimal import Decimal
from dateutil.relativedelta import relativedelta

from app.extensions import db
from app.models.user import User
from app.models.transaction import Transaction
from app.models.budget import Budget
from app.models.savings_goal import SavingsGoal
from app.models.recurring_expense import RecurringTransaction
from app.services.alert_service import AlertService
from app.utils.dates import get_kolkata_today


def seed_demo_user_data() -> User:
    """
    Idempotently populate a full demonstration dataset for Haripriya's
    SmartSpend Final Year Project showcase (budgets, multi-month transactions,
    statistical anomalies, goals, alerts, and recurring bills).
    """
    demo_email = "demo@example.com"
    user = User.query.filter_by(email=demo_email).first()
    if not user:
        user = User(
            name="Haripriya S",
            email=demo_email,
            currency="INR"
        )
        user.set_password("Password123")
        db.session.add(user)
        db.session.commit()

    today = get_kolkata_today()
    current_m = today.month
    current_y = today.year

    budgets_data = [
        ("Food", Decimal("15000.00")),
        ("Shopping", Decimal("8000.00")),
        ("Transportation", Decimal("5000.00")),
        ("Bills and Utilities", Decimal("6000.00")),
        ("Entertainment", Decimal("4000.00")),
        ("Healthcare", Decimal("3000.00")),
        ("Housing", Decimal("12000.00")),
    ]

    for cat, limit in budgets_data:
        existing_b = Budget.query.filter_by(
            user_id=user.id,
            category=cat,
            budget_month=current_m,
            budget_year=current_y
        ).first()
        if not existing_b:
            db.session.add(Budget(
                user_id=user.id,
                category=cat,
                amount_limit=limit,
                budget_month=current_m,
                budget_year=current_y
            ))
    db.session.commit()

    if user.transactions.count() < 5:
        m0 = today.replace(day=1)
        m1 = m0 - relativedelta(months=1)
        m2 = m0 - relativedelta(months=2)

        transactions_data = [
            # Current Month Income
            (Transaction.TYPE_INCOME, Decimal("75000.00"), "Salary", today.replace(day=1), "Bank Transfer", "Monthly Software Engineer Salary"),
            (Transaction.TYPE_INCOME, Decimal("15000.00"), "Freelance", today.replace(day=min(10, today.day)), "UPI", "Full-Stack Web Consulting Project"),

            # Current Month Expenses (designed to show 83% Food warning, 102% Transport alert, and Shopping anomaly spike)
            (Transaction.TYPE_EXPENSE, Decimal("12000.00"), "Housing", today.replace(day=1), "Bank Transfer", "Monthly Apartment Rent"),
            (Transaction.TYPE_EXPENSE, Decimal("3200.00"), "Food", today.replace(day=min(2, today.day)), "Credit Card", "BigBasket Weekly Groceries & Fruits"),
            (Transaction.TYPE_EXPENSE, Decimal("1450.00"), "Food", today.replace(day=min(5, today.day)), "UPI", "Swiggy Dinner with Friends"),
            (Transaction.TYPE_EXPENSE, Decimal("7800.00"), "Food", today.replace(day=min(8, today.day)), "Debit Card", "Family Celebration Dinner & Catering"),

            (Transaction.TYPE_EXPENSE, Decimal("3500.00"), "Transportation", today.replace(day=min(3, today.day)), "UPI", "Chennai Metro & Fastag Recharge"),
            (Transaction.TYPE_EXPENSE, Decimal("1600.00"), "Transportation", today.replace(day=min(7, today.day)), "UPI", "Uber Airport & Tech Meetup Cabs"),

            (Transaction.TYPE_EXPENSE, Decimal("4200.00"), "Bills and Utilities", today.replace(day=min(4, today.day)), "Bank Transfer", "TNEB Electricity & Airtel Broadband"),
            (Transaction.TYPE_EXPENSE, Decimal("2100.00"), "Entertainment", today.replace(day=min(6, today.day)), "Credit Card", "PVR Movie Tickets & Netflix Plan"),
            (Transaction.TYPE_EXPENSE, Decimal("6800.00"), "Shopping", today.replace(day=min(9, today.day)), "Credit Card", "Amazon Electronics & Running Shoes"),

            # 1 Month Ago
            (Transaction.TYPE_INCOME, Decimal("75000.00"), "Salary", m1.replace(day=1), "Bank Transfer", "Previous Month Salary"),
            (Transaction.TYPE_EXPENSE, Decimal("12000.00"), "Housing", m1.replace(day=1), "Bank Transfer", "Apartment Rent"),
            (Transaction.TYPE_EXPENSE, Decimal("2400.00"), "Food", m1.replace(day=6), "UPI", "Supermarket Groceries"),
            (Transaction.TYPE_EXPENSE, Decimal("1800.00"), "Food", m1.replace(day=15), "UPI", "Zomato Lunch Orders"),
            (Transaction.TYPE_EXPENSE, Decimal("2100.00"), "Transportation", m1.replace(day=12), "UPI", "Petrol & Metro Pass"),
            (Transaction.TYPE_EXPENSE, Decimal("3800.00"), "Bills and Utilities", m1.replace(day=8), "Bank Transfer", "Electricity & Wi-Fi Bill"),
            (Transaction.TYPE_EXPENSE, Decimal("1400.00"), "Shopping", m1.replace(day=18), "Debit Card", "Books & Accessories"),

            # 2 Months Ago
            (Transaction.TYPE_INCOME, Decimal("72000.00"), "Salary", m2.replace(day=1), "Bank Transfer", "Salary Credit"),
            (Transaction.TYPE_EXPENSE, Decimal("12000.00"), "Housing", m2.replace(day=1), "Bank Transfer", "Apartment Rent"),
            (Transaction.TYPE_EXPENSE, Decimal("2100.00"), "Food", m2.replace(day=7), "UPI", "DMart Monthly Ration"),
            (Transaction.TYPE_EXPENSE, Decimal("1500.00"), "Food", m2.replace(day=20), "UPI", "Hotel Saravana Bhavan Dinner"),
            (Transaction.TYPE_EXPENSE, Decimal("1900.00"), "Transportation", m2.replace(day=10), "UPI", "Fuel & Auto Commute"),
            (Transaction.TYPE_EXPENSE, Decimal("3600.00"), "Bills and Utilities", m2.replace(day=9), "Bank Transfer", "EB & Mobile Recharge"),
            (Transaction.TYPE_EXPENSE, Decimal("1250.00"), "Shopping", m2.replace(day=14), "UPI", "Myntra Apparel"),
        ]

        for t_type, amount, cat, t_date, method, desc in transactions_data:
            db.session.add(Transaction(
                user_id=user.id,
                transaction_type=t_type,
                amount=amount,
                category=cat,
                transaction_date=t_date,
                payment_method=method,
                description=desc
            ))
        db.session.commit()

        for cat, _ in budgets_data:
            AlertService.evaluate_and_sync_budget_alerts(user.id, cat, current_m, current_y)

    if user.savings_goals.count() == 0:
        db.session.add_all([
            SavingsGoal(
                user_id=user.id,
                goal_name="Emergency Contingency Fund",
                target_amount=Decimal("150000.00"),
                current_amount=Decimal("65000.00"),
                target_date=today + timedelta(days=180),
                description="6 months of living expenses safely deposited",
                status=SavingsGoal.STATUS_IN_PROGRESS
            ),
            SavingsGoal(
                user_id=user.id,
                goal_name="New Laptop & Workstation",
                target_amount=Decimal("80000.00"),
                current_amount=Decimal("40000.00"),
                target_date=today + timedelta(days=90),
                description="High-performance machine for software development",
                status=SavingsGoal.STATUS_IN_PROGRESS
            ),
            SavingsGoal(
                user_id=user.id,
                goal_name="Annual Medical & Health Insurance",
                target_amount=Decimal("25000.00"),
                current_amount=Decimal("25000.00"),
                target_date=today - timedelta(days=15),
                description="Comprehensive medical cover premium",
                status=SavingsGoal.STATUS_COMPLETED
            )
        ])
        db.session.commit()

    if user.recurring_transactions.count() == 0:
        db.session.add_all([
            RecurringTransaction(
                user_id=user.id,
                title="Apartment / Hostel Rent",
                transaction_type=Transaction.TYPE_EXPENSE,
                amount=Decimal("12000.00"),
                category="Housing",
                payment_method="Bank Transfer",
                frequency=RecurringTransaction.FREQ_MONTHLY,
                next_due_date=today + timedelta(days=3),
                notes="Monthly fixed accommodation rent"
            ),
            RecurringTransaction(
                user_id=user.id,
                title="Airtel Xstream Fiber Wi-Fi",
                transaction_type=Transaction.TYPE_EXPENSE,
                amount=Decimal("999.00"),
                category="Bills and Utilities",
                payment_method="UPI",
                frequency=RecurringTransaction.FREQ_MONTHLY,
                next_due_date=today + timedelta(days=5),
                notes="100 Mbps broadband plan"
            ),
            RecurringTransaction(
                user_id=user.id,
                title="Netflix & Spotify Duo",
                transaction_type=Transaction.TYPE_EXPENSE,
                amount=Decimal("649.00"),
                category="Entertainment",
                payment_method="Credit Card",
                frequency=RecurringTransaction.FREQ_MONTHLY,
                next_due_date=today + timedelta(days=12),
                notes="Streaming subscriptions"
            ),
        ])
        db.session.commit()

    return user
