"""Salted password hashing (NFR1).

Author: Student 1
"""

import base64
import hashlib
import hmac
import secrets


class PasswordHasher:
    """Hashes with PBKDF2. The stored text is "iterations:salt:hash", so the cost can be raised later."""

    ALGORITHM = "sha512"
    ITERATIONS = 220_000
    SALT_BYTES = 16
    HASH_BYTES = 32

    @staticmethod
    def hash(password: str) -> str:
        salt = secrets.token_bytes(PasswordHasher.SALT_BYTES)
        derived = PasswordHasher._derive(password, salt, PasswordHasher.ITERATIONS)
        return (f"{PasswordHasher.ITERATIONS}:{base64.b64encode(salt).decode()}"
                f":{base64.b64encode(derived).decode()}")

    @staticmethod
    def matches(password: str, stored_hash: str) -> bool:
        iterations, salt, expected = stored_hash.split(":")
        actual = PasswordHasher._derive(password, base64.b64decode(salt), int(iterations))
        return hmac.compare_digest(base64.b64decode(expected), actual)

    @staticmethod
    def _derive(password: str, salt: bytes, iterations: int) -> bytes:
        return hashlib.pbkdf2_hmac(PasswordHasher.ALGORITHM, password.encode("utf-8"), salt,
                                   iterations, PasswordHasher.HASH_BYTES)
