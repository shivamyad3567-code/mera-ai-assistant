import sqlite3
import hashlib
from datetime import date

DB_NAME = "database.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS chats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        role TEXT,
        message TEXT,
        chat_date TEXT
    )""")
    conn.commit()
    conn.close()

def hash_pass(password):
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(username, password):
    if len(username) < 3 or len(password) < 4:
        return False, "Username kam se kam 3 aur Password 4 akshar ka rakhein."
    try:
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username.lower(), hash_pass(password)))
        conn.commit()
        conn.close()
        return True, "Account ban gaya! Ab login karein."
    except sqlite3.IntegrityError:
        return False, "Yeh username pehle se liya ja chuka hai."

def verify_user(username, password):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT password FROM users WHERE username = ?", (username.lower(),))
    row = c.fetchone()
    conn.close()
    return row is not None and row[0] == hash_pass(password)

def save_message(username, role, message):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    today = str(date.today())
    c.execute("INSERT INTO chats (username, role, message, chat_date) VALUES (?, ?, ?, ?)",
              (username.lower(), role, message, today))
    conn.commit()
    conn.close()

def get_chat_history(username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT role, message FROM chats WHERE username = ? ORDER BY id ASC", (username.lower(),))
    rows = c.fetchall()
    conn.close()
    return rows

def get_today_count(username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    today = str(date.today())
    c.execute("SELECT COUNT(*) FROM chats WHERE username = ? AND role = 'user' AND chat_date = ?",
              (username.lower(), today))
    count = c.fetchone()[0]
    conn.close()
    return count

init_db()