import sqlite3
import hashlib
from pathlib import Path
import re

class login:
    def __init__(self):
        self.db_name = str(Path(__file__).resolve().parent / "users_data.db")
        self.create_table()

    def _get_connection(self):
        return sqlite3.connect(self.db_name)

    def _hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()

    def create_table(self):
        with self._get_connection() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS USERS (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL
                )
            ''')
    def email_exists(self,email):
        with self._get_connection() as conn:
            cursor=conn.execute("SELECT * FROM users WHERE email=?",(email,))
            return cursor.fetchall()
        
    def validate_email(self,email):
        email_regex=r'^[a-zA-Z0-9,_%+-]+@[a-zA-Z0-9,-]+\.[a-zA-Z]{2,}$'
        return re.match(email_regex,email) is not None
    def Hash_email(self,email):
        return hashlib.sha256(email.encode()).hexdigest()

    def register_user(self, username, password, email):
        if not self.validate_email(email):
            return False
        if self.email_exists(email):
            return False
        try:
            with self._get_connection() as conn:
                conn.execute(
                    "INSERT INTO USERS (username, password, email) VALUES (?, ?, ?)",
                    (username, self._hash_password(password), self.Hash_email(email))
                )
            return True
        except sqlite3.IntegrityError:
            return False
    def login_user(self, username, password):
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM USERS WHERE username=? AND password=?",
                (username, self._hash_password(password))
            )
            return cursor.fetchone()

    def authenticate(self, username, password):
        return bool(self.login_user(username, password))
        return bool(self.login_user(username, password))
