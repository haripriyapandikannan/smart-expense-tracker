# SmartSpend AI — Flutter Mobile App

Cross-platform Android/iOS client for **Smart Expense Tracker with Analytics and Budget Alerts** connecting to the live Flask REST API (`/api/v1`).

## Features
- **Token-Based Auth:** Sign in / Register synced with the Web Dashboard (`demo@example.com` / `Password123`).
- **Live Cloud Sync:** Expenses, Income, Budgets, Alerts, and Recurring Bills sync in real time with `https://smart-expense-tracker-loxf.onrender.com/api/v1`.
- **AI Auto-Categorizer & Smart UPI SMS Parser:** Instant category prediction and Bank/GPay/PhonePe SMS extraction.
- **AI Financial Health Score & Z-Score Anomalies:** Full 4-dimension breakdown, ML forecast, and recurring EMI reminders.

## Building the APK
- **Cloud Build (GitHub Actions):** Push changes or trigger **Actions -> Build SmartSpend Android APK** on GitHub to download `SmartSpend-Android-APK`.
- **Local Build:**
  ```bash
  flutter create --platforms=android .
  flutter pub get
  flutter build apk --release
  ```
