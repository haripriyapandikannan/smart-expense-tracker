from app import create_app
from app.extensions import db
from app.utils.seeder import seed_demo_user_data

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
        user = seed_demo_user_data()
        safe_print("\n[SUCCESS] Seed data completed successfully!")
        safe_print(f"Login with Email: {user.email} | Password: Password123\n")


if __name__ == '__main__':
    seed_demo_data()
