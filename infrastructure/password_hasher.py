import hashlib
import hmac
import secrets


def hash_password(password):
    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        600000
    ).hex()

    return salt + ":" + password_hash


def verify_password(password, stored_hash):
    salt, password_hash = stored_hash.split(":")

    new_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        600000
    ).hex()

    return hmac.compare_digest(new_hash, password_hash)