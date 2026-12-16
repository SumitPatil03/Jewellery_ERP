CREATE DATABASE jewellery_erp;

USE jewellery_erp;

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) UNIQUE,
    password VARCHAR(255),
    role VARCHAR(20)
);

CREATE TABLE customers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    phone VARCHAR(20),
    address VARCHAR(255)
);

CREATE TABLE items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    item_code VARCHAR(50) UNIQUE,
    item_name VARCHAR(100),
    metal VARCHAR(30),
    purity VARCHAR(20),
    net_weight DECIMAL(10,3),
    stock_qty INT DEFAULT 0
);

CREATE TABLE sales (
    id INT AUTO_INCREMENT PRIMARY KEY,
    invoice_no VARCHAR(50) UNIQUE,
    customer_name VARCHAR(100),
    item_name VARCHAR(100),
    quantity INT,
    total_amount DECIMAL(12,2),
    sale_date DATE
);