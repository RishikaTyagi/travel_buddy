import json
import os
import random
import requests
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

DATA_DIR = os.path.join(os.path.dirname(__file__), 'offlineData')

# API Keys
PEXELS_API_KEY = os.environ.get("PEXELS_API_KEY")
UNSPLASH_ACCESS_KEY = os.environ.get("UNSPLASH_ACCESS_KEY")

def get_unsplash_image(query):
    try:
        url = f"https://api.unsplash.com/search/photos?query={query}&client_id={UNSPLASH_ACCESS_KEY}&per_page=1"
        response = requests.get(url, timeout=5).json()
        if response.get('results') and len(response['results']) > 0:
            return response['results'][0]['urls']['regular']
    except Exception as e:
        print(f"Unsplash error: {e}")
    return "https://images.unsplash.com/photo-1488646953014-85cb44e25828" # Default travel image

def get_pexels_image(query):
    try:
        url = f"https://api.pexels.com/v1/search?query={query}&per_page=1"
        headers = {"Authorization": PEXELS_API_KEY}
        response = requests.get(url, headers=headers, timeout=5).json()
        if response.get('photos') and len(response['photos']) > 0:
            return response['photos'][0]['src']['large']
    except Exception as e:
        print(f"Pexels error: {e}")
    return "https://images.unsplash.com/photo-1488646953014-85cb44e25828" # Default travel image

def get_osrm_distance(start_coords, end_coords):
    # start_coords/end_coords should be (lat, lon)
    try:
        url = f"http://router.project-osrm.org/route/v1/driving/{start_coords[1]},{start_coords[0]};{end_coords[1]},{end_coords[0]}?overview=false"
        response = requests.get(url, timeout=5).json()
        if response.get('routes'):
            return response['routes'][0]['distance'] / 1000 # KM
    except Exception as e:
        print(f"OSRM error: {e}")
    return 5.0 # Fallback 5km

def calculate_transport_cost(distance, mode, people):
    rates = {
        'Auto': 15,
        'Cab': 25,
        'Walking': 0,
        'Public': 10
    }
    cost_per_km = rates.get(mode, 15)
    return distance * cost_per_km * people

def get_place_image(name, city):
    return get_unsplash_image(f"{name}")

def get_stay_image(acc_type, city):
    return get_pexels_image(f"{acc_type} {city}")

def get_food_image(restaurant, city):
    return get_pexels_image(f"{restaurant}")

def load_data():
    with open(os.path.join(DATA_DIR, 'places.json'), 'r', encoding='utf-8') as f:
        places_data = json.load(f)
    with open(os.path.join(DATA_DIR, 'stay.json'), 'r', encoding='utf-8') as f:
        stay_data = json.load(f)
    with open(os.path.join(DATA_DIR, 'food.json'), 'r', encoding='utf-8') as f:
        food_data = json.load(f)
    return places_data, stay_data, food_data

def parse_cost(cost_str):
    # Parses something like "500 - 5000" or "?400 - 500" into an average int cost.
    if isinstance(cost_str, int) or isinstance(cost_str, float):
        return int(cost_str)
    cost_str = str(cost_str).replace('?', '').replace('INR', '').replace(',', '').strip()
    parts = cost_str.split('-')
    if not parts or not parts[0].strip():
        return 0
    try:
        lower = int(parts[0].strip())
        return lower
    except ValueError:
        return 0

def get_coords(item):
    lat = item.get("Latitude")
    lon = item.get("Longitude")
    if lat and lon:
        try:
            return (float(lat), float(lon))
        except:
            pass
    return None

def calculate_budget(places, stay, food, days, people, transport_cost=0):
    places_cost = sum([p.get('Entrance Fee in INR', 0) for p in places]) * people
    stay_cost = parse_cost(stay.get('Accomdation_Cost', 0)) * days * people if stay else 0
    food_cost = sum([f.get('Price', 0) for f in food]) * people
    return places_cost + stay_cost + food_cost + transport_cost

