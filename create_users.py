
import sqlite3
import hashlib
import secrets
from getpass import getpass


def hash_password(password):
    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        600000
    ).hex()

    return salt + ":" + password_hash


connection = sqlite3.connect("booking_new.db")
cursor = connection.cursor()

for username, role in [
    ("student", "student"),
    ("teacher", "teacher")
]:
    password = getpass(f"Введите пароль для {username}: ")

    if not password:
        print("Пароль не может быть пустым")
        continue

    cursor.execute("""
    INSERT INTO users
    (username, password_hash, role)
    VALUES (?, ?, ?)
    ON CONFLICT(username) DO UPDATE SET
    password_hash = excluded.password_hash
""", (username, hash_password(password), role))

    if cursor.rowcount:
        print(f"Пользователь {username} создан!")
    else:
        print(f"Пользователь {username} уже существует")

connection.commit()
connection.close()
