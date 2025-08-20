from flask import Blueprint, request, jsonify, current_app, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from app.models import get_db_connection
from datetime import datetime, timedelta
import os

courier_auth_bp = Blueprint('courier_auth', __name__, url_prefix="/api/courier/auth")

UPLOAD_FOLDER = "static/uploads/couriers"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# # ------------------- COURIER LOGIN -------------------
# @courier_auth_bp.route('/login', methods=['POST'])
# def courier_login():
#     data = request.json
#     email = data.get('email')
#     password = data.get('password')

#     # Hardcoded courier credentials
#     if email == "221997441@tut4life.ac.za" and password == "Word":
#         try:
#             conn = get_db_connection()
#             cursor = conn.cursor(dictionary=True)
            
#             # Check if courier exists in database
#             cursor.execute("""
#                 SELECT c.*, u.email, u.name, u.surname, u.cell, u.profile_picture
#                 FROM couriers c
#                 JOIN users u ON c.user_id = u.id
#                 WHERE u.email = %s
#             """, (email,))
#             courier = cursor.fetchone()

#             if not courier:
#                 # Create the courier if they don't exist
#                 cursor.execute("""
#                     INSERT INTO users 
#                     (name, surname, email, password, cell)
#                     VALUES (%s, %s, %s, %s, %s)
#                 """, ("Courier", "User", email, generate_password_hash(password), "0000000000"))
                
#                 user_id = cursor.lastrowid
                
#                 # Insert into couriers table with current structure
#                 cursor.execute("""
#                     INSERT INTO couriers 
#                     (user_id, vehicle_type, license_plate)
#                     VALUES (%s, %s, %s)
#                 """, (user_id, "Bike", "TUT123GP"))
                
#                 conn.commit()
                
#                 # Get the newly created courier
#                 cursor.execute("""
#                     SELECT c.*, u.email, u.name, u.surname, u.cell, u.profile_picture
#                     FROM couriers c
#                     JOIN users u ON c.user_id = u.id
#                     WHERE u.email = %s
#                 """, (email,))
#                 courier = cursor.fetchone()

#             session['courier_email'] = email
#             session['courier_id'] = courier['id']
#             return jsonify({
#                 "message": "Login successful",
#                 "courier": {
#                     "id": courier['id'],
#                     "email": courier['email'],
#                     "name": courier['name'],
#                     "surname": courier['surname'],
#                     "cell": courier['cell'],
#                     "vehicle_type": courier['vehicle_type'],
#                     "license_plate": courier['license_plate'],
#                     "is_active": bool(courier['is_active']),
#                     "created_at": courier['created_at'].isoformat() if courier['created_at'] else None,
#                     "profile_picture": courier['profile_picture']
#                 }
#             }), 200

#         except Exception as e:
#             current_app.logger.error(f"Courier login error: {str(e)}")
#             return jsonify({"error": str(e)}), 500
#         finally:
#             cursor.close()
#             conn.close()
#     else:
#         return jsonify({"error": "Invalid courier credentials"}), 401


# ------------------- COURIER LOGIN -------------------
@courier_auth_bp.route('/login', methods=['POST'])
def courier_login():
    data = request.json
    email = data.get('email')
    password = data.get('password')

    # Basic check
    if not email or not password:
        return jsonify({"message": "Email and password are required"}), 400

    # Hardcoded courier credentials
    hardcoded_email = "221997441@tut4life.ac.za"
    hardcoded_password = "Word"

    if email == hardcoded_email:
        if password != hardcoded_password:
            return jsonify({"message": "Invalid password for courier account."}), 401

        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)

            # Check if courier exists
            cursor.execute("""
                SELECT c.*, u.email, u.name, u.surname, u.cell, u.profile_picture
                FROM couriers c
                JOIN users u ON c.user_id = u.id
                WHERE u.email = %s
            """, (email,))
            courier = cursor.fetchone()

            if not courier:
                # Create courier account if it doesn't exist
                cursor.execute("""
                    INSERT INTO users 
                    (name, surname, email, password, cell)
                    VALUES (%s, %s, %s, %s, %s)
                """, ("Courier", "User", email, generate_password_hash(hardcoded_password), "0000000000"))

                user_id = cursor.lastrowid

                cursor.execute("""
                    INSERT INTO couriers 
                    (user_id, vehicle_type, license_plate)
                    VALUES (%s, %s, %s)
                """, (user_id, "Bike", "TUT123GP"))

                conn.commit()

                # Get the newly created courier
                cursor.execute("""
                    SELECT c.*, u.email, u.name, u.surname, u.cell, u.profile_picture
                    FROM couriers c
                    JOIN users u ON c.user_id = u.id
                    WHERE u.email = %s
                """, (email,))
                courier = cursor.fetchone()

            session['courier_email'] = email
            session['courier_id'] = courier['id']

            return jsonify({
                "message": "Login successful",
                "courier": {
                    "id": courier['id'],
                    "email": courier['email'],
                    "name": courier['name'],
                    "surname": courier['surname'],
                    "cell": courier['cell'],
                    "vehicle_type": courier['vehicle_type'],
                    "license_plate": courier['license_plate'],
                    "is_active": bool(courier['is_active']),
                    "created_at": courier['created_at'].isoformat() if courier['created_at'] else None,
                    "profile_picture": courier['profile_picture']
                }
            }), 200

        except Exception as e:
            current_app.logger.error(f"Courier login error: {str(e)}")
            return jsonify({"message": "An error occurred during courier login"}), 500
        finally:
            cursor.close()
            conn.close()

    else:
        return jsonify({"message": "Courier user does not exist. Please check the email."}), 404


