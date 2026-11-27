from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db
from app.models.user import User
from app.utils.validators import validate_email_format
from app.utils.security import is_login_throttled, record_failed_login, clear_failed_login

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration with rigorous validation and duplicate check."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    if request.method == 'POST':
        # Support both JSON request and Form POST
        data = request.get_json(silent=True) or request.form

        name = (data.get('name') or '').strip()
        email_raw = data.get('email')
        password = data.get('password') or ''
        confirm_password = data.get('confirm_password') or ''

        errors = []

        if not name or len(name) < 2:
            errors.append("Please enter your full name (at least 2 characters).")

        try:
            email = validate_email_format(email_raw)
        except ValueError as e:
            errors.append(str(e))
            email = None

        if len(password) < 6:
            errors.append("Password must be at least 6 characters long.")

        if password != confirm_password:
            errors.append("Passwords do not match.")

        if email:
            existing = User.query.filter_by(email=email).first()
            if existing:
                errors.append("An account with this email address already exists. Please log in.")

        if errors:
            if request.is_json:
                return jsonify({'success': False, 'errors': errors}), 400
            for err in errors:
                flash(err, 'danger')
            return render_template('auth/register.html', name=name, email=email_raw), 400

        # Create user
        user = User(
            name=name,
            email=email,
            currency='INR'
        )
        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        # Log user in directly upon successful registration
        login_user(user)

        if request.is_json:
            return jsonify({'success': True, 'message': 'Registration successful.', 'redirect': url_for('dashboard.index')}), 201

        flash("Account created successfully! Welcome to Smart Expense Tracker.", "success")
        return redirect(url_for('dashboard.index'))

    return render_template('auth/register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login with secure verification, throttling, and generic errors."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    if request.method == 'POST':
        data = request.get_json(silent=True) or request.form

        email_raw = (data.get('email') or '').strip()
        password = data.get('password') or ''
        remember = bool(data.get('remember'))

        # Check login throttling
        if is_login_throttled(email_raw):
            msg = "Too many failed login attempts. Please wait 5 minutes before trying again."
            if request.is_json:
                return jsonify({'success': False, 'error': msg}), 429
            flash(msg, 'danger')
            return render_template('auth/login.html', email=email_raw), 429

        user = User.query.filter_by(email=email_raw.lower()).first()

        # Generic authentication failure message prevents email enumeration
        generic_error = "Invalid email or password. Please verify your credentials."

        if not user or not user.check_password(password):
            record_failed_login(email_raw)
            if request.is_json:
                return jsonify({'success': False, 'error': generic_error}), 401
            flash(generic_error, 'danger')
            return render_template('auth/login.html', email=email_raw), 401

        # Successful login
        clear_failed_login(email_raw)
        login_user(user, remember=remember)

        next_page = request.args.get('next')
        if not next_page or not next_page.startswith('/'):
            next_page = url_for('dashboard.index')

        if request.is_json:
            return jsonify({'success': True, 'message': 'Login successful.', 'redirect': next_page})

        flash(f"Welcome back, {user.name}!", 'success')
        return redirect(next_page)

    return render_template('auth/login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """Log out current user securely."""
    logout_user()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for('auth.login'))
