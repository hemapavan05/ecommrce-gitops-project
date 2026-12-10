
from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
from decimal import Decimal

app = Flask(__name__)
CORS(app)

def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="shopuser",
        password="shop_password",
        database="ecommerce"
    )

@app.route("/api/products", methods=["GET"])
def get_products():

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM products")

    products = cursor.fetchall()

    cursor.close()
    db.close()

    for product in products:
        product["price"] = float(product["price"])

    return jsonify(products)


@app.route("/api/orders", methods=["POST"])
def create_order():

    data = request.get_json()

    customer = data.get("customer_name", "").strip()
    email = data.get("email", "").strip()
    items = data.get("items", [])

    if not customer or not email or not items:
        return jsonify({"error": "Customer details and cart are required"}), 400

    db = get_db()
    cursor = db.cursor()

    try:
        total = Decimal("0.00")
        checked_items = []

        for item in items:
            product_id = int(item["product_id"])
            quantity = int(item["quantity"])

            if quantity < 1:
                raise ValueError("Invalid quantity")

            cursor.execute(
                "SELECT price, stock FROM products WHERE id=%s FOR UPDATE",
                (product_id,)
            )

            product = cursor.fetchone()

            if not product:
                raise ValueError("Product not found")

            if product[1] < quantity:
                raise ValueError("Insufficient stock")

            price = Decimal(str(product[0]))
            total += price * quantity

            checked_items.append((product_id, quantity, price))

        cursor.execute(
            """INSERT INTO orders
            (customer_name, email, total_amount)
            VALUES (%s, %s, %s)""",
            (customer, email, total)
        )

        order_id = cursor.lastrowid

        for product_id, quantity, price in checked_items:

            cursor.execute(
                """INSERT INTO order_items
                (order_id, product_id, quantity, unit_price)
                VALUES (%s, %s, %s, %s)""",
                (order_id, product_id, quantity, price)
            )

            cursor.execute(
                "UPDATE products SET stock = stock - %s WHERE id = %s",
                (quantity, product_id)
            )

        db.commit()

        return jsonify({
            "message": "Order placed successfully",
            "order_id": order_id,
            "total": float(total)
        }), 201

    except (ValueError, TypeError, KeyError) as error:
        db.rollback()
        return jsonify({"error": str(error)}), 400

    except Exception:
        db.rollback()
        app.logger.exception("Order failed")
        return jsonify({"error": "Internal server error"}), 500

    finally:
        cursor.close()
        db.close()


@app.route("/api/health", methods=["GET"])
def health():
    db = get_db()
    db.close()
    return jsonify({"status": "Application running"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
