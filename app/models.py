import mysql.connector
from flask import current_app
from flask_login import UserMixin
from datetime import datetime, timedelta
from app import db

def get_db_connection():
    return mysql.connector.connect(**current_app.config['DB_CONFIG'])

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    phone_number = db.Column(db.String(20))
    profile_picture = db.Column(db.String(255))

class Book(db.Model):
    __tablename__ = 'books'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(255), nullable=False)
    area = db.Column(db.String(255), nullable=False)
    image = db.Column(db.String(255), nullable=False)
    video = db.Column(db.String(255), nullable=True)

class CartItem(db.Model):
    __tablename__ = 'cart_items'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False)

    user = db.relationship('User', backref='cart_items')
    book = db.relationship('Book', backref='cart_items')
