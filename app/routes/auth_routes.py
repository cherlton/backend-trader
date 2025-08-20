from flask import Blueprint, request, jsonify, current_app, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from send_email import send_registration_email
from app.models import get_db_connection
import os

auth_bp = Blueprint('auth', __name__, url_prefix="/api/auth")

UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ------------------- REGISTER -------------------
@auth_bp.route('/register', methods=['POST'])
def register():
    current_app.logger.info(f"Register request data: {request.form}")

    name = request.form.get('name')
    surname = request.form.get('surname')
    email = request.form.get('email')
    password = request.form.get('password')
    cell = request.form.get('cell')
    profile_picture = request.files.get('profile_picture')

    if not all([name, surname, email, password, cell]):
        return jsonify({"error": "All fields are required"}), 400

    hashed_password = generate_password_hash(password)
    filename = None

    if profile_picture:
        filename = secure_filename(profile_picture.filename)
        profile_picture.save(os.path.join(UPLOAD_FOLDER, filename))
        current_app.logger.info(f"Profile picture saved as: {filename}")

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO users (name, surname, email, password, cell, profile_picture)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (name, surname, email, hashed_password, cell, filename))
        conn.commit()
        send_registration_email(email, name)
        return jsonify({"message": "Registered successfully"}), 201
    except Exception as e:
        current_app.logger.error(f"Registration error: {str(e)}")
        return jsonify({"error": "user exists, please login or reset password!"}), 500
    finally:
        cursor.close()
        conn.close()
