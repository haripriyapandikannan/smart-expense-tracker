import sys
from datetime import date, timedelta
from decimal import Decimal
from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.transaction import Transaction
from app.models.budget import Budget
from app.models.savings_goal import SavingsGoal
from app.services.alert_service import AlertService
from app.utils.dates import get_kolkata_today

app = create_app('development')


def safe_print(msg: str):
    """Print safely across Windows cp1252 or utf-8 shells."""
    try:
        print(msg)
    except UnicodeEncodeError:
        print(msg.encode('ascii', errors='replace').decode('ascii'))


def seed_demo_data():
    with app.app_context():
        safe_print("[*] Seeding Demo Financial Data for Smart Expense Tracker...")
        db.create_all()

        # Check or create demo user
        demo_email = "demo@example.com"
        user = User.query.filter_by(email=demo_email).first()
        if not user:
            user = User(
                name="Aarav Sharma",
                email=demo_email,
                currency="INR"
            )
            user.set_password("Password123")
            db.session.add(user)
            db.session.commit()
            safe_print(f"[+] Created demo user: {demo_email} (Password: Password123)")
        else:
            safe_print(f"[*] Demo user already exists: {demo_email}")

        today = get_kolkata_today()
        current_m = today.month
        current_y = today.year

        # Seed Budgets for current month
        budgets_data = [
            ("Food", Decimal("15000.00")),
            ("Shopping", Decimal("8000.00")),
            ("Transportation", Decimal("5000.00")),
            ("Bills and Utilities", Decimal("6000.00")),
            ("Entertainment", Decimal("4000.00")),
            ("Healthcare", Decimal("3000.00")),
        ]

        for cat, limit in budgets_data:
            existing_b = Budget.query.filter_by(
                user_id=user.id,
                category=cat,
                budget_month=current_m,
                budget_year=current_y
            ).first()
            if not existing_b:
                b = Budget(
                    user_id=user.id,
                    category=cat,
                    amount_limit=limit,
                    budget_month=current_m,
                    budget_year=current_y
                )
                db.session.add(b)
        db.session.commit()
        safe_print("[+] Monthly budgets configured.")

        # Seed Transactions over last 2 months if fewer than 5 exist
        if user.transactions.count() < 5:
            transactions_data = [
                # Current Month Incomes
                (Transaction.TYPE_INCOME, Decimal("75000.00"), "Salary", today.replace(day=1), "Bank Transfer", "Monthly Tech Corp Salary"),
                (Transaction.TYPE_INCOME, Decimal("15000.00"), "Freelance", today.replace(day=min(10, today.day)), "UPI", "Frontend Consulting project"),

                # Current Month Expenses
                (Transaction.TYPE_EXPENSE, Decimal("3200.00"), "Food", today.replace(day=min(2, today.day)), "Credit Card", "Weekly Groceries at Nature's Basket"),
                (Transaction.TYPE_EXPENSE, Decimal("1450.00"), "Food", today.replace(day=min(5, today.day)), "UPI", "Dinner with colleagues at Barbeque Nation"),
                (Transaction.TYPE_EXPENSE, Decimal("7800.00"), "Food", today.replace(day=min(8, today.day)), "Debit Card", "Family celebration dinner & catering"),
                # Total Food = 12450 out of 15000 (83% -> Warning Alert!)
                
                (Transaction.TYPE_EXPENSE, Decimal("3500.00"), "Transportation", today.replace(day=min(3, today.day)), "UPI", "Monthly Metro & Fastag recharge"),
                (Transaction.TYPE_EXPENSE, Decimal("1600.00"), "Transportation", today.replace(day=min(7, today.day)), "UPI", "Uber rides to tech meetup"),
                # Total Transportation = 5100 out of 5000 (102% -> Limit Reached Alert!)

                (Transaction.TYPE_EXPENSE, Decimal("4200.00"), "Bills and Utilities", today.replace(day=min(4, today.day)), "Bank Transfer", "Electricity and Broadband bill"),
                (Transaction.TYPE_EXPENSE, Decimal("2100.00"), "Entertainment", today.replace(day=min(6, today.day)), "Credit Card", "Movie tickets and streaming subscription"),
                (Transaction.TYPE_EXPENSE, Decimal("4500.00"), "Shopping", today.replace(day=min(9, today.day)), "Credit Card", "Clothing & running shoes"),

                # Previous Month Incomes & Expenses
                (Transaction.TYPE_INCOME, Decimal("75000.00"), "Salary", today.replace(day=1) - timedelta(days=32), "Bank Transfer", "Previous month salary"),
                (Transaction.TYPE_EXPENSE, Decimal("11000.00"), "Food", today.replace(day=1) - timedelta(days=20), "Credit Card", "Previous month groceries"),
                (Transaction.TYPE_EXPENSE, Decimal("4500.00"), "Transportation", today.replace(day=1) - timedelta(days=18), "UPI", "Fuel & cab expenses"),
                (Transaction.TYPE_EXPENSE, Decimal("5800.00"), "Bills and Utilities", today.replace(day=1) - timedelta(days=25), "Bank Transfer", "Utility bills"),
                (Transaction.TYPE_EXPENSE, Decimal("3500.00"), "Shopping", today.replace(day=1) - timedelta(days=15), "Debit Card", "Books & electronics accessories"),
            ]

            for t_type, amount, cat, t_date, method, desc in transactions_data:
                t = Transaction(
                    user_id=user.id,
                    transaction_type=t_type,
                    amount=amount,
                    category=cat,
                    transaction_date=t_date,
                    payment_method=method,
                    description=desc
                )
                db.session.add(t)
            db.session.commit()
            safe_print("[+] Transactions populated.")

            # Trigger alert evaluation for seeded data
            for cat, _ in budgets_data:
                AlertService.evaluate_and_sync_budget_alerts(user.id, cat, current_m, current_y)
            safe_print("[+] Alert thresholds evaluated and synchronized.")

        # Seed Savings Goals
        if user.savings_goals.count() == 0:
            goals = [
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
            ]
            for g in goals:
                db.session.add(g)
            db.session.commit()
            safe_print("[+] Savings goals created.")

        safe_print("\n[SUCCESS] Seed data completed successfully!")
        safe_print(f"Login with Email: {demo_email} | Password: Password123\n")


if __name__ == '__main__':
    seed_demo_data()
