-- =============================================================================
-- Form Builder - MySQL Initialization Script
-- Created: 2025-12-07
-- Description: Initial database setup for Docker deployment
-- =============================================================================

-- Set character set
SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;

-- Create database if not exists (usually created by Docker env vars)
CREATE DATABASE IF NOT EXISTS formbuilder
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

-- Grant permissions
GRANT ALL PRIVILEGES ON formbuilder.* TO 'formbuilder'@'%';
FLUSH PRIVILEGES;

-- Use the database
USE formbuilder;

-- Note: Django migrations will create all tables.
-- This script is for any additional database-level configuration.
