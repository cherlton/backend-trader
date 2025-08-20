from flask import Blueprint, request, jsonify, session
from app.models import get_db_connection
from datetime import datetime, timedelta
from order_notifications import send_order_notifications, send_delivery_update

order_bp = Blueprint('orders', __name__, url_prefix='/api/orders')

# ------------------- CREATE ORDER -------------------
# ------------------- CREATE ORDER -------------------
@order_bp.route('/create', methods=['POST'])
def create_order():
    user_email = session.get('user_email')
    if not user_email:
        return jsonify({"error": "Unauthorized"}), 401

    recipient_id = request.json.get('recipient_id')
    cart_items = request.json.get('cart_items')

    if not recipient_id or not cart_items:
        return jsonify({"error": "Recipient ID and cart items are required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        total = sum(item['price'] * item['quantity'] for item in cart_items)

        cursor.execute("""
            INSERT INTO orders 
            (user_id, recipient_id, total, status)
            VALUES (
                (SELECT id FROM users WHERE email = %s), 
                %s, %s, 'pending'
            )
        """, (user_email, recipient_id, total))
        
        order_id = cursor.lastrowid

        for item in cart_items:
            cursor.execute("""
                INSERT INTO order_items 
                (order_id, book_id, quantity, price_per_item)
                VALUES (%s, %s, %s, %s)
            """, (order_id, item['book_id'], item['quantity'], item['price']))

        conn.commit()

        # ✅ ✅ ✅ Wrap notifications in their own try
        try:
            track_url = f"http://localhost:3000/orders/{order_id}"
            send_order_notifications(order_id, track_url)
        except Exception as notify_error:
            print("Notification error:", notify_error)

        return jsonify({
            "message": "Order created successfully", 
            "order_id": order_id
        }), 201

    except Exception as e:
        conn.rollback()
        print("Error:", e)
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- GET USER ORDERS -------------------
@order_bp.route('/user', methods=['GET'])
def get_user_orders():
    user_email = session.get('user_email')
    if not user_email:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT 
                o.id, o.total, o.status, o.created_at, o.delivery_date,
                r.first_name, r.last_name, r.email, r.cell_number, r.delivery_address
            FROM orders o
            JOIN recipients r ON o.recipient_id = r.id
            WHERE o.user_id = (SELECT id FROM users WHERE email = %s)
            ORDER BY o.created_at DESC
        """, (user_email,))
        
        orders = cursor.fetchall()
        return jsonify(orders), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- GET ORDER DETAILS -------------------
@order_bp.route('/<int:order_id>', methods=['GET'])
def get_order_details(order_id):
    user_email = session.get('user_email')
    if not user_email:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Verify user has access to the order (either as buyer, seller, or courier)
        cursor.execute("""
            SELECT 
                o.id, o.total, o.status, o.created_at, o.delivery_date, o.courier_id,
                r.first_name, r.last_name, r.email, r.cell_number, r.delivery_address,
                u.id as buyer_id, u.name as buyer_name, u.surname as buyer_surname,
                u.email as buyer_email, u.cell as buyer_cell,
                c.vehicle_type, c.license_plate
            FROM orders o
            JOIN recipients r ON o.recipient_id = r.id
            JOIN users u ON o.user_id = u.id
            LEFT JOIN couriers c ON o.courier_id = c.id
            WHERE o.id = %s AND (
                o.user_id = (SELECT id FROM users WHERE email = %s) OR
                EXISTS (
                    SELECT 1 FROM order_items oi
                    JOIN books b ON oi.book_id = b.id
                    WHERE oi.order_id = o.id AND b.uploader_email = %s
                ) OR
                o.courier_id = (SELECT id FROM couriers WHERE user_id = (SELECT id FROM users WHERE email = %s))
            )
        """, (order_id, user_email, user_email, user_email))
        
        order = cursor.fetchone()
        if not order:
            return jsonify({"error": "Order not found or unauthorized"}), 404

        # Get order items
        cursor.execute("""
            SELECT 
                oi.quantity, oi.price_per_item,
                b.id as book_id, b.name as book_name, b.image_path,
                u.name as seller_name, u.surname as seller_surname,
                u.email as seller_email, u.cell as seller_cell
            FROM order_items oi
            JOIN books b ON oi.book_id = b.id
            JOIN users u ON b.uploader_email = u.email
            WHERE oi.order_id = %s
        """, (order_id,))
        
        items = cursor.fetchall()
        order['items'] = items
        return jsonify(order), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- UPDATE ORDER STATUS (SELLER/COURIER) -------------------
@order_bp.route('/<int:order_id>/status', methods=['PUT'])
def update_order_status(order_id):
    user_email = session.get('user_email')
    courier_email = session.get('courier_email')
    if not user_email and not courier_email:
        return jsonify({"error": "Unauthorized"}), 401

    new_status = request.json.get('status')
    if not new_status:
        return jsonify({"error": "Status is required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Check if user is seller or courier
        if user_email:  # Seller action
            cursor.execute("""
                SELECT o.id 
                FROM orders o
                JOIN order_items oi ON o.id = oi.order_id
                JOIN books b ON oi.book_id = b.id
                WHERE o.id = %s AND b.uploader_email = %s
            """, (order_id, user_email))
        else:  # Courier action
            cursor.execute("""
                SELECT o.id 
                FROM orders o
                WHERE o.id = %s AND o.courier_id = (
                    SELECT id FROM couriers WHERE user_id = (
                        SELECT id FROM users WHERE email = %s
                    )
                )
            """, (order_id, courier_email))
        
        if not cursor.fetchone():
            return jsonify({"error": "Not authorized to update this order"}), 403

        # Handle status-specific logic
        delivery_date = None
        if new_status == "collected":
            delivery_date = (datetime.utcnow() + timedelta(days=7)).date()
            
            # Get buyer info for delivery notification
            cursor.execute("""
                SELECT u.email, u.name, b.name as book_name
                FROM orders o
                JOIN users u ON o.user_id = u.id
                JOIN order_items oi ON o.id = oi.order_id
                JOIN books b ON oi.book_id = b.id
                WHERE o.id = %s
            """, (order_id,))
            order_info = cursor.fetchone()
            
            if order_info:
                send_delivery_update(
                    recipient_email=order_info['email'],
                    recipient_name=order_info['name'],
                    book_name=order_info['book_name'],
                    delivery_date=delivery_date
                )

        # Update order status
        cursor.execute("""
            UPDATE orders 
            SET status = %s, 
                delivery_date = CASE WHEN %s IS NOT NULL THEN %s ELSE delivery_date END
            WHERE id = %s
        """, (new_status, delivery_date, delivery_date, order_id))
        
        conn.commit()
        
        # Get the updated order
        cursor.execute("""
            SELECT o.*, c.vehicle_type, c.license_plate
            FROM orders o
            LEFT JOIN couriers c ON o.courier_id = c.id
            WHERE o.id = %s
        """, (order_id,))
        updated_order = cursor.fetchone()
        
        return jsonify(updated_order), 200

    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- GET SELLER ORDERS -------------------
@order_bp.route('/seller', methods=['GET'])
def get_seller_orders():
    user_email = session.get('user_email')
    if not user_email:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT DISTINCT 
                o.id, o.total, o.status, o.created_at, o.delivery_date,
                u.name as buyer_name, u.surname as buyer_surname,
                u.email as buyer_email, u.cell as buyer_cell
            FROM orders o
            JOIN order_items oi ON o.id = oi.order_id
            JOIN books b ON oi.book_id = b.id
            JOIN users u ON o.user_id = u.id
            WHERE b.uploader_email = %s
            ORDER BY o.created_at DESC
        """, (user_email,))
        
        orders = cursor.fetchall()
        return jsonify(orders), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- GET COURIER ORDERS -------------------
@order_bp.route('/courier', methods=['GET'])
def get_courier_orders():
    courier_email = session.get('courier_email')
    if not courier_email:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT 
                o.id, o.total, o.status, o.created_at, o.delivery_date,
                u.name as buyer_name, u.surname as buyer_surname,
                r.delivery_address
            FROM orders o
            JOIN users u ON o.user_id = u.id
            JOIN recipients r ON o.recipient_id = r.id
            WHERE o.courier_id = (
                SELECT id FROM couriers WHERE user_id = (
                    SELECT id FROM users WHERE email = %s
                )
            )
            ORDER BY 
                CASE 
                    WHEN o.status = 'in_transit' THEN 1
                    WHEN o.status = 'collected' THEN 2
                    ELSE 3
                END,
                o.delivery_date
        """, (courier_email,))
        
        orders = cursor.fetchall()
        return jsonify(orders), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- ASSIGN COURIER TO ORDER -------------------
@order_bp.route('/<int:order_id>/assign-courier', methods=['PUT'])
def assign_courier(order_id):
    user_email = session.get('user_email')  # Could be seller or admin
    if not user_email:
        return jsonify({"error": "Unauthorized"}), 401

    courier_id = request.json.get('courier_id')
    if not courier_id:
        return jsonify({"error": "Courier ID is required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Verify user has permission to assign courier (seller of items in order)
        cursor.execute("""
            SELECT o.id 
            FROM orders o
            JOIN order_items oi ON o.id = oi.order_id
            JOIN books b ON oi.book_id = b.id
            WHERE o.id = %s AND b.uploader_email = %s
        """, (order_id, user_email))
        
        if not cursor.fetchone():
            return jsonify({"error": "Not authorized to assign courier to this order"}), 403

        cursor.execute("""
            UPDATE orders 
            SET courier_id = %s, status = 'awaiting_collection'
            WHERE id = %s
        """, (courier_id, order_id))
        
        conn.commit()
        
        cursor.execute("SELECT * FROM orders WHERE id = %s", (order_id,))
        updated_order = cursor.fetchone()
        
        return jsonify(updated_order), 200

    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# [Keep all your other existing endpoints like GET ORDER RECIPIENT, GET ORDER BUYER, etc.]