def generate_city_data_with_gemini(city, days, people):
    places_needed = days * 3
    food_needed = days * 3
    prompt = f"""
    Provide travel data for {city}.
    Return ONLY a valid JSON object. NO markdown, NO codeblocks like ```json .
    {{
        "places": [
            {{"Name": "Place 1", "Type": "Monument", "time needed to visit in hrs": 2, "Entrance Fee in INR": 50, "Latitude": 20.0, "Longitude": 70.0, "City": "{city}", "Google review rating": 4.5}}
        ],
        "stays": [
            {{"Accomadation_Type": "Hotel", "Accomdation_Cost": 2000, "Latitude": 20.1, "Longitude": 70.1, "City": "{city}"}}
        ],
        "food": [
            {{"Restaurant": "Cafe 1", "Price": 300, "Latitude": 20.2, "Longitude": 70.2, "City": "{city}", "Avg ratings": 4.0}}
        ]
    }}
    Provide {places_needed} places, 5 stays, and {food_needed} food options. Make sure Latitude and Longitude are realistic for {city}.
    """
    model = genai.GenerativeModel("gemini-1.5-pro")
    try:
        res = model.generate_content(prompt)
        text = res.text.strip()
        if text.startswith("```json"):
            text = text[7:-3]
        elif text.startswith("```"):
            text = text[3:-3]
        return json.loads(text)
    except Exception as e:
        print("Gemini error:", e)
        return {"places": [], "stays": [], "food": []}

