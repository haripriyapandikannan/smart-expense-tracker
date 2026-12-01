# Smart Expense Tracker with Analytics and Budget Alerts

[![Live Demo](https://img.shields.io/badge/Live_Demo-Render-46E3B7?style=for-the-badge&logo=render&logoColor=white)](https://smart-expense-tracker-loxf.onrender.com)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0+-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)](https://getbootstrap.com/)

> **🌐 Live Application:** [https://smart-expense-tracker-loxf.onrender.com](https://smart-expense-tracker-loxf.onrender.com)  
> **Demo Login:** Email: `demo@example.com` | Password: `Password123`

A production-style full-stack personal finance web application built using Python 3, Flask, MySQL / SQLite, SQLAlchemy, Bootstrap 5, and Chart.js.

The system is tailored for college final-year project demonstrations and developer portfolios, featuring Indian Rupee (₹) currency formatting, calendar-aware periods, `Asia/Kolkata` default timezone, real-time threshold-based budget alerts, explainable linear month-end expense forecasting, savings goal tracking, and formula-injection-safe CSV exports.

---

## 1. Key Features

- **Authentication & Security:**
  - Secure session-based authentication with `Flask-Login` and `Werkzeug` password hashing (never stored in plain text).
  - CSRF protection enabled via `Flask-WTF` across form submissions and asynchronous Fetch API calls.
  - Brute-force login rate-limiting / throttling protection.
  - Strict user data isolation with parameterized queries and user ownership verification on every database operation.
- **Financial Accuracy:**
  - Accurate monetary calculations using Python's `Decimal` type and MySQL `DECIMAL(12, 2)` precision (no floating-point rounding errors).
  - Indian Numbering System formatting (Lakhs & Crores, e.g. `₹1,50,000.00`).
- **Dashboard & Real-Time Analytics:**
  - 6 Core Financial Metric Cards: Total Income, Total Expenses, Net Balance, Savings Rate (%), Total Monthly Budget, and Budget Remaining.
  - Interactive Chart.js visualizations:
    - Category Expense Distribution (Doughnut Chart)
    - Monthly Income vs. Expenses (Bar Chart)
    - 6-Month Income & Expense Historical Trend (Line Chart)
    - Budget Limit vs. Actual Spending (Bar Chart)
- **Automatic Budget Alerts:**
  - Real backend-driven alert evaluation:
    - **< 80%:** Normal status.
    - **&ge; 80% and < 100%:** Warning alert (`WARNING_80`).
    - **&ge; 100%:** Budget limit reached (`LIMIT_REACHED_100`).
    - **&ge; 120%:** Critical overspending alert (`CRITICAL_120`).
  - Alert deduplication strategy prevents spamming for the same monthly threshold event.
  - Dynamic alert reconciliation removes active unread warnings if transactions are deleted or amounts reduced below 80%.
  - Dedicated Notifications Center with unread counters and mark-as-read controls.
- **Explainable Month-End Expense Forecasting:**
  - Linear run-rate model:
    $$\text{Projected Monthly Expenses} = \left(\frac{\text{Current Month Expenses}}{\text{Elapsed Days}}\right) \times \text{Days in Month}$$
  - Clearly labeled as an explainable velocity estimate with early-month volatility disclosures.
  - Automatic comparison against the monthly budget with variance calculations.
- **Savings Goals Milestones:**
  - Target amount, current balance, progress percentage, and target date.
  - Automatic calculation of required monthly savings contribution.
  - Automatic transition to `COMPLETED` when the target is reached.
- **Reports, PDF Statements & Protected CSV Exports:**
  - Bank-style A4 PDF Monthly Financial Statement export (`ReportLab`) with AI Health Score & Z-score anomaly summary.
  - Filtered transactions export and monthly financial summaries (CSV).
  - Formula injection mitigation (RFC 4180 sanitization: prepends `'` to cells starting with `=`, `+`, `-`, or `@`).
- **AI / Machine Learning & Smart FinTech Modules (Final Year Edition):**
  - **ML Auto-Categorizer (`scikit-learn`):** TF-IDF N-gram + Multinomial Naive Bayes classifier trained on Indian merchants with personalized adaptation from user history and 5-fold cross-validation metrics.
  - **Smart UPI / Bank SMS Alert Parser:** Instant regex + NLP extraction of amount, merchant, payment method (`UPI`, `Debit Card`, `Credit Card`, `Bank Transfer`), date, and predicted category.
  - **Receipt / Bill Scanner (OCR):** Client-side `Tesseract.js` OCR + intelligent total/merchant/date extraction.
  - **Z-Score Anomaly Detection & AI Financial Health Score (0–100):** Flags statistical spending spikes, analyzes weekday vs weekend spending, evaluates 4 financial health factors, and computes multi-month Linear Regression projections.
  - **Recurring Bills, EMIs & Subscriptions Tracker:** Automated schedule reminders and 1-click transaction logging.
  - **Automated Email Alerts & Audit Log:** SMTP email dispatch for 80%/100%/120% budget thresholds with offline simulation audit trail.

---

## 2. Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | HTML5, CSS3, JavaScript (ES6+), Bootstrap 5.3, Bootstrap Icons, Chart.js 4.4 |
| **Backend** | Python 3.13, Flask 3.1, Flask-SQLAlchemy, Flask-Migrate, Flask-Login, Flask-WTF, Python Decimal |
| **Database** | MySQL 8+ / PyMySQL (with SQLite zero-configuration development/testing fallback) |
| **Testing** | pytest 9.1 |

---

## 3. Project Directory Structure

```
smart-expense-tracker/
│   .env                    # Environment variables (local credentials)
│   .env.example            # Template for environment variables
│   .gitignore              # Git ignore rules
│   config.py               # Environment configuration classes
│   pytest.ini              # Pytest test discovery rules
│   requirements.txt        # Python dependency manifest
│   run.py                  # Application entrypoint
│   schema.sql              # MySQL 8+ relational schema definition
│   seed_data.py            # Sample demo data populator
│   README.md               # Complete documentation
├── app/
│   ├── __init__.py         # Application factory & blueprint registration
│   ├── extensions.py       # SQLAlchemy, Migrate, LoginManager, CSRFProtect
│   ├── models/             # Relational database models
│   │   ├── __init__.py
│   │   ├── user.py         # User model with Werkzeug password hashing
│   │   ├── transaction.py  # Income & Expense transactions
│   │   ├── budget.py       # Category monthly budgets
│   │   ├── alert.py        # Budget alert notifications & deduplication
│   │   └── savings_goal.py # Savings goals with progress metrics
│   ├── routes/             # Blueprint route controllers
│   │   ├── __init__.py
│   │   ├── main.py         # Landing page & public routes
│   │   ├── auth.py         # Register, Login, Logout
│   │   ├── dashboard.py    # Main financial dashboard
│   │   ├── transactions.py # Transaction CRUD & filtering
│   │   ├── budgets.py      # Monthly category budgets
│   │   ├── alerts.py       # Notification center
│   │   ├── analytics.py    # Analytics & Month-end forecast
│   │   ├── goals.py        # Savings goals
│   │   ├── reports.py      # Summary tables & CSV exports
│   │   └── settings.py     # Profile & password updates
│   ├── services/           # Reusable business logic services
│   │   ├── __init__.py
│   │   ├── alert_service.py
│   │   ├── analytics_service.py
│   │   ├── budget_service.py
│   │   ├── forecast_service.py
│   │   ├── goal_service.py
│   │   ├── report_service.py
│   │   └── transaction_service.py
│   ├── utils/              # Helper utilities
│   │   ├── __init__.py
│   │   ├── currency.py     # Indian Rupee formatting (Lakhs/Crores)
│   │   ├── dates.py        # Timezone & calendar calculations
│   │   ├── security.py     # CSV sanitization & login rate-limiter
│   │   └── validators.py   # Input validators
│   ├── templates/          # Jinja2 HTML templates
│   │   ├── base.html       # Base layout with sidebar & topbar
│   │   ├── 404.html        # Custom 404 page
│   │   ├── 500.html        # Custom 500 page
│   │   ├── landing.html    # Marketing landing page
│   │   ├── auth/           # Login & Registration
│   │   ├── dashboard/      # Financial dashboard
│   │   ├── transactions/   # Transaction management
│   │   ├── budgets/        # Monthly budgets
│   │   ├── alerts/         # Notification center
│   │   ├── analytics/      # Spending analytics & forecast
│   │   ├── goals/          # Savings goals
│   │   ├── reports/        # Reports & exports
│   │   └── settings/       # Account preferences
│   └── static/             # Static assets
│       ├── css/style.css   # SaaS financial design system
│       └── js/             # Modular client-side scripts
└── tests/                  # Automated pytest suite (34 test cases)
    ├── conftest.py
    ├── test_alerts.py
    ├── test_analytics.py
    ├── test_auth.py
    ├── test_budgets.py
    ├── test_forecast.py
    ├── test_goals.py
    ├── test_reports.py
    ├── test_security.py
    └── test_transactions.py
```

---

## 4. Setup and Execution Instructions

### Prerequisites
- Python 3.10+ (Tested on Python 3.13)
- Windows PowerShell or Command Prompt
- MySQL Server 8+ (Optional; app defaults to SQLite fallback if MySQL is not active)

---

### Step 1: Open PowerShell and Navigate to Project Directory
```powershell
cd C:\Users\Admin\.gemini\antigravity\scratch\smart-expense-tracker
```

---

### Step 2: (Optional) Create and Activate Virtual Environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

---

### Step 3: Install Required Dependencies
```powershell
python -m pip install -r requirements.txt
```

---

### Step 4: Configure Database and Environment Variables

The project includes `.env.example`. Review or edit your local `.env`:
```ini
FLASK_APP=run.py
FLASK_ENV=development
FLASK_DEBUG=1
SECRET_KEY=smart_expense_tracker_secret_key_development_2026

# MySQL Configuration (Set your MySQL root credentials if running MySQL Server)
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=smart_expense_tracker

# If MySQL is not running locally, SQLite fallback runs out of the box:
DATABASE_URL=sqlite:///smart_expense_tracker.db

APP_TIMEZONE=Asia/Kolkata
DEFAULT_CURRENCY=INR
```

#### If using MySQL 8+:
Log in to MySQL command line or MySQL Workbench:
```sql
CREATE DATABASE IF NOT EXISTS smart_expense_tracker CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
Or execute the schema script directly:
```powershell
mysql -u root -p < schema.sql
```

---

### Step 5: Seed Demo Financial Data
Populate realistic Indian expense transactions, category budgets, savings goals, and threshold alerts for testing:
```powershell
python seed_data.py
```
> **Demo Account Credentials:**
> - **Email:** `demo@example.com`
> - **Password:** `Password123`

---

### Step 6: Start the Flask Development Server
```powershell
python run.py
```
Output:
```
 * Starting Smart Expense Tracker on http://127.0.0.1:5000 (Debug=True)
 * Running on http://127.0.0.1:5000
```

---

### Step 7: Open the Application in Your Browser
Navigate to:
```
http://127.0.0.1:5000
```
- Click **Sign In** and use the **Fill Demo Credentials** button to log in instantly.
- Or click **Create Free Account** to register a new user.

---

### Step 8: Run Automated Tests
Execute the comprehensive test suite (34 tests):
```powershell
python -m pytest -v
```
All tests run against an isolated in-memory SQLite database, leaving production data untouched.

---

## 5. REST API Documentation

| Method | Endpoint | Description | Auth Required |
|---|---|---|:---:|
| `POST` | `/auth/register` | Register new user account | No |
| `POST` | `/auth/login` | Authenticate user and initiate session | No |
| `GET` | `/auth/logout` | Terminate session | Yes |
| `GET` | `/dashboard/api/data` | Asynchronous JSON feed for dashboard metrics & charts | Yes |
| `GET` | `/transactions/api` | Paginated and filtered transactions list | Yes |
| `POST` | `/transactions/api` | Create new income or expense transaction | Yes |
| `GET` | `/transactions/api/<id>` | Retrieve single transaction details | Yes |
| `PUT` | `/transactions/api/<id>` | Update transaction & re-evaluate alerts | Yes |
| `DELETE` | `/transactions/api/<id>` | Delete transaction & reconcile alerts | Yes |
| `GET` | `/budgets/api` | Fetch category budgets and spending progress for period | Yes |
| `POST` | `/budgets/api` | Create category monthly budget | Yes |
| `PUT` | `/budgets/api/<id>` | Update budget limit | Yes |
| `DELETE` | `/budgets/api/<id>` | Delete budget | Yes |
| `GET` | `/alerts/api` | List alerts (supports `status=unread` filter) | Yes |
| `POST` | `/alerts/api/<id>/read` | Mark alert as read | Yes |
| `POST` | `/alerts/api/mark-all-read` | Mark all unread alerts as read | Yes |
| `GET` | `/analytics/api/data` | JSON feed for analytics distributions & forecast | Yes |
| `GET` | `/goals/api` | List user savings goals | Yes |
| `POST` | `/goals/api` | Create new savings goal | Yes |
| `PUT` | `/goals/api/<id>` | Update savings goal / current amount | Yes |
| `DELETE` | `/goals/api/<id>` | Delete savings goal | Yes |
| `GET` | `/reports/export/transactions.csv` | Download formula-injection-safe CSV of transactions | Yes |
| `GET` | `/reports/export/summary.csv` | Download monthly financial summary CSV | Yes |

---

## 6. Verification and Acceptance Criteria Status

- [x] **Registration, Login, and Session Management:** Passwords securely hashed with Werkzeug; brute force throttling; session-cookie security.
- [x] **Database Persistence:** Relational schema with Foreign Keys, `ON DELETE CASCADE`, unique constraints, and Decimal precision.
- [x] **Transaction CRUD:** Positive amount validation, type, category, date, and payment method validation.
- [x] **Dashboard:** 6 real metric cards calculated from live database data; doughnut, bar, and trend charts.
- [x] **Category Budgets:** Monthly limits, actual expense tracking, progress bars, and duplicate prevention.
- [x] **Budget Alerts:** Triggers at 80%, 100%, and 120% thresholds with deduplication and deletion reconciliation.
- [x] **Month-End Forecast:** Explainable linear run-rate formula with daily velocity, budget variance, and early-month disclaimer.
- [x] **Savings Goals:** Progress percentage, remaining target, and required monthly contributions.
- [x] **Protected Reports & CSV Export:** Formula injection prevention and strict user data isolation.
- [x] **Automated Tests:** 34 passing pytest tests covering security, edge cases, leap years, and isolation.
