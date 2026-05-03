from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_from_directory
import os
from dotenv import load_dotenv
import google.generativeai as genai
import database
import logic_engine

load_dotenv()

# Configure Gemini
genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))

app = Flask(__name__)
app.secret_key = 'travel_buddy_super_secret_key'

# Intialize database
database.init_db()

# Serve offlineData images directly
@app.route('/images/<path:filename>')
def serve_image(filename):
    offline_data_dir = os.path.join(app.root_path, 'offlineData')
    return send_from_directory(offline_data_dir, filename)

@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('trip_input'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = database.verify_user(email, password)
        if user:
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            return redirect(url_for('trip_input'))
        else:
            return render_template('auth.html', error='Invalid email or password.')
    return render_template('auth.html')

@app.route('/register', methods=['POST'])
def register():
    name = request.form.get('name')
    email = request.form.get('email')
    phone = request.form.get('phone')
    password = request.form.get('password')
    gender = request.form.get('gender')
    age = request.form.get('age')

    if database.register_user(name, email, phone, password, gender, age):
        # Auto login after register
        user = database.verify_user(email, password)
        session['user_id'] = user['id']
        session['user_name'] = user['name']
        return redirect(url_for('trip_input'))
    else:
        return render_template('auth.html', register_error='Email already registered.')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/trip_input')
def trip_input():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    places_data, _, _ = logic_engine.load_data()
    cities = sorted(list(set(p.get('City') for p in places_data if p.get('City'))))
    return render_template('trip_input.html', name=session.get('user_name'), cities=cities)

@app.route('/result', methods=['POST'])
def result():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    city = request.form.get('city')
    days = int(request.form.get('days', 1))
    people = int(request.form.get('people', 1))
    budget = int(request.form.get('budget', 10000))
    preferences_raw = request.form.get('preferences', '')
    preferences = [p.strip() for p in preferences_raw.split(',') if p.strip()]
    stay_type = request.form.get('stay_type', '')

    itinerary_data = logic_engine.generate_itinerary(
        city, days, people, budget, preferences, stay_type
    )
    
    # Store minimal form info in session for live recalculation API usage
    session['current_trip'] = {
        'city': city,
        'days': days,
        'people': people,
        'budget': budget
    }
    
    return render_template('result.html', data=itinerary_data, params=session['current_trip'])

@app.route('/api/alternatives')
def api_alternatives():
    city = request.args.get('city')
    item_type = request.args.get('type') # 'place', 'food', 'stay'
    current_name = request.args.get('current_name')
    alts = logic_engine.get_alternatives(city, current_name, item_type)
    return jsonify(alts[:5]) # limit to 5 alternatives

@app.route('/api/recalculate', methods=['POST'])
def api_recalculate():
    req = request.json
    selected_stay = req.get('stay')
    selected_places = req.get('places')
    selected_food = req.get('food')
    
    current_trip = session.get('current_trip')
    if not current_trip:
        return jsonify({'error': 'No active trip'}), 400
        
    days = current_trip['days']
    people = current_trip['people']
    budget = current_trip['budget']
    
    # Recalculate cost
    total_cost = logic_engine.calculate_budget(selected_places, selected_stay, selected_food, days, people)
    
    places_cost = sum([p.get('Entrance Fee in INR', 0) for p in selected_places]) * people
    stay_cost = logic_engine.parse_cost(selected_stay.get('Accomdation_Cost', 0)) * days * people
    food_cost = sum([f.get('Price', 0) for f in selected_food]) * people
    
    budget_status = "Within Budget"
    if total_cost > budget:
        budget_status = f"Over Budget by ₹{total_cost - budget}"
    elif total_cost > budget * 0.9:
        budget_status = "Near Limit"
        
    return jsonify({
        'status': budget_status,
        'total_cost': total_cost,
        'per_person_cost': total_cost / people if people > 0 else 0,
        'breakdown': {
            'places_cost': places_cost,
            'stay_cost': stay_cost,
            'food_cost': food_cost
        }
    })

@app.route('/previous_trips')
def previous_trips():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('previous_trips.html', name=session.get('user_name'))

@app.route('/view_offline_trip')
def view_offline_trip():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('view_offline_trip.html', name=session.get('user_name'))

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
