from flask import Blueprint, request, jsonify, session
from app.models import get_db_connection
from datetime import datetime

recipient_bp = Blueprint('recipients', __name__, url_prefix='/api/recipients')

# ------------------- ADD RECIPIENT -------------------
@recipient_bp.route('/add', methods=['POST'])
def add_recipient():
    # Check if user is logged in
    user_email = session.get('user_email')
    if not user_email:
        return jsonify({"error": "Unauthorized, please login"}), 401

    # Get JSON data
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    first_name = data.get('first_name')
    last_name = data.get('last_name')
    email = data.get('email')
    cell_number = data.get('cell_number')
    delivery_address = data.get('delivery_address')

    # Validate required fields
    if not all([first_name, last_name, email, cell_number, delivery_address]):
        return jsonify({"error": "All fields are required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Insert recipient (MySQL version)
        cursor.execute("""
            INSERT INTO recipients 
            (first_name, last_name, email, cell_number, delivery_address)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            first_name, last_name, email, cell_number, delivery_address
        ))
        
        # Get the last inserted ID (MySQL approach)
        recipient_id = cursor.lastrowid
        conn.commit()
        
        return jsonify({
            "message": "Recipient information saved successfully",
            "id": recipient_id  # Include the ID in response
        }), 201
    
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()
# ------------------- GET RECIPIENT -------------------
@recipient_bp.route('/<int:recipient_id>', methods=['GET'])
def get_recipient(recipient_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT * FROM recipients WHERE id = %s
        """, (recipient_id,))
        
        recipient = cursor.fetchone()
        
        if not recipient:
            return jsonify({"error": "Recipient not found"}), 404
            
        return jsonify(recipient), 200
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
    finally:
        cursor.close()
        conn.close()

# ------------------- UPDATE RECIPIENT -------------------
@recipient_bp.route('/<int:recipient_id>', methods=['PUT'])
def update_recipient(recipient_id):
    # Get form data
    first_name = request.form.get('first_name')
    last_name = request.form.get('last_name')
    email = request.form.get('email')
    cell_number = request.form.get('cell_number')
    delivery_address = request.form.get('delivery_address')

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Update recipient information
        cursor.execute("""
            UPDATE recipients
            SET first_name = %s,
                last_name = %s,
                email = %s,
                cell_number = %s,
                delivery_address = %s
            WHERE id = %s
        """, (
            first_name, last_name, email, cell_number, delivery_address, recipent_id
        ))
        
        conn.commit()
        return jsonify({"message": "Recipient information updated successfully"}), 200
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
    finally:
        cursor.close()
        conn.close()

# ------------------- DELETE RECIPIENT -------------------
@recipient_bp.route('/<int:recipient_id>', methods=['DELETE'])
def delete_recipient(recipient_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM recipients WHERE id = %s", (recipient_id,))
        conn.commit()
        
        return jsonify({"message": "Recipient deleted successfully"}), 200
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
    finally:
        cursor.close()
        conn.close()