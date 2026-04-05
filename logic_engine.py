import json
import os
import random

DATA_DIR = os.path.join(os.path.dirname(__file__), 'offlineData')

try:
    PLACES_IMAGES = os.listdir(os.path.join(DATA_DIR, 'placesImage'))
except: PLACES_IMAGES = []
try:
    STAY_IMAGES = os.listdir(os.path.join(DATA_DIR, 'stayImages'))
except: STAY_IMAGES = []
try:
    RESTRO_IMAGES = os.listdir(os.path.join(DATA_DIR, 'restroImages'))
except: RESTRO_IMAGES = []

def get_place_image(name, city):
    name_img = name.replace(' ', '_') + '.jpg'
    if name_img in PLACES_IMAGES:
        return f"/images/placesImage/{name_img}"
    city_img = city.replace(' ', '_') + '.jpg'
    if city_img in PLACES_IMAGES:
        return f"/images/placesImage/{city_img}"
    if PLACES_IMAGES:
        return f"/images/placesImage/{random.choice(PLACES_IMAGES)}"
    return ""

def get_stay_image(acc_type, used_images):
    prefix = acc_type.replace(' ', '_').lower()
    matches = [img for img in STAY_IMAGES if img.lower().startswith(prefix) and img not in used_images]
    if not matches:
        matches = [img for img in STAY_IMAGES if img not in used_images]
    if matches:
        choice = random.choice(matches)
        used_images.add(choice)
        return f"/images/stayImages/{choice}"
    return ""

def get_food_image(city):
    prefix = city.replace(' ', '').lower()
    matches = [img for img in RESTRO_IMAGES if img.lower().startswith(prefix)]
    if not matches:
        matches = RESTRO_IMAGES
    if matches:
        return f"/images/restroImages/{random.choice(matches)}"
    return ""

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
    # We will use lower bound for strict budget as a starting strategy.
    if isinstance(cost_str, int) or isinstance(cost_str, float):
        return int(cost_str)
    cost_str = str(cost_str).replace('?', '').replace('INR', '').replace(',', '').strip()
    parts = cost_str.split('-')
    if not parts or not parts[0].strip():
        return 0
    try:
        lower = int(parts[0].strip())
        return lower # Use the lower bound as baseline
    except ValueError:
        return 0

def calculate_budget(places, stay, food, days, people):
    places_cost = sum([p.get('Entrance Fee in INR', 0) for p in places]) * people
    stay_cost = parse_cost(stay.get('Accomdation_Cost', 0)) * days * people if stay else 0
    food_cost = sum([f.get('Price', 0) for f in food]) * people
    return places_cost + stay_cost + food_cost

