from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.models.user import User
from app.utils.validators import validate_email_format

settings_bp = Blueprint('settings', __name__)


@settings_bp.route('/', methods=['GET', 'POST'])
@login_required
def index():
    """User profile and account settings page."""
    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'update_profile':
            name = (request.form.get('name') or '').strip()
            email_raw = request.form.get('email')

            if not name or len(name) < 2:
                flash("Name must be at least 2 characters long.", "danger")
                return redirect(url_for('settings.index'))

            try:
                email = validate_email_format(email_raw)
            except ValueError as e:
                flash(str(e), "danger")
                return redirect(url_for('settings.index'))

            # Check if email is already taken by another user
            if email != current_user.email:
                existing = User.query.filter_by(email=email).first()
                if existing:
                    flash("This email address is already in use by another account.", "danger")
                    return redirect(url_for('settings.index'))
                current_user.email = email

            current_user.name = name
            db.session.commit()
            flash("Profile updated successfully.", "success")
            return redirect(url_for('settings.index'))

        elif action == 'change_password':
            current_pw = request.form.get('current_password') or ''
            new_pw = request.form.get('new_password') or ''
            confirm_pw = request.form.get('confirm_password') or ''

            if not current_user.check_password(current_pw):
                flash("Current password is incorrect.", "danger")
                return redirect(url_for('settings.index'))

            if len(new_pw) < 6:
                flash("New password must be at least 6 characters long.", "danger")
                return redirect(url_for('settings.index'))

            if new_pw != confirm_pw:
                flash("New passwords do not match.", "danger")
                return redirect(url_for('settings.index'))

            current_user.set_password(new_pw)
            db.session.commit()
            flash("Password updated successfully.", "success")
            return redirect(url_for('settings.index'))

    return render_template('settings/index.html')
