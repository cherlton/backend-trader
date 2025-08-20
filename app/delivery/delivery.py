from flask import Flask, request, render_template, session, jsonify, Blueprint, current_app
from app.delivery.db_config import get_db_connection

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # Replace with a secure key in production

checkout_bp = Blueprint('checkout', __name__, url_prefix="/api/checkout")

@checkout_bp.route('/checkout', methods=['GET', 'POST'])
@checkout_bp.route('/checkout', methods=['GET', 'POST'])
def checkout():
    session['user_email'] = 'cherltonmhangwana@gmail.com'
    seller_email = session.get('user_email')

    if not seller_email:
        return jsonify({"error": "User not logged in"}), 401

    if request.method == 'POST':
        buyer = {
            'name': request.form.get('name', '').strip(),
            'surname': request.form.get('surname', '').strip(),
            'cell': request.form.get('cell', '').strip(),
            'email': request.form.get('email', '').strip(),
            'address': request.form.get('address', '').strip()
        }

        if not all(buyer.values()):
            return jsonify({"error": "All buyer fields are required"}), 400

        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM books WHERE uploader_email = %s LIMIT 1", (seller_email,))
            seller = cursor.fetchone()
        except Exception as e:
            current_app.logger.error(f"Database error during checkout: {str(e)}")
            return jsonify({"error": "Failed to fetch seller data"}), 500
        finally:
            cursor.close()
            conn.close()

        if not seller:
            return jsonify({"error": "No book found for this seller"}), 404

        return render_template(
            'delivery.html',
            buyer=buyer,
            seller=seller,
            google_api_key='AIzaSyC5UUwkB_tsMFRxZEO-_woFoVwlo-YemFc'
        )

    # GET fallback: return form HTML
    return '''
        <form method="post">
          Name: <input name="name"><br>
          Surname: <input name="surname"><br>
          Cell: <input name="cell"><br>
          Email: <input name="email"><br>
          <div class="form-section">
            <label for="autocomplete">Your Address:</label>
            <input id="autocomplete" name="address" type="text" placeholder="Start typing your address" style="width: 80%;"><br>
            <button type="button" onclick="getCurrentLocation()">Use My Current Location</button>
          </div>
          <input type="submit" value="Deliver">
        </form>
        <script>
        function getCurrentLocation() {
          if (navigator.geolocation) {
            navigator.geolocation.getCurrentPosition(async (position) => {
              const lat = position.coords.latitude;
              const lng = position.coords.longitude;
              const response = await fetch(`https://maps.googleapis.com/maps/api/geocode/json?latlng=${lat},${lng}&key=AIzaSyC5UUwkB_tsMFRxZEO-_woFoVwlo-YemFc`);
              const data = await response.json();
              if (data.results && data.results.length > 0) {
                document.getElementById("autocomplete").value = data.results[0].formatted_address;
              } else {
                alert("Could not fetch address.");
              }
            });
          } else {
            alert("Geolocation not supported.");
          }
        }
        </script>
    '''














