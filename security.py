"""Password hashing and token helpers (standard library only)."""

import hashlib
import hmac
import secrets

ITERATIONS = 120_000


def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), ITERATIONS)
    return "pbkdf2_sha256${}${}${}".format(ITERATIONS, salt, digest.hex())


def verify_password(password, stored):
    try:
        algo, iterations, salt, digest = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        calc = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iterations))
        return hmac.compare_digest(calc.hex(), digest)
    except (ValueError, AttributeError):
        return False


def new_token():
    return secrets.token_urlsafe(24)


def new_session_id():
    return secrets.token_urlsafe(32)
