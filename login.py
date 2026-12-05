import sqlite3
import hashlib
from pathlib import Path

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
                    phone_number TEXT CHECK(LENGTH(phone_number)=10)
                )
            ''')

    def register_user(self, username, password, phone_number):
        try:
            with self._get_connection() as conn:
                conn.execute(
                    "INSERT INTO USERS (username, password, phone_number) VALUES (?, ?, ?)",
                    (username, self._hash_password(password), phone_number)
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