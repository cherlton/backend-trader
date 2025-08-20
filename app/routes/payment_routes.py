from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
import urllib.parse
import os
from dotenv import load_dotenv
load_dotenv()


payment_bp = Blueprint("payment", __name__)

# Replace with your actual PayFast merchant credentials
PAYFAST_MERCHANT_ID = os.getenv("PAYFAST_MERCHANT_ID")
PAYFAST_MERCHANT_KEY = os.getenv("PAYFAST_MERCHANT_KEY")
PAYFAST_RETURN_URL = os.getenv("PAYFAST_RETURN_URL", "http://localhost:5000/api/payment/success")
PAYFAST_CANCEL_URL = os.getenv("PAYFAST_CANCEL_URL", "http://localhost:5000/api/payment/cancel")
PAYFAST_NOTIFY_URL = os.getenv("PAYFAST_NOTIFY_URL", "http://localhost:5000/api/payment/notify")

@payment_bp.route("/payment/initiate", methods=["POST"])
@login_required
def initiate_payment():
    data = request.json
    amount = float(data.get("amount", 0))
    item_name = data.get("item_name")
    book_id = data.get("book_id")
    card_number = data.get("card_number", "")
    cvv = data.get("cvv", "")
    account_number = data.get("account_number", "")

    # Validate inputs
    if not (amount and item_name and book_id and card_number and cvv and account_number):
        return jsonify({"error": "All fields are required"}), 400

    if not card_number.isdigit() or len(card_number) != 16:
        return jsonify({"error": "Invalid card number"}), 400

    if not cvv.isdigit() or len(cvv) != 3:
        return jsonify({"error": "Invalid CVV"}), 400

    if not account_number.isdigit() or len(account_number) < 6:
        return jsonify({"error": "Invalid account number"}), 400

    # Proceed with normal logic...
    book = Book.query.filter_by(id=book_id).first()
    if not book:
        return jsonify({"error": "Book not found"}), 404

    seller_email = book.uploader_email
    seller_user = User.query.filter_by(email=seller_email).first()
    seller_name = seller_user.name if seller_user else "Seller"
    buyer_email = current_user.email
    buyer_name = current_user.name

    track_url = f"http://localhost:5173/track-order?book_id={book.id}"
    action_url = f"http://localhost:5173/manage-order?book_id={book.id}"

    payload = {
        "merchant_id": PAYFAST_MERCHANT_ID,
        "merchant_key": PAYFAST_MERCHANT_KEY,
        "return_url": PAYFAST_RETURN_URL,
        "cancel_url": PAYFAST_CANCEL_URL,
        "notify_url": PAYFAST_NOTIFY_URL,
        "amount": "%.2f" % amount,
        "item_name": item_name,
        "email_address": buyer_email
    }

    # Log fake payment info
    print("🔒 Simulated payment with:")
    print(f"Card: {card_number}, CVV: {cvv}, Account: {account_number}")

    # Send emails
    send_buyer_order_email(buyer_email, buyer_name, track_url)
    send_seller_action_email(seller_email, seller_name, action_url)

    query_string = urlencode(payload)
    redirect_url = f"https://sandbox.payfast.co.za/eng/process?{query_string}"
    return jsonify({"redirect_url": redirect_url})


@payment_bp.route("/payment/success")
def payment_success():
    return jsonify({"message": "Payment successful!"})


@payment_bp.route("/payment/cancel")
def payment_cancel():
    return jsonify({"message": "Payment cancelled"})


@payment_bp.route("/payment/notify", methods=["POST"])
def payment_notify():
    # IPN verification from PayFast goes here (optional)
    return "Notification received", 200
