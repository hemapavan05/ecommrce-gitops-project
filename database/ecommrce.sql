CREATE DATABASE IF NOT EXISTS ecommerce_db;
USE ecommerce_db;

-- Products Table
CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL,
    stock INT NOT NULL,
    image_url VARCHAR(500)
);

-- Orders Table
CREATE TABLE IF NOT EXISTS orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_name VARCHAR(150) NOT NULL,
    customer_email VARCHAR(150) NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Order Items Table
CREATE TABLE IF NOT EXISTS order_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id)
);

-- Seed Sample Products
INSERT INTO products (name, description, price, stock, image_url) VALUES
('Wireless Noise-Canceling Headphones', 'Over-ear Bluetooth headphones with 30-hour battery life.', 149.99, 15, 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&q=80'),
('Mechanical Gaming Keyboard', 'RGB backlit tactile mechanical switches with aluminum frame.', 89.50, 25, 'https://images.unsplash.com/photo-1511467687858-23d96c32e4ae?w=400&q=80'),
('Minimalist Smart Watch', 'Fitness tracker with heart rate monitor and OLED display.', 199.00, 10, 'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&q=80'),
('USB-C Multiport Hub', '7-in-1 adapter with 4K HDMI, USB 3.0, and SD card reader.', 45.00, 40, 'https://images.unsplash.com/photo-1625842268584-8f3296236761?w=400&q=80');