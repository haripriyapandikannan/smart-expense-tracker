-- Smart Expense Tracker with Analytics and Budget Alerts
-- Complete MySQL 8+ Relational Database Schema

CREATE DATABASE IF NOT EXISTS `smart_expense_tracker` 
  CHARACTER SET utf8mb4 
  COLLATE utf8mb4_unicode_ci;

USE `smart_expense_tracker`;

-- Table: users
CREATE TABLE IF NOT EXISTS `users` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `name` VARCHAR(100) NOT NULL,
  `email` VARCHAR(120) NOT NULL UNIQUE,
  `password_hash` VARCHAR(255) NOT NULL,
  `currency` VARCHAR(10) NOT NULL DEFAULT 'INR',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX `idx_users_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: transactions
CREATE TABLE IF NOT EXISTS `transactions` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `transaction_type` VARCHAR(10) NOT NULL,
  `amount` DECIMAL(12, 2) NOT NULL,
  `category` VARCHAR(50) NOT NULL,
  `transaction_date` DATE NOT NULL,
  `payment_method` VARCHAR(30) NOT NULL,
  `description` VARCHAR(255) NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT `fk_transactions_user` FOREIGN KEY (`user_id`) 
    REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `chk_positive_amount` CHECK (`amount` > 0),
  CONSTRAINT `chk_transaction_type` CHECK (`transaction_type` IN ('INCOME', 'EXPENSE')),
  INDEX `idx_trans_user_date` (`user_id`, `transaction_date`),
  INDEX `idx_trans_category` (`category`),
  INDEX `idx_trans_type` (`transaction_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: budgets
CREATE TABLE IF NOT EXISTS `budgets` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `category` VARCHAR(50) NOT NULL,
  `amount_limit` DECIMAL(12, 2) NOT NULL,
  `budget_month` INT NOT NULL,
  `budget_year` INT NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT `fk_budgets_user` FOREIGN KEY (`user_id`) 
    REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `uq_user_cat_month_year` UNIQUE (`user_id`, `category`, `budget_month`, `budget_year`),
  CONSTRAINT `chk_positive_budget_limit` CHECK (`amount_limit` > 0),
  CONSTRAINT `chk_valid_budget_month` CHECK (`budget_month` BETWEEN 1 AND 12),
  INDEX `idx_budgets_user_period` (`user_id`, `budget_year`, `budget_month`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: alerts
CREATE TABLE IF NOT EXISTS `alerts` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `budget_id` INT NULL,
  `category` VARCHAR(50) NOT NULL,
  `budget_month` INT NOT NULL,
  `budget_year` INT NOT NULL,
  `alert_type` VARCHAR(30) NOT NULL,
  `message` TEXT NOT NULL,
  `threshold_percentage` DECIMAL(5, 2) NOT NULL,
  `status` VARCHAR(10) NOT NULL DEFAULT 'unread',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `read_at` DATETIME NULL,
  CONSTRAINT `fk_alerts_user` FOREIGN KEY (`user_id`) 
    REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_alerts_budget` FOREIGN KEY (`budget_id`) 
    REFERENCES `budgets` (`id`) ON DELETE CASCADE,
  CONSTRAINT `uq_user_cat_month_year_alert` UNIQUE (`user_id`, `category`, `budget_month`, `budget_year`, `alert_type`),
  INDEX `idx_alerts_user_status` (`user_id`, `status`),
  INDEX `idx_alerts_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: savings_goals
CREATE TABLE IF NOT EXISTS `savings_goals` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `goal_name` VARCHAR(100) NOT NULL,
  `target_amount` DECIMAL(12, 2) NOT NULL,
  `current_amount` DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
  `target_date` DATE NOT NULL,
  `description` TEXT NULL,
  `status` VARCHAR(20) NOT NULL DEFAULT 'IN_PROGRESS',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT `fk_savings_goals_user` FOREIGN KEY (`user_id`) 
    REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `chk_positive_target_amount` CHECK (`target_amount` > 0),
  CONSTRAINT `chk_non_negative_current_amount` CHECK (`current_amount` >= 0),
  INDEX `idx_goals_user_status` (`user_id`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: recurring_transactions
CREATE TABLE IF NOT EXISTS `recurring_transactions` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `title` VARCHAR(100) NOT NULL,
  `transaction_type` VARCHAR(10) NOT NULL DEFAULT 'EXPENSE',
  `amount` DECIMAL(12, 2) NOT NULL,
  `category` VARCHAR(50) NOT NULL,
  `payment_method` VARCHAR(30) NOT NULL DEFAULT 'Bank Transfer',
  `frequency` VARCHAR(15) NOT NULL DEFAULT 'MONTHLY',
  `next_due_date` DATE NOT NULL,
  `is_active` BOOLEAN NOT NULL DEFAULT TRUE,
  `auto_remind` BOOLEAN NOT NULL DEFAULT TRUE,
  `last_logged_date` DATE NULL,
  `notes` VARCHAR(255) NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT `fk_recurring_user` FOREIGN KEY (`user_id`)
    REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `chk_rec_positive_amount` CHECK (`amount` > 0),
  INDEX `idx_rec_user_due` (`user_id`, `next_due_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: user_preferences
CREATE TABLE IF NOT EXISTS `user_preferences` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL UNIQUE,
  `email_alerts_enabled` BOOLEAN NOT NULL DEFAULT TRUE,
  `anomaly_alerts_enabled` BOOLEAN NOT NULL DEFAULT TRUE,
  `recurring_reminders_enabled` BOOLEAN NOT NULL DEFAULT TRUE,
  `notification_email` VARCHAR(120) NULL,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT `fk_pref_user` FOREIGN KEY (`user_id`)
    REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: email_notification_logs
CREATE TABLE IF NOT EXISTS `email_notification_logs` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `recipient_email` VARCHAR(120) NOT NULL,
  `subject` VARCHAR(200) NOT NULL,
  `body_preview` TEXT NOT NULL,
  `event_type` VARCHAR(40) NOT NULL,
  `delivery_status` VARCHAR(20) NOT NULL DEFAULT 'SIMULATED',
  `error_message` VARCHAR(255) NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT `fk_email_log_user` FOREIGN KEY (`user_id`)
    REFERENCES `users` (`id`) ON DELETE CASCADE,
  INDEX `idx_email_user_created` (`user_id`, `created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
