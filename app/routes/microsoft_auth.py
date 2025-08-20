from flask import Blueprint, jsonify, url_for, current_app
from app import oauth
from app.models import get_db_connection
from werkzeug.utils import secure_filename
import hashlib
import os
import requests

UPLOAD_FOLDER = "uploads/"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ms_bp = Blueprint('microsoft_auth', __name__, url_prefix="/api/auth/microsoft")

@ms_bp.route('/login')
def microsoft_login():
    redirect_uri = url_for('microsoft_auth.microsoft_callback', _external=True)
    print("Registered OAuth clients:", oauth._clients.keys())

    return oauth.microsoft.authorize_redirect(redirect_uri)

@ms_bp.route('/callback')

def microsoft_callback():
    token = oauth.microsoft.authorize_access_token()
    user_data = oauth.microsoft.get('me').json()

    email = user_data.get("mail") or user_data.get("userPrincipalName")
    name = user_data.get("givenName")
    surname = user_data.get("surname")
    profile_picture_url = 'https://graph.microsoft.com/v1.0/me/photo/$value'
    phone = user_data.get("mobilePhone")

    # Try to get the profile picture (optional)
    filename = None
    try:
        response = oauth.microsoft.get('me/photo/$value')
        if response.status_code == 200:
            from werkzeug.utils import secure_filename
            import os

            UPLOAD_FOLDER = "uploads/"
            os.makedirs(UPLOAD_FOLDER, exist_ok=True)

            filename = secure_filename(f"{email}_profile.jpg")
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            with open(filepath, "wb") as f:
                f.write(response.content)
    except Exception as e:
        current_app.logger.warning(f"Could not fetch profile picture: {str(e)}")

    # Save to database
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check if user already exists
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        existing = cursor.fetchone()

        if not existing:
            # Insert new Microsoft user
            cursor.execute("""
                INSERT INTO users (name, surname, email, cell, profile_picture)
                VALUES (%s, %s, %s, %s, %s)
            """, (name, surname, email, "", filename))
            conn.commit()

        cursor.close()
        conn.close()

        return jsonify({
            "message": "Microsoft login successful",
            "email": email,
            "name": name,
            "surname": surname,
            "profile_picture": filename
        })
    except Exception as e:
        current_app.logger.error(f"DB error: {str(e)}")
        return jsonify({"error": "Database error"}), 500
        
