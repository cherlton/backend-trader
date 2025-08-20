import smtplib
from email.message import EmailMessage
import os
from datetime import datetime, timedelta
from app.models import get_db_connection  # Assuming you have this DB connection helper

def send_order_notifications(order_id, track_url):
    """Send notifications to both buyer and seller when an order is placed"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get order details
        cursor.execute("""
            SELECT o.id, o.total, o.status, o.created_at,
                   u.email as buyer_email, u.name as buyer_name,
                   r.email as recipient_email, r.first_name as recipient_name,
                   b.id as book_id, b.name as book_name, b.image_path,
                   b.uploader_email as seller_email
            FROM orders o
            JOIN users u ON o.user_id = u.id
            JOIN recipients r ON o.recipient_id = r.id
            JOIN order_items oi ON o.id = oi.order_id
            JOIN books b ON oi.book_id = b.id
            WHERE o.id = %s
        """, (order_id,))
        order = cursor.fetchone()
        
        if not order:
            print(f"Order {order_id} not found")
            return False

        # Extract seller name from email if not available
        seller_name = order['seller_email'].split('@')[0].split('.')[0].capitalize()
        
        # Send email to seller
        send_seller_notification(
            seller_email=order['seller_email'],
            seller_name=seller_name,
            book_id=order['book_id'],
            book_name=order['book_name'],
            buyer_name=order['buyer_name']
        )
        
        # Send email to buyer
        send_buyer_confirmation(
            recipient_email=order['recipient_email'],
            buyer_name=order['recipient_name'],
            track_url=track_url,
            book_name=order['book_name'],
            order_id=order['id']
        )
        
        return True
        
    except Exception as e:
        print(f"Error sending order notifications: {str(e)}")
        return False
    finally:
        cursor.close()
        conn.close()

def send_seller_notification(seller_email, seller_name, book_id, book_name, buyer_name):
    """Send notification to seller that their book has been purchased"""
    EMAIL_ADDRESS = os.getenv("EMAIL_USER")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASS")

    msg = EmailMessage()
    msg['Subject'] = f'📚 Your Book "{book_name}" Has Been Purchased!'
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = seller_email
    msg.set_content(f"""Hi {seller_name.capitalize()},

Your book "{book_name}" (ID: {book_id}) has been purchased by {buyer_name.capitalize()}!

Next Steps:
- Prepare the book for collection
- A courier will contact you within the next 7 business days to arrange collection
- Please have the book ready when the courier arrives

Thank you for using Textbook Trader!
""")

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(msg)
            print(f"Seller notification sent to {seller_email}")
    except Exception as e:
        print(f"Email send error (seller notification): {str(e)}")

def send_buyer_confirmation(recipient_email, buyer_name, track_url, book_name, order_id):
    """Send confirmation email to buyer"""
    EMAIL_ADDRESS = os.getenv("EMAIL_USER")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASS")

    msg = EmailMessage()
    msg['Subject'] = f'📚 Order Confirmation - {book_name}'
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = recipient_email
    msg.set_content(f"""Hi {buyer_name.capitalize()},

Thank you for your order of "{book_name}" (Order #: {order_id}).

Your order has been received and the seller has been notified. 

Delivery Timeline:
1. The seller will prepare your book for collection
2. A courier will collect the book within 7 business days
3. You will receive another email with the exact delivery date once the book is collected

Track your order here:
{track_url}

Thank you for using Textbook Trader!
""")

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(msg)
            print(f"Buyer confirmation sent to {recipient_email}")
    except Exception as e:
        print(f"Email send error (buyer confirmation): {str(e)}")

def send_delivery_update(recipient_email, recipient_name, book_name, delivery_date):
    """Send delivery date confirmation to buyer"""
    EMAIL_ADDRESS = os.getenv("EMAIL_USER")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASS")

    formatted_date = delivery_date.strftime("%A, %B %d, %Y")
    
    msg = EmailMessage()
    msg['Subject'] = f'📦 Delivery Scheduled - {book_name}'
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = recipient_email
    msg.set_content(f"""Hi {recipient_name.capitalize()},

Great news! Your book "{book_name}" has been collected by our courier and is on its way to you.

Expected Delivery Date: {formatted_date}

Please ensure someone will be available to receive the package on this date.

Thank you for using Textbook Trader!
""")

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(msg)
            print(f"Delivery update sent to {recipient_email}")
    except Exception as e:
        print(f"Email send error (delivery update): {str(e)}")