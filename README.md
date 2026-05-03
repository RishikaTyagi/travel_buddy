<div align="center">
  <h1>🌍 Travel Buddy</h1>
  <p><strong>Your Ultimate AI-Powered Offline Travel Planner</strong></p>

  <p>
    <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white" alt="Flask" />
    <img src="https://img.shields.io/badge/SQLite-07405E?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite" />
    <img src="https://img.shields.io/badge/Gemini_AI-4285F4?style=for-the-badge&logo=google&logoColor=white" alt="Gemini" />
  </p>
</div>

<br />

Travel Buddy is an intelligent web application designed to help you plan your trips efficiently, even when you're offline. By combining curated offline datasets with the power of Google's Gemini AI, Travel Buddy generates customized day-by-day itineraries that fit your budget, preferences, and schedule.

---

## ✨ Key Features

- 🔋 **Offline-First Capabilities**: Access robust trip planning without an internet connection using local JSON datasets for places, stays, and food.
- 🤖 **AI Fallback & Generation**: Uses Google's Gemini AI to dynamically generate and fill in travel data for destinations that aren't available in the local cache.
- 💰 **Real-Time Budget Tracking**: Monitors your expenses across accommodation, activities, food, and transport, warning you if you exceed your limits.
- 🔄 **Dynamic Item Swapping**: Don't like a suggested restaurant or hotel? Swap it out instantly with smart alternatives while the budget recalculates on the fly.
- 🗺️ **Smart Routing & Transport**: Uses OSRM logic to calculate distances between locations and estimates realistic transport costs (Auto, Cab, Public Transport).
- 🔒 **Secure Authentication**: Built with a robust SQLite database using PBKDF2-SHA256 password hashing to keep user data safe.
- 🎨 **Premium UI/UX**: Features a beautiful, modern interface with dark/light modes, animated gradients, and seamless skeleton loading states.

## 🛠️ Tech Stack

- **Backend**: Python, Flask
- **Database**: SQLite
- **AI Integration**: Google Generative AI (Gemini 1.5 Pro)
- **APIs**: Unsplash & Pexels (for dynamic imagery), OSRM (for distance calculations)
- **Frontend**: HTML5, Vanilla CSS, Vanilla JavaScript

## 🚀 Getting Started

### Prerequisites

Make sure you have Python 3.8+ installed on your machine. You will also need API keys for:
- Google Gemini API
- Unsplash API
- Pexels API

### Installation

1. **Clone the repository** (if applicable) or navigate to the project directory:
   ```bash
   cd travel_buddy
   ```

2. **Create a virtual environment** (Recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**:
   Create a `.env` file in the root directory and add your API keys:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   PEXELS_API_KEY=your_pexels_api_key_here
   UNSPLASH_ACCESS_KEY=your_unsplash_access_key_here
   PORT=5000
   ```

5. **Run the Application**:
   You can start the app using the included batch script on Windows:
   ```bash
   start.bat
   ```
   Or manually via Python:
   ```bash
   python app.py
   ```

6. **Access the Web App**:
   Open your browser and navigate to `http://localhost:5000`.

## 📂 Project Structure

```text
travel_buddy/
├── app.py                 # Main Flask application and routing
├── logic_engine.py        # Core logic for itinerary generation and API calls
├── database.py            # SQLite database initialization and user auth operations
├── requirements.txt       # Project dependencies
├── .env                   # Environment variables (not tracked by git)
├── offlineData/           # Local JSON datasets (places.json, food.json, stay.json)
├── templates/             # HTML templates for the frontend
└── static/                # CSS, JavaScript, and static assets
```

## 💡 How It Works

1. **User Input**: Enter your destination city, number of days, travelers, budget, and preferences.
2. **Data Fetching**: The engine first checks `offlineData/`. If the data is insufficient, it queries Gemini AI.
3. **Optimization**: It builds an itinerary matching your preferences while strictly adhering to your budget, removing or replacing expensive items if necessary.
4. **Display**: The result is presented day-by-day, complete with images pulled from Unsplash/Pexels, and a real-time budget breakdown.

## 🤝 Contributing

Contributions, issues, and feature requests are welcome! Feel free to check the issues page if you want to contribute.

---
<div align="center">
  <i>Designed and built for seamless travel planning.</i>
</div>
