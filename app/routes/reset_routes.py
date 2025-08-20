from flask import Blueprint, request, jsonify, url_for, render_template
from app.models import get_db_connection
from send_email import send_password_reset_email
from werkzeug.security import generate_password_hash

import hashlib
import secrets

reset_bp = Blueprint('reset', __name__, url_prefix="/api/reset")

@reset_bp.route('/request', methods=['POST'])
def request_password_reset():
    email = request.json.get('email')
    if not email:
        return jsonify({"error": "Email required"}), 400

    token = secrets.token_urlsafe(32)

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Get the user's name using the provided email
        cursor.execute("SELECT name FROM users WHERE email = %s", (email,))
        result = cursor.fetchone()

        if not result:
            return jsonify({"error": "Email not found"}), 404

        user_name = result[0].capitalize()  # Capitalize first letter of name

        # Save the reset token
        cursor.execute("UPDATE users SET reset_token = %s WHERE email = %s", (token, email))
        conn.commit()

        # Generate full reset URL
        reset_link = url_for('reset.reset_password', token=token, _external=True)

        # Send password reset email with user name
        send_password_reset_email(email, user_name, reset_link)

        return jsonify({"message": "Password reset link sent to your email"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()


@reset_bp.route('/password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if request.method == 'GET':
        # Serve HTML page with form for resetting the password
        return render_template('reset_password.html', token=token)

    elif request.method == 'POST':
        data = request.form  # Get form data instead of JSON
        new_password = data.get("password")
        confirm_password = data.get("confirm_password")

        if not new_password or not confirm_password:
            return jsonify({"error": "Both password fields are required"}), 400
        if new_password != confirm_password:
            return jsonify({"error": "Passwords do not match"}), 400

        
        hashed_password = generate_password_hash(new_password)

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET password = %s, reset_token = NULL WHERE reset_token = %s",
                           (hashed_password, token))
            conn.commit()

            if cursor.rowcount == 0:
                 return render_template('reset_password.html', error="Invalid or expired token. Please request a new password reset email.")


            return render_template('reset_success.html')
        except Exception as e:
            return jsonify({"error": str(e)}), 500
        finally:
            cursor.close()
            conn.close()
