"""Unit tests for the database layer (init_db, create_user, login_user,
get_usage, increment_usage).

Because app.py executes Streamlit UI code at module level, we replicate
the pure-logic functions here with an injectable db_path parameter so
they can be tested without a running Streamlit server.
"""

import sqlite3

import pytest
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


# ---- helpers that mirror app.py logic but accept a db_path arg ----

def init_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            email TEXT,
            password TEXT
        )
        """
    )
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS usage (
            username TEXT,
            count INTEGER DEFAULT 0
        )
        """
    )
    conn.commit()
    conn.close()


def create_user(db_path: str, username: str, email: str, password: str):
    if not username or len(username) < 3:
        return False, "Username must be at least 3 characters"
    if not password or len(password) < 6:
        return False, "Password must be at least 6 characters"

    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    try:
        hashed_pw = pwd_context.hash(password)
        c.execute(
            "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
            (username, email, hashed_pw),
        )
        conn.commit()
        return True, "Account created successfully"
    except sqlite3.IntegrityError:
        return False, "Username already exists"
    except Exception as e:
        return False, "An error occurred during signup"
    finally:
        conn.close()


def login_user(db_path: str, username: str, email: str, password: str):
    """Returns (is_valid, fetched_username, fetched_email)."""
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    try:
        c.execute(
            "SELECT username, email, password FROM users WHERE username=? or email=?",
            (username, email),
        )
        data = c.fetchone()
        if data:
            is_valid = pwd_context.verify(password, data[2])
            return is_valid, data[0], data[1]
        return False, None, None
    except Exception:
        return False, None, None
    finally:
        conn.close()


def get_usage(db_path: str, username: str) -> int:
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT count FROM usage WHERE username=?", (username,))
    data = c.fetchone()
    conn.close()
    return data[0] if data else 0


def increment_usage(db_path: str, username: str) -> None:
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT count FROM usage WHERE username=?", (username,))
    data = c.fetchone()
    if data:
        c.execute("UPDATE usage SET count = count + 1 WHERE username=?", (username,))
    else:
        c.execute("INSERT INTO usage (username, count) VALUES (?, 1)", (username,))
    conn.commit()
    conn.close()


# ======================= Tests =======================


class TestInitDb:
    """Tests for init_db()."""

    def test_creates_tables(self, tmp_path):
        db_path = str(tmp_path / "fresh.db")
        init_db(db_path)

        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in c.fetchall()}
        conn.close()

        assert "users" in tables
        assert "usage" in tables

    def test_idempotent(self, tmp_path):
        db_path = str(tmp_path / "fresh.db")
        init_db(db_path)
        init_db(db_path)  # should not raise

        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in c.fetchall()}
        conn.close()
        assert "users" in tables


class TestCreateUser:
    """Tests for create_user()."""

    def test_success(self, tmp_db):
        ok, msg = create_user(tmp_db, "alice", "alice@example.com", "secret123")
        assert ok is True
        assert msg == "Account created successfully"

    def test_duplicate_username(self, tmp_db):
        create_user(tmp_db, "alice", "a@b.com", "secret123")
        ok, msg = create_user(tmp_db, "alice", "other@b.com", "secret456")
        assert ok is False
        assert msg == "Username already exists"

    def test_short_username(self, tmp_db):
        ok, msg = create_user(tmp_db, "ab", "a@b.com", "secret123")
        assert ok is False
        assert "at least 3 characters" in msg

    def test_empty_username(self, tmp_db):
        ok, msg = create_user(tmp_db, "", "a@b.com", "secret123")
        assert ok is False

    def test_short_password(self, tmp_db):
        ok, msg = create_user(tmp_db, "alice", "a@b.com", "12345")
        assert ok is False
        assert "at least 6 characters" in msg

    def test_empty_password(self, tmp_db):
        ok, msg = create_user(tmp_db, "alice", "a@b.com", "")
        assert ok is False

    def test_password_is_hashed_in_db(self, tmp_db):
        create_user(tmp_db, "alice", "a@b.com", "secret123")
        conn = sqlite3.connect(tmp_db)
        c = conn.cursor()
        c.execute("SELECT password FROM users WHERE username='alice'")
        stored = c.fetchone()[0]
        conn.close()
        assert stored != "secret123"
        assert pwd_context.verify("secret123", stored)

    def test_email_stored(self, tmp_db):
        create_user(tmp_db, "bob", "bob@example.com", "secret123")
        conn = sqlite3.connect(tmp_db)
        c = conn.cursor()
        c.execute("SELECT email FROM users WHERE username='bob'")
        email = c.fetchone()[0]
        conn.close()
        assert email == "bob@example.com"


class TestLoginUser:
    """Tests for login_user()."""

    def test_valid_login_by_username(self, tmp_db):
        create_user(tmp_db, "alice", "alice@example.com", "secret123")
        ok, uname, email = login_user(tmp_db, "alice", "", "secret123")
        assert ok is True
        assert uname == "alice"
        assert email == "alice@example.com"

    def test_valid_login_by_email(self, tmp_db):
        create_user(tmp_db, "alice", "alice@example.com", "secret123")
        ok, uname, email = login_user(tmp_db, "", "alice@example.com", "secret123")
        assert ok is True
        assert uname == "alice"

    def test_wrong_password(self, tmp_db):
        create_user(tmp_db, "alice", "alice@example.com", "secret123")
        ok, _, _ = login_user(tmp_db, "alice", "", "wrongpass")
        assert ok is False

    def test_nonexistent_user(self, tmp_db):
        ok, uname, email = login_user(tmp_db, "nobody", "", "secret123")
        assert ok is False
        assert uname is None
        assert email is None

    def test_login_after_duplicate_signup(self, tmp_db):
        create_user(tmp_db, "alice", "a@b.com", "pass1234")
        create_user(tmp_db, "alice", "x@y.com", "other789")  # fails
        ok, _, _ = login_user(tmp_db, "alice", "", "pass1234")
        assert ok is True
        ok2, _, _ = login_user(tmp_db, "alice", "", "other789")
        assert ok2 is False


class TestGetUsage:
    """Tests for get_usage()."""

    def test_returns_zero_for_new_user(self, tmp_db):
        assert get_usage(tmp_db, "newuser") == 0

    def test_returns_count_after_insert(self, tmp_db):
        conn = sqlite3.connect(tmp_db)
        conn.execute("INSERT INTO usage (username, count) VALUES ('alice', 5)")
        conn.commit()
        conn.close()
        assert get_usage(tmp_db, "alice") == 5


class TestIncrementUsage:
    """Tests for increment_usage()."""

    def test_first_increment_creates_row(self, tmp_db):
        increment_usage(tmp_db, "alice")
        assert get_usage(tmp_db, "alice") == 1

    def test_multiple_increments(self, tmp_db):
        for _ in range(5):
            increment_usage(tmp_db, "alice")
        assert get_usage(tmp_db, "alice") == 5

    def test_independent_users(self, tmp_db):
        increment_usage(tmp_db, "alice")
        increment_usage(tmp_db, "alice")
        increment_usage(tmp_db, "bob")
        assert get_usage(tmp_db, "alice") == 2
        assert get_usage(tmp_db, "bob") == 1

    def test_increment_existing_row(self, tmp_db):
        conn = sqlite3.connect(tmp_db)
        conn.execute("INSERT INTO usage (username, count) VALUES ('alice', 10)")
        conn.commit()
        conn.close()
        increment_usage(tmp_db, "alice")
        assert get_usage(tmp_db, "alice") == 11
