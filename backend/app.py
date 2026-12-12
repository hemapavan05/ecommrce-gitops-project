import os
import time
import mysql.connector
from mysql.connector import pooling
from flask import Flask, jsonify, request
from flask_cors import CORS
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
CORS(app)
metrics = PrometheusMetrics(app)

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "mysql-service"),
    "port": int(os.environ.get("DB_PORT", 3306)),
    "user": os.environ.get("DB_USER", "ecom_user"),
    "password": os.environ.get("DB_PASSWORD", "ecom_pass"),
    "database": os.environ.get("DB_NAME", "ecommerce"),
}

db_pool = None


def init_pool():
    global db_pool
    for _ in range(25):
        try:
            db_pool = pooling.MySQLConnectionPool(
                pool_name="novacart_pool",
                pool_size=10,
                pool_reset_session=True,
                **DB_CONFIG,
            )
            return
        except mysql.connector.Error:
            time.sleep(2)
    raise RuntimeError("Could not connect to MySQL database after retries.")


def get_db():
    if db_pool is None:
        init_pool()
    return db_pool.get_connection()


def init_db():
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INT AUTO_INCREMENT PRIMARY KEY,
                sku VARCHAR(50) UNIQUE NOT NULL,
                name VARCHAR(120) NOT NULL,
                category VARCHAR(50) NOT NULL,
                description VARCHAR(255),
                price DECIMAL(10, 2) NOT NULL,
                stock INT NOT NULL DEFAULT 25,
                image_url VARCHAR(500),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_category (category)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INT AUTO_INCREMENT PRIMARY KEY,
                customer_name VARCHAR(120) NOT NULL,
                customer_email VARCHAR(120) NOT NULL,
                shipping_address VARCHAR(255) NOT NULL,
                subtotal DECIMAL(10, 2) NOT NULL,
                shipping_fee DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
                total DECIMAL(10, 2) NOT NULL,
                status VARCHAR(30) DEFAULT 'Confirmed',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_customer_email (customer_email)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                id INT AUTO_INCREMENT PRIMARY KEY,
                order_id INT NOT NULL,
                product_id INT NOT NULL,
                quantity INT NOT NULL,
                unit_price DECIMAL(10, 2) NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        cur.execute("SELECT COUNT(*) FROM products")
        if cur.fetchone()[0] == 0:
            seed_products = [
                ("NC-LAP-001", "ProBook X1 Carbon", "Laptops", "14-inch Ultra-Light Developer Laptop, 32GB RAM, 1TB NVMe", 1299.00, 14, "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600"),
                ("NC-LAP-002", "StudioBook Pro 16", "Laptops", "16-inch Workstation with 4K OLED Display & RTX Graphics", 1899.00, 9, "https://images.unsplash.com/photo-1496181133206-80ce9b88a853?w=600"),
                ("NC-AUD-001", "AeroPods Max ANC", "Audio", "Spatial Audio Wireless Over-Ear Noise Canceling Headphones", 249.00, 32, "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=600"),
                ("NC-AUD-002", "PulseBuds Pro", "Audio", "Low-Latency True Wireless Earbuds with 36h Battery", 129.00, 45, "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=600"),
                ("NC-MON-001", "UltraWide 34\" Curved", "Monitors", "144Hz WQHD IPS USB-C Docking Monitor for Productivity", 479.00, 18, "https://images.unsplash.com/photo-1527443224154-c4a3942d3acf?w=600"),
                ("NC-ACC-001", "KeyChronicle Q1 Pro", "Accessories", "Hot-Swappable Custom Aluminum Mechanical Keyboard", 149.00, 27, "https://images.unsplash.com/photo-1587829741301-dc798b83add3?w=600"),
                ("NC-ACC-002", "Precision MX Master", "Accessories", "Ergonomic Wireless Multi-Device Productivity Mouse", 89.00, 40, "https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=600"),
                ("NC-ACC-003", "Thunderbolt 4 Dock", "Accessories", "12-in-1 Dual 4K Display & 96W Charging Hub", 199.00, 22, "https://images.unsplash.com/photo-1625842268584-8f3296236761?w=600"),
            ]
            cur.executemany(
                """INSERT INTO products (sku, name, category, description, price, stock, image_url)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                seed_products,
            )
        conn.commit()
    finally:
        cur.close()
        conn.close()


@app.route("/health", methods=["GET"])
def health():
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT 1")
        cur.fetchone()
        cur.close()
        conn.close()
        return jsonify({"status": "healthy", "mysql": "connected"}), 200
    except Exception as e:
        return jsonify({"status": "unhealthy", "error": str(e)}), 500


@app.route("/api/products", methods=["GET"])
def get_products():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT id, sku, name, category, description, price, stock, image_url FROM products ORDER BY id ASC")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    for r in rows:
        r["price"] = float(r["price"])
    return jsonify(rows), 200


@app.route("/api/orders", methods=["GET"])
def list_orders():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT o.id, o.customer_name, o.customer_email, o.total, o.status, o.created_at,
               COUNT(oi.id) AS item_count
        FROM orders o
        LEFT JOIN order_items oi ON o.id = oi.order_id
        GROUP BY o.id
        ORDER BY o.id DESC
        LIMIT 20
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    for r in rows:
        r["total"] = float(r["total"])
        r["created_at"] = str(r["created_at"])
    return jsonify(rows), 200


@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json() or {}
    items = data.get("items", [])
    if not items:
        return jsonify({"error": "Cart is empty"}), 400

    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        subtotal = 0.0
        validated_items = []

        for item in items:
            pid = int(item["id"])
            qty = int(item["qty"])
            cur.execute("SELECT id, name, price, stock FROM products WHERE id = %s FOR UPDATE", (pid,))
            prod = cur.fetchone()
            if not prod:
                raise ValueError(f"Product ID {pid} not found")
            if prod["stock"] < qty:
                raise ValueError(f"Insufficient stock for {prod['name']} (Available: {prod['stock']})")

            unit_price = float(prod["price"])
            subtotal += unit_price * qty
            validated_items.append((pid, qty, unit_price))

            cur.execute("UPDATE products SET stock = stock - %s WHERE id = %s", (qty, pid))

        shipping_fee = 0.0 if subtotal > 100 else 12.0
        total = subtotal + shipping_fee

        cur.execute(
            """INSERT INTO orders (customer_name, customer_email, shipping_address, subtotal, shipping_fee, total)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (
                data.get("customer_name", "Guest"),
                data.get("customer_email", "guest@example.com"),
                data.get("shipping_address", "N/A"),
                subtotal,
                shipping_fee,
                total,
            ),
        )
        order_id = cur.lastrowid

        cur.executemany(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (%s, %s, %s, %s)",
            [(order_id, pid, qty, price) for pid, qty, price in validated_items],
        )

        conn.commit()
        return jsonify({"order_id": order_id, "total": total, "status": "Confirmed"}), 201
    except ValueError as ve:
        conn.rollback()
        return jsonify({"error": str(ve)}), 400
    except Exception as e:
        conn.rollback()
        return jsonify({"error": f"Database transaction failed: {str(e)}"}), 500
    finally:
        cur.close()
        conn.close()


init_pool()
init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)