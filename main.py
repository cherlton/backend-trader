from flask import Flask
from app.config import Config
from app.routes.auth_routes import auth_bp
from app.routes.whatsapp_auth import wa_bp
from app.routes.microsoft_auth import ms_bp
from app.routes.cart_routes import cart_bp
from app.routes.payment_routes import payment_bp
from app.routes.reset_routes import reset_bp
from app.books.book_routes import book_bp
from app.delivery.delivery import checkout_bp
from app.receipient.rec import recipient_bp
from app.orders.order import order_bp
from app.routes.courier_auth import courier_auth_bp
from app.courier.courier_api import courier_bp
from app.help_email.support import support_bp



import os

app = Flask(__name__, template_folder='app/templates')
app.config.from_object(Config)



# Register all blueprints (url_prefix is already set in each blueprint)
app.register_blueprint(auth_bp)
app.register_blueprint(ms_bp)
app.register_blueprint(wa_bp)
app.register_blueprint(book_bp)
app.register_blueprint(cart_bp)
app.register_blueprint(payment_bp)
app.register_blueprint(reset_bp)
app.register_blueprint(checkout_bp)
app.register_blueprint(order_bp)
app.register_blueprint(recipient_bp)
app.register_blueprint(support_bp)
app.register_blueprint(courier_auth_bp)
app.register_blueprint(courier_bp)
app.static_folder = 'static'


@app.route("/")
def home():
    return render_template("payment_form.html")

if __name__ == '__main__':
    app.run(debug=True)
