from flask import Blueprint, request, jsonify, current_app
from email.message import EmailMessage
import smtplib
import os

support_bp = Blueprint('support', __name__, url_prefix='/api/support')

@support_bp.route('/request', methods=['POST'])
def send_support_request():
    data = request.get_json()
    user_email = data.get('user_email')
    user_name = data.get('user_name')
    user_query = data.get('user_query')

    if not user_email or not user_name or not user_query:
        return jsonify({"error": "All fields are required."}), 400

    EMAIL_ADDRESS = os.getenv("EMAIL_USER")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASS")
    SUPPORT_TEAM_EMAIL = os.getenv("SUPPORT_TEAM_EMAIL") or EMAIL_ADDRESS

    # Email to Support Team
    support_msg = EmailMessage()
    support_msg['Subject'] = f'🆘 New Support Request from {user_name.capitalize()}'
    support_msg['From'] = EMAIL_ADDRESS
    support_msg['To'] = SUPPORT_TEAM_EMAIL

    support_msg.set_content(f"""\
Hi Support Team,

You have received a new support request.

From: {user_name} <{user_email}>

Query:
{user_query}

Please respond as soon as possible — remember we promise 24 Hour Support!

Cheers,
Textbook Trader Support System
""")

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as smtp:
            smtp.starttls()
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(support_msg)
            current_app.logger.info("Support request sent to support team.")
    except Exception as e:
        current_app.logger.error(f"Email send error (support request): {str(e)}")
        return jsonify({"error": "Failed to send support request."}), 500

    # Confirmation email back to user
    confirmation_msg = EmailMessage()
    confirmation_msg['Subject'] = '✅ We Received Your Support Request'
    confirmation_msg['From'] = EMAIL_ADDRESS
    confirmation_msg['To'] = user_email

    confirmation_msg.set_content(f"""\
Hi {user_name.capitalize()},

Thanks for reaching out to us. We’ve received your support request and one of our team members will get back to you within 24 hours.

Your Query:
{user_query}

If you need to add anything, just reply to this email.

Warm regards,
Textbook Trader Support Team
Call: 065 242 1927
""")

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as smtp:
            smtp.starttls()
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(confirmation_msg)
            current_app.logger.info("Confirmation email sent to user.")
    except Exception as e:
        current_app.logger.error(f"Email send error (support confirmation): {str(e)}")
        return jsonify({"error": "Failed to send confirmation email."}), 500

    return jsonify({"message": "Support request sent successfully!"}), 200
