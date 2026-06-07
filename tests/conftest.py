"""Shared fixtures for AI-Chatbot tests."""

import os
import sqlite3
import tempfile

import pytest


@pytest.fixture()
def tmp_db(tmp_path):
    """Create a temporary SQLite database with the app schema.

    Yields the path (str) to the database file.
    """
    db_path = str(tmp_path / "test.db")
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
    yield db_path


@pytest.fixture()
def tmp_workdir(tmp_path, monkeypatch):
    """Change the working directory to a temporary directory for file-based tests."""
    monkeypatch.chdir(tmp_path)
    return tmp_path
