import time
from flask import session


def sanitize_csv_cell(value) -> str:
    """
    Prevent CSV Injection / Formula Injection vulnerability.
    If cell begins with =, +, -, @, tab, or carriage return,
    prefix with single quote so spreadsheet software does not execute formulas.
    """
    if value is None:
        return ""
    val_str = str(value)
    if val_str and val_str[0] in ('=', '+', '-', '@', '\t', '\r'):
        return f"'{val_str}"
    return val_str


# Maximum failed attempts allowed before temporary lock
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_DURATION_SECONDS = 300  # 5 minutes


def is_login_throttled(email: str) -> bool:
    """Check if the current session or email is locked out due to repeated failed logins."""
    key = f"login_attempts_{email.lower().strip()}"
    attempt_info = session.get(key)
    if not attempt_info:
        return False
    
    count = attempt_info.get('count', 0)
    last_time = attempt_info.get('last_time', 0)

    if count >= MAX_LOGIN_ATTEMPTS:
        elapsed = time.time() - last_time
        if elapsed < LOCKOUT_DURATION_SECONDS:
            return True
        else:
            # Lockout expired, reset counter
            session.pop(key, None)
            return False
    return False


def record_failed_login(email: str) -> None:
    """Record a failed login attempt for the email."""
    key = f"login_attempts_{email.lower().strip()}"
    attempt_info = session.get(key, {'count': 0, 'last_time': time.time()})
    attempt_info['count'] += 1
    attempt_info['last_time'] = time.time()
    session[key] = attempt_info
    session.modified = True


def clear_failed_login(email: str) -> None:
    """Reset failed login attempts upon successful login."""
    key = f"login_attempts_{email.lower().strip()}"
    session.pop(key, None)
    session.modified = True
