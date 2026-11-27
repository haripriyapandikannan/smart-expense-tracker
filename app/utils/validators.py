import re
from decimal import Decimal, InvalidOperation
from app.models.transaction import Transaction

EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$')


def validate_email_format(email: str) -> str:
    """Validate and clean email address."""
    if not email or not isinstance(email, str):
        raise ValueError("Email address is required.")
    cleaned = email.strip().lower()
    if not EMAIL_REGEX.match(cleaned):
        raise ValueError("Invalid email format.")
    return cleaned


def validate_amount(amount_val, field_name="Amount", min_val=Decimal('0.01')) -> Decimal:
    """Validate and return positive Decimal amount."""
    if amount_val is None or str(amount_val).strip() == "":
        raise ValueError(f"{field_name} is required.")
    try:
        dec = Decimal(str(amount_val)).quantize(Decimal('0.01'))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{field_name} must be a valid number.")
    
    if dec < min_val:
        raise ValueError(f"{field_name} must be at least ₹{min_val}.")
    return dec


def validate_category(category: str, is_income: bool = False) -> str:
    """Validate category against allowed list."""
    if not category:
        raise ValueError("Category is required.")
    category = category.strip()
    valid_categories = Transaction.INCOME_CATEGORIES if is_income else Transaction.EXPENSE_CATEGORIES
    if category not in valid_categories:
        raise ValueError(f"Invalid category '{category}'. Allowed: {', '.join(valid_categories)}")
    return category


def validate_payment_method(payment_method: str) -> str:
    """Validate payment method against allowed list."""
    if not payment_method:
        raise ValueError("Payment method is required.")
    payment_method = payment_method.strip()
    if payment_method not in Transaction.PAYMENT_METHODS:
        raise ValueError(f"Invalid payment method '{payment_method}'. Allowed: {', '.join(Transaction.PAYMENT_METHODS)}")
    return payment_method


def validate_month_year(month, year):
    """Validate calendar month (1-12) and year."""
    try:
        m = int(month)
        y = int(year)
    except (ValueError, TypeError):
        raise ValueError("Month and year must be valid integers.")
    if not (1 <= m <= 12):
        raise ValueError("Month must be between 1 and 12.")
    if not (2000 <= y <= 2100):
        raise ValueError("Year must be between 2000 and 2100.")
    return m, y
