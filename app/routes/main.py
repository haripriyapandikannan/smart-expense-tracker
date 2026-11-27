from flask import Blueprint, render_template, redirect, url_for
from flask_login import current_user

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Landing page or redirect authenticated users to dashboard."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    return render_template('landing.html')


@main_bp.route('/about')
def about():
    """Application about / architectural information."""
    return render_template('landing.html', anchor='features')