# ------------------- GET COURIER PROFILE -------------------
@courier_auth_bp.route('/profile', methods=['GET'])
def get_courier_profile():
    if 'courier_email' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT c.*, u.email, u.name, u.surname, u.cell, u.profile_picture
            FROM couriers c
            JOIN users u ON c.user_id = u.id
            WHERE u.email = %s
        """, (session['courier_email'],))
        courier = cursor.fetchone()
        
        if not courier:
            return jsonify({"error": "Courier not found"}), 404
            
        return jsonify({
            "courier": {
                "id": courier['id'],
                "email": courier['email'],
                "name": courier['name'],
                "surname": courier['surname'],
                "cell": courier['cell'],
                "vehicle_type": courier['vehicle_type'],
                "license_plate": courier['license_plate'],
                "is_active": bool(courier['is_active']),
                "created_at": courier['created_at'].isoformat() if courier['created_at'] else None,
                "profile_picture": courier['profile_picture']
            }
        }), 200
    except Exception as e:
        current_app.logger.error(f"Get courier profile error: {str(e)}")
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- UPDATE COURIER PROFILE -------------------
@courier_auth_bp.route('/profile', methods=['PUT'])
def update_courier_profile():
    if 'courier_email' not in session:
        return jsonify({"error": "Unauthorized - please login first"}), 401

    current_app.logger.info(f"Update courier profile request data: {request.form}")

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get current courier data
        cursor.execute("""
            SELECT c.*, u.name, u.surname, u.cell, u.profile_picture
            FROM couriers c
            JOIN users u ON c.user_id = u.id
            WHERE u.email = %s
        """, (session['courier_email'],))
        courier = cursor.fetchone()
        
        if not courier:
            return jsonify({"error": "Courier not found"}), 404

        # Get updated fields from form data
        name = request.form.get('name', courier['name'])
        surname = request.form.get('surname', courier['surname'])
        cell = request.form.get('cell', courier['cell'])
        vehicle_type = request.form.get('vehicle_type', courier['vehicle_type'])
        license_plate = request.form.get('license_plate', courier['license_plate'])
        
        # Handle is_active conversion properly
        is_active_str = request.form.get('is_active', str(courier['is_active']))
        is_active = 1 if is_active_str.lower() == 'true' else 0
        
        profile_picture = request.files.get('profile_picture')
        
        # Handle profile picture upload if provided
        filename = courier['profile_picture']  # keep existing if no new one provided
        if profile_picture:
            # Delete old profile picture if it exists
            if courier['profile_picture']:
                try:
                    os.remove(os.path.join(UPLOAD_FOLDER, courier['profile_picture']))
                except OSError as e:
                    current_app.logger.error(f"Error deleting old profile picture: {str(e)}")
            
            filename = secure_filename(profile_picture.filename)
            profile_picture.save(os.path.join(UPLOAD_FOLDER, filename))
            current_app.logger.info(f"New courier profile picture saved as: {filename}")

        # Update user info
        cursor.execute("""
            UPDATE users 
            SET name = %s, surname = %s, cell = %s, profile_picture = %s
            WHERE email = %s
        """, (name, surname, cell, filename, session['courier_email']))
        
        # Update courier info
        cursor.execute("""
            UPDATE couriers 
            SET vehicle_type = %s, license_plate = %s, is_active = %s
            WHERE id = %s
        """, (vehicle_type, license_plate, is_active, courier['id']))
        
        conn.commit()
        
        return jsonify({
            "message": "Courier profile updated successfully",
            "updated_fields": {
                "name": name,
                "surname": surname,
                "cell": cell,
                "vehicle_type": vehicle_type,
                "license_plate": license_plate,
                "is_active": bool(is_active),
                "profile_picture": filename
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Courier profile update error: {str(e)}")
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()
# ------------------- UPDATE COURIER PASSWORD -------------------
@courier_auth_bp.route('/update-password', methods=['PUT'])
def update_courier_password():
    if 'courier_email' not in session:
        return jsonify({"error": "Unauthorized - please login first"}), 401

    data = request.get_json()
    if not data or not all(key in data for key in ['current_password', 'new_password']):
        return jsonify({"error": "Current and new password are required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get current user data
        cursor.execute("""
            SELECT u.password 
            FROM users u
            JOIN couriers c ON u.id = c.user_id
            WHERE u.email = %s
        """, (session['courier_email'],))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({"error": "Courier not found"}), 404

        # Verify current password (using hardcoded check for the specific courier)
        if session['courier_email'] == "221997441@tut4life.ac.za" and data['current_password'] != "Word":
            return jsonify({"error": "Current password is incorrect"}), 401

        # Update password
        new_hashed_password = generate_password_hash(data['new_password'])
        cursor.execute("""
            UPDATE users 
            SET password = %s
            WHERE email = %s
        """, (new_hashed_password, session['courier_email']))
        conn.commit()
        
        return jsonify({"message": "Password updated successfully"}), 200
        
    except Exception as e:
        current_app.logger.error(f"Courier password update error: {str(e)}")
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- COURIER LOGOUT -------------------
@courier_auth_bp.route('/logout', methods=['POST'])
def courier_logout():
    session.pop('courier_email', None)
    session.pop('courier_id', None)
    return jsonify({"message": "Logged out successfully"}), 200

# ------------------- SERVE COURIER UPLOADED FILES -------------------
@courier_auth_bp.route('/uploads/<filename>')
def courier_uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)