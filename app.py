import mysql.connector
from mysql.connector import Error
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

app = Flask(__name__, static_folder="static", static_url_path="")
CORS(app)

# Update these credentials to match your local MySQL server
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "your_mysql_password",
    "database": "ecommerce_db",
}


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


# Serve Frontend
@app.route("/")
def serve_index():
    return send_from_directory(app.static_folder, "index.html")


# API: Get all products
@app.route("/api/products", methods=["GET"])
def get_products():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, name, description, CAST(price AS FLOAT) AS price, stock, image_url FROM products")
        products = cursor.fetchall()
        return jsonify(products)
    except Error as e:
        return jsonify({"error": f"Database error: {str(e)}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# API: Create a new order
@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json()
    customer_name = data.get("customer_name")
    customer_email = data.get("customer_email")
    items = data.get("items", [])

    if not customer_name or not customer_email or not items:
        return jsonify({"error": "Missing required order details"}), 400

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        conn.start_transaction()
        cursor = conn.cursor(dictionary=True)

        total_amount = 0.0
        validated_items = []

        # Lock rows and verify stock using DB prices
        for item in items:
            cursor.execute(
                "SELECT id, name, CAST(price AS FLOAT) AS price, stock FROM products WHERE id = %s FOR UPDATE",
                (item["id"],),
            )
            product = cursor.fetchone()

            if not product:
                raise ValueError(f"Product ID {item['id']} not found.")
            if product["stock"] < item["quantity"]:
                raise ValueError(f"Insufficient stock for {product['name']}.")

            line_total = product["price"] * item["quantity"]
            total_amount += line_total
            validated_items.append((product["id"], item["quantity"], product["price"]))

        # Insert Order
        cursor.execute(
            "INSERT INTO orders (customer_name, customer_email, total_amount) VALUES (%s, %s, %s)",
            (customer_name, customer_email, round(total_amount, 2)),
        )
        order_id = cursor.lastrowid

        # Insert Order Items & Decrement Stock
        for product_id, quantity, price in validated_items:
            cursor.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (%s, %s, %s, %s)",
                (order_id, product_id, quantity, price),
            )
            cursor.execute(
                "UPDATE products SET stock = stock - %s WHERE id = %s",
                (quantity, product_id),
            )

        conn.commit()
        return jsonify({"message": "Order placed successfully!", "order_id": order_id}), 201

    except ValueError as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 400
    except Error as e:
        if conn:
            conn.rollback()
        return jsonify({"error": f"MySQL error: {str(e)}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


if __name__ == "__main__":
    app.run(debug=True, port=5000)
