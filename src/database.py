import sqlite3
from datetime import datetime
import logging
from passlib.context import CryptContext

DB_NAME = "alerts.db"

# Password Hashing Config
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

logger = logging.getLogger(__name__)

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Alerts Table
    c.execute('''CREATE TABLE IF NOT EXISTS alerts 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  type TEXT, 
                  message TEXT, 
                  confidence REAL DEFAULT 0.0,
                  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    
    # Users Table
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  username TEXT UNIQUE, 
                  password_hash TEXT)''')
    
    conn.commit()
    conn.close()
    
    # Ensure default admin exists
    create_default_user()

def create_default_user():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username = ?", ("admin",))
    if not c.fetchone():
        hashed_pw = pwd_context.hash("parent123")
        c.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", ("admin", hashed_pw))
        conn.commit()
        logger.info("Default admin user created.")
    conn.close()

def verify_user(username, password):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = c.fetchone()
    conn.close()
    
    if user and pwd_context.verify(password, user['password_hash']):
        return True
    return False

def log_alert(type, message, confidence=0.0):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO alerts (type, message, confidence) VALUES (?, ?, ?)", 
              (type, message, confidence))
    conn.commit()
    conn.close()

def get_recent_alerts(limit=10):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (limit,))
    rows = [dict(row) for row in c.fetchall()]
    conn.close()
    return rows
