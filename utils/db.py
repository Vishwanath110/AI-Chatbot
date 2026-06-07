import sqlite3
import logging
from contextlib import contextmanager

logger = logging.getLogger(__name__)

DB_PATH = "app.db"


@contextmanager
def get_db():
    """Context manager for database connections."""
    conn = sqlite3.connect(DB_PATH)
    try:
        yield conn, conn.cursor()
        conn.commit()
    finally:
        conn.close()


def init_db():
    """Create tables if they don't exist."""
    with get_db() as (conn, c):
        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                email TEXT,
                password TEXT
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS usage (
                username TEXT,
                count INTEGER DEFAULT 0
            )
        """)


def create_user(username, email, password, pwd_context):
    """Create a new user account. Returns (success, message)."""
    if not username or len(username) < 3:
        return False, "Username must be at least 3 characters"
    if not password or len(password) < 6:
        return False, "Password must be at least 6 characters"

    with get_db() as (conn, c):
        try:
            hashed_pw = pwd_context.hash(password)
            c.execute(
                "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                (username, email, hashed_pw),
            )
            logger.info(f"User created: {username}")
            return True, "Account created successfully"
        except sqlite3.IntegrityError:
            logger.warning(f"Signup failed: Username already exists - {username}")
            return False, "Username already exists"
        except Exception as e:
            logger.error(f"Signup error: {e}")
            return False, "An error occurred during signup"


def login_user(username, email, password, pwd_context, session_state):
    """Authenticate a user. Returns True on success."""
    with get_db() as (conn, c):
        try:
            c.execute(
                "SELECT username, email, password FROM users WHERE username=? or email=?",
                (username, email),
            )
            data = c.fetchone()
            if data:
                session_state.user = data[0]
                session_state.email = data[1]
                is_valid = pwd_context.verify(password, data[2])
                if is_valid:
                    logger.info(f"User logged in: {data[0]}")
                return is_valid
            logger.warning(f"Login attempt failed for: {username or email}")
            return False
        except Exception as e:
            logger.error(f"Login error: {e}")
            return False


def get_usage(username):
    """Return the current usage count for a user."""
    with get_db() as (conn, c):
        c.execute("SELECT count FROM usage WHERE username=?", (username,))
        data = c.fetchone()
        return data[0] if data else 0


def increment_usage(username):
    """Increment usage count for a user, inserting a row if needed."""
    with get_db() as (conn, c):
        c.execute("SELECT count FROM usage WHERE username=?", (username,))
        data = c.fetchone()
        if data:
            c.execute("UPDATE usage SET count = count + 1 WHERE username=?", (username,))
        else:
            c.execute("INSERT INTO usage (username, count) VALUES (?, 1)", (username,))