# ------------------- LOGIN -------------------
@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({"message": "Email and password are required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Check if user exists by email
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()

        if not user:
            return jsonify({"message": "User does not exist. Please create an account."}), 404

        # User exists — check password
        if not check_password_hash(user['password'], password):
            return jsonify({"message": "Invalid password."}), 401

        # All good — log in
        session['user_email'] = email
        return jsonify({"message": "Login successful"}), 200

    except Exception as e:
        current_app.logger.error(f"Login error: {str(e)}")
        return jsonify({"message": "An error occurred during login"}), 500

    finally:
        cursor.close()
        conn.close()

# ------------------- UPDATE PROFILE -------------------
@auth_bp.route('/profile', methods=['PUT'])
def update_profile():
    # Check if user is logged in
    if 'user_email' not in session:
        return jsonify({"error": "Unauthorized - please login first"}), 401

    current_app.logger.info(f"Update profile request data: {request.form}")

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get current user data
        cursor.execute("SELECT * FROM users WHERE email = %s", (session['user_email'],))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({"error": "User not found"}), 404

        # Get updated fields from form data
        name = request.form.get('name', user['name'])
        surname = request.form.get('surname', user['surname'])
        cell = request.form.get('cell', user['cell'])
        profile_picture = request.files.get('profile_picture')
        
        # Handle profile picture upload if provided
        filename = user['profile_picture']  # keep existing if no new one provided
        if profile_picture:
            # Delete old profile picture if it exists
            if user['profile_picture']:
                try:
                    os.remove(os.path.join(UPLOAD_FOLDER, user['profile_picture']))
                except OSError as e:
                    current_app.logger.error(f"Error deleting old profile picture: {str(e)}")
            
            filename = secure_filename(profile_picture.filename)
            profile_picture.save(os.path.join(UPLOAD_FOLDER, filename))
            current_app.logger.info(f"New profile picture saved as: {filename}")

        # Update user in database
        cursor.execute("""
            UPDATE users 
            SET name = %s, surname = %s, cell = %s, profile_picture = %s
            WHERE email = %s
        """, (name, surname, cell, filename, session['user_email']))
        conn.commit()
        
        return jsonify({
            "message": "Profile updated successfully",
            "updated_fields": {
                "name": name,
                "surname": surname,
                "cell": cell,
                "profile_picture": filename
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Profile update error: {str(e)}")
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()
# ------------------- GET PROFILE PICTURE -------------------
@auth_bp.route('/profile-picture', methods=['GET'])
def get_profile_picture():
    user_email = session.get('user_email')
    if not user_email:
        return jsonify({"error": "User not logged in"}), 401

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT profile_picture FROM users WHERE email = %s", (user_email,))
        user = cursor.fetchone()

        if user and user['profile_picture']:
            profile_url = f"/api/auth/uploads/{user['profile_picture']}"
            return jsonify({"profile_picture": profile_url}), 200
        else:
            return jsonify({"message": "No profile picture found"}), 404
    except Exception as e:
        current_app.logger.error(f"Fetch profile picture error: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- SERVE UPLOADED FILES -------------------
@auth_bp.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

# ------------------- GET USER BY EMAIL -------------------
@auth_bp.route('/profile', methods=['GET'])
def get_profile():
    if 'user_email' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT name, surname, email, cell, profile_picture FROM users WHERE email = %s", (session['user_email'],))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({"error": "User not found"}), 404
            
        return jsonify(user), 200
    except Exception as e:
        current_app.logger.error(f"Get profile error: {str(e)}")
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- GET USER NAME -------------------
@auth_bp.route('/me', methods=['GET'])
def get_user_info():
    user_email = session.get('user_email')
    if not user_email:
        return jsonify({"error": "User not logged in"}), 401

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT name, surname FROM users WHERE email = %s", (user_email,))
        user = cursor.fetchone()

        if user:
            return jsonify({"full_name": f"{user['name']} {user['surname']}"}), 200
        else:
            return jsonify({"error": "User not found"}), 404
    except Exception as e:
        current_app.logger.error(f"Get user info error: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- LOGOUT -------------------
@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.pop('user_email', None)
    return jsonify({"message": "Logged out successfully"}), 200



# ------------------- UPDATE PASSWORD -------------------
@auth_bp.route('/update-password', methods=['PUT'])
def update_password():
    if 'user_email' not in session:
        return jsonify({"error": "Unauthorized - please login first"}), 401

    data = request.get_json()
    if not data or not all(key in data for key in ['current_password', 'new_password']):
        return jsonify({"error": "Current and new password are required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get current user data
        cursor.execute("SELECT password FROM users WHERE email = %s", (session['user_email'],))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({"error": "User not found"}), 404

        # Verify current password
        if not check_password_hash(user['password'], data['current_password']):
            return jsonify({"error": "Current password is incorrect"}), 401

        # Update password
        new_hashed_password = generate_password_hash(data['new_password'])
        cursor.execute("""
            UPDATE users 
            SET password = %s
            WHERE email = %s
        """, (new_hashed_password, session['user_email']))
        conn.commit()
        
        return jsonify({"message": "Password updated successfully"}), 200
        
    except Exception as e:
        current_app.logger.error(f"Password update error: {str(e)}")
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- DELETE PROFILE -------------------
@auth_bp.route('/profile', methods=['DELETE'])
def delete_profile():
    if 'user_email' not in session:
        return jsonify({"error": "Unauthorized - please login first"}), 401

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get user info by email
        cursor.execute("SELECT id, profile_picture FROM users WHERE email = %s", (session['user_email'],))
        user = cursor.fetchone()

        if not user:
            return jsonify({"error": "User not found"}), 404

        user_id = user['id']

        # Get all order IDs for this user
        cursor.execute("SELECT id FROM orders WHERE user_id = %s", (user_id,))
        orders = cursor.fetchall()
        order_ids = [order['id'] for order in orders]

        if order_ids:
            # Delete from order_items where order_id in user's orders
            format_strings = ','.join(['%s'] * len(order_ids))
            cursor.execute(f"DELETE FROM order_items WHERE order_id IN ({format_strings})", tuple(order_ids))

            # Delete orders for this user
            cursor.execute("DELETE FROM orders WHERE user_id = %s", (user_id,))

        # Delete profile picture file if exists
        if user['profile_picture']:
            try:
                profile_pic_path = os.path.join(UPLOAD_FOLDER, user['profile_picture'])
                if os.path.exists(profile_pic_path):
                    os.remove(profile_pic_path)
            except OSError as e:
                current_app.logger.error(f"Error deleting profile picture: {str(e)}")

        # Delete user from users table
        cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))

        conn.commit()

        # Clear user session
        session.clear()

        return jsonify({"message": "Profile deleted successfully"}), 200

    except Exception as e:
        current_app.logger.error(f"Profile deletion error: {str(e)}")
        return jsonify({"error": str(e)}), 500

    finally:
        cursor.close()
        conn.close()


