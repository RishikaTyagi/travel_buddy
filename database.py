import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'travel_buddy.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            password TEXT NOT NULL,
            gender TEXT,
            age INTEGER
        )
    ''')
    conn.commit()
    conn.close()

def register_user(name, email, phone, password, gender, age):
    conn = get_db_connection()
    try:
        conn.execute('''
            INSERT INTO users (name, email, phone, password, gender, age)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (name, email, phone, password, gender, age))
        conn.commit()
        success = True
    except sqlite3.IntegrityError:
        success = False # Email already exists
    conn.close()
    return success

def verify_user(email, password):
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE email = ? AND password = ?', (email, password)).fetchone()
    conn.close()
    return user
