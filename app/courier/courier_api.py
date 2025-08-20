from flask import Blueprint, request, jsonify, session
from app.models import get_db_connection
from datetime import datetime, timedelta
from order_notifications import send_delivery_update

courier_bp = Blueprint('courier_api', __name__, url_prefix='/api/courier')

# ------------------- GET ALL COURIER ORDERS -------------------
@courier_bp.route('/orders', methods=['GET'])
def get_courier_orders():
    courier_email = session.get('courier_email')
    if not courier_email:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get courier ID
        cursor.execute("""
            SELECT id FROM couriers WHERE user_id = (
                SELECT id FROM users WHERE email = %s
            )
        """, (courier_email,))
        courier = cursor.fetchone()
        if not courier:
            return jsonify({"error": "Courier not found"}), 404

        courier_id = courier['id']

        base_query = """
            SELECT 
                o.id, o.status, o.total, o.created_at, o.delivery_date,
                u.name AS buyer_name, u.surname AS buyer_surname,
                r.first_name AS recipient_first_name,
                r.last_name AS recipient_last_name,
                r.cell_number AS recipient_cell,
                r.email AS recipient_email,
                r.delivery_address
            FROM orders o
            JOIN users u ON o.user_id = u.id
            JOIN recipients r ON o.recipient_id = r.id
        """

        if courier_id == 1:
            # Master courier: see all orders
            cursor.execute(base_query + """
                ORDER BY 
                    CASE 
                        WHEN o.status = 'pending' THEN 1
                        WHEN o.status = 'collected' THEN 2
                        WHEN o.status = 'in_transit' THEN 3
                        WHEN o.status = 'delivered' THEN 4
                        ELSE 5
                    END,
                    o.created_at DESC
            """)
        else:
            # Regular courier: see only assigned orders
            cursor.execute(base_query + """
                WHERE o.courier_id = %s
                ORDER BY 
                    CASE 
                        WHEN o.status = 'pending' THEN 1
                        WHEN o.status = 'collected' THEN 2
                        WHEN o.status = 'in_transit' THEN 3
                        WHEN o.status = 'delivered' THEN 4
                        ELSE 5
                    END,
                    o.created_at DESC
            """, (courier_id,))

        orders = cursor.fetchall()
        return jsonify(orders), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- GET ORDER DETAILS FOR COURIER -------------------
@courier_bp.route('/order/<int:order_id>', methods=['GET'])
def get_order_details(order_id):
    courier_email = session.get('courier_email')
    if not courier_email:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get courier ID
        cursor.execute("""
            SELECT id FROM couriers WHERE user_id = (
                SELECT id FROM users WHERE email = %s
            )
        """, (courier_email,))
        courier = cursor.fetchone()
        if not courier:
            return jsonify({"error": "Courier not found"}), 404

        courier_id = courier['id']

        # Master courier can access any order
        if courier_id == 1:
            cursor.execute("""
                SELECT 
                    o.*, u.name as buyer_name, u.surname as buyer_surname,
                    r.first_name as recipient_name, r.last_name as recipient_surname,
                    r.delivery_address, r.cell_number, r.email as recipient_email
                FROM orders o
                JOIN users u ON o.user_id = u.id
                JOIN recipients r ON o.recipient_id = r.id
                WHERE o.id = %s
            """, (order_id,))
        else:
            cursor.execute("""
                SELECT 
                    o.*, u.name as buyer_name, u.surname as buyer_surname,
                    r.first_name as recipient_name, r.last_name as recipient_surname,
                    r.delivery_address, r.cell_number, r.email as recipient_email
                FROM orders o
                JOIN users u ON o.user_id = u.id
                JOIN recipients r ON o.recipient_id = r.id
                WHERE o.id = %s AND o.courier_id = %s
            """, (order_id, courier_id))

        order = cursor.fetchone()
        if not order:
            return jsonify({"error": "Order not found or unauthorized"}), 404

        # Get items in the order
        cursor.execute("""
            SELECT 
                oi.quantity, oi.price_per_item,
                b.name AS book_name, b.image_path,
                u.email AS seller_email,
                b.area as seller_address      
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

# ------------------- UPDATE ORDER STATUS -------------------
@courier_bp.route('/order/<int:order_id>/status', methods=['PUT'])
def update_order_status(order_id):
    courier_email = session.get('courier_email')
    if not courier_email:
        return jsonify({"error": "Unauthorized"}), 401

    new_status = request.json.get('status')
    if not new_status:
        return jsonify({"error": "Status is required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT id FROM couriers WHERE user_id = (
                SELECT id FROM users WHERE email = %s
            )
        """, (courier_email,))
        courier = cursor.fetchone()
        if not courier:
            return jsonify({"error": "Courier not found"}), 404

        courier_id = courier['id']

        if courier_id != 1:
            cursor.execute("""
                SELECT id FROM orders WHERE id = %s AND courier_id = %s
            """, (order_id, courier_id))
            if not cursor.fetchone():
                return jsonify({"error": "Not authorized to update this order"}), 403

        delivery_date = None
        if new_status == "collected":
            delivery_date = (datetime.utcnow() + timedelta(days=5)).date()

        # Update status
        cursor.execute("""
            UPDATE orders 
            SET status = %s,
                delivery_date = CASE WHEN %s IS NOT NULL THEN %s ELSE delivery_date END
            WHERE id = %s
        """, (new_status, delivery_date, delivery_date, order_id))
        conn.commit()

        # Notify buyer if needed
        if new_status == "collected":
            cursor.execute("""
                SELECT u.email, u.name, b.name as book_name
                FROM orders o
                JOIN users u ON o.user_id = u.id
                JOIN order_items oi ON o.id = oi.order_id
                JOIN books b ON oi.book_id = b.id
                WHERE o.id = %s
            """, (order_id,))
            info = cursor.fetchone()
            if info:
                try:
                    send_delivery_update(
                        recipient_email=info['email'],
                        recipient_name=info['name'],
                        book_name=info['book_name'],
                        delivery_date=delivery_date
                    )
                except Exception as notify_error:
                    print("Notification error:", notify_error)

        cursor.execute("""
            SELECT * FROM orders WHERE id = %s
        """, (order_id,))
        updated = cursor.fetchone()
        return jsonify(updated), 200

    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()
