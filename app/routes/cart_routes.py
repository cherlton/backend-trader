from flask import Blueprint, request, jsonify, session, current_app
from app.models import get_db_connection  # ensure this returns a DB connection compatible with .cursor(dictionary=True)

cart_bp = Blueprint("cart", __name__, url_prefix="/api/cart")

def get_logged_in_user():
    user_email = session.get('user_email')
    if not user_email:
        return jsonify({"error": "User not logged in"}), 401

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)  # works if using mysql.connector or similar

        cursor.execute("SELECT * FROM users WHERE email = %s", (user_email,))
        user = cursor.fetchone()

        if not user:
            return None, jsonify({"error": "User not found"}), 404

        return user, None, None

    except Exception as e:
        current_app.logger.error(f"Fetch user error: {str(e)}")
        return None, jsonify({"error": "Internal server error"}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@cart_bp.route("/view", methods=["GET"])
def view_cart():
    user, error_response, status = get_logged_in_user()
    if error_response:
        return error_response, status

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT 
                ci.book_id, b.name AS title, ci.quantity, b.price AS price_per_item,
                (ci.quantity * b.price) AS subtotal,
                b.image_path, b.video_path AS video_preview
            FROM cart_items ci
            JOIN books b ON ci.book_id = b.id
            WHERE ci.user_id = %s
        """, (user['id'],))
        items = cursor.fetchall()

        total_price = sum(item["subtotal"] for item in items)

        return jsonify({
            "cart": items,
            "total_price": total_price
        }), 200

    except Exception as e:
        current_app.logger.error(f"View cart error: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@cart_bp.route("/add", methods=["POST"])
def add_to_cart():
    user, error_response, status = get_logged_in_user()
    if error_response:
        return error_response, status

    data = request.json
    book_id = data.get("book_id")
    quantity = data.get("quantity", 1)

    if not book_id or not isinstance(quantity, int) or quantity < 1:
        return jsonify({"error": "Invalid book ID or quantity"}), 400

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM books WHERE id = %s", (book_id,))
        book = cursor.fetchone()
        if not book:
            return jsonify({"error": "Book not found"}), 404

        cursor.execute("SELECT * FROM cart_items WHERE user_id = %s AND book_id = %s", (user['id'], book_id))
        item = cursor.fetchone()

        if item:
            new_quantity = item['quantity'] + quantity
            cursor.execute(
                "UPDATE cart_items SET quantity = %s WHERE user_id = %s AND book_id = %s",
                (new_quantity, user['id'], book_id)
            )
        else:
            cursor.execute(
                "INSERT INTO cart_items (user_id, book_id, quantity) VALUES (%s, %s, %s)",
                (user['id'], book_id, quantity)
            )

        conn.commit()

        cursor.execute("""
            SELECT SUM(ci.quantity * b.price) AS total 
            FROM cart_items ci 
            JOIN books b ON ci.book_id = b.id 
            WHERE ci.user_id = %s
        """, (user['id'],))
        total = cursor.fetchone()["total"] or 0.0

        return jsonify({
            "message": "Book added to cart",
            "updated_total_price": total
        }), 201

    except Exception as e:
        current_app.logger.error(f"Add to cart error: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@cart_bp.route("/update/<int:book_id>", methods=["PUT"])
def update_cart_item(book_id):
    user, error_response, status = get_logged_in_user()
    if error_response:
        return error_response, status

    data = request.json
    new_quantity = data.get("quantity")

    if not isinstance(new_quantity, int) or new_quantity < 1:
        return jsonify({"error": "Quantity must be at least 1"}), 400

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM cart_items WHERE user_id = %s AND book_id = %s", (user['id'], book_id))
        item = cursor.fetchone()
        if not item:
            return jsonify({"error": "Item not in cart"}), 404

        cursor.execute(
            "UPDATE cart_items SET quantity = %s WHERE user_id = %s AND book_id = %s",
            (new_quantity, user['id'], book_id)
        )
        conn.commit()

        cursor.execute("""
            SELECT SUM(ci.quantity * b.price) AS total 
            FROM cart_items ci 
            JOIN books b ON ci.book_id = b.id 
            WHERE ci.user_id = %s
        """, (user['id'],))
        total = cursor.fetchone()["total"] or 0.0

        return jsonify({
            "message": "Cart updated",
            "updated_total_price": total
        }), 200

    except Exception as e:
        current_app.logger.error(f"Update cart error: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@cart_bp.route("/remove/<int:book_id>", methods=["DELETE"])
def remove_from_cart(book_id):
    user, error_response, status = get_logged_in_user()
    if error_response:
        return error_response, status

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM cart_items WHERE user_id = %s AND book_id = %s", (user['id'], book_id))
        item = cursor.fetchone()
        if not item:
            return jsonify({"error": "Item not found in cart"}), 404

        cursor.execute("DELETE FROM cart_items WHERE user_id = %s AND book_id = %s", (user['id'], book_id))
        conn.commit()

        cursor.execute("""
            SELECT SUM(ci.quantity * b.price) AS total 
            FROM cart_items ci 
            JOIN books b ON ci.book_id = b.id 
            WHERE ci.user_id = %s
        """, (user['id'],))
        total = cursor.fetchone()["total"] or 0.0

        return jsonify({
            "message": "Item removed from cart",
            "updated_total_price": total
        }), 200

    except Exception as e:
        current_app.logger.error(f"Remove from cart error: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@cart_bp.route("/clear", methods=["DELETE"])
def clear_cart():
    user, error_response, status = get_logged_in_user()
    if error_response:
        return error_response, status

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM cart_items WHERE user_id = %s", (user['id'],))
        conn.commit()

        return jsonify({"message": "Cart cleared"}), 200

    except Exception as e:
        current_app.logger.error(f"Clear cart error: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@cart_bp.route("/checkout", methods=["POST"])
def checkout():
    user, error_response, status = get_logged_in_user()
    if error_response:
        return error_response, status

    data = request.json
    buyer_name = data.get("name")
    if not buyer_name or not isinstance(buyer_name, str):
        return jsonify({"error": "Buyer name is required and must be a string"}), 400

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get cart items for user
        cursor.execute("""
            SELECT ci.book_id, ci.quantity, b.price
            FROM cart_items ci
            JOIN books b ON ci.book_id = b.id
            WHERE ci.user_id = %s
        """, (user['id'],))
        cart_items = cursor.fetchall()

        if not cart_items:
            return jsonify({"error": "Cart is empty"}), 400

        # Calculate total price
        total_price = sum(item['quantity'] * item['price'] for item in cart_items)

        # Insert order
        cursor.execute("""
            INSERT INTO orders (user_id, buyer_name, total) VALUES (%s, %s, %s)
        """, (user['id'], buyer_name, total_price))
        order_id = cursor.lastrowid

        # Insert order items
        for item in cart_items:
            cursor.execute("""
                INSERT INTO order_items (order_id, book_id, quantity, price_at_purchase)
                VALUES (%s, %s, %s, %s)
            """, (order_id, item['book_id'], item['quantity'], item['price']))

        # Clear cart after checkout
        cursor.execute("DELETE FROM cart_items WHERE user_id = %s", (user['id'],))

        conn.commit()

        return jsonify({
            "message": "Checkout successful",
            "order_id": order_id,
            "buyer_name": buyer_name,
            "total": total_price
        }), 201

    except Exception as e:
        current_app.logger.error(f"Checkout error: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

