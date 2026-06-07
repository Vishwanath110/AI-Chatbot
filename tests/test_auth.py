"""Unit tests for authentication / password hashing logic."""

from passlib.context import CryptContext

# Mirror the exact config from app.py
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


class TestPasswordHashing:
    """Verify passlib CryptContext behaves as the app expects."""

    def test_hash_differs_from_plaintext(self):
        hashed = pwd_context.hash("mypassword")
        assert hashed != "mypassword"

    def test_verify_correct_password(self):
        hashed = pwd_context.hash("mypassword")
        assert pwd_context.verify("mypassword", hashed) is True

    def test_verify_wrong_password(self):
        hashed = pwd_context.hash("mypassword")
        assert pwd_context.verify("wrongpassword", hashed) is False

    def test_different_hashes_for_same_password(self):
        h1 = pwd_context.hash("same")
        h2 = pwd_context.hash("same")
        # salted hashes should differ
        assert h1 != h2

    def test_both_verify_for_same_password(self):
        h1 = pwd_context.hash("same")
        h2 = pwd_context.hash("same")
        assert pwd_context.verify("same", h1) is True
        assert pwd_context.verify("same", h2) is True

    def test_empty_password_hashes(self):
        hashed = pwd_context.hash("")
        assert pwd_context.verify("", hashed) is True
        assert pwd_context.verify("notempty", hashed) is False

    def test_unicode_password(self):
        pw = "p\u00e4ssw\u00f6rd\U0001f600"
        hashed = pwd_context.hash(pw)
        assert pwd_context.verify(pw, hashed) is True

    def test_long_password(self):
        pw = "a" * 1000
        hashed = pwd_context.hash(pw)
        assert pwd_context.verify(pw, hashed) is True
