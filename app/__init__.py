from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from authlib.integrations.flask_client import OAuth
from app.config import Config
import os

# Initialize extensions
db = SQLAlchemy()
login_manager = LoginManager()
oauth = OAuth()

# Secret key configuration
secret_key = os.getenv("FLASK_SECRET_KEY", "temporary-secret")

# OAuth config
def configure_oauth(app):
    oauth.init_app(app)
    oauth.register(
        name='microsoft',
        client_id='9418e725-74d9-40ae-a9ce-e7c21dad1168',
        client_secret='5baaa5bc-e429-4947-af4a-4c8832c963e6',
        access_token_url='https://login.microsoftonline.com/common/oauth2/v2.0/token',
        authorize_url='https://login.microsoftonline.com/common/oauth2/v2.0/authorize',
        api_base_url='https://graph.microsoft.com/v1.0/',
        client_kwargs={'scope': 'User.Read'}
    )

def create_app():
    app = Flask(__name__, template_folder='app/templates')
    app.config.from_object(Config)
    app.secret_key = secret_key
    
    db.init_app(app)
    login_manager.init_app(app)
    configure_oauth(app)

    from app.models import User
    from app import db
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register Blueprints
    from app.routes.auth_routes import auth_bp
    from app.routes.microsoft_auth import ms_bp
    from app.routes.whatsapp_auth import wa_bp
    from app.books.book_routes import book_bp
    from app.routes.cart_routes import cart_bp
    from app.routes.payment_routes import payment_bp
    from app.routes.reset_routes import reset_bp
    from app.delivery.delivery import checkout_bp
    from app.receipient.rec import recipient_bp
    from app.orders.order import order_bp
    from app.routes.courier_auth import courier_auth_bp
    from app.courier.courier_api import courier_bp
    from app.help_email.support import support_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(ms_bp, url_prefix="/api/auth")
    app.register_blueprint(wa_bp, url_prefix="/api/auth")
    app.register_blueprint(book_bp, url_prefix="/api/books")
    app.register_blueprint(checkout_bp, url_prefix="/api/checkout")
    app.register_blueprint(cart_bp, url_prefix="/api")
    app.register_blueprint(payment_bp, url_prefix="/api")
    app.register_blueprint(reset_bp, url_prefix="/api/reset")
    app.register_blueprint(order_bp, url_prefix="/api/orders")
    app.register_blueprint(recipient_bp, url_prefix="/api/recipients")
    app.register_blueprint(courier_auth_bp, url_prefix="/api/courier/auth")
    app.register_blueprint(courier_bp, url_prefix="/api/courier")
    app.register_blueprint(support_bp, url_prefix="/api/support")

    app.static_folder = 'static'

    return app