def generate_itinerary(city, days, people, budget, preferences=None, preferred_stay_type=None):
    if preferences is None:
        preferences = []
    
    places_data, stay_data, food_data = load_data()
    
    # 1. Filter places
    city_places = [p for p in places_data if str(p.get('City', '')).lower() == city.lower()]
    
    # Sort places by preference first, then rating
    def sort_places_key(p):
        is_pref = 1 if p.get('Type', '').lower() in [pref.lower() for pref in preferences] else 0
        rating = p.get('Google review rating', 0)
        return (is_pref, rating)
        
    city_places.sort(key=sort_places_key, reverse=True)
    
    # 2. Select Stay
    city_stays = [s for s in stay_data if str(s.get('City', '')).lower() == city.lower()]
    if not city_stays:
        # Fallback 5 types if city not in stay_data
        city_stays = [
            {'City': city, 'Accomadation_Type': 'Hotel', 'Accomdation_Cost': '2500'},
            {'City': city, 'Accomadation_Type': 'GuestHouse', 'Accomdation_Cost': '1500'},
            {'City': city, 'Accomadation_Type': 'Homestay', 'Accomdation_Cost': '800'},
            {'City': city, 'Accomadation_Type': 'Luxury Camps', 'Accomdation_Cost': '3500'},
            {'City': city, 'Accomadation_Type': 'Boutique Hotel', 'Accomdation_Cost': '5000'}
        ]
    
    if preferred_stay_type:
        filtered_stays = [s for s in city_stays if str(s.get('Accomadation_Type', '')).lower() == preferred_stay_type.lower()]
        if filtered_stays:
            city_stays = filtered_stays
    
    # Pick a stay (cheapest if not specified)
    selected_stay = sorted(city_stays, key=lambda x: parse_cost(x.get('Accomdation_Cost', 0)))[0]

    # 3. Filter Food
    city_food = [f for f in food_data if str(f.get('City', '')).lower() == city.lower()]
    if not city_food:
        # Fallback food
        city_food = [{'Restaurant': f'Local Cafe {i}', 'Price': 200, 'Avg ratings': 4.0, 'Food type': 'Mixed'} for i in range(1, 10)]
    else:
        city_food.sort(key=lambda x: x.get('Avg ratings', 0), reverse=True)

    # Calculate required numbers
    places_needed = days * 3
    food_meals_needed = days * 3 # 3 meals a day
    
    selected_places = city_places[:places_needed] if len(city_places) >= places_needed else city_places
    # Fill remaining required places with random duplicates if not enough places for the city (fallback for small datasets)
    
    selected_food = city_food[:food_meals_needed]
    while len(selected_food) < food_meals_needed:
        if city_food:
            selected_food.append(random.choice(city_food))
        else:
            break

    total_cost = calculate_budget(selected_places, selected_stay, selected_food, days, people)
    
    # Budget Optimization (Drop expensive stuff if > budget)
    # Simple strategy: replace expensive restaurant with cheap one, or remove expensive place
    # Keep checking
    while total_cost > budget:
        modified = False
        
        # Try replacing stay first
        cheaper_stays = [s for s in city_stays if parse_cost(s.get('Accomdation_Cost', 0)) < parse_cost(selected_stay.get('Accomdation_Cost', 0))]
        if cheaper_stays:
            selected_stay = cheaper_stays[0]
            modified = True
        else:
            # Try replacing expensive food
            max_food = max(selected_food, key=lambda f: f.get('Price', 0), default=None)
            if max_food:
                cheaper_foods = [f for f in city_food if f.get('Price', 0) < max_food.get('Price', 0)]
                if cheaper_foods:
                    idx = selected_food.index(max_food)
                    selected_food[idx] = cheaper_foods[0]
                    modified = True

        if not modified:
            # Try removing expensive places
            max_place = max(selected_places, key=lambda p: p.get('Entrance Fee in INR', 0), default=None)
            if max_place and max_place.get('Entrance Fee in INR', 0) > 0:
                selected_places.remove(max_place)
                modified = True
                
        if not modified:
            break # Can't reduce further
            
        total_cost = calculate_budget(selected_places, selected_stay, selected_food, days, people)

    # Distribute the final selected items by Day
    itinerary = []
    
    place_idx = 0
    food_idx = 0
    used_stay_images = set()

    for p in selected_places:
        p['image_url'] = get_place_image(p.get('Name', ''), p.get('City', ''))
        p['safe_name'] = p.get('Name', '').replace("'", "")
    for f in selected_food:
        f['image_url'] = get_food_image(f.get('City', ''))
        f['safe_name'] = f.get('Restaurant', '').replace("'", "")
        
    selected_stay['image_url'] = get_stay_image(selected_stay.get('Accomadation_Type', ''), used_stay_images)
    
    for d in range(days):
        day_plan = {
            'day': d + 1,
            'places': [],
            'food': []
        }
        
        # Max 3 places per day
        for _ in range(3):
            if place_idx < len(selected_places):
                day_plan['places'].append(selected_places[place_idx])
                place_idx += 1
                
        # 3 meals per day
        for _ in range(3):
            if food_idx < len(selected_food):
                day_plan['food'].append(selected_food[food_idx])
                food_idx += 1
                
        itinerary.append(day_plan)

    # Budget info
    budget_status = "Within Budget"
    if total_cost > budget:
        budget_status = f"Over Budget by ₹{total_cost - budget}"
    elif total_cost > budget * 0.9:
        budget_status = "Near Limit"

    places_cost = sum([p.get('Entrance Fee in INR', 0) for p in selected_places]) * people
    stay_cost = parse_cost(selected_stay.get('Accomdation_Cost', 0)) * days * people
    food_cost = sum([f.get('Price', 0) for f in selected_food]) * people

    return {
        'status': budget_status,
        'total_cost': total_cost,
        'per_person_cost': total_cost / people if people > 0 else 0,
        'breakdown': {
            'places_cost': places_cost,
            'stay_cost': stay_cost,
            'food_cost': food_cost
        },
        'stay': selected_stay,
        'itinerary': itinerary
    }

def get_alternatives(city, current_item_name, item_type):
    # Helper for the UI to fetch alternative places/food/stay
    places_data, stay_data, food_data = load_data()
    if item_type == 'place':
        alts = [p for p in places_data if str(p.get('City', '')).lower() == city.lower() and p.get('Name') != current_item_name]
        for a in alts:
            a['image_url'] = get_place_image(a.get('Name', ''), a.get('City', ''))
            a['safe_name'] = a.get('Name', '').replace("'", "")
        return alts
    elif item_type == 'food':
        alts = [f for f in food_data if str(f.get('City', '')).lower() == city.lower() and f.get('Restaurant') != current_item_name]
        for a in alts:
            a['image_url'] = get_food_image(a.get('City', ''))
            a['safe_name'] = a.get('Restaurant', '').replace("'", "")
        return alts
    elif item_type == 'stay':
        # current_item_name can be Type or combined. We'll match Accomadation_Type
        alts = [s for s in stay_data if str(s.get('City', '')).lower() == city.lower() and s.get('Accomadation_Type') != current_item_name]
        if not alts:
            fallback_types = [
                {'City': city, 'Accomadation_Type': 'Hotel', 'Accomdation_Cost': '2500'},
                {'City': city, 'Accomadation_Type': 'GuestHouse', 'Accomdation_Cost': '1500'},
                {'City': city, 'Accomadation_Type': 'Homestay', 'Accomdation_Cost': '800'},
                {'City': city, 'Accomadation_Type': 'Luxury Camps', 'Accomdation_Cost': '3500'},
                {'City': city, 'Accomadation_Type': 'Boutique Hotel', 'Accomdation_Cost': '5000'}
            ]
            alts = [s for s in fallback_types if s.get('Accomadation_Type') != current_item_name]
            
        used = set()
        for a in alts:
            a['image_url'] = get_stay_image(a.get('Accomadation_Type', ''), used)
        return alts
    return []
