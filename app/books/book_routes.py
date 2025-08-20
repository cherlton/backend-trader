from flask import Blueprint, request, jsonify, current_app, send_from_directory, session
from werkzeug.utils import secure_filename
from app.models import get_db_connection
import os
from datetime import datetime

book_bp = Blueprint('books', __name__, url_prefix='/api/books')

# ------------------- ADD BOOK -------------------
@book_bp.route('/add', methods=['POST'])
def add_book():
    user_email = session.get('user_email')
    if not user_email:
        return jsonify({"error": "Unauthorized, please login"}), 401

    name = request.form.get('name')
    category = request.form.get('category')
    price = request.form.get('price')
    area = request.form.get('area')
    image = request.files.get('image')
    video = request.files.get('video')

    if not all([name, category, price]):
        return jsonify({"error": "Name, category,area and price are required"}), 400

    image_path = None
    video_path = None

    # Directories
    image_folder = os.path.join(current_app.root_path, 'static/uploads/books/images')
    video_folder = os.path.join(current_app.root_path, 'static/uploads/books/videos')
    os.makedirs(image_folder, exist_ok=True)
    os.makedirs(video_folder, exist_ok=True)

    if image:
        filename = secure_filename(image.filename)
        image_path = f'books/images/{filename}'
        image.save(os.path.join(image_folder, filename))

    if video:
        filename = secure_filename(video.filename)
        video_path = f'books/videos/{filename}'
        video.save(os.path.join(video_folder, filename))

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO books 
            (name, category, image_path, video_path, uploader_email, uploaded_at, price, area)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            name, category, image_path, video_path, user_email,
            datetime.now(), price, area
        ))
        conn.commit()
        return jsonify({"message": "Book added successfully"}), 201
    except Exception as e:
        current_app.logger.error(f"Add book error: {str(e)}")
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- GET ALL BOOKS -------------------
@book_bp.route('/', methods=['GET'])
def get_all_books():
    user_email = session.get('user_email')
    if not user_email:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT id, name, category, image_path, video_path, 
                   uploader_email, uploaded_at, price, area 
            FROM books 
            WHERE uploader_email = %s
        """, (user_email,))
        books = cursor.fetchall()
        return jsonify(books), 200
    except Exception as e:
        current_app.logger.error(f"Fetch books error: {str(e)}")
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- SERVE MEDIA FILE -------------------
@book_bp.route('/uploads/<path:filepath>')
def serve_book_media(filepath):
    directory = os.path.join(current_app.root_path, 'static/uploads')
    full_path = os.path.join(directory, filepath)

    if not os.path.exists(full_path):
        current_app.logger.error(f"File not found: {full_path}")
        return jsonify({"error": "File not found"}), 404

    return send_from_directory(directory, filepath)
# ------------------- UPDATE BOOK -------------------
@book_bp.route('/<int:book_id>', methods=['PUT'])
def update_book(book_id):
    user_email = session.get('user_email')
    if not user_email:
        return jsonify({"error": "Unauthorized"}), 401

    name = request.form.get('name')
    category = request.form.get('category')
    price = request.form.get('price')
    area = request.form.get('area')
    new_image = request.files.get('image')
    new_video = request.files.get('video')

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Check if book exists
        cursor.execute("SELECT * FROM books WHERE id = %s", (book_id,))
        book = cursor.fetchone()
        if not book:
            return jsonify({"error": "Book not found"}), 404

        if book['uploader_email'] != user_email:
            return jsonify({"error": "Unauthorized to update this book"}), 403

        # ✅ Correct: Check if book is in any order_items
        cursor.execute("""
            SELECT COUNT(*) AS order_count 
            FROM order_items 
            WHERE book_id = %s
        """, (book_id,))
        order_info = cursor.fetchone()
        if order_info and order_info['order_count'] > 0:
            return jsonify({
                "error": "Cannot update book details,This book is currently linked to one or more active orders. To keep order history accurate, its details cannot be updated while it’s ordered.",
                "reason": "This book is currently linked to one or more active orders. To keep order history accurate, its details cannot be updated while it’s ordered."
            }), 400

        # Existing paths
        image_path = book['image_path']
        video_path = book['video_path']

        image_folder = os.path.join(current_app.root_path, 'static/uploads/books/images')
        video_folder = os.path.join(current_app.root_path, 'static/uploads/books/videos')

        # Replace image if new one is uploaded
        if new_image:
            if image_path:
                old_image = os.path.join(current_app.root_path, 'static/uploads', image_path)
                if os.path.exists(old_image):
                    os.remove(old_image)
            filename = secure_filename(new_image.filename)
            image_path = f'books/images/{filename}'
            new_image.save(os.path.join(image_folder, filename))

        # Replace video if new one is uploaded
        if new_video:
            if video_path:
                old_video = os.path.join(current_app.root_path, 'static/uploads', video_path)
                if os.path.exists(old_video):
                    os.remove(old_video)
            filename = secure_filename(new_video.filename)
            video_path = f'books/videos/{filename}'
            new_video.save(os.path.join(video_folder, filename))

        # Build dynamic SET clause
        fields = []
        values = []

        if name:
            fields.append("name = %s")
            values.append(name)
        if category:
            fields.append("category = %s")
            values.append(category)
        if price:
            fields.append("price = %s")
            values.append(price)
        if area:
            fields.append("area = %s")
            values.append(area)
        if new_image:
            fields.append("image_path = %s")
            values.append(image_path)
        if new_video:
            fields.append("video_path = %s")
            values.append(video_path)

        if not fields:
            return jsonify({"message": "No fields to update"}), 400

        query = f"UPDATE books SET {', '.join(fields)} WHERE id = %s"
        values.append(book_id)

        cursor.execute(query, values)
        conn.commit()
        return jsonify({"message": "Book updated successfully"}), 200

    except Exception as e:
        current_app.logger.error(f"Update book error: {str(e)}")
        return jsonify({"error": str(e)}), 500

    finally:
        cursor.close()
        conn.close()


# ------------------- DELETE BOOK -------------------
# ------------------- DELETE BOOK -------------------
@book_bp.route('/<int:book_id>', methods=['DELETE'])
def delete_book(book_id):
    user_email = session.get('user_email')
    if not user_email:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Find book and owner
        cursor.execute("""
            SELECT uploader_email 
            FROM books 
            WHERE id = %s
        """, (book_id,))
        book = cursor.fetchone()

        if not book:
            return jsonify({"error": "Book not found"}), 404

        if book['uploader_email'] != user_email:
            return jsonify({"error": "Unauthorized to delete this book"}), 403

        # ✅ Correct: Check if book is in any order_items
        cursor.execute("""
            SELECT COUNT(*) AS order_count 
            FROM order_items 
            WHERE book_id = %s
        """, (book_id,))
        order_info = cursor.fetchone()
        if order_info and order_info['order_count'] > 0:
            return jsonify({
                "error": "Cannot delete book due to active orders,This book is currently linked to one or more active orders. Deletion is blocked to protect order history and delivery tracking.",
                "reason": "This book is currently linked to one or more active orders. Deletion is blocked to protect order history and delivery tracking."
            }), 400

        # ✅ Soft delete only
        cursor.execute("UPDATE books SET is_active = FALSE WHERE id = %s", (book_id,))
        conn.commit()

        return jsonify({"message": "Book marked as inactive (soft deleted)"}), 200

    except Exception as e:
        current_app.logger.error(f"Delete book error: {str(e)}")
        return jsonify({"error": str(e)}), 500

    finally:
        cursor.close()
        conn.close()


@book_bp.route('/filter', methods=['GET'])
def filter_books():
    user_email = session.get('user_email')
    if not user_email:
        return jsonify({"error": "Unauthorized"}), 401

    category = request.args.get('category')
    area = request.args.get('area')
    name = request.args.get('name')

    filters = ["uploader_email = %s"]  # always filter by logged-in user
    values = [user_email]

    if category:
        filters.append("category = %s")
        values.append(category)
    if area:
        filters.append("area = %s")
        values.append(area)
    if name:
        filters.append("name = %s")
        values.append(name)

    query = "SELECT * FROM books WHERE " + " AND ".join(filters)

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, values)
        books = cursor.fetchall()
        return jsonify(books), 200
    except Exception as e:
        current_app.logger.error(f"Error retrieving books: {str(e)}")
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- GET ALL BOOKS (NO FILTER - ADMIN VIEW) -------------------
@book_bp.route('/all', methods=['GET'])
def get_all_books_no_filter():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT id, name, category, image_path, video_path, 
                   uploader_email, uploaded_at, price, area 
            FROM books
            ORDER BY uploaded_at DESC
        """)
        books = cursor.fetchall()
        return jsonify(books), 200
    except Exception as e:
        current_app.logger.error(f"Fetch all books error: {str(e)}")
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ------------------- FILTER ALL BOOKS (NO USER RESTRICTION) -------------------
@book_bp.route('/all/filter', methods=['GET'])
def filter_all_books():
    category = request.args.get('category')
    area = request.args.get('area')
    name = request.args.get('name')

    filters = []
    values = []

    if category:
        filters.append("category = %s")
        values.append(category)
    if area:
        filters.append("area = %s")
        values.append(area)
    if name:
        filters.append("name = %s")
        values.append(name)

    query = "SELECT * FROM books"
    if filters:
        query += " WHERE " + " AND ".join(filters)
    query += " ORDER BY uploaded_at DESC"

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, values)
        books = cursor.fetchall()
        return jsonify(books), 200
    except Exception as e:
        current_app.logger.error(f"Filter all books error: {str(e)}")
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()


@book_bp.route('/<int:book_id>/owner', methods=['GET'])
def get_book_owner(book_id):
    if not book_id:
        return jsonify({"error": "Invalid book ID"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Fetch the owner's details
        cursor.execute("""
            SELECT u.name, u.surname, u.email, u.cell, u.profile_picture
            FROM books b
            JOIN users u ON b.uploader_email = u.email
            WHERE b.id = %s
        """, (book_id,))
        
        owner = cursor.fetchone()

        if not owner:
            return jsonify({"error": "Owner not found"}), 404

        # Fix profile picture path if present
        profile_pic = owner.get('profile_picture')
        if profile_pic:
            owner['profile_picture'] = f"/api/auth/uploads/{profile_pic}"

        return jsonify(owner), 200

    except Exception as e:
        current_app.logger.error(f"Error fetching owner details: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
