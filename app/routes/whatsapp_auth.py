
import traceback
import os
from flask import Blueprint, jsonify, request
from twilio.rest import Client
from dotenv import load_dotenv
from app.routes.database import get_db_connection

# Load environment variables from .env file
load_dotenv()

# Twilio Configuration from .env
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_SERVICE_SID = os.getenv('TWILIO_SERVICE_SID')
TWILIO_PHONE_NUMBER = os.getenv('TWILIO_PHONE_NUMBER')

# Initialize Twilio client
client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

wa_bp = Blueprint('whatsapp_auth', __name__, url_prefix="/api/auth/whatsapp")

# Route to send OTP after login
def send_otp_after_login():
    email = request.json.get('email')
    phone_number = request.json.get('phone_number')  # e.g., whatsapp:+27821234567

    if not email or not phone_number:
        return jsonify({"message": "Email and phone number are required"}), 400

    try:
        # Strip prefix to compare only the number
        plain_number = phone_number.replace("whatsapp:", "")

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()

        if not user:
            return jsonify({"message": "User not found"}), 404

        registered_number = user['cell']
        if not plain_number.endswith(registered_number[-4:]) or plain_number != registered_number:
            return jsonify({"message": "Phone number does not match the registered number"}), 403

        # Send OTP via Twilio to the WhatsApp number
        verification = client.verify.services(TWILIO_SERVICE_SID) \
            .verifications.create(to=phone_number, channel='whatsapp')

        return jsonify({"message": "OTP sent to WhatsApp"}), 200
    except Exception as e:
        return jsonify({"message": str(e)}), 500

# Route to verify OTP
@wa_bp.route('/verify', methods=['POST'])
def verify_otp():
    phone_number = request.json.get('phone_number')
    otp = request.json.get('otp')

    if not phone_number or not otp:
        return jsonify({"message": "Phone number and OTP are required"}), 400

    try:
        # Verify OTP via Twilio
        verification_check = client.verify.services(TWILIO_SERVICE_SID) \
            .verification_checks.create(to=phone_number, code=otp)

        if verification_check.status == 'approved':
            return jsonify({"message": "OTP verified successfully. Login complete!"}), 200
        else:
            return jsonify({"message": "Invalid OTP"}), 400
    except Exception as e:

        print("Exception in send_otp_after_login:", traceback.format_exc())
        return jsonify({"message": "Failed to send OTP", "details": str(e)}), 500

