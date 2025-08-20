import smtplib
from email.message import EmailMessage
import os


def send_buyer_order_email(recipient_email, buyer_name, track_url):
    EMAIL_ADDRESS = os.getenv("EMAIL_USER")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASS")

    msg = EmailMessage()
    msg['Subject'] = '📚 Order Placed - Textbook Trader'
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = recipient_email
    msg.set_content(f"""Hi {buyer_name.capitalize()},

Your order has been placed and is currently pending seller acceptance.

You can track or manage your order here:
{track_url}

Thank you for using Textbook Trader!
""")

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as smtp:
            smtp.starttls()
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(msg)
            print("Order confirmation email sent to buyer.")
    except Exception as e:
        print(f"Email send error (buyer): {str(e)}")


def send_seller_action_email(seller_email, seller_name, action_url):
    EMAIL_ADDRESS = os.getenv("EMAIL_USER")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASS")

    msg = EmailMessage()
    msg['Subject'] = '📚 Action Required - Book Purchase Request'
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = seller_email
    msg.set_content(f"""Hi {seller_name.capitalize()},

A buyer has requested to purchase your book.

Please click the link below to accept or reject the request:
{action_url}

Thanks for using Textbook Trader!
""")

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as smtp:
            smtp.starttls()
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(msg)
            print("Notification email sent to seller.")
    except Exception as e:
        print(f"Email send error (seller): {str(e)}")


def send_registration_email(recipient_email, user_name):
    EMAIL_ADDRESS = os.getenv("EMAIL_USER")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASS")

    msg = EmailMessage()
    msg['Subject'] = '🎉 Welcome to Textbook Trader!'
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = recipient_email

    msg.set_content(f"""\
Hi {user_name.capitalize()},

Welcome to the Textbook Trader family! 📚✨

We’re thrilled to have you join our community of students and book lovers who believe in sharing knowledge and making textbooks more accessible to everyone.

Here’s what you can look forward to:
✅ Buy and sell textbooks with ease  
✅ Connect with other students near you  
✅ Save money while supporting sustainable learning

Thank you for choosing us — your support means the world to us!

If you ever need help, our friendly team is just an email away.

Happy trading and happy studying!

Warm regards,  
The Textbook Trader Team
""")
    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(msg)
            print("Password reset email sent successfully.")
    except Exception as e:
        print(f"Email send error (password reset): {str(e)}")

def send_password_reset_email(recipient_email, recipient_name, reset_url):
    EMAIL_ADDRESS = os.getenv("EMAIL_USER")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASS")

    msg = EmailMessage()
    msg['Subject'] = '🔐 Reset Your Textbook Trader Password'
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = recipient_email
    msg.set_content(f"""Hi {recipient_name.capitalize()},

You requested a password reset. Click the link below to reset your password:

{reset_url}

If you did not request this, please ignore this email.

Warm regards,  
Cherlton
""")

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(msg)
            print("Password reset email sent successfully.")
    except Exception as e:
        print(f"Email send error (password reset): {str(e)}")





def send_support_request_email(user_email, user_name, user_query):
    EMAIL_ADDRESS = os.getenv("EMAIL_USER")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASS")
    SUPPORT_TEAM_EMAIL = os.getenv("SUPPORT_TEAM_EMAIL") or EMAIL_ADDRESS  # fallback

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
            print("Support request sent to support team.")
    except Exception as e:
        print(f"Email send error (support request): {str(e)}")

    # Optional: Confirm receipt back to the user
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
            print("Confirmation email sent to user.")
    except Exception as e:
        print(f"Email send error (support confirmation): {str(e)}")
