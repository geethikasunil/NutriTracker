-- Optional reference schema for a MySQL database.
-- The app creates its tables automatically using SQLAlchemy.
CREATE DATABASE IF NOT EXISTS nutritracker CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE nutritracker;
-- Recommended: let SQLAlchemy create tables after configuring DATABASE_URL.
