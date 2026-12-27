-- Only for a locally installed MySQL (not Docker). Run once as root:
--   mysql -u root -p < database/create_user.sql
-- Change the password here and in .env.
CREATE DATABASE IF NOT EXISTS shopmate CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER IF NOT EXISTS 'shopmate'@'localhost' IDENTIFIED BY 'change_me';
CREATE USER IF NOT EXISTS 'shopmate'@'127.0.0.1' IDENTIFIED BY 'change_me';
GRANT ALL PRIVILEGES ON shopmate.* TO 'shopmate'@'localhost';
GRANT ALL PRIVILEGES ON shopmate.* TO 'shopmate'@'127.0.0.1';
