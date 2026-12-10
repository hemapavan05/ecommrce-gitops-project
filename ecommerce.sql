
CREATE DATABASE ecommerce;

USE ecommerce;

CREATE TABLE products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    price DECIMAL(10,2) NOT NULL,
    image_url VARCHAR(500),
    stock INT DEFAULT 0
);

CREATE TABLE orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_name VARCHAR(100),
    email VARCHAR(150),
    total_amount DECIMAL(10,2),
    status VARCHAR(30) DEFAULT 'PLACED',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE order_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT,
    product_id INT,
    quantity INT,
    unit_price DECIMAL(10,2),

    FOREIGN KEY (order_id)
    REFERENCES orders(id),

    FOREIGN KEY (product_id)
    REFERENCES products(id)
);

INSERT INTO products
(name, description, price, image_url, stock)
VALUES
(
    'Headphones',
    'Wireless Bluetooth Headphones',
    1499.00,
    'https://placehold.co/400x300?text=Headphones',
    20
),
(
    'Smart Watch',
    'Digital Smart Watch',
    2299.00,
    'https://placehold.co/400x300?text=Watch',
    15
),
(
    'Shoes',
    'Running Sports Shoes',
    1899.00,
    'https://placehold.co/400x300?text=Shoes',
    25
),
(
    'Laptop Bag',
    'Office Laptop Bag',
    999.00,
    'https://placehold.co/400x300?text=Bag',
    30
);