def generate_itinerary(city, days, people, budget, preferences=None, preferred_stay_type=None):
    if preferences is None:
        preferences = []
    
    places_data, stay_data, food_data = load_data()
    
    places_needed = days * 3
    food_meals_needed = days * 3
    
    city_places = [p for p in places_data if str(p.get('City', '')).lower() == city.lower()]
    city_stays = [s for s in stay_data if str(s.get('City', '')).lower() == city.lower()]
    city_food = [f for f in food_data if str(f.get('City', '')).lower() == city.lower()]

    # Use Gemini if city is missing or lacking enough data
    if len(city_places) < places_needed or len(city_food) < food_meals_needed:
        gemini_data = generate_city_data_with_gemini(city, days, people)
        if gemini_data.get('places'): city_places.extend(gemini_data['places'])
        if gemini_data.get('stays'): city_stays.extend(gemini_data['stays'])
        if gemini_data.get('food'): city_food.extend(gemini_data['food'])

    # Sort places by preference first, then rating
    def sort_places_key(p):
        is_pref = 1 if p.get('Type', '').lower() in [pref.lower() for pref in preferences] else 0
        rating = p.get('Google review rating', 0)
        return (is_pref, rating)
        
    city_places.sort(key=sort_places_key, reverse=True)
    
    if not city_stays:
        city_stays = [{'City': city, 'Accomadation_Type': 'Hotel', 'Accomdation_Cost': '2500'}]
    
    if preferred_stay_type:
        filtered_stays = [s for s in city_stays if str(s.get('Accomadation_Type', '')).lower() == preferred_stay_type.lower()]
        if filtered_stays:
            city_stays = filtered_stays
    
    selected_stay = sorted(city_stays, key=lambda x: parse_cost(x.get('Accomdation_Cost', 0)))[0]

    if not city_food:
        city_food = [{'Restaurant': f'Local Cafe', 'Price': 200, 'Avg ratings': 4.0}]
    else:
        city_food.sort(key=lambda x: x.get('Avg ratings', 0), reverse=True)

    selected_places = city_places[:places_needed]
    
    # Build a shuffled pool of all available food for this city
    # This will be consumed day-by-day so each day gets unique options
    food_pool = city_food[:]
    random.shuffle(food_pool)
    food_pool_cycle = food_pool  # We'll pop from this or cycle it

    # Prepare an estimated food sample for budget check (pre-day-loop)
    all_food_sample = food_pool_cycle[:food_meals_needed] if len(food_pool_cycle) >= food_meals_needed else food_pool_cycle[:]
    while len(all_food_sample) < food_meals_needed:
        all_food_sample.append(random.choice(city_food))

    total_cost = calculate_budget(selected_places, selected_stay, all_food_sample, days, people)
    
    # Budget Optimization (Drop expensive stuff if > budget)
    while total_cost > budget:
        modified = False
        
        # Try replacing stay first
        cheaper_stays = [s for s in city_stays if parse_cost(s.get('Accomdation_Cost', 0)) < parse_cost(selected_stay.get('Accomdation_Cost', 0))]
        if cheaper_stays:
            selected_stay = cheaper_stays[0]
            modified = True
        else:
            # Try replacing expensive food
            max_food = max(all_food_sample, key=lambda f: f.get('Price', 0), default=None)
            if max_food:
                cheaper_foods = [f for f in city_food if f.get('Price', 0) < max_food.get('Price', 0)]
                if cheaper_foods:
                    idx = all_food_sample.index(max_food)
                    all_food_sample[idx] = cheaper_foods[0]
                    modified = True

        if not modified:
            # Try removing expensive places
            max_place = max(selected_places, key=lambda p: p.get('Entrance Fee in INR', 0), default=None)
            if max_place and max_place.get('Entrance Fee in INR', 0) > 0:
                selected_places.remove(max_place)
                modified = True
                
        if not modified:
            break
            
        total_cost = calculate_budget(selected_places, selected_stay, all_food_sample, days, people)

    # Distribute the final selected items by Day and calculate transport
    itinerary = []
    
    place_idx = 0
    # Food pool: rebuild a fresh shuffled pool to consume day by day
    daily_food_pool = city_food[:]
    random.shuffle(daily_food_pool)
    used_food_ids = set()

    for p in selected_places:
        p['image_url'] = get_place_image(p.get('Name', ''), p.get('City', city))
        p['safe_name'] = p.get('Name', '').replace("'", "")
    
    selected_stay['image_url'] = get_stay_image(selected_stay.get('Accomadation_Type', ''), city)
    
    total_transport_cost = 0
    places_per_day = max(1, len(selected_places) // days)
    extra_places = len(selected_places) % days

    for d in range(days):
        day_places = []
        day_food = []
        
        places_for_this_day = places_per_day + (1 if d < extra_places else 0)
        for _ in range(places_for_this_day):
            if place_idx < len(selected_places):
                day_places.append(selected_places[place_idx])
                place_idx += 1
        
        # Pick 3 unique restaurants for this day from the pool
        # Try to avoid re-using restaurants already used on previous days
        day_food_picked = []
        attempts = 0
        pool_copy = [f for f in daily_food_pool if f.get('ID', f.get('Restaurant','')) not in used_food_ids]
        if len(pool_copy) < 3:
            # Pool nearly exhausted, allow repeats but reshuffle
            pool_copy = city_food[:]
            random.shuffle(pool_copy)
        
        for item in pool_copy:
            if len(day_food_picked) >= 3:
                break
            item_id = item.get('ID', item.get('Restaurant', ''))
            used_food_ids.add(item_id)
            item['image_url'] = get_food_image(item.get('Restaurant', ''), item.get('City', city))
            item['safe_name'] = item.get('Restaurant', '').replace("'", "")
            day_food_picked.append(item)
        
        day_food = day_food_picked

        day_distance = 0
        transport_mode = random.choice(['Auto', 'Cab', 'Public'])
        current_loc = get_coords(selected_stay)
        
        sequence = []
        for i in range(max(len(day_places), len(day_food))):
            if i < len(day_places): sequence.append(day_places[i])
            if i < len(day_food): sequence.append(day_food[i])
            
        for item in sequence:
            item_loc = get_coords(item)
            if current_loc and item_loc:
                day_distance += get_osrm_distance(current_loc, item_loc)
            else:
                day_distance += 5.0 # Fallback 5km
            current_loc = item_loc if item_loc else current_loc
            
        end_loc = get_coords(selected_stay)
        if current_loc and end_loc:
            day_distance += get_osrm_distance(current_loc, end_loc)
        else:
            day_distance += 5.0
            
        day_transport_cost = calculate_transport_cost(day_distance, transport_mode, people)
        total_transport_cost += day_transport_cost
                
        itinerary.append({
            'day': d + 1,
            'places': day_places,
            'food': day_food,
            'transport': {
                'mode': transport_mode,
                'distance_km': round(day_distance, 1),
                'cost': round(day_transport_cost)
            }
        })

    total_cost = calculate_budget(selected_places, selected_stay, all_food_sample, days, people, total_transport_cost)

    # Budget info
    budget_status = "Within Budget"
    if total_cost > budget:
        budget_status = f"Over Budget by ₹{round(total_cost - budget)}"
    elif total_cost > budget * 0.9:
        budget_status = "Near Limit"

    places_cost = sum([p.get('Entrance Fee in INR', 0) for p in selected_places]) * people
    stay_cost = parse_cost(selected_stay.get('Accomdation_Cost', 0)) * days * people
    food_cost = sum([f.get('Price', 0) for f in all_food_sample]) * people

    return {
        'status': budget_status,
        'total_cost': total_cost,
        'per_person_cost': total_cost / people if people > 0 else 0,
        'breakdown': {
            'places_cost': places_cost,
            'stay_cost': stay_cost,
            'food_cost': food_cost,
            'transport_cost': round(total_transport_cost)
        },
        'stay': selected_stay,
        'itinerary': itinerary,
        'warning': f"Note: Only {len(selected_places)} places available offline for {days} days." if len(selected_places) < (days * 2) else ""
    }

def get_alternatives(city, current_item_name, item_type):
    # Helper for the UI to fetch alternative places/food/stay
    places_data, stay_data, food_data = load_data()
    if item_type == 'place':
        alts = [p for p in places_data if str(p.get('City', '')).lower() == city.lower() and p.get('Name') != current_item_name]
        alts = alts[:5] # Limit search
        for a in alts:
            a['image_url'] = get_place_image(a.get('Name', ''), city)
            a['safe_name'] = a.get('Name', '').replace("'", "")
        return alts
    elif item_type == 'food':
        alts = [f for f in food_data if str(f.get('City', '')).lower() == city.lower() and f.get('Restaurant') != current_item_name]
        alts = alts[:5]
        for a in alts:
            a['image_url'] = get_food_image(a.get('Restaurant', ''), city)
            a['safe_name'] = a.get('Restaurant', '').replace("'", "")
        return alts
    elif item_type == 'stay':
        # current_item_name can be Type or combined. We'll match Accomadation_Type
        alts = [s for s in stay_data if str(s.get('City', '')).lower() == city.lower() and s.get('Accomadation_Type') != current_item_name]
        alts = alts[:5]
        if not alts:
            fallback_types = [
                {'City': city, 'Accomadation_Type': 'Hotel', 'Accomdation_Cost': '2500'},
                {'City': city, 'Accomadation_Type': 'GuestHouse', 'Accomdation_Cost': '1500'},
                {'City': city, 'Accomadation_Type': 'Homestay', 'Accomdation_Cost': '800'},
                {'City': city, 'Accomadation_Type': 'Luxury Camps', 'Accomdation_Cost': '3500'},
                {'City': city, 'Accomadation_Type': 'Boutique Hotel', 'Accomdation_Cost': '5000'}
            ]
            alts = [s for s in fallback_types if s.get('Accomadation_Type') != current_item_name]
            
        for a in alts:
            a['image_url'] = get_stay_image(a.get('Accomadation_Type', ''), city)
        return alts
    return []
